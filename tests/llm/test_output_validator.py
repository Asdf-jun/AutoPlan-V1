from __future__ import annotations

from copy import deepcopy

import pytest

from llm_matrad_autoplan.llm.client import generate_optimization_settings
from llm_matrad_autoplan.llm.output_validator import (
    LLMOutputValidationError,
    validate_llm_output,
)
from llm_matrad_autoplan.llm.prompt_builder import build_initial_planning_prompt


def _case_inputs() -> dict:
    return {
        "prescription": {"dose_gy": 70.0, "fractions": 35},
        "ct_info": {
            "structures": ["PTV", "Brainstem", "SpinalCord"],
            "image_size": [128, 128, 64],
        },
        "objective_library": {
            "objective_types": ["SquaredDeviation", "MaxDose", "MinDose"]
        },
        "target_structures": ["PTV"],
        "organs_at_risk": ["Brainstem", "SpinalCord"],
        "weight_range": [0.0, 100.0],
    }


def _valid_output() -> dict:
    return {
        "optimization_settings": {
            "objectives": [
                {
                    "structure": "PTV",
                    "objective_type": "SquaredDeviation",
                    "target_dose": 70.0,
                    "weight": 5.0,
                }
            ],
            "safety_checks": {
                "all_structures_verified": True,
                "objectives_from_library": True,
                "weights_in_range": True,
                "target_dose_not_below_prescription": True,
            },
        }
    }


def test_dry_run_output_passes_validator() -> None:
    case_inputs = _case_inputs()
    prompt = build_initial_planning_prompt(case_inputs)
    llm_output = generate_optimization_settings(prompt, case_inputs, dry_run=True)

    settings = validate_llm_output(llm_output, case_inputs)

    assert settings["objectives"][0]["structure"] == "PTV"


def test_validator_accepts_valid_output() -> None:
    settings = validate_llm_output(_valid_output(), _case_inputs())

    assert settings["objectives"][0]["objective_type"] == "SquaredDeviation"


def test_validator_rejects_invalid_structure() -> None:
    llm_output = _valid_output()
    llm_output["optimization_settings"]["objectives"][0]["structure"] = "UnknownOrgan"

    with pytest.raises(LLMOutputValidationError, match="invalid structure"):
        validate_llm_output(llm_output, _case_inputs())


def test_validator_rejects_invalid_objective_type() -> None:
    llm_output = _valid_output()
    llm_output["optimization_settings"]["objectives"][0][
        "objective_type"
    ] = "UnknownObjective"

    with pytest.raises(LLMOutputValidationError, match="invalid objective_type"):
        validate_llm_output(llm_output, _case_inputs())


@pytest.mark.parametrize("weight", [-0.1, 100.1])
def test_validator_rejects_out_of_range_weight(weight: float) -> None:
    llm_output = _valid_output()
    llm_output["optimization_settings"]["objectives"][0]["weight"] = weight

    with pytest.raises(LLMOutputValidationError, match="outside"):
        validate_llm_output(llm_output, _case_inputs())


def test_validator_rejects_target_dose_below_prescription() -> None:
    llm_output = _valid_output()
    llm_output["optimization_settings"]["objectives"][0]["target_dose"] = 69.9

    with pytest.raises(LLMOutputValidationError, match="below prescription"):
        validate_llm_output(llm_output, _case_inputs())


def test_validator_rejects_false_safety_check() -> None:
    llm_output = deepcopy(_valid_output())
    llm_output["optimization_settings"]["safety_checks"]["weights_in_range"] = False

    with pytest.raises(LLMOutputValidationError, match="safety_checks.weights_in_range"):
        validate_llm_output(llm_output, _case_inputs())
