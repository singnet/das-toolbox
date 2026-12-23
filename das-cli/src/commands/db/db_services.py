import click

from common import Command, StdoutSeverity
from common.container_manager.atomdb.mongodb_container_manager import MongodbContainerManager
from common.container_manager.atomdb.morkdb_container_manager import MorkdbContainerManager
from common.container_manager.atomdb.redis_container_manager import RedisContainerManager
from common.docker.exceptions import (
    DockerContainerDuplicateError,
    DockerContainerNotFoundError,
    DockerError,
)
from common.exceptions import PortBindingError
from common.factory.atomdb.remote_start_targets import remote_local_persistences
from common.service_response import ServiceResponse, StdoutStatus

CLI_SERVICE_NAME = "database"
LOCAL_NODE_HOSTS = {"", "localhost", "127.0.0.1", "0.0.0.0"}
SCOPED_DB_SERVICES = {"redis", "mongodb", "morkdb"}


def invoked_db_service() -> str | None:
    ctx = click.get_current_context(silent=True)
    while ctx is not None:
        if ctx.info_name in SCOPED_DB_SERVICES:
            return ctx.info_name
        ctx = ctx.parent
    return None


def run_configured_backends(
    command,
    action: str,
    *,
    prune: bool = False,
    service: str | None = None,
) -> None:
    """Start or stop the databases selected by atomdb.type."""
    settings = command._settings
    atomdb_type = settings.get("atomdb.type")
    service = service if service is not None else invoked_db_service()

    if atomdb_type == "adapterdb":
        atomdb_type = settings.get("atomdb.adapterdb.atomdb_backend.type")

    if atomdb_type == "inmemorydb":
        command.log(
            f"InMemoryDB is not supported on the 'db {action}' command",
            severity=StdoutSeverity.WARNING,
        )
        return

    if atomdb_type == "redismongodb":
        provider = command._atomdb_backend.get_active_providers()[0]
        _redis_mongo(command, action, provider, prune=prune, service=service)
        return

    if atomdb_type == "morkdb":
        provider = command._atomdb_backend.get_active_providers()[0]
        _mork_mongo(command, action, provider, prune=prune, service=service)
        return

    if atomdb_type == "remotedb":
        providers = {
            provider.peer_uid: provider
            for provider in command._atomdb_backend.get_active_providers()
            if getattr(provider, "peer_uid", None)
        }
        started = False
        for persistence in remote_local_persistences(settings.get_content()):
            provider = providers.get(persistence["codename"])
            if provider is None:
                continue
            if not _persistence_supports_service(persistence["type"], service):
                continue
            verb = "Stopping" if action == "stop" else "Starting"
            command.log(f"{verb} RemoteDB local persistence {persistence['codename']}...")
            if persistence["type"] == "redismongodb":
                _redis_mongo(command, action, provider, prune=prune, service=service)
                started = True
            elif persistence["type"] == "morkdb":
                _mork_mongo(command, action, provider, prune=prune, service=service)
                started = True

        if not started:
            if service:
                command.log(
                    f"{service} is not configured for the current AtomDB type.",
                    severity=StdoutSeverity.WARNING,
                )
            else:
                command.log(
                    "RemoteDB has no Redis or Mork local persistence to start.",
                    severity=StdoutSeverity.WARNING,
                )


def _persistence_supports_service(persistence_type: str, service: str | None) -> bool:
    if service in (None, "mongodb"):
        return persistence_type in {"redismongodb", "morkdb"}
    if service == "redis":
        return persistence_type == "redismongodb"
    if service == "morkdb":
        return persistence_type == "morkdb"
    return False


def _redis_mongo(
    command, action: str, provider, *, prune: bool, service: str | None = None
) -> None:
    if service == "morkdb":
        command.log(
            "MorkDB is not configured for the current AtomDB type.",
            severity=StdoutSeverity.WARNING,
        )
        return

    if action == "stop":
        if service in (None, "redis"):
            command._db.stop_redis(provider.redis_container_manager, prune=prune)
        if service in (None, "mongodb"):
            command._db.stop_mongodb(provider.mongodb_container_manager, prune=prune)
        return

    if service in (None, "redis"):
        command._db.start_redis(provider.redis_container_manager)
    if service in (None, "mongodb"):
        command._db.start_mongodb(provider.mongodb_container_manager)


def _mork_mongo(command, action: str, provider, *, prune: bool, service: str | None = None) -> None:
    if service == "redis":
        command.log(
            "Redis is not configured for the current AtomDB type.",
            severity=StdoutSeverity.WARNING,
        )
        return

    if action == "stop":
        if service in (None, "mongodb"):
            command._db.stop_mongodb(provider.mongodb_container_manager, prune=prune)
        if service in (None, "morkdb"):
            command._db.stop_morkdb(provider.morkdb_container_manager, prune=prune)
        return

    if service in (None, "mongodb"):
        command._db.start_mongodb(provider.mongodb_container_manager)
    if service in (None, "morkdb"):
        command._db.start_morkdb(provider.morkdb_container_manager)


