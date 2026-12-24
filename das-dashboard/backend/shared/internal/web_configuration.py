import json
import os

from shared.exceptions.custom_exceptions import (
    ConfigurationFileLoadError,
    ConfigurationValueNotFoundError,
)
from shared.internal.constants import (
    CONFIG_PATH,
    DEFAULT_WEBPROFILE_PATH as PROFILE_PATH,
    LOCAL_HOSTS,
    LOCAL_DASHBOARD_HOST,
)

# das-cli runs every database of the AtomDB through this one command.
DATABASE_SERVICE = "database"

# Agent section keys mapped to das-cli service command names.
AGENT_SERVICE_COMMANDS = {
    "attention": "attention-broker",
    "query": "query-agent",
    "link_creation": "link-creation-agent",
    "evolution": "evolution-agent",
    "context": "context-broker",
    "atomdb": "atomdb-broker",
    "command_router": "command-router",
}

DATABASES_BY_TYPE = {
    "redismongodb": ("mongodb", "redis"),
    "morkdb": ("mongodb", "morkdb"),
}


def _endpoint_host(section: dict | None) -> str:
    return str((section or {}).get("endpoint") or "").partition(":")[0].strip()


def _database_hosts(atomdb: dict | None) -> list[str]:
    """Every machine with a database of this AtomDB, including peers and backends."""
    atomdb = atomdb or {}
    hosts = []

    for name in DATABASES_BY_TYPE.get(atomdb.get("type"), ()):
        database = atomdb.get(name) or {}
        hosts.append(_endpoint_host(database))
        if database.get("cluster"):
            hosts.extend((node.get("ip") or "").strip() for node in database.get("nodes") or [])

    if atomdb.get("type") == "adapterdb":
        hosts.extend(_database_hosts((atomdb.get("adapterdb") or {}).get("atomdb_backend")))

    if atomdb.get("type") == "remotedb":
        for peer in atomdb.get("remote_peers") or []:
            hosts.extend(_database_hosts(peer))
            hosts.extend(_database_hosts(peer.get("local_persistence")))

    return hosts


class WebConfiguration:

    _instance = None
    # das-cli service command -> machines it runs on.
    service_hosts: dict[str, list[str]] = {}
    user_profile: dict[str, str] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_user_profile(self):
        if not os.path.exists(PROFILE_PATH):
            self.user_profile = {}
            return

        try:
            with open(PROFILE_PATH) as profile_file:
                self.user_profile = json.load(profile_file)
        except (OSError, json.JSONDecodeError):
            self.user_profile = {}

    def load_service_hosts(self, config: dict | None = None, *, required: bool = True) -> None:
        if config is None:
            if not required and not os.path.exists(CONFIG_PATH):
                self.service_hosts = {}
                return
            config = self.load_raw_configuration()

        self._validate_nested_config(config)
        self.service_hosts = self._map_service_hosts(config)

    def load_raw_configuration(self) -> dict:
        if not os.path.exists(CONFIG_PATH):
            raise ConfigurationFileLoadError(f"Configuration file not found: {CONFIG_PATH}")

        try:
            with open(CONFIG_PATH, "r") as file:
                loaded = json.load(file)
        except json.JSONDecodeError as error:
            raise ConfigurationFileLoadError(
                f"Invalid JSON in configuration file: {error}"
            ) from error
        except OSError as error:
            raise ConfigurationFileLoadError(
                f"Could not read configuration file: {error}"
            ) from error

        if isinstance(loaded, list):
            if not loaded:
                raise ConfigurationFileLoadError("Configuration file is empty.")
            loaded = loaded[0]

        self._validate_nested_config(loaded)
        return loaded

    def get_service_host(self, service_command: str) -> str:
        hosts = self.service_hosts.get(service_command)
        if not hosts:
            raise ConfigurationValueNotFoundError(service_command)
        return hosts[0]

    def require_service_hosts(self) -> dict[str, list[str]]:
        if not self.service_hosts:
            raise ConfigurationFileLoadError("Configuration has not been loaded.")
        return self.service_hosts

    def remote_hosts(self) -> list[str]:
        """Machines named in the configuration, except this one."""
        return sorted(self._all_hosts() - LOCAL_HOSTS)

    def map_dashboard_hosts(self) -> list[dict]:
        """Every machine named in the configuration, with this one first."""
        local = [LOCAL_DASHBOARD_HOST] if self._all_hosts() & LOCAL_HOSTS else []
        return [{"ip": host} for host in [*local, *self.remote_hosts()]]

    def _all_hosts(self) -> set[str]:
        return {host for hosts in self.require_service_hosts().values() for host in hosts}

    @staticmethod
    def _validate_nested_config(config) -> None:
        if not isinstance(config, dict):
            raise ConfigurationFileLoadError("Configuration must be a JSON object.")

        if "atomdb" not in config or "agents" not in config:
            raise ConfigurationFileLoadError(
                "Configuration must include 'atomdb' and 'agents' sections."
            )

    @staticmethod
    def _map_service_hosts(config: dict) -> dict[str, list[str]]:
        atomdb = config.get("atomdb") or {}
        agents = config.get("agents") or {}

        service_hosts = {
            DATABASE_SERVICE: _database_hosts(atomdb),
            "database-adapter": [_endpoint_host(atomdb.get("adapterdb"))]
            if atomdb.get("type") == "adapterdb"
            else [],
        }
        for agent_key, service_command in AGENT_SERVICE_COMMANDS.items():
            service_hosts[service_command] = [_endpoint_host(agents.get(agent_key))]

        # Without repeated hosts, and without the services that have none.
        unique = {name: [*dict.fromkeys(filter(None, hosts))] for name, hosts in service_hosts.items()}
        return {name: hosts for name, hosts in unique.items() if hosts}
