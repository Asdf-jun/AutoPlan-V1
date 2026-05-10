from __future__ import annotations

from pathlib import Path

from llm_matrad_autoplan.io.io_utils import load_json, save_json


def _case_inputs() -> dict:
    return {
        "case_id": "tmp_case",
        "prescription": {
            "dose_gy": 70.0,
            "fractions": 35,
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
        },
        "ct_info": {
            "structures": ["PTV", "Rectum"],
            "selected_slice": {"image_path": "ct_slice_001.png"},
        },
        "objective_library": {
            "objective_types": [
                "MinDVH",
                "MaxDVH",
                "SquaredDeviation",
                "MeanDose",
                "MaxDose",
            ]
        },
        "target_structures": ["PTV"],
        "organs_at_risk": ["Rectum"],
        "weight_range": [0.0, 100.0],
    }


def _write_inputs(tmp_path: Path) -> tuple[Path, Path]:
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    case_inputs_json = case_dir / "case_inputs.json"
    save_json(_case_inputs(), case_inputs_json)
    return case_inputs_json, case_dir


def test_run_autoplan_experiment_import_does_not_run() -> None:
    import run_autoplan_experiment

    assert hasattr(run_autoplan_experiment, "CONFIG")
    assert callable(run_autoplan_experiment.run_experiment)


def test_autoplan_config_to_dict_and_validate(tmp_path: Path) -> None:
    from run_autoplan_experiment import AutoPlanExperimentConfig

    case_inputs_json, case_dir = _write_inputs(tmp_path)
    config = AutoPlanExperimentConfig(
        project_name="tmp_project",
        case_inputs_json=case_inputs_json,
        case_dir=case_dir,
        output_dir=tmp_path / "outputs",
        dry_run_llm=True,
        matlab_mode="mock",
    )

    config.validate()
    config_dict = config.to_dict()

    assert config_dict["project_name"] == "tmp_project"
    assert config_dict["case_inputs_json"] == str(case_inputs_json)
    assert config_dict["case_dir"] == str(case_dir)
    assert config_dict["output_dir"] == str(tmp_path / "outputs")


def test_run_experiment_dry_run_mock(tmp_path: Path) -> None:
    from run_autoplan_experiment import AutoPlanExperimentConfig, run_experiment

    case_inputs_json, case_dir = _write_inputs(tmp_path)
    output_dir = tmp_path / "experiment_outputs"
    config = AutoPlanExperimentConfig(
        project_name="tmp_project",
        case_inputs_json=case_inputs_json,
        case_dir=case_dir,
        output_dir=output_dir,
        dry_run_llm=True,
        matlab_mode="mock",
        max_iterations=2,
        print_summary=False,
    )

    summary = run_experiment(config)

    assert summary["pass"] is True
    assert (output_dir / "experiment_config.json").exists()
    assert (output_dir / "final_summary.json").exists()
    assert (output_dir / "iteration_001" / "prompt.txt").exists()
    assert (output_dir / "iteration_001" / "optimization_settings.json").exists()
    assert (output_dir / "iteration_001" / "plan_evaluation.json").exists()
    assert (output_dir / "iteration_001" / "iteration_summary.json").exists()


def test_run_propose_objectives_dry_run(tmp_path: Path) -> None:
    from run_propose_objectives import propose_objectives

    case_inputs_json, _ = _write_inputs(tmp_path)
    output_json = tmp_path / "propose" / "optimization_settings.json"
    prompt_output = tmp_path / "propose" / "prompt.txt"

    payload = propose_objectives(
        case_inputs_json=case_inputs_json,
        output_json=output_json,
        prompt_output=prompt_output,
        dry_run_llm=True,
    )

    assert "optimization_settings" in payload
    assert output_json.exists()
    assert prompt_output.exists()
    saved = load_json(output_json)
    assert saved["optimization_settings"]["objectives"][0]["structure"] == "PTV"


def test_run_matrad_only_mock(tmp_path: Path) -> None:
    from run_matrad_only import run_matrad_only

    _, case_dir = _write_inputs(tmp_path)
    optimization_json = tmp_path / "optimization_settings.json"
    output_dir = tmp_path / "matrad_outputs"
    save_json(
        {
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
        },
        optimization_json,
    )

    evaluation_path = run_matrad_only(
        case_dir=case_dir,
        optimization_json=optimization_json,
        output_dir=output_dir,
        matlab_mode="mock",
    )

    assert evaluation_path == output_dir / "plan_evaluation.json"
    evaluation = load_json(evaluation_path)
    assert evaluation["pass"] is True
