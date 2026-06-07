"""Real AutoPlan-V1 experiment entrypoint.

Edit the USER CONFIGURATION AREA, then run:

    python run_autoplan_real.py

This script is for real ChatGPT + real MATLAB/matRad runs.
"""

from __future__ import annotations

import os
from pathlib import Path

from autoplan_core.run_autoplan_loop import run_real_autoplan_loop


# Resolve all project-local paths from this file location, not from the
# current working directory selected by PowerShell or PyCharm.
PROJECT_ROOT = Path(__file__).resolve().parent


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

PROJECT_NAME = "case_001_real_autoplan"

LLM_INPUT_DIR = PROJECT_ROOT / "LLM_Input"
LLM_OUTPUT_DIR = PROJECT_ROOT / "LLM_Output"
MATRAD_OUTPUT_DIR = PROJECT_ROOT / "matRad_Output"

PRESCRIPTION_JSON = LLM_INPUT_DIR / "prescription.json"
CT_INFO_JSON = LLM_INPUT_DIR / "ct_info.json"
OBJECTIVE_LIBRARY_JSON = LLM_INPUT_DIR / "objective_library.json"
# CURRENT_OBJECTIVES_JSON似乎没有用上
CURRENT_OBJECTIVES_JSON = LLM_INPUT_DIR / "current_objectives.json"
CT_SLICE_IMAGE = LLM_INPUT_DIR / "ct_slice.png"

CHATGPT_MODEL = "gpt-5.5"
MAX_ITERATIONS = 5

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")

MATLAB_SCRIPT_DIR = PROJECT_ROOT / "matlab"
MATLAB_CASE_DIR = PROJECT_ROOT / "matlab_case"
MATLAB_START_MODE = "gui_keep_open"
# MATLAB_TIMEOUT_SECONDS：MATLAB的总运行时间
MATLAB_TIMEOUT_SECONDS = 3600

# ============================================================


def _check_real_inputs() -> None:
    """Check files that a real run needs before starting the expensive loop."""

    # Step 1: Collect all files and folders needed by a real run.
    required_paths = [
        PRESCRIPTION_JSON,
        CT_INFO_JSON,
        OBJECTIVE_LIBRARY_JSON,
        CT_SLICE_IMAGE,
        MATRAD_ROOT,
        MATLAB_SCRIPT_DIR,
        MATLAB_CASE_DIR,
    ]
    if str(MATLAB_EXE) != "matlab":
        required_paths.append(MATLAB_EXE)

    # Step 2: Check each path explicitly. This makes missing paths easy to debug.
    missing: list[str] = []
    for path in required_paths:
        path_obj = Path(path)
        if not path_obj.exists():
            missing.append(str(path_obj))

    if missing:
        raise FileNotFoundError("Missing required real-run paths: " + ", ".join(missing))

    # Step 3: Confirm the API key exists without ever writing it to disk.
    if not os.environ.get("OPENAI_API_KEY"):
        raise ValueError(
            "OPENAI_API_KEY is not set. Please set it before running the real experiment."
        )


def run_real_experiment() -> dict:
    """Run the full real closed loop and return the final summary."""

    # Step 1: Fail early if required real-run inputs are missing.
    _check_real_inputs()

    # Step 2: Run the real LLM + real MATLAB/matRad closed loop.
    summary = run_real_autoplan_loop(
        project_name=PROJECT_NAME,
        llm_input_dir=LLM_INPUT_DIR,
        llm_output_dir=LLM_OUTPUT_DIR,
        matrad_output_dir=MATRAD_OUTPUT_DIR,
        model=CHATGPT_MODEL,
        max_iterations=MAX_ITERATIONS,
        matlab_exe=MATLAB_EXE,
        matrad_root=MATRAD_ROOT,
        matlab_case_dir=MATLAB_CASE_DIR,
        matlab_script_dir=MATLAB_SCRIPT_DIR,
        matlab_start_mode=MATLAB_START_MODE,
        matlab_timeout_seconds=MATLAB_TIMEOUT_SECONDS,
    )

    # Step 3: Print a compact summary for the user.
    print("AutoPlan real run finished.")
    print(f"Project: {summary.get('project_name')}")
    print(f"Stopped reason: {summary.get('stopped_reason')}")
    print(f"Total iterations: {summary.get('total_iterations')}")
    print(f"Final pass: {summary.get('final_pass')}")
    print(f"Final plan score: {summary.get('final_plan_score')}")
    print(f"Final summary: {MATRAD_OUTPUT_DIR / 'final_summary.json'}")
    return summary


if __name__ == "__main__":
    run_real_experiment()
