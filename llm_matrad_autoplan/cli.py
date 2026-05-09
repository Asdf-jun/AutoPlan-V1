"""CLI compatibility entrypoint for ``python -m llm_matrad_autoplan.cli``."""

from rt_llm_planner.cli import build_parser, main

__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    raise SystemExit(main())
