"""Compatibility CLI entrypoint for the former rt_llm_planner package."""

from llm_matrad_autoplan.cli import build_parser, main

__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    raise SystemExit(main())
