"""Check the beginner-friendly AutoPlan-V1 project structure."""

from __future__ import annotations

import sys
from pathlib import Path


REQUIRED_PATHS = [
    "run_autoplan_real.py",
    "autoplan_core/read_json_files.py",
    "autoplan_core/build_llm_prompt.py",
    "autoplan_core/call_chatgpt.py",
    "autoplan_core/check_llm_output.py",
    "autoplan_core/call_matrad.py",
    "autoplan_core/read_matrad_output.py",
    "autoplan_core/evaluate_plan.py",
    "autoplan_core/progress_status.py",
    "autoplan_core/save_iteration_record.py",
    "autoplan_core/run_autoplan_loop.py",
    "run_autoplan_monitor_gui.py",
    "LLM_Input/prescription.json",
    "LLM_Input/ct_info.json",
    "LLM_Input/objective_library.json",
    "LLM_Input/ct_slice.png",
    "LLM_Output/.gitkeep",
    "matRad_Output/.gitkeep",
    "matlab_case/.gitkeep",
    "test/run_autoplan_test.py",
    "test/run_llm_only_test.py",
    "test/run_matrad_only_test.py",
    "test/run_matrad_example2_real.py",
    "test/run_matrad_example2_gui.py",
    "test/test_matlab_startup.py",
    "test/test_matrad_path.py",
    "test/test_python_call_matlab_smoke.py",
    "test/LLM_Input/prescription.json",
    "test/LLM_Input/ct_info.json",
    "test/LLM_Input/objective_library.json",
    "test/LLM_Input/ct_slice.png",
    "matlab/run_matrad_optimization_from_json.m",
    "matlab/run_matrad_smoke_test_from_json.m",
]


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    missing: list[str] = []
    for item in REQUIRED_PATHS:
        required_path = root / item
        if not required_path.exists():
            missing.append(item)

    if missing:
        print("Project structure check failed. Missing paths:")
        for item in missing:
            print(f"- {item}")
        return 1

    print("Project structure check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
