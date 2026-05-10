"""Check that the expected AutoPlan-V1 project structure exists."""

from __future__ import annotations

import sys
from pathlib import Path


REQUIRED_PATHS = [
    "run_autoplan_experiment.py",
    "run_propose_objectives.py",
    "run_matrad_only.py",
    "llm_matrad_autoplan/core/workflow.py",
    "llm_matrad_autoplan/io/io_utils.py",
    "llm_matrad_autoplan/llm/client.py",
    "llm_matrad_autoplan/llm/prompt_builder.py",
    "llm_matrad_autoplan/llm/output_validator.py",
    "llm_matrad_autoplan/matrad/bridge.py",
    "llm_matrad_autoplan/evaluation/plan_evaluator.py",
    "llm_matrad_autoplan/iteration/manager.py",
    "examples/case_001/input/case_inputs.json",
    "matlab/run_matrad_optimization_from_json.m",
    "docs/project_structure.md",
]


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    missing = [path for path in REQUIRED_PATHS if not (root / path).exists()]

    if missing:
        print("Project structure check failed. Missing paths:")
        for path in missing:
            print(f"- {path}")
        return 1

    print("Project structure check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
