"""Read and write the small JSON/text files used by AutoPlan-V1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PathLike = str | Path


def ensure_folder(path: PathLike) -> Path:
    """Create a folder when it does not exist and return it as a Path."""

    folder = Path(path)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def read_json(path: PathLike) -> Any:
    """Read a UTF-8 JSON file."""

    json_path = Path(path)
    with json_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(obj: Any, path: PathLike) -> Path:
    """Save a Python object as UTF-8 JSON with readable indentation."""

    json_path = Path(path)
    parent_folder = json_path.parent
    if parent_folder != Path("."):
        ensure_folder(parent_folder)

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(obj, file, ensure_ascii=False, indent=2)
        file.write("\n")

    return json_path


def save_text(text: str, path: PathLike) -> Path:
    """Save a UTF-8 text file."""

    text_path = Path(path)
    parent_folder = text_path.parent
    if parent_folder != Path("."):
        ensure_folder(parent_folder)

    text_path.write_text(text, encoding="utf-8")
    return text_path


def _optional_json(path: Path) -> Any | None:
    if not path.exists():
        return None
    return read_json(path)


def load_llm_input_folder(input_dir: PathLike) -> dict[str, Any]:
    """Load the standard LLM_Input folder.

    Required files:
    - prescription.json
    - ct_info.json
    - objective_library.json
    - ct_slice.png

    Optional file:
    - current_objectives.json
    """

    input_path = Path(input_dir)
    required_files = {
        "prescription": input_path / "prescription.json",
        "ct_info": input_path / "ct_info.json",
        "objective_library": input_path / "objective_library.json",
        "ct_slice_path": input_path / "ct_slice.png",
    }

    # Step 1: Check required files one by one so missing inputs are easy to read.
    missing: list[str] = []
    for path in required_files.values():
        if not path.exists():
            missing.append(str(path))

    if missing:
        raise FileNotFoundError("Missing LLM input files: " + ", ".join(missing))

    # Step 2: Load JSON files and keep the CT image as a path string.
    current_objectives_path = input_path / "current_objectives.json"
    llm_inputs: dict[str, Any] = {
        "input_dir": str(input_path),
        "prescription": read_json(required_files["prescription"]),
        "ct_info": read_json(required_files["ct_info"]),
        "objective_library": read_json(required_files["objective_library"]),
        "current_objectives": _optional_json(current_objectives_path),
        "ct_slice_path": str(required_files["ct_slice_path"]),
        "weight_range": [0.0, 100.0],
    }

    return llm_inputs
