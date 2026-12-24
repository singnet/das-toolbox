from shared.internal.configuration_constants import ATOMDB_TEMPLATES, CONSTANTS
from shared.utils.path_utils import split_endpoint

AGENTS_WITH_PORTS = (
    "query",
    "link_creation",
    "evolution",
    "context",
    "atomdb",
    "command_router",
)

# Databases of each type: nested section name and flat field prefix.
DATABASES = {
    "redismongodb": (("redis", "redis"), ("mongodb", "mongo")),
    "morkdb": (("morkdb", "mork"), ("mongodb", "mongo")),
}


class NestedConfigMapper:

    @classmethod
    def to_flat(cls, nested: dict) -> dict:
        flat: dict = {}

        atomdb = nested.get("atomdb")
        if atomdb:
            flat["atomdb"] = {
                "atomdb_type": atomdb.get("type"),
                **cls._atomdb_to_flat(atomdb),
                "atomdb_uid": atomdb.get("uid") or "local",
                "composite_type_enabled": atomdb.get("composite_type_enabled", True),
            }

        flat.update(cls._agents_to_flat(nested.get("agents") or {}))

        environment = nested.get("environment")
        if environment:
            jupyter = environment.get("jupyter") or {}
            endpoint = jupyter.get("endpoint", CONSTANTS["environment"]["jupyter_endpoint"])
            flat["environment"] = {"jupyter_endpoint": endpoint}

        vault = nested.get("vault")
        if vault:
            flat["vault"] = dict(vault)

        return flat

    @staticmethod
    def _agents_to_flat(agents: dict) -> dict:
        flat: dict = {}

        for agent_key in ("base_proxy", "base_query"):
            if agent_key in agents:
                flat[f"agents.{agent_key}"] = dict(agents[agent_key].get("params") or {})

        if "attention" in agents:
            flat["agents.attention"] = {"endpoint": agents["attention"].get("endpoint")}

        for agent_key in AGENTS_WITH_PORTS:
            section = agents.get(agent_key)
            if section:
                flat[f"agents.{agent_key}"] = {
                    "endpoint": section.get("endpoint"),
                    "ports_range": section.get("ports_range"),
                    **(section.get("params") or {}),
                }

        if "agents.command_router" in flat:
            http_api = agents["command_router"].get("http_api") or {}
            _, http_port = split_endpoint(
                http_api.get("endpoint"),
                default_port=CONSTANTS["agents.command_router"]["http_api_port"],
            )
            flat["agents.command_router"]["http_api_port"] = http_port

        return flat

    @classmethod
    def _atomdb_to_flat(cls, atomdb: dict) -> dict:
        atomdb_type = atomdb.get("type")

        if atomdb_type == "inmemorydb":
            return {}

        if atomdb_type in DATABASES:
            return cls._databases_to_flat(atomdb)

        if atomdb_type == "remotedb":
            peers = [cls._peer_to_flat(peer) for peer in atomdb.get("remote_peers", [])]
            return {"remote_peers": peers}

        if atomdb_type == "adapterdb":
            return cls._adapter_db_to_flat(atomdb.get("adapterdb") or {})

        raise ValueError(f"Unsupported atomdb type in nested config: {atomdb_type}")

    @staticmethod
    def _connections_to_flat(source: dict) -> dict:
        database_type = source.get("type")
        if database_type not in DATABASES:
            return {}

        defaults = ATOMDB_TEMPLATES[database_type]
        flat = {}
        for name, prefix in DATABASES[database_type]:
            host, port = split_endpoint(
                (source.get(name) or {}).get("endpoint"),
                defaults[f"{prefix}_endpoint"],
                defaults[f"{prefix}_port"],
            )
            flat[f"{prefix}_endpoint"] = host
            flat[f"{prefix}_port"] = port

        mongo = source.get("mongodb") or {}
        flat["mongo_username"] = mongo.get("username", defaults["mongo_username"])
        flat["mongo_password"] = mongo.get("password", defaults["mongo_password"])
        return flat

    @classmethod
    def _databases_to_flat(cls, source: dict) -> dict:
        flat = cls._connections_to_flat(source)

        for name, prefix in DATABASES.get(source.get("type"), ()):
            if name != "morkdb":
                database = source.get(name) or {}
                flat[f"{prefix}_cluster"] = database.get("cluster", False)
                flat[f"{prefix}_nodes"] = database.get("nodes", [])

        return flat

    @classmethod
    def _peer_to_flat(cls, peer: dict) -> dict:
        local = {"type": "inmemorydb", **(peer.get("local_persistence") or {})}
        flat_local = {"type": local["type"], **cls._connections_to_flat(local)}

        if local.get("uid"):
            flat_local["uid"] = local["uid"]
        if local.get("context") or local["type"] != "inmemorydb":
            flat_local["context"] = local.get("context", "")

        return {
            "uid": peer.get("uid"),
            "type": peer.get("type"),
            "context": peer.get("context"),
            **cls._connections_to_flat(peer),
            "local_persistence": flat_local,
        }

    @classmethod
    def _adapter_db_to_flat(cls, adapterdb: dict) -> dict:
        defaults = ATOMDB_TEMPLATES["adapterdb"]
        credentials = adapterdb.get("database_credentials") or {}
        metta = adapterdb.get("export_metta_on_mapping") or {}
        persistence = adapterdb.get("persistence") or {}
        mapping_paths = adapterdb.get("context_mapping_paths") or [defaults["context_mapping_path"]]
        backend = {"type": "inmemorydb", **(adapterdb.get("atomdb_backend") or {})}

        adapter_host, adapter_port = split_endpoint(
            adapterdb.get("endpoint"),
            defaults["adapter_endpoint"],
            defaults["adapter_port"],
        )

        return {
            "adapter_type": adapterdb.get("type", defaults["adapter_type"]),
            "adapter_endpoint": adapter_host,
            "adapter_port": adapter_port,
            "db_host": credentials.get("host", ""),
            "db_port": credentials.get("port", defaults["db_port"]),
            "db_name": credentials.get("database", ""),
            "db_username": credentials.get("username", ""),
            "db_password": credentials.get("password", ""),
            "context_mapping_path": mapping_paths[0],
            "export_metta_enabled": metta.get("enabled", defaults["export_metta_enabled"]),
            "export_metta_output_dir": metta.get("output_dir", ""),
            "persistence_reuse_mongodb": persistence.get(
                "reuse_mongodb", defaults["persistence_reuse_mongodb"]
            ),
            "atomdb_backend": {"type": backend["type"], **cls._databases_to_flat(backend)},
        }
