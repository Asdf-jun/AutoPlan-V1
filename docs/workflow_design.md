# Workflow Design

The current workflow keeps algorithmic logic in reusable modules and leaves root scripts as thin experiment entrypoints.

## Closed Loop

1. Load `case_inputs.json`.
2. Build an initial Chinese LLM prompt.
3. Generate `optimization_settings` with dry-run or OpenAI API.
4. Validate LLM output.
5. Run matRad through `MatRadBridge`.
6. Read `plan_evaluation.json`.
7. Save iteration outputs.
8. Stop if `pass=true`; otherwise build a feedback prompt and continue.
9. Stop at `max_iterations`.

## Iteration Outputs

Each iteration directory contains:

- `prompt.txt`
- `optimization_settings.json`
- `plan_evaluation.json`
- `iteration_summary.json`

The experiment output directory also contains:

- `workflow_summary.json`
- `final_summary.json` when using `run_autoplan_experiment.py`
- `experiment_config.json` when enabled

## Safety

This project is for research and prototyping only. It must not be used for direct clinical decision-making.
