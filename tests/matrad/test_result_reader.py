from __future__ import annotations

import pytest

from llm_matrad_autoplan.io.io_utils import save_json
from llm_matrad_autoplan.matrad.result_reader import (
    PlanEvaluationValidationError,
    assert_plan_evaluation_valid,
    read_plan_evaluation,
)


def _valid_violation() -> dict:
    return {
        "structure": "PTV",
        "metric": "D95",
        "actual": 66.0,
        "goal": 70.0,
        "operator": ">=",
        "type": "underdose",
        "priority": "high",
        "severity": "moderate",
    }


def test_assert_plan_evaluation_valid_accepts_pass_true() -> None:
    evaluation = {
        "pass": True,
        "dvh_metrics": {"PTV": {"D95": 70.0}},
        "constraint_violations": [],
        "plan_score": 100,
        "feedback_for_llm": {"main_problem": "none"},
    }

    assert assert_plan_evaluation_valid(evaluation) is evaluation


def test_assert_plan_evaluation_valid_accepts_pass_false() -> None:
    evaluation = {
        "pass": False,
        "dvh_metrics": {"PTV": {"D95": 66.0}},
        "constraint_violations": [_valid_violation()],
        "plan_score": 80,
    }

    assert assert_plan_evaluation_valid(evaluation) is evaluation


def test_read_plan_evaluation_reads_utf8_json(tmp_path) -> None:
    evaluation = {
        "pass": False,
        "dvh_metrics": {"PTV": {"D95": 66.0}},
        "constraint_violations": [_valid_violation()],
        "plan_score": 80,
        "feedback_for_llm": "需要提高 PTV 覆盖。",
    }
    path = tmp_path / "plan_evaluation.json"
    save_json(evaluation, path)

    assert read_plan_evaluation(path) == evaluation


def test_assert_plan_evaluation_rejects_inconsistent_pass_true() -> None:
    evaluation = {
        "pass": True,
        "constraint_violations": [_valid_violation()],
    }

    with pytest.raises(PlanEvaluationValidationError, match="cannot pass"):
        assert_plan_evaluation_valid(evaluation)
