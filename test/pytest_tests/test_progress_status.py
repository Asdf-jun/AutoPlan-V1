from __future__ import annotations

import json
from pathlib import Path

from autoplan_core.progress_status import append_event_log, read_status, write_status


def test_write_status_and_read_status(tmp_path: Path) -> None:
    status_file = tmp_path / "matRad_Output" / "autoplan_status.json"

    write_status(
        status_file,
        stage="call_matrad",
        message="Starting MATLAB.",
        iteration=2,
        status="running",
        current_file="iteration_002/optimization_settings.json",
    )

    status = read_status(status_file)
    assert status["stage"] == "call_matrad"
    assert status["message"] == "Starting MATLAB."
    assert status["iteration"] == 2
    assert status["status"] == "running"
    assert status["current_file"] == "iteration_002/optimization_settings.json"
    assert "timestamp" in status


def test_append_event_log_writes_json_lines(tmp_path: Path) -> None:
    log_file = tmp_path / "matRad_Output" / "autoplan_events.log"

    append_event_log(log_file, "start", "Started.", iteration=1)
    append_event_log(
        log_file,
        "error",
        "Failed.",
        iteration=1,
        status="failed",
        error_message="example error",
    )

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    second = json.loads(lines[1])
    assert first["stage"] == "start"
    assert second["status"] == "failed"
    assert second["error_message"] == "example error"


def test_read_status_missing_file_returns_empty_dict(tmp_path: Path) -> None:
    assert read_status(tmp_path / "missing.json") == {}
