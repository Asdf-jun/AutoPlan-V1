"""Case input loading helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .io_utils import load_json


def load_case_inputs(path: str | Path) -> dict[str, Any]:
    """Load a case_inputs.json file and ensure it contains a JSON object."""

    case_inputs = load_json(path)
    if not isinstance(case_inputs, dict):
        raise ValueError(f"case inputs must be a JSON object: {path}")
    return case_inputs


__all__ = ["load_case_inputs"]
