from __future__ import annotations

from llm_matrad_autoplan.cli import build_parser
from llm_matrad_autoplan.core.workflow import run_closed_loop


def test_llm_matrad_autoplan_package_alias_imports_cli() -> None:
    parser = build_parser()

    assert parser.prog == "llm-matrad-autoplan"


def test_llm_matrad_autoplan_package_alias_imports_workflow() -> None:
    assert callable(run_closed_loop)


def test_rt_llm_planner_compatibility_import_still_works() -> None:
    from rt_llm_planner.workflow import run_closed_loop as legacy_run_closed_loop

    assert legacy_run_closed_loop is run_closed_loop
