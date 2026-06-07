"""Local diagnostic: Python calls a project MATLAB smoke-test script.

Run locally with:

    E:\anaconda\python.exe -u test/test_python_call_matlab_smoke.py

This script is intentionally not part of pytest. It requires local MATLAB.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_matrad import build_matrad_startup_command


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

PYTHON_EXE = Path(r"E:\anaconda\python.exe")
MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_SCRIPT_DIR = PROJECT_ROOT / "matlab"
TEST_OUTPUT_DIR = PROJECT_ROOT / "test" / "matRad_Output" / "matlab_smoke_test"
OPTIMIZATION_JSON = PROJECT_ROOT / "test" / "LLM_Output" / "llm_only_test" / "optimization_settings.json"
MATLAB_START_MODE = "gui_keep_open"
TIMEOUT_SECONDS = 3600

# ============================================================


def _matlab_string(path: str | Path) -> str:
    value = Path(path).resolve().as_posix().replace("'", "''")
    return f"'{value}'"


def _smoke_optimization_settings() -> dict:
    return {
        "schema_version": "1.0",
        "case_id": "matlab_smoke_test",
        "iteration": 1,
        "decision_summary": "Smoke test optimization settings.",
        "structures": [
            {
                "structure": "PTV",
                "role": "target",
                "objectives": [
                    {
                        "objective_type": "MinDVH",
                        "matrad_className": "DoseObjectives.matRad_MinDVH",
                        "dose_Gy": 60,
                        "volume_percent": 95,
                        "weight": 800,
                        "reason": "Smoke test target coverage objective.",
                    }
                ],
            }
        ],
        "safety_checks": {
            "target_prescription_not_reduced": True,
            "high_priority_constraints_preserved": True,
            "weights_within_allowed_range": True,
        },
    }


def _is_smoke_compatible(path: Path) -> bool:
    if not path.exists():
        return False

    try:
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except json.JSONDecodeError:
        return False

    if not isinstance(payload, dict):
        return False

    has_smoke_key = False
    for key in ("schema_version", "structures", "objectives"):
        if key in payload:
            has_smoke_key = True
            break

    return has_smoke_key


def _ensure_optimization_json() -> None:
    if _is_smoke_compatible(OPTIMIZATION_JSON):
        return

    OPTIMIZATION_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OPTIMIZATION_JSON.open("w", encoding="utf-8") as file:
        json.dump(_smoke_optimization_settings(), file, ensure_ascii=False, indent=2)
        file.write("\n")


def _print_paths() -> None:
    print("Python to MATLAB smoke test paths:")
    print(f"PYTHON_EXE: {PYTHON_EXE}")
    print(f"MATLAB_EXE: {MATLAB_EXE}")
    print(f"MATRAD_ROOT: {MATRAD_ROOT}")
    print(f"MATLAB_SCRIPT_DIR: {MATLAB_SCRIPT_DIR}")
    print(f"OPTIMIZATION_JSON: {OPTIMIZATION_JSON}")
    print(f"TEST_OUTPUT_DIR: {TEST_OUTPUT_DIR}")
    print(f"MATLAB_START_MODE: {MATLAB_START_MODE}")


def main() -> int:
    _print_paths()

    matlab_exe_is_on_system_path = False
    if str(MATLAB_EXE) == "matlab":
        matlab_exe_is_on_system_path = True

    if not matlab_exe_is_on_system_path:
        if not MATLAB_EXE.exists():
            print(f"MATLAB_EXE does not exist: {MATLAB_EXE}")
            return 1

    if not MATRAD_ROOT.exists():
        print(f"MATRAD_ROOT does not exist: {MATRAD_ROOT}")
        return 1

    if not MATLAB_SCRIPT_DIR.exists():
        print(f"MATLAB_SCRIPT_DIR does not exist: {MATLAB_SCRIPT_DIR}")
        return 1

    _ensure_optimization_json()
    TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    matlab_command = (
        build_matrad_startup_command(MATRAD_ROOT, MATLAB_SCRIPT_DIR)
        + "run_matrad_smoke_test_from_json("
        f"{_matlab_string(OPTIMIZATION_JSON)},"
        f"{_matlab_string(TEST_OUTPUT_DIR)});"
    )

    stdout_path = TEST_OUTPUT_DIR / "matlab_stdout.txt"
    stderr_path = TEST_OUTPUT_DIR / "matlab_stderr.txt"
    evaluation_path = TEST_OUTPUT_DIR / "plan_evaluation.json"
    if evaluation_path.exists():
        evaluation_path.unlink()

    return_code = _run_matlab(matlab_command, stdout_path, stderr_path, evaluation_path)
    print(f"Return code: {return_code}")

    print("STDOUT:")
    stdout_text = ""
    if stdout_path.exists():
        stdout_text = stdout_path.read_text(encoding="utf-8")
    print(stdout_text)

    print("STDERR:")
    stderr_text = ""
    if stderr_path.exists():
        stderr_text = stderr_path.read_text(encoding="utf-8")
    print(stderr_text)

    if not evaluation_path.exists():
        print(f"MATLAB completed but did not write: {evaluation_path}")
        raise SystemExit(1)

    with evaluation_path.open("r", encoding="utf-8") as file:
        evaluation = json.load(file)

    feedback = evaluation.get("feedback_for_llm", {})
    print(f"pass: {evaluation.get('pass')}")
    print(f"plan_score: {evaluation.get('plan_score')}")
    print(f"feedback_for_llm.recommended_direction: {feedback.get('recommended_direction')}")
    if MATLAB_START_MODE == "gui_keep_open":
        print("Python to MATLAB GUI smoke test passed.")
    else:
        print("Python to MATLAB smoke test passed.")
    return 0


def _run_matlab(
    matlab_command: str,
    stdout_path: Path,
    stderr_path: Path,
    evaluation_path: Path,
) -> int | None:
    mode = MATLAB_START_MODE.lower()
    if mode == "batch":
        command = [str(MATLAB_EXE), "-batch", matlab_command]
        print("MATLAB command:")
        print(matlab_command)
        print("Subprocess command:")
        print(command)
        completed = subprocess.run(command, capture_output=True, text=True)
        stdout_path.write_text(completed.stdout or "", encoding="utf-8")
        stderr_path.write_text(completed.stderr or "", encoding="utf-8")
        if completed.returncode != 0:
            print("Python to MATLAB smoke test failed during MATLAB execution.")
            raise SystemExit(1)
        return completed.returncode

    if mode == "gui_wait":
        gui_command = (
            "try; "
            f"{matlab_command} "
            "catch ME; disp(getReport(ME,'extended')); exit(1); end; exit(0);"
        )
        command = [str(MATLAB_EXE), "-desktop", "-r", gui_command]
        print("MATLAB GUI command:")
        print(gui_command)
        print("Subprocess command:")
        print(command)
        completed = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        stdout_path.write_text(completed.stdout or "", encoding="utf-8")
        stderr_path.write_text(completed.stderr or "", encoding="utf-8")
        if completed.returncode != 0:
            print("Python to MATLAB GUI smoke test failed during MATLAB execution.")
            raise SystemExit(1)
        return completed.returncode

    if mode == "gui_keep_open":
        gui_command = (
            "try; "
            f"{matlab_command} "
            "disp('AutoPlan MATLAB smoke test finished.'); "
            "catch ME; disp(getReport(ME,'extended')); end;"
        )
        command = [str(MATLAB_EXE), "-desktop", "-r", gui_command]
        print("MATLAB GUI command:")
        print(gui_command)
        print("Subprocess command:")
        print(command)
        with stdout_path.open("w", encoding="utf-8") as stdout_file, stderr_path.open(
            "w", encoding="utf-8"
        ) as stderr_file:
            process = subprocess.Popen(command, stdout=stdout_file, stderr=stderr_file, text=True)
            start = time.monotonic()
            while True:
                if evaluation_path.exists():
                    return process.poll()
                return_code = process.poll()
                if return_code is not None:
                    if return_code != 0:
                        print(f"MATLAB GUI exited with return code {return_code}.")
                        raise SystemExit(1)
                    return return_code
                if time.monotonic() - start > TIMEOUT_SECONDS:
                    print(f"Timed out waiting for {evaluation_path}. MATLAB GUI may still be open.")
                    raise SystemExit(1)
                time.sleep(5)

    raise ValueError("MATLAB_START_MODE must be batch, gui_wait, or gui_keep_open.")


if __name__ == "__main__":
    raise SystemExit(main())
