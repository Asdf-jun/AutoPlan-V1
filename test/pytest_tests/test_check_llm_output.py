from __future__ import annotations

import pytest

from autoplan_core.call_chatgpt import call_mock_chatgpt
from autoplan_core.check_llm_output import check_optimization_settings


def _llm_inputs() -> dict:
    return {
        "prescription": {
            "dose_gy": 70.0,
            "targets": {"PTV": {"D95": {"operator": ">=", "goal": 70.0}}},
            "oars": {"Rectum": {"V45": {"operator": "<=", "goal": 30.0}}},
        },
        "ct_info": {"structures": ["PTV", "Rectum"]},
        "objective_library": {"objective_types": ["SquaredDeviation", "MaxDose"]},
        "ct_slice_path": "ct_slice.png",
        "weight_range": [0.0, 100.0],
    }


def _valid_payload() -> dict:
    return {
        "optimization_settings": {
            "objectives": [
                {
                    "structure": "PTV",
                    "objective_type": "SquaredDeviation",
                    "target_dose": 70.0,
                    "weight": 1.0,
                }
            ],
            "safety_checks": {"research_use_only": True},
        }
    }


def test_mock_chatgpt_output_is_valid() -> None:
    payload = call_mock_chatgpt(_llm_inputs(), iteration=1)
    settings = check_optimization_settings(payload, _llm_inputs())

    assert settings["objectives"][0]["structure"] == "PTV"


def test_invalid_structure_is_rejected() -> None:
    payload = _valid_payload()
    payload["optimization_settings"]["objectives"][0]["structure"] = "InvalidOrgan"

    with pytest.raises(ValueError, match="invalid structure"):
        check_optimization_settings(payload, _llm_inputs())


def test_invalid_objective_type_is_rejected() -> None:
    payload = _valid_payload()
    payload["optimization_settings"]["objectives"][0]["objective_type"] = "BadObjective"

    with pytest.raises(ValueError, match="invalid objective_type"):
        check_optimization_settings(payload, _llm_inputs())


def test_out_of_range_weight_is_rejected() -> None:
    payload = _valid_payload()
    payload["optimization_settings"]["objectives"][0]["weight"] = 101.0

    with pytest.raises(ValueError, match="outside"):
        check_optimization_settings(payload, _llm_inputs())


def test_target_dose_below_prescription_is_rejected() -> None:
    payload = _valid_payload()
    payload["optimization_settings"]["objectives"][0]["target_dose"] = 60.0

    with pytest.raises(ValueError, match="below prescription"):
        check_optimization_settings(payload, _llm_inputs())

