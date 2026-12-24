from copy import deepcopy

from shared.internal.configuration_constants import (
    ATOMDB_TEMPLATES,
    CONSTANTS,
    FLAT_SECTION_ORDER,
)


def merge_flat_config(current: dict | None) -> dict:
    """Fill missing flat sections and keys with the defaults."""
    merged: dict = {}

    for key in FLAT_SECTION_ORDER:
        section = (current or {}).get(key) or {}
        supplied = {name: value for name, value in section.items() if value is not None}

        defaults = CONSTANTS[key]
        if key == "atomdb":
            defaults = ATOMDB_TEMPLATES.get(supplied.get("atomdb_type"), defaults)

        merged[key] = deepcopy({**defaults, **supplied})

    return merged
