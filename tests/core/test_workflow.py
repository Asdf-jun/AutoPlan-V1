from __future__ import annotations

from pathlib import Path

from llm_matrad_autoplan.core.workflow import run_closed_loop
from llm_matrad_autoplan.io.io_utils import load_json, save_json


def _case_inputs() -> dict:
    return {
        "prescription": {
            "dose_gy": 70.0,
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
            "image_size": [128, 128, 64],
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


def _write_case_inputs(tmp_path: Path) -> Path:
    case_inputs_path = tmp_path / "case_inputs.json"
    save_json(_case_inputs(), case_inputs_path)
    return case_inputs_path


def _failing_evaluation() -> dict:
    return {
        "pass": False,
        "dvh_metrics": {"PTV": {"D95": 66.0}, "Rectum": {"V45": 25.0}},
        "constraint_violations": [
            {
                "structure": "PTV",
                "metric": "D95",
                "actual": 66.0,
                "goal": 70.0,
                "operator": ">=",
                "type": "underdose",
                "priority": "high",
                "severity": "moderate",
            }
        ],
        "plan_score": 80,
        "feedback_for_llm": {
            "main_problem": "target_underdose",
            "recommended_direction": "提高 PTV 覆盖相关权重。",
            "avoid": "避免降低靶区目标剂量。",
        },
    }


def _passing_evaluation() -> dict:
    return {
        "pass": True,
        "dvh_metrics": {"PTV": {"D95": 70.0}, "Rectum": {"V45": 25.0}},
        "constraint_violations": [],
        "plan_score": 100,
        "feedback_for_llm": {
            "main_problem": "none",
            "recommended_direction": "保持当前设置。",
            "avoid": "避免无依据调整。",
        },
    }


class AlwaysFailBridge:
    def __init__(self) -> None:
        self.calls = 0

    def run_optimization(self, case_dir, optimization_json, output_dir, matlab_mode="mock"):
        self.calls += 1
        path = Path(output_dir) / "plan_evaluation.json"
        save_json(_failing_evaluation(), path)
        return path


class PassOnSecondBridge:
    def __init__(self) -> None:
        self.calls = 0

    def run_optimization(self, case_dir, optimization_json, output_dir, matlab_mode="mock"):
        self.calls += 1
        path = Path(output_dir) / "plan_evaluation.json"
        save_json(_passing_evaluation() if self.calls >= 2 else _failing_evaluation(), path)
        return path


def test_mock_llm_and_mock_matrad_closed_loop_runs(tmp_path: Path) -> None:
    case_inputs_path = _write_case_inputs(tmp_path)
    case_dir = tmp_path / "case"
    output_dir = tmp_path / "loop"
    case_dir.mkdir()

    summary = run_closed_loop(
        case_inputs_path,
        case_dir,
        output_dir,
        max_iterations=3,
        dry_run_llm=True,
        matlab_mode="mock",
    )

    assert summary["pass"] is True
    assert summary["iterations_run"] == 1
    assert summary["stopped_reason"] == "pass"

    iteration_dir = output_dir / "iteration_001"
    assert iteration_dir.is_dir()
    assert (iteration_dir / "prompt.txt").exists()
    assert (iteration_dir / "optimization_settings.json").exists()
    assert (iteration_dir / "plan_evaluation.json").exists()
    assert (iteration_dir / "iteration_summary.json").exists()
    assert (output_dir / "workflow_summary.json").exists()


def test_closed_loop_saves_required_files_for_each_round(tmp_path: Path) -> None:
    bridge = AlwaysFailBridge()
    output_dir = tmp_path / "loop"
    case_dir = tmp_path / "case"
    case_dir.mkdir()

    summary = run_closed_loop(
        _case_inputs(),
        case_dir,
        output_dir,
        max_iterations=2,
        dry_run_llm=True,
        matlab_mode="mock",
        matrad_bridge=bridge,
    )

    assert summary["iterations_run"] == 2
    assert bridge.calls == 2
    for index in (1, 2):
        iteration_dir = output_dir / f"iteration_{index:03d}"
        assert iteration_dir.is_dir()
        assert (iteration_dir / "prompt.txt").exists()
        assert (iteration_dir / "optimization_settings.json").exists()
        assert (iteration_dir / "plan_evaluation.json").exists()
        assert (iteration_dir / "iteration_summary.json").exists()


def test_max_iterations_stops_failed_loop(tmp_path: Path) -> None:
    bridge = AlwaysFailBridge()

    summary = run_closed_loop(
        _case_inputs(),
        tmp_path / "case",
        tmp_path / "loop",
        max_iterations=3,
        dry_run_llm=True,
        matlab_mode="mock",
        matrad_bridge=bridge,
    )

    assert summary["pass"] is False
    assert summary["iterations_run"] == 3
    assert summary["stopped_reason"] == "max_iterations"
    assert bridge.calls == 3


def test_pass_true_stops_before_max_iterations(tmp_path: Path) -> None:
    bridge = PassOnSecondBridge()

    summary = run_closed_loop(
        _case_inputs(),
        tmp_path / "case",
        tmp_path / "loop",
        max_iterations=5,
        dry_run_llm=True,
        matlab_mode="mock",
        matrad_bridge=bridge,
    )

    assert summary["pass"] is True
    assert summary["iterations_run"] == 2
    assert summary["stopped_reason"] == "pass"
    assert bridge.calls == 2
    assert not (tmp_path / "loop" / "iteration_003").exists()


def test_iteration_summary_contains_expected_payload(tmp_path: Path) -> None:
    output_dir = tmp_path / "loop"
    run_closed_loop(
        _case_inputs(),
        tmp_path / "case",
        output_dir,
        max_iterations=1,
        dry_run_llm=True,
        matlab_mode="mock",
    )

    iteration_summary = load_json(output_dir / "iteration_001" / "iteration_summary.json")
    assert iteration_summary["iteration"] == 1
    assert iteration_summary["phase"] == "initial"
    assert "optimization_settings" in iteration_summary
    assert "plan_evaluation" in iteration_summary
