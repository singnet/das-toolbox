import os

from common import Settings
from common.config.store import JsonConfigStore
from common.container_manager.agents.generic_agent_containers import ContainerTypes
from common.docker.container_manager import Container, ContainerImageMetadata, ContainerMetadata
from common.factory.atomdb.remote_start_targets import remote_local_persistences
from common.utils import extract_service_port
from settings.config import DAS_IMAGE_NAME, DAS_IMAGE_VERSION, SECRETS_PATH


class ContainerManagerFactory:
    _DATABASE_TYPES = {
        ContainerTypes.MONGODB,
        ContainerTypes.MORKDB,
        ContainerTypes.REDIS,
    }

    def __init__(self):
        self._settings = Settings(store=JsonConfigStore(os.path.expanduser(SECRETS_PATH)))

    def _gen_container_name(self, type: ContainerTypes, port: int | None):
        if type in self._DATABASE_TYPES:
            return f"das-cli-{type.name.lower()}-{port}"

        return f"das-{type.name.lower().replace('_', '-')}-{port}"

    def _endpoint(self, type: ContainerTypes) -> str:
        if type in self._DATABASE_TYPES:
            return self._database_endpoint(type)

        return self._settings.get(f"{type.settings_path}.endpoint")

    def _database_endpoint(self, type: ContainerTypes) -> str:
        if self._settings.get("atomdb.type") == "adapterdb":
            return self._adapterdb_endpoint(type)

        if self._settings.get("atomdb.type") == "remotedb":
            return self._remotedb_endpoint(type)

        return self._settings.get(f"{type.settings_path}.endpoint")

    def _adapterdb_endpoint(self, type: ContainerTypes) -> str:
        return self._settings.get(
            f"atomdb.adapterdb.atomdb_backend.{type.name.lower()}.endpoint"
        )

    def _remotedb_endpoint(self, type: ContainerTypes) -> str:
        db_key = type.name.lower()
        for persistence in remote_local_persistences(self._settings.get_content()):
            endpoint = (persistence.get(db_key) or {}).get("endpoint")
            if endpoint:
                return endpoint

        return self._settings.get(f"{type.settings_path}.endpoint")

    def build(self, type: ContainerTypes):
        container_port = extract_service_port(self._endpoint(type))

        container_name = self._gen_container_name(type, container_port)

        container_image_metadata: ContainerImageMetadata = {
            "name": DAS_IMAGE_NAME,
            "version": DAS_IMAGE_VERSION,
        }

        container_data: ContainerMetadata = {
            "port": container_port,
            "image": container_image_metadata,
        }

        container = Container(name=container_name, metadata=container_data)

        return type.manager_type(container, exec_context=None)
