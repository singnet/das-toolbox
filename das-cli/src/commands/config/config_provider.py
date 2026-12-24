from abc import ABC, abstractmethod
from typing import Any, Dict

from common.config.defaults import get_default_config_dict
from common.settings import Settings


class ConfigProvider(ABC):
    def __init__(self, settings: Settings):
        super().__init__()

        self._settings = settings

    def _get_core_defaults(self) -> Dict[str, Any]:
        return get_default_config_dict()

    def _get_current_or_default_config(self) -> Dict[str, Any]:

        core_defaults = get_default_config_dict()
        user_settings = self._settings.get_content()

        core_defaults.update(user_settings)

        return core_defaults

    @abstractmethod
    def setup_settings(self) -> Dict[str, Any]:
        pass

    def raise_property_invalid(self, key: str) -> None:
        default_mappings = self._get_core_defaults()

        parts = key.split('.')
        current = default_mappings

        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                raise AttributeError(f"'{key}' is not a valid configuration property.")

    def apply_values_to_settings(self, default_mappings: Dict):
        for default_key, default_value_or_func in default_mappings.items():
            if callable(default_value_or_func):
                if "nodes" in default_key:
                    self._settings.set(default_key, default_value_or_func)
                continue
            else:
                self._settings.set(default_key, default_value_or_func)


class NonInteractiveConfigProvider(ConfigProvider):

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._settings = settings

    def setup_settings(self) -> Dict[str, Any]:
        default_mappings = self._get_current_or_default_config()

        return default_mappings
