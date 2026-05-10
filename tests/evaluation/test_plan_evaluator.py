from __future__ import annotations

from llm_matrad_autoplan.evaluation.plan_evaluator import (
    build_constraint_violations,
    compute_plan_score,
    summarize_feedback_for_llm,
)


def _prescription() -> dict:
    return {
        "targets": {
            "PTV": {
                "D95": {
                    "operator": ">=",
                    "goal": 70.0,
                    "priority": "high",
                }
            }
        },
        "oars": {
            "Rectum": {
                "V45": {
                    "operator": "<=",
                    "goal": 30.0,
                    "priority": "medium",
                }
            }
        },
    }


def test_ptv_d95_underdose_is_detected() -> None:
    dvh_metrics = {"PTV": {"D95": 66.0}, "Rectum": {"V45": 25.0}}

    violations = build_constraint_violations(dvh_metrics, _prescription())

    assert len(violations) == 1
    assert violations[0]["structure"] == "PTV"
    assert violations[0]["metric"] == "D95"
    assert violations[0]["type"] == "underdose"
    assert violations[0]["severity"] == "moderate"
    assert violations[0]["priority"] == "high"


def test_rectum_v45_overdose_is_detected() -> None:
    dvh_metrics = {"PTV": {"D95": 71.0}, "Rectum": {"V45": 35.0}}

    violations = build_constraint_violations(dvh_metrics, _prescription())

    assert len(violations) == 1
    assert violations[0]["structure"] == "Rectum"
    assert violations[0]["metric"] == "V45"
    assert violations[0]["type"] == "overdose"
    assert violations[0]["severity"] == "severe"
    assert violations[0]["priority"] == "medium"


def test_pass_true_when_no_constraint_violations() -> None:
    dvh_metrics = {"PTV": {"D95": 70.0}, "Rectum": {"V45": 30.0}}

    violations = build_constraint_violations(dvh_metrics, _prescription())
    evaluation = {"pass": not violations, "constraint_violations": violations}

    assert evaluation["pass"] is True


def test_pass_false_when_constraint_violations_exist() -> None:
    dvh_metrics = {"PTV": {"D95": 66.0}, "Rectum": {"V45": 35.0}}

    violations = build_constraint_violations(dvh_metrics, _prescription())
    evaluation = {"pass": not violations, "constraint_violations": violations}

    assert evaluation["pass"] is False


def test_plan_score_uses_priority_and_severity_penalties() -> None:
    dvh_metrics = {"PTV": {"D95": 66.0}, "Rectum": {"V45": 35.0}}
    violations = build_constraint_violations(dvh_metrics, _prescription())
    evaluation = {"constraint_violations": violations}

    assert compute_plan_score(evaluation) == 65


def test_feedback_for_llm_summarizes_main_problem_and_direction() -> None:
    dvh_metrics = {"PTV": {"D95": 66.0}, "Rectum": {"V45": 25.0}}
    violations = build_constraint_violations(dvh_metrics, _prescription())
    evaluation = {"constraint_violations": violations}

    feedback = summarize_feedback_for_llm(evaluation)

    assert feedback["main_problem"] == "target_underdose"
    assert "提高 PTV" in feedback["recommended_direction"]
    assert "避免继续降低靶区目标剂量" in feedback["avoid"]
    assert feedback["priority_violations"][0]["structure"] == "PTV"
