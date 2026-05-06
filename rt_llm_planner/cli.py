"""Command-line interface skeleton for rt_llm_planner."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .config import GROUP_MODES


def _print_args(args: argparse.Namespace) -> None:
    payload = vars(args).copy()
    payload.pop("handler", None)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rt-llm-planner",
        description="Research CLI for LLM dose-state JSON generation.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_dose_state = subparsers.add_parser(
        "build-dose-state",
        help="Build a dose-state JSON object from research inputs.",
    )
    build_dose_state.add_argument("--mode", choices=GROUP_MODES.keys(), required=True)
    build_dose_state.add_argument("--input-json", type=Path, required=True)
    build_dose_state.add_argument("--output-json", type=Path)
    build_dose_state.set_defaults(handler=_print_args)

    build_prompt = subparsers.add_parser(
        "build-prompt",
        help="Build an LLM prompt from a dose-state JSON file.",
    )
    build_prompt.add_argument("--mode", choices=GROUP_MODES.keys(), required=True)
    build_prompt.add_argument("--dose-state-json", type=Path, required=True)
    build_prompt.add_argument("--output-path", type=Path)
    build_prompt.set_defaults(handler=_print_args)

    validate_llm_output = subparsers.add_parser(
        "validate-llm-output",
        help="Validate a candidate LLM JSON output.",
    )
    validate_llm_output.add_argument("--input-json", type=Path, required=True)
    validate_llm_output.add_argument("--schema-json", type=Path)
    validate_llm_output.set_defaults(handler=_print_args)

    summarize_history = subparsers.add_parser(
        "summarize-history",
        help="Summarize optimization and LLM interaction history.",
    )
    summarize_history.add_argument("--history-json", type=Path, required=True)
    summarize_history.add_argument("--output-json", type=Path)
    summarize_history.set_defaults(handler=_print_args)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.handler(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
