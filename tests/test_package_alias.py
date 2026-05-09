from __future__ import annotations

from llm_matrad_autoplan.cli import build_parser
from llm_matrad_autoplan.workflow import run_closed_loop


def test_llm_matrad_autoplan_package_alias_imports_cli() -> None:
    parser = build_parser()

    assert parser.prog == "llm-matrad-autoplan"


def test_llm_matrad_autoplan_package_alias_imports_workflow() -> None:
    assert callable(run_closed_loop)
