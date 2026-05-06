"""JSON and filesystem helpers used by the planner package."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PathLike = str | Path


def ensure_dir(path: PathLike) -> Path:
    """Create a directory if needed and return it as a ``Path``."""

    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def load_json(path: PathLike) -> Any:
    """Load a UTF-8 encoded JSON file."""

    json_path = Path(path)
    with json_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(obj: Any, path: PathLike) -> Path:
    """Save an object as UTF-8 encoded JSON and return the output path."""

    json_path = Path(path)
    if json_path.parent != Path("."):
        ensure_dir(json_path.parent)

    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    return json_path


def read_optional_json(path: PathLike | None, default: Any = None) -> Any:
    """Read JSON when the path exists; otherwise return ``default``."""

    if path is None:
        return default

    json_path = Path(path)
    if not json_path.exists():
        return default

    return load_json(json_path)
