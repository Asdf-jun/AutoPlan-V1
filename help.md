# AutoPlan-V1 Help

This document summarizes the reorganized project. For more detail, see:

- `docs/project_structure.md`
- `docs/quick_start_zh.md`
- `docs/workflow_design.md`

## Root Entry Programs

Only three user-facing Python programs are kept in the project root.

### run_autoplan_experiment.py

Full closed-loop experiment entrypoint. Edit the `USER CONFIGURATION AREA`, then run:

```powershell
python run_autoplan_experiment.py
```

It runs:

```text
case_inputs.json -> prompt -> LLM/dry-run -> optimization_settings.json -> matRad/mock -> plan_evaluation.json -> feedback loop
```

### run_propose_objectives.py

LLM-only test:

```powershell
python run_propose_objectives.py
```

Output:

- `outputs/propose_test/prompt.txt`
- `outputs/propose_test/optimization_settings.json`

### run_matrad_only.py

matRad/mock-only test:

```powershell
python run_matrad_only.py
```

Output:

- `outputs/matrad_test/plan_evaluation.json`

## Main Package: llm_matrad_autoplan

New code should import from this package.

### core/

- `config.py`: group mode definitions.
- `workflow.py`: closed-loop orchestration.

### io/

- `io_utils.py`: UTF-8 JSON and directory helpers.
- `case_loader.py`: case input loader.

### llm/

- `prompt_builder.py`: Chinese prompt builders.
- `client.py`: dry-run and OpenAI API client.
- `output_validator.py`: validates LLM optimization settings.

### matrad/

- `bridge.py`: mock/subprocess/engine matRad bridge.
- `result_reader.py`: reads and validates `plan_evaluation.json`.

### evaluation/

- `plan_evaluator.py`: constraint violations, plan score, and feedback summaries.

### iteration/

- `manager.py`: iteration folder naming helpers.

### utils/

- `logging_utils.py`: lightweight console helpers.

## Compatibility Package: rt_llm_planner

`rt_llm_planner` is kept only for older code. It forwards imports to `llm_matrad_autoplan`.

Old:

```python
from rt_llm_planner.workflow import run_closed_loop
```

New:

```python
from llm_matrad_autoplan.core.workflow import run_closed_loop
```

## MATLAB

`matlab/` contains framework files for future real matRad integration:

- `run_matrad_optimization_from_json.m`
- `import_llm_optimization_json_to_cst.m`
- `evaluate_matrad_plan_to_json.m`

## Examples

`examples/case_001/input/` contains mock files:

- `case_inputs.json`
- `prescription.json`
- `ct_info.json`
- `objective_library.json`
- `current_objectives.json`
- `ct_slice.png`

These files are not real patient data.

## Tests

Tests are grouped by function:

- `tests/io/`
- `tests/llm/`
- `tests/matrad/`
- `tests/evaluation/`
- `tests/core/`
- `tests/test_main_scripts.py`

Run:

```powershell
pytest tests/ -v
```

## Structure Check

Run:

```powershell
python tools/check_project_structure.py
```

Success output:

```text
Project structure check passed.
```