class DbOperations:
    def __init__(self, command: Command) -> None:
        self._command = command
        self.errors: list[str] = []

    def reset(self) -> None:
        self.errors = []

    def log(self, message: str, severity: StdoutSeverity = StdoutSeverity.INFO) -> None:
        self._command.log(message, severity=severity)

    def stdout(self, *args, **kwargs) -> None:
        self._command.stdout(*args, **kwargs)

    def get_execution_context(self):
        return self._command.get_execution_context()

    def _resolve_public_ip(self, node_ip: str) -> str:
        return self.get_execution_context().source.get("ip") or node_ip

    def _set_node_context(self, manager, context: str) -> None:
        if context and context != "default":
            manager.set_exec_context(context)
        else:
            manager.unset_exec_context()

    def _missing_remote_context(self, service: str, node: dict) -> bool:
        node_ip = node.get("ip", "")
        if node.get("context") or node_ip in LOCAL_NODE_HOSTS:
            return False

        self._record_error(
            f"{service} node {node_ip} has no Docker context. "
            "Run 'das-cli config set --file <config path>' to create it."
        )
        return True

    def _record_error(self, message: str) -> None:
        self.errors.append(message)

    def finish(self, action: str, success_message: str, **extra_details) -> None:
        if self.errors:
            error_lines = "\n".join(f"- {error}" for error in self.errors)
            self.stdout(
                dict(
                    ServiceResponse(
                        service=CLI_SERVICE_NAME,
                        action=action,
                        status=StdoutStatus.ERROR,
                        message=f"Database command failed.\n{error_lines}",
                        errors=self.errors,
                        **extra_details,
                    )
                ),
                severity=StdoutSeverity.ERROR,
            )
            return

        self.stdout(
            dict(
                ServiceResponse(
                    service=CLI_SERVICE_NAME,
                    action=action,
                    status=StdoutStatus.SUCCESS,
                    message=success_message,
                    **extra_details,
                )
            ),
            severity=StdoutSeverity.SUCCESS,
        )

    def start_redis(self, manager: RedisContainerManager) -> None:
        self.log("Starting Redis service...", severity=StdoutSeverity.INFO)
        self._start_redis_nodes(manager)

    def _start_redis_nodes(self, manager: RedisContainerManager) -> None:
        options = manager._options
        port = options["redis_port"]
        nodes = options["redis_nodes"]
        cluster = options["redis_cluster"]
        redis_errors: list[str] = []

        for node in nodes:
            if self._missing_remote_context("Redis", node):
                redis_errors.append(node.get("ip", ""))
                continue

            context = node.get("context", "")
            node_username = node.get("username", "")
            node_ip = node.get("ip", "")
            public_ip = self._resolve_public_ip(node_ip)

            try:
                self._set_node_context(manager, context)

                try:
                    manager.start_container(port, node_username, node_ip, cluster)
                    self.log(
                        f"Redis has started successfully on port {port} at {public_ip}, "
                        f"operating under the server user {node_username}.",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerDuplicateError:
                    self.log(
                        f"Redis is already running. It is currently listening on port {port} at "
                        f"{public_ip} under the server user {node_username}.",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    msg = f"Failed to start Redis at {public_ip} under {node_username}: {error}"
                    redis_errors.append(msg)
                    self._record_error(msg)
            finally:
                manager.unset_exec_context()

        if cluster and not redis_errors:
            try:
                manager.start_cluster(nodes, port)
            except Exception as error:
                self._record_error(
                    f"Failed to start Redis cluster. Please check connectivity between nodes: {error}"
                )

    def start_mongodb(self, manager: MongodbContainerManager) -> None:
        self.log("Starting MongoDB service...", severity=StdoutSeverity.INFO)
        self._start_mongo_nodes(manager)

    def _start_mongo_nodes(self, manager: MongodbContainerManager) -> None:
        options = manager._options
        port = options["mongodb_port"]
        nodes = options["mongodb_nodes"]
        cluster = options["mongodb_cluster"]
        username = options["mongodb_username"]
        password = options["mongodb_password"]
        cluster_key = options.get("mongodb_cluster_secret_key")
        mongo_errors: list[str] = []

        for node in nodes:
            if self._missing_remote_context("MongoDB", node):
                mongo_errors.append(node.get("ip", ""))
                continue

            context = node.get("context", "")
            node_username = node.get("username", "")
            node_ip = node.get("ip", "")
            public_ip = self._resolve_public_ip(node_ip)
            cluster_node = self._normalize_cluster_node(node) if cluster else None

            try:
                self._set_node_context(manager, context)

                try:
                    manager.start_container(port, username, password, cluster_node, cluster_key)
                    self.log(
                        f"MongoDB has started successfully on port {port} at {public_ip}, "
                        f"operating under the server user {node_username}.",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerDuplicateError:
                    self.log(
                        f"MongoDB is already running. It is currently listening on port {port} at "
                        f"{public_ip} under the server user {node_username}.",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    msg = f"Failed to start MongoDB at {public_ip} under {node_username}: {error}"
                    mongo_errors.append(msg)
                    self._record_error(msg)
            finally:
                manager.unset_exec_context()

        if cluster and not mongo_errors:
            try:
                manager.start_cluster(nodes, port, username, password)
            except Exception as error:
                self._record_error(
                    f"Failed to start MongoDB cluster. Please check connectivity between nodes: {error}"
                )

    @staticmethod
    def _normalize_cluster_node(node: dict) -> dict:
        return {
            **node,
            "host": node.get("host") or node.get("ip", ""),
        }

    def start_morkdb(self, manager: MorkdbContainerManager) -> None:
        port = manager._options["morkdb_port"]
        nodes = manager._options.get("morkdb_nodes") or [
            {"context": "default", "ip": "localhost", "username": ""}
        ]
        self.log("Starting MorkDB service...", severity=StdoutSeverity.INFO)

        for node in nodes:
            if self._missing_remote_context("MorkDB", node):
                continue

            context = node.get("context", "")
            node_username = node.get("username", "")
            public_ip = self._resolve_public_ip(node.get("ip", ""))
            try:
                self._set_node_context(manager, context)
                try:
                    manager.start_container()
                    self.log(
                        f"MorkDB service has started successfully at port {port} at {public_ip}, "
                        f"operating under the server user {node_username}.",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerDuplicateError:
                    self.log(
                        f"MorkDB is already running at port {port} at {public_ip}",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    self._record_error(
                        f"Failed to start MorkDB at {public_ip} under {node_username}: {error}"
                    )
            finally:
                manager.unset_exec_context()

    def stop_redis(self, manager: RedisContainerManager, *, prune: bool = False) -> None:
        self.log("Stopping Redis service...", severity=StdoutSeverity.INFO)
        self._stop_redis_nodes(manager, prune=prune)

    def _stop_redis_nodes(self, manager: RedisContainerManager, *, prune: bool) -> None:
        nodes = manager._options["redis_nodes"]

        for node in nodes:
            if self._missing_remote_context("Redis", node):
                continue

            context = node.get("context", "")
            node_ip = node.get("ip", "")
            node_username = node.get("username", "")
            public_ip = self._resolve_public_ip(node_ip)

            try:
                self._set_node_context(manager, context)

                try:
                    manager.stop(remove_volume=prune, force=prune)
                    self.log(
                        f"The Redis service at {public_ip} has been stopped "
                        f"by the server user {node_username}",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerNotFoundError:
                    container_name = manager.get_container().name
                    self.log(
                        f"The Redis service named {container_name} at {public_ip} is already stopped.",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    self._record_error(
                        f"Failed to stop Redis at {public_ip} under {node_username}: {error}"
                    )
            finally:
                manager.unset_exec_context()

    def stop_mongodb(self, manager: MongodbContainerManager, *, prune: bool = False) -> None:
        self.log("Stopping MongoDB service...", severity=StdoutSeverity.INFO)
        self._stop_mongo_nodes(manager, prune=prune)

    def _stop_mongo_nodes(self, manager: MongodbContainerManager, *, prune: bool) -> None:
        nodes = manager._options["mongodb_nodes"]

        for node in nodes:
            if self._missing_remote_context("MongoDB", node):
                continue

            context = node.get("context", "")
            node_ip = node.get("ip", "")
            node_username = node.get("username", "")
            public_ip = self._resolve_public_ip(node_ip)

            try:
                self._set_node_context(manager, context)

                try:
                    manager.stop(remove_volume=prune, force=prune)
                    self.log(
                        f"The MongoDB service at {public_ip} has been stopped "
                        f"by the server user {node_username}",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerNotFoundError:
                    container_name = manager.get_container().name
                    self.log(
                        f"The MongoDB service named {container_name} at {public_ip} is already stopped.",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    self._record_error(
                        f"Failed to stop MongoDB at {public_ip} under {node_username}: {error}"
                    )
            finally:
                manager.unset_exec_context()

    def stop_morkdb(self, manager: MorkdbContainerManager, *, prune: bool = False) -> None:
        nodes = manager._options.get("morkdb_nodes") or [
            {"context": "default", "ip": "localhost", "username": ""}
        ]
        self.log("Stopping MorkDB service...", severity=StdoutSeverity.INFO)

        for node in nodes:
            if self._missing_remote_context("MorkDB", node):
                continue

            context = node.get("context", "")
            node_username = node.get("username", "")
            public_ip = self._resolve_public_ip(node.get("ip", ""))
            try:
                self._set_node_context(manager, context)
                try:
                    manager.stop(remove_volume=prune)
                    self.log(
                        f"The service MorkDB at {public_ip} has been stopped "
                        f"by the server user {node_username}.",
                        severity=StdoutSeverity.SUCCESS,
                    )
                except DockerContainerNotFoundError:
                    self.log(
                        f"The service MorkDB at {public_ip} is already stopped.",
                        severity=StdoutSeverity.WARNING,
                    )
                except (DockerError, PortBindingError) as error:
                    self._record_error(
                        f"Failed to stop MorkDB at {public_ip} under {node_username}: {error}"
                    )
            finally:
                manager.unset_exec_context()
