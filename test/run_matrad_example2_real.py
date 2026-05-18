"""Local diagnostic: run matRad example2 photons through the Python bridge.

Run locally with:

    E:\anaconda\python.exe -u test/run_matrad_example2_real.py

This script starts MATLAB and runs the batch-safe example2 bridge. It is not
part of pytest and does not call OpenAI.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_matrad import call_real_matrad
from autoplan_core.read_json_files import save_json


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_SCRIPT_DIR = Path("matlab")
MATLAB_CASE_DIR = Path("matlab_case")
OPTIMIZATION_JSON = Path("test/LLM_Output/example2_real/optimization_settings.json")
OUTPUT_DIR = Path("test/matRad_Output/example2_real")

# ============================================================


def _ensure_optimization_json() -> Path:
    """Create a small provenance JSON accepted by the MATLAB bridge."""

    if OPTIMIZATION_JSON.exists():
        return OPTIMIZATION_JSON

    payload = {
        "optimization_settings": {
            "schema_version": "1.0",
            "case_id": "matrad_example2_real",
            "decision_summary": (
                "Diagnostic JSON for running matRad example2 through Python. "
                "TG119 built-in cst objectives are used by the MATLAB bridge."
            ),
            "objectives": [],
            "safety_checks": {
                "research_use_only": True,
                "example2_builtin_objectives_used": True,
            },
        }
    }
    return save_json(payload, OPTIMIZATION_JSON)


def main() -> int:
    print("Running matRad example2 real diagnostic.")
    print(f"MATLAB_EXE: {MATLAB_EXE}")
    print(f"MATRAD_ROOT: {MATRAD_ROOT}")
    print(f"MATLAB_SCRIPT_DIR: {MATLAB_SCRIPT_DIR}")
    print(f"MATLAB_CASE_DIR: {MATLAB_CASE_DIR}")
    print(f"OPTIMIZATION_JSON: {OPTIMIZATION_JSON}")
    print(f"OUTPUT_DIR: {OUTPUT_DIR}")

    optimization_json = _ensure_optimization_json()
    evaluation_path = call_real_matrad(
        optimization_json=optimization_json,
        output_dir=OUTPUT_DIR,
        matlab_exe=MATLAB_EXE,
        matrad_root=MATRAD_ROOT,
        matlab_script_dir=MATLAB_SCRIPT_DIR,
        matlab_case_dir=MATLAB_CASE_DIR,
    )

    with evaluation_path.open("r", encoding="utf-8") as file:
        evaluation = json.load(file)

    print(f"plan_evaluation.json: {evaluation_path}")
    print(f"pass: {evaluation.get('pass')}")
    print(f"plan_score: {evaluation.get('plan_score')}")
    print("matRad example2 real diagnostic finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
