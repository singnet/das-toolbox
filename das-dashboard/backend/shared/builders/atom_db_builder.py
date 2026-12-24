from shared.builders.builder_helpers import _is_missing, _require
from shared.internal.constants import LOCAL_HOSTS
from shared.utils.adapter_context_mapping import validate_context_mapping_path


class AtomDbBuilder:

    IMAGES = {
        "redis": "redis:7.2.3-alpine",
        "mongodb": "mongodb/mongodb-community-server:8.0.4-ubuntu2204",
        "morkdb": "trueagi/das:mork-server-1.0.4",
    }

    _MONGO_FIELDS = ("mongo_endpoint", "mongo_port", "mongo_username", "mongo_password")

    # Database types that hold connections of their own, with the fields each one needs.
    _DATABASE_FIELDS = {
        "redismongodb": ("redis_endpoint", "redis_port", *_MONGO_FIELDS),
        "morkdb": ("mork_endpoint", "mork_port", *_MONGO_FIELDS),
        "inmemorydb": (),
    }

    _ADAPTER_FIELDS = (
        "adapter_endpoint",
        "adapter_port",
        "adapter_type",
        "db_host",
        "db_port",
        "db_name",
        "db_username",
        "db_password",
        "context_mapping_path",
        "export_metta_enabled",
        "export_metta_output_dir",
        "persistence_reuse_mongodb",
        "atomdb_backend",
    )

    def __init__(self, profile_username: str = ""):
        self.profile_username = profile_username or ""

    def build(self, flat_atomdb: dict) -> dict:
        _require(flat_atomdb, "atomdb_type")
        atomdb_type = flat_atomdb["atomdb_type"]

        if atomdb_type == "remotedb":
            atomdb = self._build_remote_db(flat_atomdb)
        elif atomdb_type == "adapterdb":
            atomdb = self._build_adapter_db(flat_atomdb)
        else:
            atomdb = self._build_databases(atomdb_type, flat_atomdb, "atomdb")

        return {
            "type": atomdb_type,
            **atomdb,
            "uid": flat_atomdb.get("atomdb_uid") or "local",
            "composite_type_enabled": flat_atomdb.get("composite_type_enabled", True),
        }

    def _build_connections(self, database_type: str, flat: dict, where: str) -> dict:
        """How to reach the databases. Remote peers and local persistences need only this."""
        if database_type not in self._DATABASE_FIELDS:
            raise ValueError(f"Unsupported database type at {where}: {database_type}")

        _require(flat, *self._DATABASE_FIELDS[database_type], label=where)
        if database_type == "inmemorydb":
            return {}

        connections = {
            "mongodb": {
                "endpoint": f"{flat['mongo_endpoint']}:{flat['mongo_port']}",
                "username": flat["mongo_username"],
                "password": flat["mongo_password"],
            }
        }
        if database_type == "morkdb":
            connections["morkdb"] = {"endpoint": f"{flat['mork_endpoint']}:{flat['mork_port']}"}
        else:
            connections["redis"] = {
                "endpoint": f"{flat['redis_endpoint']}:{flat['redis_port']}",
                "cluster": False,
            }
        return connections

    def _build_databases(self, database_type: str, flat: dict, where: str) -> dict:
        """The connections, plus what das-cli needs to run the databases: images and nodes."""
        databases = self._build_connections(database_type, flat, where)

        for name, database in databases.items():
            database["image"] = self.IMAGES[name]

        for name, prefix in (("redis", "redis"), ("mongodb", "mongo")):
            if name in databases:
                databases[name]["cluster"] = flat.get(f"{prefix}_cluster", False)
                databases[name]["nodes"] = self._build_nodes(flat, prefix, where)

        if "mongodb" in databases:
            databases["mongodb"]["cluster_secret_key"] = None

        return databases

    def _build_nodes(self, flat: dict, prefix: str, where: str) -> list[dict]:
        field_name = f"{prefix}_nodes"
        cluster_enabled = flat.get(f"{prefix}_cluster", False)
        flat_nodes = flat.get(field_name)

        if cluster_enabled and not isinstance(flat_nodes, list):
            raise ValueError(f"{where}.{field_name} must be a list when cluster mode is enabled")

        nodes = [
            {
                "context": node.get("context", "default"),
                "ip": node.get("ip", ""),
                "username": self._node_username(node),
            }
            for node in flat_nodes or []
            if isinstance(node, dict)
        ]
        if nodes:
            return nodes

        if cluster_enabled:
            raise ValueError(f"{where}.{field_name} cannot be empty when cluster mode is enabled")

        return [{
            "context": "default",
            "ip": flat[f"{prefix}_endpoint"] or "localhost",
            "username": self.profile_username,
        }]

    def _node_username(self, node: dict) -> str:
        username = node.get("username")
        return self.profile_username if username in (None, "", "root", "default") else username

    def _build_remote_db(self, flat: dict) -> dict:
        _require(flat, "remote_peers", label="atomdb")

        remote_peers = flat["remote_peers"]
        if not isinstance(remote_peers, list):
            raise ValueError("atomdb.remote_peers must be a list")

        peers = []
        has_local_peer = False

        for index, peer in enumerate(remote_peers):
            where = f"atomdb.remote_peers[{index}]"
            _require(peer, "uid", "type", "context", "local_persistence", label=where)
            connections = self._build_connections(peer["type"], peer, where)

            if peer["type"] == "redismongodb" and self._is_local_peer(peer):
                if has_local_peer:
                    raise ValueError("RemoteDB supports only one local RedisMongo peer.")
                has_local_peer = True
                connections["redis"]["endpoint"] = f"127.0.0.1:{peer['redis_port']}"
                connections["mongodb"]["endpoint"] = f"127.0.0.1:{peer['mongo_port']}"

            peers.append({
                "uid": peer["uid"],
                "type": peer["type"],
                "context": peer["context"],
                **connections,
                "local_persistence": self._build_local_persistence(
                    peer["local_persistence"],
                    where=f"{where}.local_persistence",
                    uid=f"{peer['uid']}-local",
                ),
            })

        return {"remote_peers": peers}

    @staticmethod
    def _is_local_peer(peer: dict) -> bool:
        redis_local = peer["redis_endpoint"] in LOCAL_HOSTS
        mongo_local = peer["mongo_endpoint"] in LOCAL_HOSTS
        if redis_local != mongo_local:
            raise ValueError("The local peer must use local endpoints for both databases.")
        return redis_local

    def _build_local_persistence(self, flat: dict, *, where: str, uid: str) -> dict:
        _require(flat, "type", label=where)
        if flat["type"] != "inmemorydb":
            _require(flat, "context", label=where)

        context = {} if _is_missing(flat, "context") else {"context": flat["context"]}
        return {
            "type": flat["type"],
            "uid": flat.get("uid") or uid,
            **context,
            **self._build_connections(flat["type"], flat, where),
        }

    def _build_adapter_db(self, flat: dict) -> dict:
        _require(flat, *self._ADAPTER_FIELDS, label="atomdb")
        backend = flat["atomdb_backend"]
        _require(backend, "type", label="atomdb.atomdb_backend")

        return {
            "adapterdb": {
                "endpoint": f"{flat['adapter_endpoint']}:{flat['adapter_port']}",
                "type": flat["adapter_type"],
                "database_credentials": {
                    "host": flat["db_host"],
                    "port": flat["db_port"],
                    "username": flat["db_username"],
                    "password": flat["db_password"],
                    "database": flat["db_name"],
                },
                "context_mapping_paths": [
                    validate_context_mapping_path(flat["context_mapping_path"])
                ],
                "export_metta_on_mapping": {
                    "enabled": flat["export_metta_enabled"],
                    "output_dir": flat["export_metta_output_dir"],
                },
                "persistence": {
                    "reuse_mongodb": flat["persistence_reuse_mongodb"],
                },
                "atomdb_backend": {
                    "type": backend["type"],
                    **self._build_databases(backend["type"], backend, "atomdb.atomdb_backend"),
                },
            },
        }
