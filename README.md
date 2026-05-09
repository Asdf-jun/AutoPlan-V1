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

The project also provides the `llm_matrad_autoplan` package alias, so this works
from the repository root or an environment where the project is installed:

```powershell
python -m llm_matrad_autoplan.cli --help
```

The early skeleton commands still print parsed arguments where full workflow
logic has not been implemented yet.

The `call-llm` command can run either in dry-run mode or against the OpenAI API.

## OpenAI API Key

Set the API key in your shell environment. Do not write the key into source code,
tests, README examples, or committed config files.

PowerShell, current terminal only:

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

PowerShell, persistent user environment:

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "your_api_key_here", "User")
```

After setting a persistent variable, restart PyCharm or its terminal so the new
environment is visible to Python.

## Dry-Run LLM Test

Dry-run mode returns deterministic mock `optimization_settings` and does not call
the OpenAI API:

```powershell
python -m rt_llm_planner.cli call-llm `
  --dry-run `
  --prompt-path prompt.txt `
  --case-inputs-json case_inputs.json `
  --output-json llm_output.json
```

## Real OpenAI API Call

For a real call, omit `--dry-run`, choose a model, and provide a raw response
output path for debugging:

```powershell
python -m rt_llm_planner.cli call-llm `
  --prompt-path prompt.txt `
  --case-inputs-json case_inputs.json `
  --ct-info-json ct_info.json `
  --output-json llm_output.json `
  --raw-response-json raw_openai_response.json `
  --model gpt-4.1
```

The CT key slice image is read from `ct_info.json` when it contains:

```json
{
  "selected_slice": {
    "image_path": "path/to/ct_slice.png"
  }
}
```

If no usable image is found, or if the selected model rejects image input, the
client prints a warning and retries or proceeds with a text-only request.

## Python Usage

```python
from rt_llm_planner.llm_client import generate_optimization_settings
from rt_llm_planner.llm_output_validator import validate_llm_output
from rt_llm_planner.llm_prompt_builder import build_initial_planning_prompt

prompt = build_initial_planning_prompt(case_inputs)
llm_output = generate_optimization_settings(prompt, case_inputs, dry_run=True)
settings = validate_llm_output(llm_output, case_inputs)
```

Real API usage from Python:

```python
llm_output = generate_optimization_settings(
    prompt,
    case_inputs,
    dry_run=False,
    model="gpt-4.1",
    raw_response_path="raw_openai_response.json",
)
```

For compatibility during early project migration, root-level modules such as `llm_prompt_builder.py`, `llm_client.py`, and `llm_output_validator.py` re-export the package implementations.
