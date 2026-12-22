import os

from common import Settings
from common.config.store import JsonConfigStore
from common.container_manager.atomdb.redis_container_manager import (
    RedisContainerManager,
)
from common.utils import extract_service_port
from settings.config import SECRETS_PATH


class RedisContainerManagerFactory:

    def __init__(self):
        self._settings = Settings(store=JsonConfigStore(os.path.expanduser(SECRETS_PATH)))

    def _get_backend_path(self) -> str:
        if self._settings.get("atomdb.type") == "adapterdb":
            return "atomdb.adapterdb.atomdb_backend.redis"

        return "atomdb.redis"

    def build(self, section: dict = {}):
        if len(section.items()) == 0:
            section = self._settings.get(self._get_backend_path(), {}) or {}

        redis_endpoint: str = section.get("endpoint", "")
        redis_port = extract_service_port(redis_endpoint)

        redis_nodes = section.get("nodes", []) or []
        redis_cluster = section.get("cluster", False)

        container_name = f"das-cli-redis-{redis_port}"

        return RedisContainerManager(
            container_name,
            options={
                "service_name": "Redis",
                "service_command_label": "redis",
                "redis_endpoint": redis_endpoint,
                "redis_port": redis_port,
                "redis_nodes": redis_nodes,
                "redis_cluster": redis_cluster,
            },
        )
