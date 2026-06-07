"""Create iteration folders and save summaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .read_json_files import ensure_folder, save_json


def create_iteration_folder(base_dir: str | Path, iteration: int) -> Path:
    """Create iteration_001, iteration_002, ... under a base folder."""

    base_path = Path(base_dir)
    # f-string 格式化字符串；{iteration} 变量插入；:03d 数字格式控制
    folder_name = f"iteration_{iteration:03d}"
    iteration_folder = base_path / folder_name
    return ensure_folder(iteration_folder)


def save_iteration_summary(
    path: str | Path,
    *,
    project_name: str,
    iteration: int,
    prompt_path: str | Path,
    optimization_json: str | Path,
    plan_evaluation_json: str | Path,
    plan_evaluation: dict[str, Any],
) -> Path:
    """Save a compact summary for one closed-loop iteration."""

    # Keep this summary small so users can quickly inspect one iteration.
    summary = {
        "project_name": project_name,
        "iteration": iteration,
        "pass": plan_evaluation.get("pass"),
        "plan_score": plan_evaluation.get("plan_score"),
        "prompt_path": str(prompt_path),
        "optimization_settings_path": str(optimization_json),
        "plan_evaluation_path": str(plan_evaluation_json),
        "feedback_for_llm": plan_evaluation.get("feedback_for_llm"),
    }
    return save_json(summary, path)


def save_final_summary(path: str | Path, summary: dict[str, Any]) -> Path:
    """Save the final closed-loop summary."""

    return save_json(summary, path)
