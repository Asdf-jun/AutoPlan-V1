from __future__ import annotations

from autoplan_core.evaluate_plan import (
    build_constraint_violations,
    build_feedback_for_llm,
    compute_plan_score,
)


def _prescription() -> dict:
    return {
        "targets": {"PTV": {"D95": {"operator": ">=", "goal": 70.0, "priority": "high"}}},
        "oars": {"Rectum": {"V45": {"operator": "<=", "goal": 30.0, "priority": "medium"}}},
    }


def test_target_underdose_and_oar_overdose_are_detected() -> None:
    violations = build_constraint_violations(
        {"PTV": {"D95": 60.0}, "Rectum": {"V45": 40.0}},
        _prescription(),
    )

    assert {item["type"] for item in violations} == {"underdose", "overdose"}
    assert any(item["structure"] == "PTV" for item in violations)
    assert any(item["structure"] == "Rectum" for item in violations)


def test_plan_score_and_feedback() -> None:
    violations = build_constraint_violations(
        {"PTV": {"D95": 60.0}, "Rectum": {"V45": 40.0}},
        _prescription(),
    )
    evaluation = {"constraint_violations": violations}

    assert compute_plan_score(evaluation) == 55
    feedback = build_feedback_for_llm(evaluation)
    assert feedback["main_problem"] == "mixed_target_underdose_and_oar_overdose"
    assert feedback["priority_violations"]

