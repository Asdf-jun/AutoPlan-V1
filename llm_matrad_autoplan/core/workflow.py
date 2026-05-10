"""Closed-loop orchestration for LLM-guided matRad auto-planning."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from ..io.io_utils import ensure_dir, load_json, save_json
from ..llm.client import generate_optimization_settings
from ..llm.output_validator import validate_llm_output
from ..llm.prompt_builder import build_feedback_prompt, build_initial_planning_prompt
from ..matrad.bridge import MatRadBridge
from ..matrad.result_reader import read_plan_evaluation


class MatRadRunner(Protocol):
    def run_optimization(
        self,
        case_dir: str | Path,
        optimization_json: str | Path,
        output_dir: str | Path,
        matlab_mode: str = "subprocess",
    ) -> Path:
        """Run matRad and return a plan_evaluation.json path."""


def _load_case_inputs(case_inputs: dict[str, Any] | str | Path) -> dict[str, Any]:
    if isinstance(case_inputs, dict):
        return case_inputs

    loaded = load_json(case_inputs)
    if not isinstance(loaded, dict):
        raise ValueError("case inputs JSON must contain a JSON object.")
    return loaded


def _iteration_dir(output_dir: str | Path, iteration: int) -> Path:
    return ensure_dir(Path(output_dir) / f"iteration_{iteration:03d}")


def _summary_payload(
    *,
    iteration: int,
    phase: str,
    prompt_path: Path,
    optimization_path: Path,
    evaluation_path: Path,
    optimization_settings: dict[str, Any],
    plan_evaluation: dict[str, Any],
) -> dict[str, Any]:
    return {
        "iteration": iteration,
        "phase": phase,
        "pass": plan_evaluation["pass"],
        "plan_score": plan_evaluation.get("plan_score"),
        "prompt_path": str(prompt_path),
        "optimization_settings_path": str(optimization_path),
        "plan_evaluation_path": str(evaluation_path),
        "optimization_settings": optimization_settings,
        "plan_evaluation": plan_evaluation,
    }


def _run_iteration(
    *,
    case_inputs: dict[str, Any],
    case_dir: str | Path,
    output_dir: str | Path,
    iteration: int,
    phase: str,
    prompt: str,
    dry_run_llm: bool,
    llm_model: str,
    matlab_mode: str,
    matrad_bridge: MatRadRunner | None,
    ct_info_path: str | Path | None,
) -> dict[str, Any]:
    iteration_path = _iteration_dir(output_dir, iteration)

    prompt_path = iteration_path / "prompt.txt"
    prompt_path.write_text(prompt, encoding="utf-8")

    raw_response_path = None if dry_run_llm else iteration_path / "raw_llm_response.json"
    llm_output = generate_optimization_settings(
        prompt,
        case_inputs,
        dry_run=dry_run_llm,
        model=llm_model,
        ct_info_path=ct_info_path,
        raw_response_path=raw_response_path,
    )
    optimization_settings = validate_llm_output(llm_output, case_inputs)

    optimization_path = iteration_path / "optimization_settings.json"
    save_json({"optimization_settings": optimization_settings}, optimization_path)

    bridge = matrad_bridge or MatRadBridge()
    evaluation_path = bridge.run_optimization(
        case_dir,
        optimization_path,
        iteration_path,
        matlab_mode=matlab_mode,
    )
    plan_evaluation = read_plan_evaluation(evaluation_path)

    summary = _summary_payload(
        iteration=iteration,
        phase=phase,
        prompt_path=prompt_path,
        optimization_path=optimization_path,
        evaluation_path=evaluation_path,
        optimization_settings=optimization_settings,
        plan_evaluation=plan_evaluation,
    )
    summary_path = iteration_path / "iteration_summary.json"
    save_json(summary, summary_path)
    summary["iteration_summary_path"] = str(summary_path)
    return summary


def run_initial_iteration(
    case_inputs: dict[str, Any] | str | Path,
    case_dir: str | Path,
    output_dir: str | Path,
    *,
    dry_run_llm: bool = True,
    llm_model: str = "gpt-4.1",
    matlab_mode: str = "mock",
    matrad_bridge: MatRadRunner | None = None,
    ct_info_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run iteration 1: case inputs -> initial prompt -> LLM -> matRad."""

    loaded_case_inputs = _load_case_inputs(case_inputs)
    prompt = build_initial_planning_prompt(loaded_case_inputs)
    return _run_iteration(
        case_inputs=loaded_case_inputs,
        case_dir=case_dir,
        output_dir=output_dir,
        iteration=1,
        phase="initial",
        prompt=prompt,
        dry_run_llm=dry_run_llm,
        llm_model=llm_model,
        matlab_mode=matlab_mode,
        matrad_bridge=matrad_bridge,
        ct_info_path=ct_info_path,
    )


