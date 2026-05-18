from __future__ import annotations

from autoplan_core.build_llm_prompt import build_feedback_prompt, build_first_prompt


def _llm_inputs() -> dict:
    return {
        "prescription": {"dose_gy": 70.0, "targets": {"PTV": {"D95": {"goal": 70.0}}}},
        "ct_info": {"structures": ["PTV", "Rectum"]},
        "objective_library": {"objective_types": ["SquaredDeviation", "MaxDose"]},
        "current_objectives": None,
        "ct_slice_path": "ct_slice.png",
    }


def test_first_prompt_contains_required_research_instructions() -> None:
    prompt = build_first_prompt(_llm_inputs())

    assert "计划指导者" in prompt
    assert "matRad 负责" in prompt
    assert "只输出 JSON" in prompt
    assert "prescription" in prompt
    assert "ct_info" in prompt
    assert "objective_library" in prompt
    assert "不允许降低处方剂量" in prompt


def test_feedback_prompt_contains_matrad_feedback() -> None:
    prompt = build_feedback_prompt(
        _llm_inputs(),
        {"objectives": []},
        {
            "pass": False,
            "plan_score": 70,
            "dvh_metrics": {"PTV": {"D95": 65.0}},
            "constraint_violations": [{"structure": "PTV"}],
            "feedback_for_llm": {"main_problem": "target_underdose"},
        },
        [],
    )

    assert "上一轮 matRad" in prompt
    assert "constraint_violations" in prompt
    assert "feedback_for_llm" in prompt
    assert "只输出 JSON" in prompt

