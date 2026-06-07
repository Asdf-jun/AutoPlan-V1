"""Progress status helpers for the AutoPlan monitor GUI."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def _timestamp() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _payload(
    *,
    stage: str,
    message: str,
    iteration: int | None,
    status: str,
    current_file: str | None = None,
    error_message: str | None = None,
) -> dict[str, Any]:
    """Build the status/event payload shared by status JSON and event log."""

    data: dict[str, Any] = {
        "timestamp": _timestamp(),
        "stage": stage,
        "message": message,
        "iteration": iteration,
        "status": status,
        "current_file": current_file,
    }
    if error_message:
        data["error_message"] = error_message
    return data


def write_status(
    status_file: str | Path,
    stage: str,
    message: str,
    iteration: int | None = None,
    status: str = "running",
    current_file: str | None = None,
    error_message: str | None = None,
) -> None:
    """Write the current AutoPlan status as UTF-8 JSON."""

    # Step 1: Build the latest status payload.
    path = Path(status_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _payload(
        stage=stage,
        message=message,
        iteration=iteration,
        status=status,
        current_file=current_file,
        error_message=error_message,
    )

    # Step 2: Overwrite the single current-status JSON file.
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def append_event_log(
    log_file: str | Path,
    stage: str,
    message: str,
    iteration: int | None = None,
    status: str = "running",
    error_message: str | None = None,
) -> None:
    """Append one JSON line to the AutoPlan event log."""

    # Step 1: Build one event payload.
    path = Path(log_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _payload(
        stage=stage,
        message=message,
        iteration=iteration,
        status=status,
        error_message=error_message,
    )

    # Step 2: Append the event as one JSON line.
    event_line = json.dumps(data, ensure_ascii=False)
    with path.open("a", encoding="utf-8") as file:
        file.write(event_line + "\n")


def read_status(status_file: str | Path) -> dict[str, Any]:
    """Read the current status JSON. Return an empty dict if it is missing."""

    path = Path(status_file)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"Status file must contain a JSON object: {path}")

    return data
