"""Command-line interface for llm_matrad_autoplan."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .core.config import GROUP_MODES
from .core.workflow import run_closed_loop
from .evaluation.plan_evaluator import compute_plan_score, summarize_feedback_for_llm
from .io.io_utils import load_json, save_json
from .llm.client import generate_optimization_settings
from .llm.output_validator import validate_llm_output
from .llm.prompt_builder import build_feedback_prompt, build_initial_planning_prompt
from .matrad.bridge import MatRadBridge
from .matrad.result_reader import read_plan_evaluation


def _print_args(args: argparse.Namespace) -> None:
    payload = vars(args).copy()
    payload.pop("handler", None)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def _call_llm(args: argparse.Namespace) -> None:
    if not args.dry_run and args.raw_response_json is None:
        raise ValueError("--raw-response-json is required for real OpenAI API calls.")

    prompt = args.prompt_path.read_text(encoding="utf-8")
    case_inputs = load_json(args.case_inputs_json)
    output = generate_optimization_settings(
        prompt,
        case_inputs,
        dry_run=args.dry_run,
        model=args.model,
        ct_info_path=args.ct_info_json,
        raw_response_path=args.raw_response_json,
    )
    save_json(output, args.output_json)
    print(json.dumps(output, ensure_ascii=False, indent=2, default=str))


def _propose_objectives(args: argparse.Namespace) -> None:
    if not args.dry_run and args.raw_response_json is None:
        raise ValueError("--raw-response-json is required for real OpenAI API calls.")

    case_inputs = load_json(args.case_inputs_json)
    if not isinstance(case_inputs, dict):
        raise ValueError("--case-inputs-json must contain a JSON object.")

    if args.feedback_evaluation_json:
        plan_evaluation = load_json(args.feedback_evaluation_json)
        last_optimization = (
            load_json(args.last_optimization_json)
            if args.last_optimization_json
            else {}
        )
        history = load_json(args.history_json) if args.history_json else []
        prompt = build_feedback_prompt(
            case_inputs,
            last_optimization,
            plan_evaluation,
            history,
        )
    else:
        prompt = build_initial_planning_prompt(case_inputs)

    if args.prompt_output:
        args.prompt_output.write_text(prompt, encoding="utf-8")

    llm_output = generate_optimization_settings(
        prompt,
        case_inputs,
        dry_run=args.dry_run,
        model=args.model,
        ct_info_path=args.ct_info_json,
        raw_response_path=args.raw_response_json,
    )
    optimization_settings = validate_llm_output(llm_output, case_inputs)
    payload = {"optimization_settings": optimization_settings}
    save_json(payload, args.output_json)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def _run_matrad(args: argparse.Namespace) -> None:
    bridge = MatRadBridge(
        matlab_executable=args.matlab_executable,
        matlab_dir=args.matlab_dir,
    )
    evaluation_path = bridge.run_optimization(
        args.case_dir,
        args.optimization_json,
        args.output_dir,
        matlab_mode=args.matlab_mode,
    )
    evaluation = read_plan_evaluation(evaluation_path)
    print(json.dumps(evaluation, ensure_ascii=False, indent=2, default=str))


def _summarize_evaluation(args: argparse.Namespace) -> None:
    evaluation = read_plan_evaluation(args.evaluation_json)
    enriched = dict(evaluation)
    enriched["plan_score"] = compute_plan_score(enriched)
    enriched["feedback_for_llm"] = summarize_feedback_for_llm(enriched)
    if args.output_json:
        save_json(enriched, args.output_json)
    print(json.dumps(enriched, ensure_ascii=False, indent=2, default=str))


def _run_loop(args: argparse.Namespace) -> None:
    summary = run_closed_loop(
        args.case_inputs_json,
        args.case_dir,
        args.output_dir,
        max_iterations=args.max_iterations,
        dry_run_llm=args.dry_run_llm,
        llm_model=args.model,
        matlab_mode=args.matlab_mode,
        ct_info_path=args.ct_info_json,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-matrad-autoplan",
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

    call_llm = subparsers.add_parser(
        "call-llm",
        help="Generate optimization_settings with dry-run or the OpenAI API.",
    )
    call_llm.add_argument("--prompt-path", type=Path, required=True)
    call_llm.add_argument("--case-inputs-json", type=Path, required=True)
    call_llm.add_argument("--output-json", type=Path, required=True)
    call_llm.add_argument("--raw-response-json", type=Path)
    call_llm.add_argument("--ct-info-json", type=Path)
    call_llm.add_argument("--model", default="gpt-4.1")
    call_llm.add_argument(
        "--dry-run",
        action="store_true",
        help="Return deterministic mock optimization_settings without calling OpenAI.",
    )
    call_llm.set_defaults(handler=_call_llm)

    propose_objectives = subparsers.add_parser(
        "propose-objectives",
        help="Build a prompt and generate validated optimization_settings.",
    )
    propose_objectives.add_argument("--case-inputs-json", type=Path, required=True)
    propose_objectives.add_argument("--output-json", type=Path, required=True)
    propose_objectives.add_argument("--prompt-output", type=Path)
    propose_objectives.add_argument("--feedback-evaluation-json", type=Path)
    propose_objectives.add_argument("--last-optimization-json", type=Path)
    propose_objectives.add_argument("--history-json", type=Path)
    propose_objectives.add_argument("--ct-info-json", type=Path)
    propose_objectives.add_argument("--raw-response-json", type=Path)
    propose_objectives.add_argument("--model", default="gpt-4.1")
    propose_objectives.add_argument(
        "--dry-run",
        action="store_true",
        help="Return deterministic mock optimization_settings without calling OpenAI.",
    )
    propose_objectives.set_defaults(handler=_propose_objectives)

    run_matrad = subparsers.add_parser(
        "run-matrad",
        help="Run matRad optimization using mock, subprocess, or engine mode.",
    )
    run_matrad.add_argument("--case-dir", type=Path, required=True)
    run_matrad.add_argument("--optimization-json", type=Path, required=True)
    run_matrad.add_argument("--output-dir", type=Path, required=True)
    run_matrad.add_argument(
        "--matlab-mode",
        choices=("mock", "subprocess", "engine"),
        default="mock",
    )
    run_matrad.add_argument("--matlab-executable", default="matlab")
    run_matrad.add_argument("--matlab-dir", type=Path)
    run_matrad.set_defaults(handler=_run_matrad)

    summarize_evaluation = subparsers.add_parser(
        "summarize-evaluation",
        help="Compute plan score and LLM feedback from a plan evaluation.",
    )
    summarize_evaluation.add_argument("--evaluation-json", type=Path, required=True)
    summarize_evaluation.add_argument("--output-json", type=Path)
    summarize_evaluation.set_defaults(handler=_summarize_evaluation)

    run_loop = subparsers.add_parser(
        "run-loop",
        help="Run the full LLM -> matRad -> evaluation closed loop.",
    )
    run_loop.add_argument("--case-inputs-json", type=Path, required=True)
    run_loop.add_argument("--case-dir", type=Path, required=True)
    run_loop.add_argument("--output-dir", type=Path, required=True)
    run_loop.add_argument("--max-iterations", type=int, default=3)
    run_loop.add_argument("--ct-info-json", type=Path)
    run_loop.add_argument("--model", default="gpt-4.1")
    run_loop.add_argument(
        "--matlab-mode",
        choices=("mock", "subprocess", "engine"),
        default="mock",
    )
    run_loop.add_argument(
        "--dry-run-llm",
        action="store_true",
        default=True,
        help="Use deterministic mock LLM output. This is the default.",
    )
    run_loop.add_argument(
        "--real-llm",
        action="store_false",
        dest="dry_run_llm",
        help="Call the real OpenAI API instead of dry-run LLM output.",
    )
    run_loop.set_defaults(handler=_run_loop)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.handler(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
