"""Mock LLM-only test program.

Run:

    python test/run_llm_only_test.py

This checks the path:

    LLM_Input -> prompt -> mock LLM -> optimization_settings.json
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.run_autoplan_loop import run_llm_only_test


# ============================================================
# TEST CONFIGURATION AREA
# ============================================================

LLM_INPUT_DIR = PROJECT_ROOT / "test" / "LLM_Input"
OUTPUT_DIR = PROJECT_ROOT / "test" / "LLM_Output" / "llm_only_test"

# ============================================================


def run_llm_test() -> dict:
    """Generate prompt and mock optimization settings."""

    # Step 1: Generate a prompt and mock optimization_settings.json.
    outputs = run_llm_only_test(
        llm_input_dir=LLM_INPUT_DIR,
        output_dir=OUTPUT_DIR,
    )

    # Step 2: Print the generated file paths.
    print("LLM-only mock test finished.")
    print(f"Prompt: {outputs['prompt_path']}")
    print(f"Optimization settings: {outputs['optimization_settings_path']}")
    return outputs


if __name__ == "__main__":
    run_llm_test()
