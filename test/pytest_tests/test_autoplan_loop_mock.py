from __future__ import annotations

import importlib.util
from pathlib import Path

from autoplan_core.call_matrad import call_mock_matrad
from autoplan_core.read_json_files import load_llm_input_folder, read_json, save_json
from autoplan_core.run_autoplan_loop import run_test_autoplan_loop


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _write_mock_llm_input(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    save_json(
        {
            "dose_gy": 70.0,
            "targets": {"PTV": {"D95": {"operator": ">=", "goal": 70.0, "priority": "high"}}},
            "oars": {"Rectum": {"V45": {"operator": "<=", "goal": 30.0, "priority": "medium"}}},
        },
        folder / "prescription.json",
    )
    save_json({"structures": ["PTV", "Rectum"], "selected_slice": {"image_path": "ct_slice.png"}}, folder / "ct_info.json")
    save_json({"objective_types": ["SquaredDeviation", "MaxDose"]}, folder / "objective_library.json")
    save_json({"optimization_settings": {"objectives": []}}, folder / "current_objectives.json")
    (folder / "ct_slice.png").write_bytes(b"mock png")
    return folder


def _valid_optimization_json(path: Path) -> Path:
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
        path,
    )
    return path


def test_mock_matrad_generates_valid_evaluation(tmp_path: Path) -> None:
    optimization_json = _valid_optimization_json(tmp_path / "optimization_settings.json")
    evaluation_path = call_mock_matrad(optimization_json, tmp_path / "matRad_Output", iteration=1)

    evaluation = read_json(evaluation_path)
    assert evaluation["pass"] is True
    assert evaluation["plan_score"] == 100


def test_run_test_autoplan_loop_mock(tmp_path: Path) -> None:
    input_dir = _write_mock_llm_input(tmp_path / "LLM_Input")
    summary = run_test_autoplan_loop(
        project_name="tmp_test",
        llm_input_dir=input_dir,
        llm_output_dir=tmp_path / "LLM_Output",
        matrad_output_dir=tmp_path / "matRad_Output",
        max_iterations=3,
    )

    assert summary["final_pass"] is True
    assert summary["total_iterations"] == 1
    assert (tmp_path / "LLM_Output" / "iteration_001" / "prompt_to_llm.txt").exists()
    assert (tmp_path / "LLM_Output" / "iteration_001" / "optimization_settings.json").exists()
    assert (tmp_path / "matRad_Output" / "iteration_001" / "plan_evaluation.json").exists()
    assert (tmp_path / "matRad_Output" / "final_summary.json").exists()


def test_import_real_main_does_not_run() -> None:
    import run_autoplan_real

    assert callable(run_autoplan_real.run_real_experiment)


def test_import_test_main_does_not_run() -> None:
    script_path = PROJECT_ROOT / "test" / "run_autoplan_test.py"
    spec = importlib.util.spec_from_file_location("autoplan_test_script", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert callable(module.run_test_experiment)


def test_load_repository_test_inputs() -> None:
    llm_inputs = load_llm_input_folder(PROJECT_ROOT / "test" / "LLM_Input")

    assert llm_inputs["prescription"]
    assert llm_inputs["ct_info"]
    assert llm_inputs["objective_library"]
