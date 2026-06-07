"""Call real matRad through MATLAB, or generate mock matRad output for tests."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from .evaluate_plan import build_feedback_for_llm, compute_plan_score
from .read_json_files import ensure_folder, read_json, save_json, save_text
from .read_matrad_output import read_plan_evaluation


def _matlab_string(path: str | Path) -> str:
    """Convert a Python path into a quoted MATLAB string."""

    resolved_path = Path(path).resolve()
    matlab_path = resolved_path.as_posix()
    escaped_path = matlab_path.replace("'", "''")
    return f"'{escaped_path}'"


def build_matrad_startup_command(
    matrad_root: str | Path,
    matlab_script_dir: str | Path,
) -> str:
    """Build the shared MATLAB startup command for AutoPlan + matRad."""

    matlab_script_text = _matlab_string(matlab_script_dir)
    matrad_root_text = _matlab_string(matrad_root)

    command_parts: list[str] = []
    command_parts.append(f"addpath(genpath({matlab_script_text}));")
    command_parts.append(f"addpath(genpath({matrad_root_text}));")
    command_parts.append(f"cd({matrad_root_text});")
    command_parts.append("try, matRad_rc;")
    command_parts.append(
        "catch ME, warning('AutoPlan:matRadRcFailed', "
        "'matRad_rc failed or is not required, continue with addpath. %s', ME.message);"
    )
    command_parts.append("end;")

    return " ".join(command_parts)


def _build_matlab_batch_command(
    optimization_json: str | Path,
    output_dir: str | Path,
    matrad_root: str | Path,
    matlab_script_dir: str | Path,
    matlab_case_dir: str | Path,
) -> str:
    """Build the MATLAB command that runs one AutoPlan/matRad optimization."""

    startup_command = build_matrad_startup_command(matrad_root, matlab_script_dir)
    matlab_case_text = _matlab_string(matlab_case_dir)
    optimization_text = _matlab_string(optimization_json)
    output_text = _matlab_string(output_dir)

    optimization_call = (
        "run_matrad_optimization_from_json("
        f"{matlab_case_text},"
        f"{optimization_text},"
        f"{output_text});"
    )

    command_parts = [startup_command, optimization_call]
    return " ".join(command_parts)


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

    # Step 1: Normalize and validate input paths.
    matlab_exe_path = Path(matlab_exe)
    matrad_root_path = Path(matrad_root)
    matlab_script_path = Path(matlab_script_dir)
    matlab_case_path = Path(matlab_case_dir)
    optimization_path = Path(optimization_json)

    matlab_exe_is_on_system_path = False
    if str(matlab_exe) == "matlab":
        matlab_exe_is_on_system_path = True

    if not matlab_exe_is_on_system_path:
        if not matlab_exe_path.exists():
            raise FileNotFoundError(f"MATLAB executable was not found: {matlab_exe_path}")

    if not matrad_root_path.exists():
        raise FileNotFoundError(f"matRad root folder was not found: {matrad_root_path}")

    if not matlab_script_path.exists():
        raise FileNotFoundError(f"MATLAB script folder was not found: {matlab_script_path}")

    if not matlab_case_path.exists():
        raise FileNotFoundError(f"MATLAB case folder was not found: {matlab_case_path}")

    if not optimization_path.exists():
        raise FileNotFoundError(f"Optimization JSON was not found: {optimization_path}")

    # Step 2: Prepare output paths for MATLAB results and logs.
    output_path = ensure_folder(output_dir)
    evaluation_path = output_path / "plan_evaluation.json"
    stdout_path = output_path / "matlab_stdout.txt"
    stderr_path = output_path / "matlab_stderr.txt"
    command_path = output_path / "matlab_command.txt"

    # Step 3: Build the MATLAB command that loads matRad and runs AutoPlan.
    batch_command = _build_matlab_batch_command(
        optimization_path,
        output_path,
        matrad_root_path,
        matlab_script_path,
        matlab_case_path,
    )

    # Step 4: Start MATLAB in the requested mode.
    mode = matlab_start_mode.lower()
    if mode == "batch":
        _run_matlab_batch_mode(
            matlab_exe=matlab_exe,
            matlab_script_path=matlab_script_path,
            batch_command=batch_command,
            command_path=command_path,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
        )
    elif mode == "gui_wait":
        _run_matlab_gui_wait_mode(
            matlab_exe=matlab_exe,
            matlab_script_path=matlab_script_path,
            batch_command=batch_command,
            command_path=command_path,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            timeout_seconds=timeout_seconds,
        )
    elif mode == "gui_keep_open":
        _run_matlab_gui_keep_open_mode(
            matlab_exe=matlab_exe,
            matlab_script_path=matlab_script_path,
            batch_command=batch_command,
            command_path=command_path,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            evaluation_path=evaluation_path,
            timeout_seconds=timeout_seconds,
        )
    else:
        raise ValueError(
            f"Unsupported matlab_start_mode {matlab_start_mode!r}. "
            "Expected 'batch', 'gui_wait', or 'gui_keep_open'."
        )

    # Step 5: Confirm MATLAB wrote the expected JSON file.
    if not evaluation_path.exists():
        raise FileNotFoundError(f"MATLAB finished but did not write {evaluation_path}.")

    # Step 6: Validate the JSON before returning it to the workflow.
    read_plan_evaluation(evaluation_path)
    return evaluation_path


def _run_matlab_batch_mode(
    *,
    matlab_exe: str | Path,
    matlab_script_path: Path,
    batch_command: str,
    command_path: Path,
    stdout_path: Path,
    stderr_path: Path,
) -> None:
    """Run MATLAB in non-GUI batch mode."""

    command = [str(matlab_exe), "-batch", batch_command]
    _save_command(command_path, command, batch_command)

    completed = subprocess.run(
        command,
        cwd=str(matlab_script_path),
        capture_output=True,
        text=True,
    )

    _save_completed_process_logs(completed, stdout_path, stderr_path)

    if completed.returncode != 0:
        raise RuntimeError(
            f"MATLAB/matRad failed with return code {completed.returncode}. "
            f"See {stdout_path} and {stderr_path}."
        )


def _run_matlab_gui_wait_mode(
    *,
    matlab_exe: str | Path,
    matlab_script_path: Path,
    batch_command: str,
    command_path: Path,
    stdout_path: Path,
    stderr_path: Path,
    timeout_seconds: int,
) -> None:
    """Open MATLAB GUI, wait for completion, then let MATLAB exit."""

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

    _save_completed_process_logs(completed, stdout_path, stderr_path)

    if completed.returncode != 0:
        raise RuntimeError(
            f"MATLAB/matRad GUI wait mode failed with return code {completed.returncode}. "
            f"See {stdout_path} and {stderr_path}."
        )


def _run_matlab_gui_keep_open_mode(
    *,
    matlab_exe: str | Path,
    matlab_script_path: Path,
    batch_command: str,
    command_path: Path,
    stdout_path: Path,
    stderr_path: Path,
    evaluation_path: Path,
    timeout_seconds: int,
) -> None:
    """Open MATLAB GUI and keep it open while Python waits for JSON output."""

    gui_command = _wrap_gui_keep_open_command(batch_command)
    command = [str(matlab_exe), "-desktop", "-r", gui_command]
    _save_command(command_path, command, gui_command)

    with stdout_path.open("w", encoding="utf-8") as stdout_file:
        with stderr_path.open("w", encoding="utf-8") as stderr_file:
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


def _save_completed_process_logs(
    completed: subprocess.CompletedProcess[str],
    stdout_path: Path,
    stderr_path: Path,
) -> None:
    """Save stdout/stderr from a completed MATLAB process."""

    stdout_text = completed.stdout
    if stdout_text is None:
        stdout_text = ""

    stderr_text = completed.stderr
    if stderr_text is None:
        stderr_text = ""

    save_text(stdout_text, stdout_path)
    save_text(stderr_text, stderr_path)


def _wrap_gui_wait_command(batch_command: str) -> str:
    command_parts: list[str] = []
    command_parts.append("try;")
    command_parts.append(batch_command)
    command_parts.append("catch ME; disp(getReport(ME,'extended')); exit(1); end;")
    command_parts.append("exit(0);")
    return " ".join(command_parts)


def _wrap_gui_keep_open_command(batch_command: str) -> str:
    command_parts: list[str] = []
    command_parts.append("try;")
    command_parts.append(batch_command)
    command_parts.append("disp('AutoPlan MATLAB run finished.');")
    command_parts.append("catch ME; disp(getReport(ME,'extended')); end;")
    return " ".join(command_parts)


def _save_command(command_path: Path, command: list[str], matlab_command: str) -> None:
    command_text = (
        "Subprocess command:\n"
        f"{command}\n\n"
        "MATLAB command:\n"
        f"{matlab_command}\n"
    )
    save_text(command_text, command_path)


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

        elapsed_seconds = time.monotonic() - start_time
        if elapsed_seconds > timeout_seconds:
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

    # Step 1: Read the optimization JSON for provenance metadata.
    output_path = ensure_folder(output_dir)
    optimization_payload = read_json(optimization_json)
    optimization_settings = optimization_payload.get("optimization_settings", optimization_payload)

    objective_count = 0
    if isinstance(optimization_settings, dict):
        objectives = optimization_settings.get("objectives", [])
        objective_count = len(objectives)

    # Step 2: Build deterministic mock DVH metrics and feedback.
    dvh_metrics = {
        "PTV": {"D95": 70.0, "D98": 68.0},
        "Rectum": {"V45": 25.0, "MeanDose": 32.0},
    }
    feedback_input = {
        "pass": True,
        "plan_score": 100,
        "dvh_metrics": dvh_metrics,
        "constraint_violations": [],
    }

    evaluation = {
        "pass": True,
        "plan_score": 100,
        "dvh_metrics": dvh_metrics,
        "constraint_violations": [],
        "feedback_for_llm": build_feedback_for_llm(feedback_input),
        "metadata": {
            "mode": "mock",
            "iteration": iteration,
            "optimization_json": str(optimization_json),
            "objective_count": objective_count,
        },
    }
    evaluation["plan_score"] = compute_plan_score(evaluation)

    # Step 3: Save files using the same names as a real MATLAB run.
    evaluation_path = output_path / "plan_evaluation.json"
    save_json(evaluation, evaluation_path)
    save_text("mock matRad run completed\n", output_path / "matlab_stdout.txt")
    save_text("", output_path / "matlab_stderr.txt")

    # Step 4: Validate and return the generated mock evaluation.
    read_plan_evaluation(evaluation_path)
    return evaluation_path
