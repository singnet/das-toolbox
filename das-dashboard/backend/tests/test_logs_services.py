import asyncio
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from controllers.logs_controllers import router
from services.logs_services import LogsServices
from services_init import LOGS_SERVICES


class _ProfileConfig:
    def __init__(self, profile=None):
        self.user_profile = profile or {}


class _Stdout:
    def __init__(self, lines, hang_after=False):
        self._buffer = b"".join(lines)
        self._offset = 0
        self._hang_after = hang_after
        self._hang = asyncio.Event()

    async def read(self, n=-1):
        if self._offset >= len(self._buffer):
            if self._hang_after:
                await self._hang.wait()
            return b""

        if n is None or n < 0:
            n = len(self._buffer) - self._offset

        chunk = self._buffer[self._offset:self._offset + n]
        self._offset += len(chunk)
        return chunk

    def release(self):
        self._hang.set()


class _Process:
    def __init__(self, lines, returncode=0, hang_after=False):
        self.stdout = _Stdout(lines, hang_after=hang_after)
        self.returncode = None
        self._returncode = returncode
        self.terminated = False

    def terminate(self):
        self.terminated = True
        self.returncode = -15
        self.stdout.release()

    async def wait(self):
        if self.returncode is None:
            self.returncode = self._returncode
        return self.returncode


def _service(profile=None) -> LogsServices:
    return LogsServices(_ProfileConfig(profile))


def _collect(service: LogsServices, target_ip: str, service_name: str) -> list[dict]:
    async def collect():
        return [
            event
            async for event in service._iter_log_events(target_ip, service_name)
        ]

    return asyncio.run(collect())


def test_local_logs_command_follows_without_remote():
    command = _service().build_logs_follow_command("localhost", "redis")

    assert command == ["das-cli", "logs", "redis", "--follow", "--tail", "500", "-o", "json"]
    assert "--remote" not in command


def test_remote_logs_command_uses_remote_host(monkeypatch):
    monkeypatch.setattr(
        "services.logs_services.os.path.exists",
        lambda path: path == "/keys/id",
    )
    service = _service({
        "profile_username": "ubuntu",
        "profile_ssh_keypath": "/keys/id",
    })

    command = service.build_logs_follow_command("10.0.0.8", "query-agent")

    assert command == [
        "das-cli",
        "logs",
        "query-agent",
        "--follow",
        "--tail",
        "500",
        "-o",
        "json",
        "--remote",
        "--host",
        "10.0.0.8",
        "-u",
        "ubuntu",
        "-k",
        "/keys/id",
    ]


def test_stream_yields_cli_payload_and_stops_on_error_status(monkeypatch):
    info = {"status": "info", "message": "ready", "service": "redis"}
    failure = {"status": "error", "message": "container is down", "errors": ["down"]}
    lines = [
        (json.dumps(info) + "\n").encode(),
        (json.dumps(failure) + "\n").encode(),
        b'{"status":"info","message":"ignored"}\n',
    ]
    process = _Process(lines)

    async def start(*args, **kwargs):
        return process

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)
    events = _collect(_service(), "127.0.0.1", "redis")

    assert events == [info, failure]
    assert process.terminated is True
    assert LogsServices._event_is_terminal(failure) is True
    assert LogsServices._event_is_terminal(info) is False


def test_stream_stops_when_errors_field_is_present(monkeypatch):
    failure = {"status": "info", "message": "partial", "errors": "ssh failed"}
    process = _Process([(json.dumps(failure) + "\n").encode()])

    async def start(*args, **kwargs):
        return process

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)
    events = _collect(_service(), "localhost", "redis")

    assert events == [failure]
    assert process.terminated is True


def test_stream_keeps_plain_text_log_lines(monkeypatch):
    process = _Process([
        b"about to fork child process, waiting until server is ready for connections.\n",
        b'{"status":"info","message":"ready"}\n',
    ])

    async def start(*args, **kwargs):
        return process

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)
    events = _collect(_service(), "localhost", "mongodb")

    assert events == [
        {
            "status": "info",
            "message": "about to fork child process, waiting until server is ready for connections.",
        },
        {"status": "info", "message": "ready"},
    ]


