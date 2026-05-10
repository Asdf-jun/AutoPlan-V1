# Project Structure

`AutoPlan-V1` is organized around the research workflow:

```text
case inputs -> LLM prompt -> optimization_settings.json -> matRad/mock -> plan_evaluation.json -> feedback iteration
```

## Root Programs

- `run_autoplan_experiment.py`: beginner-friendly full closed-loop entrypoint.
- `run_propose_objectives.py`: LLM-only dry-run or API test for generating `optimization_settings.json`.
- `run_matrad_only.py`: matRad/mock-only test for producing `plan_evaluation.json`.

These scripts are the recommended starting point for single-case medical physics experiments.

## llm_matrad_autoplan/core

Core experiment configuration and workflow orchestration.

- `config.py`: group mode definitions.
- `workflow.py`: `run_initial_iteration`, `run_feedback_iteration`, and `run_closed_loop`.

## llm_matrad_autoplan/io

JSON and case loading utilities.

- `io_utils.py`: UTF-8 JSON read/write and directory helpers.
- `case_loader.py`: `case_inputs.json` loader.

## llm_matrad_autoplan/llm

LLM-facing code.

- `prompt_builder.py`: Chinese initial and feedback prompts.
- `client.py`: dry-run mock output and real OpenAI API call support.
- `output_validator.py`: validates structure names, objective types, weights, target dose, and safety checks.

## llm_matrad_autoplan/matrad

Python bridge to MATLAB/matRad.

- `bridge.py`: `MatRadBridge` with `mock`, `subprocess`, and reserved `engine` modes.
- `result_reader.py`: reads and validates `plan_evaluation.json`.

## llm_matrad_autoplan/evaluation

Plan evaluation helpers.

- `plan_evaluator.py`: builds constraint violations, computes plan score, and summarizes feedback for the LLM.

## llm_matrad_autoplan/iteration

Iteration bookkeeping helpers.

- `manager.py`: standard iteration directory naming.

## llm_matrad_autoplan/utils

General lightweight utilities.

- `logging_utils.py`: simple console section printing.

## matlab

MATLAB framework files for future real matRad integration:

- `run_matrad_optimization_from_json.m`
- `import_llm_optimization_json_to_cst.m`
- `evaluate_matrad_plan_to_json.m`

These are framework/TODO files and are not clinical-ready implementations.

## examples

`examples/case_001/input/` contains mock, non-patient inputs for dry-run and mock mode:

- `case_inputs.json`
- `prescription.json`
- `ct_info.json`
- `objective_library.json`
- `current_objectives.json`
- `ct_slice.png`

## tests

Tests are grouped by functionality:

- `tests/io`
- `tests/llm`
- `tests/matrad`
- `tests/evaluation`
- `tests/core`
- `tests/test_main_scripts.py`

Run all tests with:

```powershell
pytest tests/ -v
```

## Compatibility Layer

`rt_llm_planner` is now a compatibility layer for old imports. New code should prefer `llm_matrad_autoplan.*`.

Old imports such as:

```python
from rt_llm_planner.workflow import run_closed_loop
```

still work, but new code should use:

```python
from llm_matrad_autoplan.core.workflow import run_closed_loop
```

`legacy/` stores old flat wrapper files that were moved out of the root during
the reorganization. New code should not import from `legacy/`.
