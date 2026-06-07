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

    # Step 1: Check the pass/fail flag.
    pass_value = evaluation.get("pass")
    if not isinstance(pass_value, bool):
        errors.append("plan_evaluation.pass must be a boolean.")

    # Step 2: Check the numeric plan score.
    plan_score = evaluation.get("plan_score")
    plan_score_is_number = isinstance(plan_score, (int, float))
    plan_score_is_bool = isinstance(plan_score, bool)
    if not plan_score_is_number:
        errors.append("plan_evaluation.plan_score must be numeric.")
    elif plan_score_is_bool:
        errors.append("plan_evaluation.plan_score must be numeric.")

    # Step 3: Check fields needed by feedback prompt construction.
    dvh_metrics = evaluation.get("dvh_metrics")
    if not isinstance(dvh_metrics, dict):
        errors.append("plan_evaluation.dvh_metrics must be an object.")

    constraint_violations = evaluation.get("constraint_violations")
    if not isinstance(constraint_violations, list):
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