def test_stream_delivers_record_larger_than_default_reader_limit(monkeypatch):
    payload = {"status": "info", "message": "y" * 70_000}
    later = {"status": "info", "message": "after large record"}
    process = _Process([
        (json.dumps(payload) + "\n").encode(),
        (json.dumps(later) + "\n").encode(),
    ])

    async def start(*args, **kwargs):
        return process

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)
    events = _collect(_service(), "localhost", "redis")

    assert events == [payload, later]


def test_stream_yields_last_error_when_cli_is_missing(monkeypatch):
    async def start(*args, **kwargs):
        raise FileNotFoundError("das-cli")

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)
    events = _collect(_service(), "localhost", "redis")

    assert events == [{
        "status": "error",
        "message": "das-cli not found.",
        "errors": "das-cli not found.",
    }]


def test_websocket_sends_events_and_closes_on_terminal_error(monkeypatch):
    async def fake_stream(target_ip, service_name):
        assert target_ip == "localhost"
        assert service_name == "redis"
        yield {"status": "info", "message": "hello"}
        yield {"status": "error", "message": "fail", "errors": "fail"}
        yield {"status": "info", "message": "should-not-arrive"}

    monkeypatch.setattr(LOGS_SERVICES, "_iter_log_events", fake_stream)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    with client.websocket_connect(
        "/dashboard/services/logs/?target_ip=localhost&service_name=redis"
    ) as websocket:
        assert websocket.receive_json() == {"status": "info", "message": "hello"}
        assert websocket.receive_json() == {
            "status": "error",
            "message": "fail",
            "errors": "fail",
        }
        with pytest.raises(WebSocketDisconnect):
            websocket.receive_json()


def test_websocket_yields_last_error_when_stream_fails(monkeypatch):
    async def fake_stream(target_ip, service_name):
        yield {"status": "info", "message": "hello"}
        raise RuntimeError("pipe broken")

    monkeypatch.setattr(LOGS_SERVICES, "_iter_log_events", fake_stream)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    with client.websocket_connect(
        "/dashboard/services/logs/?target_ip=10.0.0.8&service_name=mongodb"
    ) as websocket:
        assert websocket.receive_json()["message"] == "hello"
        error = websocket.receive_json()
        assert error["status"] == "error"
        assert error["message"] == "pipe broken"
        assert error["errors"] == "pipe broken"
        with pytest.raises(WebSocketDisconnect):
            websocket.receive_json()


def test_websocket_disconnect_closes_pending_stream(monkeypatch):
    closed = {"value": False}

    async def fake_stream(target_ip, service_name):
        try:
            yield {"status": "info", "message": "hello"}
            await asyncio.Event().wait()
        finally:
            closed["value"] = True

    monkeypatch.setattr(LOGS_SERVICES, "_iter_log_events", fake_stream)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    with client.websocket_connect(
        "/dashboard/services/logs/?target_ip=localhost&service_name=redis"
    ) as websocket:
        assert websocket.receive_json() == {"status": "info", "message": "hello"}

    assert closed["value"] is True


def test_disconnect_stops_process_while_stdout_read_is_pending(monkeypatch):
    process = _Process(
        [b'{"status":"info","message":"hello"}\n'],
        hang_after=True,
    )

    async def start(*args, **kwargs):
        return process

    monkeypatch.setattr("services.logs_services.asyncio.create_subprocess_exec", start)

    class _FakeWebSocket:
        def __init__(self):
            self.sent = []
            self.incoming = asyncio.Queue()

        async def send_json(self, event):
            self.sent.append(event)

        async def receive(self):
            return await self.incoming.get()

        async def close(self, code=1000, reason=None):
            return None

    async def run():
        websocket = _FakeWebSocket()
        task = asyncio.create_task(
            _service().stream_service_logs(websocket, "localhost", "redis")
        )
        while not websocket.sent:
            await asyncio.sleep(0)
        await websocket.incoming.put({"type": "websocket.disconnect"})
        await asyncio.wait_for(task, timeout=2)

    asyncio.run(run())

    assert process.terminated is True
