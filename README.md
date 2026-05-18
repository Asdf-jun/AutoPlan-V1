# AutoPlan-V1

AutoPlan-V1 is a research prototype for LLM-guided radiotherapy auto-planning.

Concept:

- The LLM acts as a planning guide.
- matRad acts as the optimization and evaluation engine.
- Python controls the multi-iteration loop.

```text
LLM_Input -> ChatGPT -> LLM_Output -> matRad -> matRad_Output -> feedback -> ChatGPT
```

This project is for research only. It is not intended for direct clinical decision-making.

## Recommended Entry Points

Real run:

```powershell
python run_autoplan_real.py
```

Mock full-loop test:

```powershell
python test/run_autoplan_test.py
```

Mock LLM-only test:

```powershell
python test/run_llm_only_test.py
```

Mock matRad-only test:

```powershell
python test/run_matrad_only_test.py
```

## Folders

- `LLM_Input/`: prescription, CT information, objective library, current objectives, and CT slice image.
- `LLM_Output/`: LLM prompts, raw responses, and `optimization_settings.json`; also the matRad input.
- `matRad_Output/`: matRad `plan_evaluation.json` files and final summaries; also the next LLM feedback input.
- `test/`: mock programs, mock data, and pytest tests.
- `autoplan_core/`: beginner-friendly core Python functions.
- `matlab/`: MATLAB interface skeleton for matRad.

## Real Run Configuration

Edit the `USER CONFIGURATION AREA` in `run_autoplan_real.py`, then run:

```powershell
python run_autoplan_real.py
```

Real runs require `OPENAI_API_KEY` and a working MATLAB/matRad environment.

## Tests

```powershell
pytest test/pytest_tests -v
python test/check_project_structure.py
```

