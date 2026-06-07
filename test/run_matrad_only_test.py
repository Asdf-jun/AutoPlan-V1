"""Mock matRad-only test program.

Run:

    python test/run_matrad_only_test.py

This checks the path:

    optimization_settings.json -> mock matRad -> plan_evaluation.json
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_chatgpt import call_mock_chatgpt
from autoplan_core.check_llm_output import check_optimization_settings
from autoplan_core.read_json_files import load_llm_input_folder, save_json
from autoplan_core.run_autoplan_loop import run_matrad_only_test


# ============================================================
# TEST CONFIGURATION AREA
# ============================================================

LLM_INPUT_DIR = PROJECT_ROOT / "test" / "LLM_Input"
OPTIMIZATION_JSON = PROJECT_ROOT / "test" / "LLM_Output" / "optimization_settings.json"
OUTPUT_DIR = PROJECT_ROOT / "test" / "matRad_Output" / "matrad_only_test"

# ============================================================


def _ensure_test_optimization_json() -> Path:
    """Create a small mock optimization JSON when the test input is missing."""

    if OPTIMIZATION_JSON.exists():
        return OPTIMIZATION_JSON

    # Step 1: Load mock LLM inputs.
    llm_inputs = load_llm_input_folder(LLM_INPUT_DIR)

    # Step 2: Generate and validate mock optimization settings.
    payload = call_mock_chatgpt(llm_inputs, iteration=1)
    settings = check_optimization_settings(payload, llm_inputs)

    # Step 3: Save the optimization JSON for the matRad-only test.
    optimization_payload = {"optimization_settings": settings}
    return save_json(optimization_payload, OPTIMIZATION_JSON)


def run_matrad_test() -> Path:
    """Generate a mock plan_evaluation.json from optimization_settings.json."""

    # Step 1: Ensure there is an optimization_settings.json input file.
    optimization_json = _ensure_test_optimization_json()

    # Step 2: Run mock matRad and save plan_evaluation.json.
    evaluation_path = run_matrad_only_test(
        optimization_json=optimization_json,
        output_dir=OUTPUT_DIR,
    )

    # Step 3: Print the output path.
    print("matRad-only mock test finished.")
    print(f"Plan evaluation: {evaluation_path}")
    return evaluation_path


if __name__ == "__main__":
    run_matrad_test()
