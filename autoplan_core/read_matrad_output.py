"""Read and validate matRad plan_evaluation.json files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .read_json_files import read_json


def check_plan_evaluation(evaluation: dict[str, Any]) -> dict[str, Any]:
    """Check the minimum fields needed by the feedback loop."""

    if not isinstance(evaluation, dict):
        raise ValueError("plan_evaluation must be a JSON object.")

    errors: list[str] = []
    if not isinstance(evaluation.get("pass"), bool):
        errors.append("plan_evaluation.pass must be a boolean.")
    if not isinstance(evaluation.get("plan_score"), (int, float)) or isinstance(evaluation.get("plan_score"), bool):
        errors.append("plan_evaluation.plan_score must be numeric.")
    if not isinstance(evaluation.get("dvh_metrics"), dict):
        errors.append("plan_evaluation.dvh_metrics must be an object.")
    if not isinstance(evaluation.get("constraint_violations"), list):
        errors.append("plan_evaluation.constraint_violations must be a list.")
    if "feedback_for_llm" not in evaluation:
        errors.append("plan_evaluation.feedback_for_llm is required.")

    if errors:
        raise ValueError("; ".join(errors))
    return evaluation


def read_plan_evaluation(path: str | Path) -> dict[str, Any]:
    """Read a plan_evaluation.json file and validate it."""

    evaluation = read_json(path)
    return check_plan_evaluation(evaluation)

