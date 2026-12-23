import asyncio
import json
import os
from contextlib import aclosing, suppress

from fastapi import WebSocket, WebSocketDisconnect

from shared.internal.constants import DEFAULT_SSHKEY_CLONE_PATH, LOCAL_HOSTS
from shared.internal.web_configuration import WebConfiguration
from shared.utils.das_cli_response import clean_cli_output


class LogsServices:

    _STDOUT_READ_SIZE = 65_536

    def __init__(self, web_config: WebConfiguration):
        self.web_config = web_config

    async def stream_service_logs(
        self,
        websocket: WebSocket,
        target_ip: str,
        service_name: str,
    ) -> None:
        try:
            async with aclosing(self._iter_log_events(target_ip, service_name)) as stream:
                async def forward_events() -> None:
                    async for event in stream:
                        try:
                            await websocket.send_json(event)
                        except (WebSocketDisconnect, RuntimeError):
                            return

                        if self._event_is_terminal(event):
                            await self._close_log_socket(websocket)
                            return

                async def watch_disconnect() -> None:
                    try:
                        while True:
                            message = await websocket.receive()
                            if message.get("type") == "websocket.disconnect":
                                return
                    except WebSocketDisconnect:
                        return

                forward_task = asyncio.create_task(forward_events())
                disconnect_task = asyncio.create_task(watch_disconnect())
                done, pending = await asyncio.wait(
                    {forward_task, disconnect_task},
                    return_when=asyncio.FIRST_COMPLETED,
                )

                for task in pending:
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task

                for task in done:
                    if task.cancelled():
                        continue
                    error = task.exception()
                    if error:
                        raise error
        except WebSocketDisconnect:
            return
        except Exception as exc:
            await self._yield_socket_error(websocket, exc)

    def build_logs_follow_command(self, target_ip: str, service_name: str) -> list[str]:
        command = ["das-cli", "logs", service_name, "--follow", "--tail", "500", "-o", "json"]
        if target_ip in LOCAL_HOSTS:
            return command

        profile = self.web_config.user_profile or {}
        ssh_username = profile.get("profile_username") or "root"
        ssh_key = profile.get("profile_ssh_keypath") or DEFAULT_SSHKEY_CLONE_PATH
        if not os.path.exists(ssh_key):
            raise ValueError("SSH key is not configured. Set up your profile first.")

        command.extend([
            "--remote",
            "--host",
            target_ip,
            "-u",
            ssh_username,
            "-k",
            ssh_key,
        ])
        return command

    async def _iter_log_events(self, target_ip: str, service_name: str):
        target = (target_ip or "").strip()
        service = (service_name or "").strip()
        if not target or not service:
            yield self._log_stream_error("target_ip and service_name are required.")
            return

        try:
            command = self.build_logs_follow_command(target, service)
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError:
            yield self._log_stream_error("das-cli not found.")
            return
        except Exception as exc:
            yield self._log_stream_error(str(exc) or exc.__class__.__name__)
            return

        try:
            async for line_bytes in self._iter_stdout_records(process.stdout):
                cleaned = clean_cli_output(line_bytes.decode(errors="replace"))
                if not cleaned:
                    continue

                event = self._parse_log_line(cleaned)
                yield event
                if self._event_is_terminal(event):
                    return

            return_code = await process.wait()
            if return_code:
                yield self._log_stream_error("Failed to stream service logs.")
        except Exception as exc:
            yield self._log_stream_error(str(exc) or exc.__class__.__name__)
        finally:
            await self._stop_log_process(process)

    async def _iter_stdout_records(self, stdout):
        buffer = bytearray()

        while True:
            chunk = await stdout.read(self._STDOUT_READ_SIZE)
            if not chunk:
                if buffer:
                    yield bytes(buffer)
                return

            start = 0
            while start < len(chunk):
                newline_at = chunk.find(b"\n", start)
                if newline_at == -1:
                    buffer.extend(chunk[start:])
                    break

                buffer.extend(chunk[start:newline_at])
                yield bytes(buffer)
                buffer.clear()
                start = newline_at + 1

    async def _yield_socket_error(self, websocket: WebSocket, exc: Exception) -> None:
        message = str(exc) or exc.__class__.__name__
        try:
            await websocket.send_json(self._log_stream_error(message))
        except (WebSocketDisconnect, RuntimeError):
            return
        await self._close_log_socket(websocket)

    async def _close_log_socket(self, websocket: WebSocket) -> None:
        await asyncio.sleep(0.1)
        try:
            await websocket.close(code=1011, reason="Log stream error")
        except RuntimeError:
            pass

    @staticmethod
    def _log_stream_error(message: str) -> dict:
        return {
            "status": "error",
            "message": message,
            "errors": message,
        }

    @staticmethod
    def _event_is_terminal(event: dict) -> bool:
        status = event.get("status")
        if status is not None and str(status).strip().lower() == "error":
            return True

        if event.get("errors"):
            return True

        return bool(event.get("error"))

    @staticmethod
    def _parse_log_line(cleaned: str) -> dict:
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            return {
                "status": "info",
                "message": cleaned,
            }

        if isinstance(parsed, dict):
            return parsed

        return {
            "status": "info",
            "message": cleaned,
        }

    @staticmethod
    async def _stop_log_process(process) -> None:
        if process.returncode is not None:
            return

        try:
            process.terminate()
            await process.wait()
        except Exception:
            pass
