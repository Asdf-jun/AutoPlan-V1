# rt_llm_planner

`rt_llm_planner` is a lightweight Python package skeleton for research on LLM-assisted dose-state JSON generation in radiotherapy automated planning workflows.

This stage only includes:

- Basic UTF-8 JSON read/write helpers.
- Group mode configuration for A, B, C, D1, D2, and D3 research settings.
- Chinese LLM prompt builders for initial planning and failed-plan feedback.
- Dry-run LLM client output for local development without a real API call.
- Validation for LLM `optimization_settings` JSON, including structure names, objective types, weights, prescription dose floor, and safety checks.
- A placeholder argparse CLI with four subcommands:
  - `build-dose-state`
  - `build-prompt`
  - `validate-llm-output`
  - `summarize-history`
- Pytest coverage for the JSON utility functions.

## Safety Notice

This project is for scientific research and workflow prototyping only. It is not intended for direct clinical decision-making, treatment approval, or unsupervised patient care. Any outputs from this project must be reviewed under appropriate research governance and by qualified clinical professionals before any clinical interpretation.

## Quick Start

```powershell
python -m pip install -r requirements.txt
python -m pytest
```

Example CLI usage:

```powershell
python -m rt_llm_planner.cli build-dose-state --mode A --input-json inputs.json --output-json dose_state.json
```

At this skeleton stage, CLI commands only print parsed arguments.

## Python Usage

```python
from rt_llm_planner.llm_client import generate_optimization_settings
from rt_llm_planner.llm_output_validator import validate_llm_output
from rt_llm_planner.llm_prompt_builder import build_initial_planning_prompt

prompt = build_initial_planning_prompt(case_inputs)
llm_output = generate_optimization_settings(prompt, case_inputs, dry_run=True)
settings = validate_llm_output(llm_output, case_inputs)
```

For compatibility during early project migration, root-level modules such as `llm_prompt_builder.py`, `llm_client.py`, and `llm_output_validator.py` re-export the package implementations.
