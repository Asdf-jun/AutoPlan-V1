"""Call real matRad through MATLAB, or generate mock matRad output for tests."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from .evaluate_plan import build_feedback_for_llm, compute_plan_score
from .read_json_files import ensure_folder, read_json, save_json, save_text
from .read_matrad_output import read_plan_evaluation

# _表示是一个内部辅助函数，python命名习惯
# _matlab_string将python路径转换为matlab路径
def _matlab_string(path: str | Path) -> str:
    value = Path(path).resolve().as_posix().replace("'", "''")
    return f"'{value}'"


def build_matrad_startup_command(
    matrad_root: str | Path,
    matlab_script_dir: str | Path,
) -> str:
    # str | Path类型提示，表示输入既可以是字符串，也可以是path
    # 函数开头的三引号字符串叫 docstring,解释函数功能，外部可以使用help看到
    """Build the shared MATLAB startup command for AutoPlan + matRad."""

    return (
        f"addpath(genpath({_matlab_string(matlab_script_dir)}));"
        f"addpath(genpath({_matlab_string(matrad_root)}));"
        f"cd({_matlab_string(matrad_root)});"
        "try, matRad_rc; "
        "catch ME, warning('AutoPlan:matRadRcFailed', "
        "'matRad_rc failed or is not required, continue with addpath. %s', ME.message); "
        "end;"
    )


def _build_matlab_batch_command(
    optimization_json: str | Path,
    output_dir: str | Path,
    matrad_root: str | Path,
    matlab_script_dir: str | Path,
    matlab_case_dir: str | Path,
) -> str:
    batch_call = (
        build_matrad_startup_command(matrad_root, matlab_script_dir)
        + "run_matrad_optimization_from_json("
        f"{_matlab_string(matlab_case_dir)},"
        f"{_matlab_string(optimization_json)},"
        f"{_matlab_string(output_dir)});"
    )
    return batch_call


def call_real_matrad(
    optimization_json: str | Path,
    output_dir: str | Path,
    matlab_exe: str | Path,
    matrad_root: str | Path,
    matlab_script_dir: str | Path,
    matlab_case_dir: str | Path,
    matlab_start_mode: str = "batch",
    timeout_seconds: int = 3600,
) -> Path:
    """Run real MATLAB/matRad through batch or GUI MATLAB modes."""

    matlab_exe_path = Path(matlab_exe)
    matrad_root_path = Path(matrad_root)
    matlab_script_path = Path(matlab_script_dir)
    matlab_case_path = Path(matlab_case_dir)
    optimization_path = Path(optimization_json)

    if str(matlab_exe) != "matlab" and not matlab_exe_path.exists():
        raise FileNotFoundError(f"MATLAB executable was not found: {matlab_exe_path}")
    if not matrad_root_path.exists():
        raise FileNotFoundError(f"matRad root folder was not found: {matrad_root_path}")
    if not matlab_script_path.exists():
        raise FileNotFoundError(f"MATLAB script folder was not found: {matlab_script_path}")
    if not matlab_case_path.exists():
        raise FileNotFoundError(f"MATLAB case folder was not found: {matlab_case_path}")
    if not optimization_path.exists():
        raise FileNotFoundError(f"Optimization JSON was not found: {optimization_path}")

    output_path = ensure_folder(output_dir)
    evaluation_path = output_path / "plan_evaluation.json"
    stdout_path = output_path / "matlab_stdout.txt"
    stderr_path = output_path / "matlab_stderr.txt"
    command_path = output_path / "matlab_command.txt"

    batch_command = _build_matlab_batch_command(
        optimization_path,
        output_path,
        matrad_root_path,
        matlab_script_path,
        matlab_case_path,
    )

    mode = matlab_start_mode.lower()
    if mode == "batch":
        command = [str(matlab_exe), "-batch", batch_command]
        _save_command(command_path, command, batch_command)
        completed = subprocess.run(
            command,
            cwd=str(matlab_script_path),
            capture_output=True,
            text=True,
        )
        save_text(completed.stdout or "", stdout_path)
        save_text(completed.stderr or "", stderr_path)
        if completed.returncode != 0:
            raise RuntimeError(
                f"MATLAB/matRad failed with return code {completed.returncode}. "
                f"See {stdout_path} and {stderr_path}."
            )
    elif mode == "gui_wait":
        gui_command = _wrap_gui_wait_command(batch_command)
        command = [str(matlab_exe), "-desktop", "-r", gui_command]
        _save_command(command_path, command, gui_command)
        completed = subprocess.run(
            command,
            cwd=str(matlab_script_path),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        save_text(completed.stdout or "", stdout_path)
        save_text(completed.stderr or "", stderr_path)
        if completed.returncode != 0:
            raise RuntimeError(
                f"MATLAB/matRad GUI wait mode failed with return code {completed.returncode}. "
                f"See {stdout_path} and {stderr_path}."
            )
    elif mode == "gui_keep_open":
        gui_command = _wrap_gui_keep_open_command(batch_command)
        command = [str(matlab_exe), "-desktop", "-r", gui_command]
        _save_command(command_path, command, gui_command)
        with stdout_path.open("w", encoding="utf-8") as stdout_file, stderr_path.open(
            "w", encoding="utf-8"
        ) as stderr_file:
            process = subprocess.Popen(
                command,
                cwd=str(matlab_script_path),
                stdout=stdout_file,
                stderr=stderr_file,
                text=True,
            )
            _wait_for_gui_output(
                process=process,
                evaluation_path=evaluation_path,
                timeout_seconds=timeout_seconds,
            )
    else:
        raise ValueError(
            f"Unsupported matlab_start_mode {matlab_start_mode!r}. "
            "Expected 'batch', 'gui_wait', or 'gui_keep_open'."
        )

    if not evaluation_path.exists():
        raise FileNotFoundError(f"MATLAB finished but did not write {evaluation_path}.")

    read_plan_evaluation(evaluation_path)
    return evaluation_path


def _wrap_gui_wait_command(batch_command: str) -> str:
    return (
        "try; "
        f"{batch_command} "
        "catch ME; disp(getReport(ME,'extended')); exit(1); end; "
        "exit(0);"
    )


def _wrap_gui_keep_open_command(batch_command: str) -> str:
    return (
        "try; "
        f"{batch_command} "
        "disp('AutoPlan MATLAB run finished.'); "
        "catch ME; disp(getReport(ME,'extended')); end;"
    )


def _save_command(command_path: Path, command: list[str], matlab_command: str) -> None:
    save_text(
        "Subprocess command:\n"
        f"{command}\n\n"
        "MATLAB command:\n"
        f"{matlab_command}\n",
        command_path,
    )


def _wait_for_gui_output(
    *,
    process: subprocess.Popen[str],
    evaluation_path: Path,
    timeout_seconds: int,
) -> None:
    start_time = time.monotonic()

    while True:
        if evaluation_path.exists():
            return

        return_code = process.poll()
        if return_code is not None:
            if return_code != 0:
                raise RuntimeError(
                    f"MATLAB GUI process exited with return code {return_code} "
                    f"before writing {evaluation_path}."
                )
            break

        if time.monotonic() - start_time > timeout_seconds:
            raise TimeoutError(
                f"Timed out after {timeout_seconds} seconds waiting for {evaluation_path}. "
                "MATLAB GUI may still be open; check the MATLAB window and output files."
            )

        time.sleep(5)


def call_mock_matrad(
    optimization_json: str | Path,
    output_dir: str | Path,
    iteration: int = 1,
) -> Path:
    """Generate a deterministic, valid plan_evaluation.json for tests."""

    output_path = ensure_folder(output_dir)
    optimization_payload = read_json(optimization_json)
    optimization_settings = optimization_payload.get("optimization_settings", optimization_payload)

    dvh_metrics = {
        "PTV": {"D95": 70.0, "D98": 68.0},
        "Rectum": {"V45": 25.0, "MeanDose": 32.0},
    }
    evaluation = {
        "pass": True,
        "plan_score": 100,
        "dvh_metrics": dvh_metrics,
        "constraint_violations": [],
        "feedback_for_llm": build_feedback_for_llm(
            {
                "pass": True,
                "plan_score": 100,
                "dvh_metrics": dvh_metrics,
                "constraint_violations": [],
            }
        ),
        "metadata": {
            "mode": "mock",
            "iteration": iteration,
            "optimization_json": str(optimization_json),
            "objective_count": len(optimization_settings.get("objectives", []))
            if isinstance(optimization_settings, dict)
            else 0,
        },
    }
    evaluation["plan_score"] = compute_plan_score(evaluation)

    evaluation_path = output_path / "plan_evaluation.json"
    save_json(evaluation, evaluation_path)
    save_text("mock matRad run completed\n", output_path / "matlab_stdout.txt")
    save_text("", output_path / "matlab_stderr.txt")
    read_plan_evaluation(evaluation_path)
    return evaluation_path