def run_feedback_iteration(
    case_inputs: dict[str, Any] | str | Path,
    case_dir: str | Path,
    output_dir: str | Path,
    *,
    iteration: int,
    last_optimization: dict[str, Any],
    plan_evaluation: dict[str, Any],
    iteration_history: list[dict[str, Any]],
    dry_run_llm: bool = True,
    llm_model: str = "gpt-4.1",
    matlab_mode: str = "mock",
    matrad_bridge: MatRadRunner | None = None,
    ct_info_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run a feedback iteration after a failed plan evaluation."""

    loaded_case_inputs = _load_case_inputs(case_inputs)
    prompt = build_feedback_prompt(
        loaded_case_inputs,
        last_optimization,
        plan_evaluation,
        iteration_history,
    )
    return _run_iteration(
        case_inputs=loaded_case_inputs,
        case_dir=case_dir,
        output_dir=output_dir,
        iteration=iteration,
        phase="feedback",
        prompt=prompt,
        dry_run_llm=dry_run_llm,
        llm_model=llm_model,
        matlab_mode=matlab_mode,
        matrad_bridge=matrad_bridge,
        ct_info_path=ct_info_path,
    )


def run_closed_loop(
    case_inputs: dict[str, Any] | str | Path,
    case_dir: str | Path,
    output_dir: str | Path,
    *,
    max_iterations: int = 3,
    dry_run_llm: bool = True,
    llm_model: str = "gpt-4.1",
    matlab_mode: str = "mock",
    matrad_bridge: MatRadRunner | None = None,
    ct_info_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run the full closed loop until pass=true or max_iterations is reached."""

    if max_iterations < 1:
        raise ValueError("max_iterations must be >= 1.")

    loaded_case_inputs = _load_case_inputs(case_inputs)
    ensure_dir(output_dir)

    history: list[dict[str, Any]] = []
    first_summary = run_initial_iteration(
        loaded_case_inputs,
        case_dir,
        output_dir,
        dry_run_llm=dry_run_llm,
        llm_model=llm_model,
        matlab_mode=matlab_mode,
        matrad_bridge=matrad_bridge,
        ct_info_path=ct_info_path,
    )
    history.append(first_summary)

    while not history[-1]["pass"] and len(history) < max_iterations:
        last = history[-1]
        next_iteration = len(history) + 1
        feedback_summary = run_feedback_iteration(
            loaded_case_inputs,
            case_dir,
            output_dir,
            iteration=next_iteration,
            last_optimization=last["optimization_settings"],
            plan_evaluation=last["plan_evaluation"],
            iteration_history=history,
            dry_run_llm=dry_run_llm,
            llm_model=llm_model,
            matlab_mode=matlab_mode,
            matrad_bridge=matrad_bridge,
            ct_info_path=ct_info_path,
        )
        history.append(feedback_summary)

    workflow_summary = {
        "stopped_reason": "pass" if history[-1]["pass"] else "max_iterations",
        "pass": history[-1]["pass"],
        "max_iterations": max_iterations,
        "iterations_run": len(history),
        "history": history,
    }
    save_json(workflow_summary, Path(output_dir) / "workflow_summary.json")
    return workflow_summary
