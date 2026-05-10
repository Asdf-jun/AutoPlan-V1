from pathlib import Path

from llm_matrad_autoplan.llm.prompt_builder import (
    build_feedback_prompt,
    build_initial_planning_prompt,
)


def _case_inputs(tmp_path: Path) -> dict:
    return {
        "prescription": {"dose_gy": 70.0, "fractions": 35},
        "ct_info": {
            "spacing_mm": [1.0, 1.0, 2.5],
            "structures": ["PTV", "Brainstem", "SpinalCord"],
        },
        "objective_library": {
            "objective_types": ["SquaredDeviation", "MaxDose", "MinDose"]
        },
        "ct_slice": tmp_path / "ct_slice_001.png",
        "target_structures": ["PTV"],
        "organs_at_risk": ["Brainstem", "SpinalCord"],
    }


def test_initial_prompt_contains_required_sections(tmp_path: Path) -> None:
    prompt = build_initial_planning_prompt(_case_inputs(tmp_path))

    assert "只输出 JSON" in prompt
    assert "计划指导者" in prompt
    assert "matRad 负责" in prompt
    assert "optimization_settings" in prompt
    assert "prescription" in prompt
    assert "ct_info" in prompt
    assert "objective_library" in prompt
    assert "ct_slice_001.png" in prompt


def test_feedback_prompt_contains_evaluation_context(tmp_path: Path) -> None:
    prompt = build_feedback_prompt(
        _case_inputs(tmp_path),
        last_optimization={"objectives": [{"structure": "PTV", "weight": 1.0}]},
        plan_evaluation={
            "DVH": {"PTV": {"D95": 68.0}},
            "constraint_violations": [{"structure": "PTV", "metric": "D95"}],
            "feedback_for_llm": "PTV 覆盖不足，需要提高靶区相关权重。",
        },
        iteration_history=[{"iteration": 1, "accepted": False}],
    )

    assert "只输出 JSON" in prompt
    assert "上一轮 matRad 自动计划结果未达到研究评价标准" in prompt
    assert "DVH" in prompt
    assert "constraint_violations" in prompt
    assert "feedback_for_llm" in prompt
    assert "物理师调计划" in prompt
