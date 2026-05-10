"""Read and validate matRad plan evaluation JSON outputs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..io.io_utils import load_json


class PlanEvaluationValidationError(ValueError):
    """Raised when a plan evaluation JSON object is malformed."""


def assert_plan_evaluation_valid(evaluation: dict[str, Any]) -> dict[str, Any]:
    """Validate a normalized plan evaluation object and return it."""

    if not isinstance(evaluation, dict):
        raise PlanEvaluationValidationError("Plan evaluation must be a JSON object.")

    errors: list[str] = []

    if "pass" not in evaluation:
        errors.append("Plan evaluation must include a boolean 'pass' field.")
    elif not isinstance(evaluation["pass"], bool):
        errors.append("Plan evaluation field 'pass' must be boolean.")

    dvh_metrics = evaluation.get("dvh_metrics")
    if dvh_metrics is not None and not isinstance(dvh_metrics, dict):
        errors.append("Plan evaluation field 'dvh_metrics' must be an object.")

    violations = evaluation.get("constraint_violations", [])
    if not isinstance(violations, list):
        errors.append("Plan evaluation field 'constraint_violations' must be a list.")
        violations = []

    required_violation_fields = {
        "structure",
        "metric",
        "actual",
        "goal",
        "operator",
        "type",
        "priority",
        "severity",
    }
    for index, violation in enumerate(violations):
        if not isinstance(violation, dict):
            errors.append(f"constraint_violations[{index}] must be an object.")
            continue
        missing = required_violation_fields.difference(violation)
        if missing:
            missing_text = ", ".join(sorted(missing))
            errors.append(
                f"constraint_violations[{index}] missing fields: {missing_text}."
            )

    if isinstance(evaluation.get("pass"), bool):
        if evaluation["pass"] and violations:
            errors.append("Plan evaluation cannot pass with constraint violations.")
        if not evaluation["pass"] and not violations:
            errors.append("Failed plan evaluation must include constraint violations.")

    plan_score = evaluation.get("plan_score")
    if plan_score is not None:
        if not isinstance(plan_score, (int, float)) or isinstance(plan_score, bool):
            errors.append("Plan evaluation field 'plan_score' must be numeric.")
        elif not 0 <= float(plan_score) <= 100:
            errors.append("Plan evaluation field 'plan_score' must be between 0 and 100.")

    feedback = evaluation.get("feedback_for_llm")
    if feedback is not None and not isinstance(feedback, (dict, str)):
        errors.append("Plan evaluation field 'feedback_for_llm' must be an object or string.")

    if errors:
        raise PlanEvaluationValidationError("; ".join(errors))

    return evaluation


def read_plan_evaluation(path: str | Path) -> dict[str, Any]:
    """Read a UTF-8 plan evaluation JSON file and validate its shape."""

    evaluation = load_json(path)
    return assert_plan_evaluation_valid(evaluation)
