# llm_matrad_autoplan

`llm_matrad_autoplan` is a research prototype for LLM-guided matRad auto-planning experiments. The recommended workflow is:

```text
case inputs -> prompt -> LLM/dry-run -> optimization_settings.json -> matRad/mock -> plan_evaluation.json -> feedback loop
```

This project is for scientific research and workflow prototyping only. It is not intended for direct clinical decision-making or unsupervised patient care.

## Recommended Structure

- `run_autoplan_experiment.py`: beginner-friendly full experiment entrypoint.
- `run_propose_objectives.py`: test LLM -> `optimization_settings.json`.
- `run_matrad_only.py`: test `optimization_settings.json` -> matRad/mock -> `plan_evaluation.json`.
- `llm_matrad_autoplan/`: primary package.
- `rt_llm_planner/`: backward-compatible legacy import layer.
- `examples/case_001/input/`: default mock example inputs.
- `outputs/`: experiment outputs, ignored by Git except `.gitkeep`.
- `docs/`: structure and quick-start documents.

## Quick Start

```powershell
python -m pip install -r requirements.txt
python tools/check_project_structure.py
pytest tests/ -v
```

Run the beginner-friendly scripts:

```powershell
python run_propose_objectives.py
python run_matrad_only.py
python run_autoplan_experiment.py
```

The default scripts use dry-run LLM and mock matRad, so they do not require a real OpenAI API key or MATLAB.

## CLI

The CLI is still available for batch and server-style workflows:

```powershell
python -m llm_matrad_autoplan.cli --help
python -m llm_matrad_autoplan.cli run-loop --help
```

## Python Imports

New code should use the `llm_matrad_autoplan` package:

```python
from llm_matrad_autoplan.core.workflow import run_closed_loop
from llm_matrad_autoplan.llm.prompt_builder import build_initial_planning_prompt
from llm_matrad_autoplan.llm.client import generate_optimization_settings
from llm_matrad_autoplan.llm.output_validator import validate_llm_output
from llm_matrad_autoplan.matrad.bridge import MatRadBridge
from llm_matrad_autoplan.evaluation.plan_evaluator import build_constraint_violations
from llm_matrad_autoplan.io.io_utils import load_json, save_json
```

Older `rt_llm_planner` imports still work as a compatibility layer, but are not recommended for new code.

## OpenAI API Key

Do not write API keys into code, README files, tests, or Git-tracked config files. Use an environment variable:

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

For persistent Windows user environment:

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "your_api_key_here", "User")
```

Restart PyCharm or the terminal after setting a persistent variable.

## More Docs

- [Project structure](docs/project_structure.md)
- [Chinese quick start](docs/quick_start_zh.md)
- [Workflow design](docs/workflow_design.md)
