"""Mock full-loop test program for AutoPlan-V1.

Run:

    python test/run_autoplan_test.py

This script uses mock LLM and mock matRad by default. It does not require an
OpenAI API key or MATLAB.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.run_autoplan_loop import run_test_autoplan_loop


# ============================================================
# TEST CONFIGURATION AREA
# ============================================================

PROJECT_NAME = "case_001_test_autoplan"

LLM_INPUT_DIR = PROJECT_ROOT / "test" / "LLM_Input"
LLM_OUTPUT_DIR = PROJECT_ROOT / "test" / "LLM_Output"
MATRAD_OUTPUT_DIR = PROJECT_ROOT / "test" / "matRad_Output"

USE_MOCK_LLM = True
USE_MOCK_MATRAD = True
MAX_ITERATIONS = 3

# ============================================================


def run_test_experiment() -> dict:
    """Run the complete mock AutoPlan loop."""

    # Step 1: Run the mock loop. This does not call OpenAI or MATLAB.
    summary = run_test_autoplan_loop(
        project_name=PROJECT_NAME,
        llm_input_dir=LLM_INPUT_DIR,
        llm_output_dir=LLM_OUTPUT_DIR,
        matrad_output_dir=MATRAD_OUTPUT_DIR,
        use_mock_llm=USE_MOCK_LLM,
        use_mock_matrad=USE_MOCK_MATRAD,
        max_iterations=MAX_ITERATIONS,
    )

    # Step 2: Print a compact result summary.
    print("AutoPlan mock test finished.")
    print(f"Project: {summary.get('project_name')}")
    print(f"Stopped reason: {summary.get('stopped_reason')}")
    print(f"Total iterations: {summary.get('total_iterations')}")
    print(f"Final pass: {summary.get('final_pass')}")
    print(f"Final plan score: {summary.get('final_plan_score')}")
    print(f"Final summary: {MATRAD_OUTPUT_DIR / 'final_summary.json'}")
    return summary


if __name__ == "__main__":
    run_test_experiment()
