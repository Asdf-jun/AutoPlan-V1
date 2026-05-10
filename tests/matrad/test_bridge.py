from __future__ import annotations

import subprocess

from llm_matrad_autoplan.io.io_utils import save_json
from llm_matrad_autoplan.matrad.bridge import MatRadBridge
from llm_matrad_autoplan.matrad.result_reader import read_plan_evaluation


def _optimization_json(path) -> None:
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


def test_mock_mode_generates_plan_evaluation_json(tmp_path) -> None:
    case_dir = tmp_path / "case"
    output_dir = tmp_path / "output"
    optimization_path = tmp_path / "optimization_settings.json"
    case_dir.mkdir()
    _optimization_json(optimization_path)

    bridge = MatRadBridge()
    evaluation_path = bridge.run_optimization(
        case_dir,
        optimization_path,
        output_dir,
        matlab_mode="mock",
    )

    assert evaluation_path == output_dir / "plan_evaluation.json"
    evaluation = read_plan_evaluation(evaluation_path)
    assert evaluation["pass"] is True
    assert evaluation["plan_score"] == 100
    assert evaluation["constraint_violations"] == []


def test_subprocess_mode_constructs_command_and_saves_logs(tmp_path, monkeypatch) -> None:
    case_dir = tmp_path / "case"
    output_dir = tmp_path / "output"
    matlab_dir = tmp_path / "matlab"
    optimization_path = tmp_path / "optimization_settings.json"
    case_dir.mkdir()
    matlab_dir.mkdir()
    _optimization_json(optimization_path)

    captured = {}

    def fake_run(command, cwd, capture_output, text):
        captured["command"] = command
        captured["cwd"] = cwd
        captured["capture_output"] = capture_output
        captured["text"] = text
        save_json(
            {
                "pass": True,
                "dvh_metrics": {"PTV": {"D95": 70.0}},
                "constraint_violations": [],
                "plan_score": 100,
                "feedback_for_llm": {"main_problem": "none"},
            },
            output_dir / "plan_evaluation.json",
        )
        return subprocess.CompletedProcess(command, 0, stdout="matlab ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    bridge = MatRadBridge(matlab_executable="matlab", matlab_dir=matlab_dir)
    evaluation_path = bridge.run_optimization(
        case_dir,
        optimization_path,
        output_dir,
        matlab_mode="subprocess",
    )

    command = captured["command"]
    assert command[0] == "matlab"
    assert command[1] == "-batch"
    assert "run_matrad_optimization_from_json(" in command[2]
    assert str(case_dir.resolve()).replace("\\", "/") in command[2]
    assert str(optimization_path.resolve()).replace("\\", "/") in command[2]
    assert str(output_dir.resolve()).replace("\\", "/") in command[2]
    assert captured["cwd"] == str(matlab_dir)
    assert captured["capture_output"] is True
    assert captured["text"] is True
    assert evaluation_path == output_dir / "plan_evaluation.json"
    assert (output_dir / "matlab_stdout.txt").read_text(encoding="utf-8") == "matlab ok"
    assert (output_dir / "matlab_stderr.txt").read_text(encoding="utf-8") == ""


def test_subprocess_mode_raises_on_nonzero_return_code(tmp_path, monkeypatch) -> None:
    case_dir = tmp_path / "case"
    output_dir = tmp_path / "output"
    matlab_dir = tmp_path / "matlab"
    optimization_path = tmp_path / "optimization_settings.json"
    case_dir.mkdir()
    matlab_dir.mkdir()
    _optimization_json(optimization_path)

    def fake_run(command, cwd, capture_output, text):
        return subprocess.CompletedProcess(
            command,
            1,
            stdout="partial output",
            stderr="matlab failed",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    bridge = MatRadBridge(matlab_dir=matlab_dir)

    try:
        bridge.run_optimization(
            case_dir,
            optimization_path,
            output_dir,
            matlab_mode="subprocess",
        )
    except RuntimeError as exc:
        assert "return code 1" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for nonzero MATLAB return code.")

    assert (output_dir / "matlab_stdout.txt").read_text(encoding="utf-8") == "partial output"
    assert (output_dir / "matlab_stderr.txt").read_text(encoding="utf-8") == "matlab failed"
