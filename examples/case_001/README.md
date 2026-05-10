# Example Case 001

This folder contains a minimal mock input case for dry-run LLM and mock matRad
testing. It is not patient data and is not suitable for clinical use.

Input files live in `input/`:

- `case_inputs.json`: combined input used by the Python workflow.
- `prescription.json`: mock prescription and constraints.
- `ct_info.json`: mock CT metadata and selected slice path.
- `objective_library.json`: allowed objective types.
- `current_objectives.json`: a small example optimization settings file.
- `ct_slice.png`: placeholder key-slice image for API wiring tests.

From the project root, try:

```powershell
python run_propose_objectives.py
python run_matrad_only.py
python run_autoplan_experiment.py
```
