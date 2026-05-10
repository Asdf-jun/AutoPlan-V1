# Legacy Wrappers

This folder holds old flat compatibility files that used to live in the project
root or directly under `llm_matrad_autoplan/`.

New code should not import from this folder. Use the organized package paths:

```python
from llm_matrad_autoplan.core.workflow import run_closed_loop
from llm_matrad_autoplan.llm.client import generate_optimization_settings
```

The `rt_llm_planner/` package remains the supported compatibility layer for old
imports.
