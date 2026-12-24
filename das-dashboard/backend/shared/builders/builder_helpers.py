def _is_missing(source: dict | None, key: str) -> bool:
    return (source or {}).get(key) is None


def _require(source: dict | None, *keys: str, label: str = "atomdb") -> None:
    missing = [key for key in keys if _is_missing(source, key)]
    if missing:
        raise ValueError(f"Missing required {label} fields: {missing}")
