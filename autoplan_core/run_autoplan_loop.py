"""High-level AutoPlan-V1 loops used by the real and test programs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .build_llm_prompt import build_feedback_prompt, build_first_prompt
from .call_chatgpt import call_mock_chatgpt, call_real_chatgpt
from .call_matrad import call_mock_matrad, call_real_matrad
from .check_llm_output import check_optimization_settings
from .read_json_files import ensure_folder, load_llm_input_folder, save_json, save_text
from .read_matrad_output import read_plan_evaluation
from .progress_status import append_event_log, write_status
from .save_iteration_record import (
    create_iteration_folder,
    save_final_summary,
    save_iteration_summary,
)


def _save_llm_outputs(
    *,
    llm_iteration_dir: Path,
    prompt: str,
    raw_response: str,
    settings: dict[str, Any],
) -> tuple[Path, Path, Path]:
    prompt_path = save_text(prompt, llm_iteration_dir / "prompt_to_llm.txt")
    raw_path = save_text(raw_response, llm_iteration_dir / "raw_llm_response.txt")
    optimization_path = save_json(
        {"optimization_settings": settings},
        llm_iteration_dir / "optimization_settings.json",
    )
    return prompt_path, raw_path, optimization_path


def _build_final_summary(
    *,
    project_name: str,
    max_iterations: int,
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    final = history[-1]
    final_evaluation = final["plan_evaluation"]
    return {
        "project_name": project_name,
        "stopped_reason": "pass" if final_evaluation.get("pass") else "max_iterations",
        "total_iterations": len(history),
        "max_iterations": max_iterations,
        "final_pass": final_evaluation.get("pass"),
        "final_plan_score": final_evaluation.get("plan_score"),
        "history": history,
    }


def _run_loop(
    *,
    project_name: str,
    llm_input_dir: str | Path,
    llm_output_dir: str | Path,
    matrad_output_dir: str | Path,
    max_iterations: int,
    use_mock_llm: bool,
    use_mock_matrad: bool,
    model: str,
    matlab_exe: str | Path | None,
    matrad_root: str | Path | None,
    matlab_case_dir: str | Path | None,
    matlab_script_dir: str | Path | None,
    matlab_start_mode: str = "batch",
    matlab_timeout_seconds: int = 3600,
    status_file: str | Path | None = None,
    event_log_file: str | Path | None = None,
) -> dict[str, Any]:
    if max_iterations < 1:
        raise ValueError("max_iterations must be >= 1.")

    ensure_folder(llm_output_dir)
    ensure_folder(matrad_output_dir)
    _record_progress(
        status_file,
        event_log_file,
        "start",
        f"AutoPlan project {project_name} started.",
    )

    try:
        _record_progress(
            status_file,
            event_log_file,
            "load_input",
            f"Loading LLM input folder: {llm_input_dir}",
        )
        llm_inputs = load_llm_input_folder(llm_input_dir)

        history: list[dict[str, Any]] = []
        previous_optimization: dict[str, Any] | None = None
        previous_evaluation: dict[str, Any] | None = None

        for iteration in range(1, max_iterations + 1):
            _record_progress(
                status_file,
                event_log_file,
                "start",
                f"Starting iteration {iteration}.",
                iteration=iteration,
            )
            llm_iteration_dir = create_iteration_folder(llm_output_dir, iteration)
            matrad_iteration_dir = create_iteration_folder(matrad_output_dir, iteration)

            _record_progress(
                status_file,
                event_log_file,
                "build_prompt",
                "Building initial prompt." if iteration == 1 else "Building feedback prompt.",
                iteration=iteration,
            )
            if iteration == 1:
                prompt = build_first_prompt(llm_inputs)
            else:
                if previous_optimization is None or previous_evaluation is None:
                    raise RuntimeError("Feedback iteration requires previous optimization and evaluation.")
                prompt = build_feedback_prompt(
                    llm_inputs,
                    previous_optimization,
                    previous_evaluation,
                    history,
                )

            raw_response_path = llm_iteration_dir / "raw_llm_response.txt"
            _record_progress(
                status_file,
                event_log_file,
                "call_llm",
                "Calling LLM.",
                iteration=iteration,
                current_file=str(raw_response_path),
            )
            if use_mock_llm:
                llm_payload = call_mock_chatgpt(llm_inputs, iteration=iteration)
                raw_response = save_json(llm_payload, raw_response_path).read_text(encoding="utf-8")
            else:
                llm_payload = call_real_chatgpt(
                    prompt=prompt,
                    image_path=llm_inputs.get("ct_slice_path"),
                    model=model,
                    output_raw_path=raw_response_path,
                )
                raw_response = raw_response_path.read_text(encoding="utf-8")

            _record_progress(
                status_file,
                event_log_file,
                "validate_llm_output",
                "Validating LLM optimization settings.",
                iteration=iteration,
            )
            settings = check_optimization_settings(llm_payload, llm_inputs)
            prompt_path, raw_path, optimization_json = _save_llm_outputs(
                llm_iteration_dir=llm_iteration_dir,
                prompt=prompt,
                raw_response=raw_response,
                settings=settings,
            )
            _record_progress(
                status_file,
                event_log_file,
                "save_llm_output",
                "Saved prompt, raw LLM response, and optimization settings.",
                iteration=iteration,
                current_file=str(optimization_json),
            )

            _record_progress(
                status_file,
                event_log_file,
                "call_matrad",
                f"Starting matRad with MATLAB mode: {matlab_start_mode}.",
                iteration=iteration,
            )
            if use_mock_matrad:
                evaluation_json = call_mock_matrad(
                    optimization_json=optimization_json,
                    output_dir=matrad_iteration_dir,
                    iteration=iteration,
                )
            else:
                if (
                    matlab_exe is None
                    or matrad_root is None
                    or matlab_case_dir is None
                    or matlab_script_dir is None
                ):
                    raise ValueError(
                        "matlab_exe, matrad_root, matlab_case_dir, and matlab_script_dir "
                        "are required for real matRad."
                    )
                evaluation_json = call_real_matrad(
                    optimization_json=optimization_json,
                    output_dir=matrad_iteration_dir,
                    matlab_exe=matlab_exe,
                    matrad_root=matrad_root,
                    matlab_script_dir=matlab_script_dir,
                    matlab_case_dir=matlab_case_dir,
                    matlab_start_mode=matlab_start_mode,
                    timeout_seconds=matlab_timeout_seconds,
                )
            _record_progress(
                status_file,
                event_log_file,
                "wait_matrad_output",
                "matRad returned plan_evaluation.json.",
                iteration=iteration,
                current_file=str(evaluation_json),
            )

            _record_progress(
                status_file,
                event_log_file,
                "read_matrad_output",
                "Reading matRad plan evaluation.",
                iteration=iteration,
                current_file=str(evaluation_json),
            )
            plan_evaluation = read_plan_evaluation(evaluation_json)
            iteration_summary_path = matrad_iteration_dir / "iteration_summary.json"
            save_iteration_summary(
                iteration_summary_path,
                project_name=project_name,
                iteration=iteration,
                prompt_path=prompt_path,
                optimization_json=optimization_json,
                plan_evaluation_json=evaluation_json,
                plan_evaluation=plan_evaluation,
            )

            history_item = {
                "iteration": iteration,
                "prompt_path": str(prompt_path),
                "raw_llm_response_path": str(raw_path),
                "optimization_settings_path": str(optimization_json),
                "plan_evaluation_path": str(evaluation_json),
                "iteration_summary_path": str(iteration_summary_path),
                "optimization_settings": settings,
                "plan_evaluation": plan_evaluation,
            }
            history.append(history_item)

            previous_optimization = settings
            previous_evaluation = plan_evaluation
            _record_progress(
                status_file,
                event_log_file,
                "evaluate_pass",
                f"Iteration pass={plan_evaluation.get('pass')}, score={plan_evaluation.get('plan_score')}.",
                iteration=iteration,
                status="success",
                current_file=str(iteration_summary_path),
            )
            if plan_evaluation.get("pass") is True:
                break

        summary = _build_final_summary(
            project_name=project_name,
            max_iterations=max_iterations,
            history=history,
        )
        final_summary_path = Path(matrad_output_dir) / "final_summary.json"
        save_final_summary(final_summary_path, summary)
        _record_progress(
            status_file,
            event_log_file,
            "finish",
            "AutoPlan loop finished.",
            status="success",
            current_file=str(final_summary_path),
        )
        return summary
    except Exception as exc:
        _record_progress(
            status_file,
            event_log_file,
            "error",
            "AutoPlan loop failed.",
            status="failed",
            error_message=str(exc),
        )
        raise


def run_real_autoplan_loop(
    *,
    project_name: str,
    llm_input_dir: str | Path,
    llm_output_dir: str | Path,
    matrad_output_dir: str | Path,
    model: str,
    max_iterations: int,
    matlab_exe: str | Path,
    matrad_root: str | Path,
    matlab_case_dir: str | Path,
    matlab_script_dir: str | Path,
    matlab_start_mode: str = "batch",
    matlab_timeout_seconds: int = 3600,
) -> dict[str, Any]:
    """Run the real ChatGPT + real MATLAB/matRad loop."""

    return _run_loop(
        project_name=project_name,
        llm_input_dir=llm_input_dir,
        llm_output_dir=llm_output_dir,
        matrad_output_dir=matrad_output_dir,
        max_iterations=max_iterations,
        use_mock_llm=False,
        use_mock_matrad=False,
        model=model,
        matlab_exe=matlab_exe,
        matrad_root=matrad_root,
        matlab_case_dir=matlab_case_dir,
        matlab_script_dir=matlab_script_dir,
        matlab_start_mode=matlab_start_mode,
        matlab_timeout_seconds=matlab_timeout_seconds,
        status_file=Path(matrad_output_dir) / "autoplan_status.json",
        event_log_file=Path(matrad_output_dir) / "autoplan_events.log",
    )


def run_test_autoplan_loop(
    *,
    project_name: str,
    llm_input_dir: str | Path,
    llm_output_dir: str | Path,
    matrad_output_dir: str | Path,
    use_mock_llm: bool = True,
    use_mock_matrad: bool = True,
    max_iterations: int = 3,
) -> dict[str, Any]:
    """Run the default mock loop for tests and demonstrations."""

    return _run_loop(
        project_name=project_name,
        llm_input_dir=llm_input_dir,
        llm_output_dir=llm_output_dir,
        matrad_output_dir=matrad_output_dir,
        max_iterations=max_iterations,
        use_mock_llm=use_mock_llm,
        use_mock_matrad=use_mock_matrad,
        model="mock-model",
        matlab_exe=None,
        matrad_root=None,
        matlab_case_dir=None,
        matlab_script_dir=None,
        matlab_start_mode="batch",
        matlab_timeout_seconds=3600,
    )


def run_llm_only_test(
    *,
    llm_input_dir: str | Path,
    output_dir: str | Path,
    iteration: int = 1,
) -> dict[str, Path]:
    """Run only LLM_Input -> prompt -> mock LLM -> optimization_settings.json."""

    llm_inputs = load_llm_input_folder(llm_input_dir)
    output_path = ensure_folder(output_dir)
    prompt = build_first_prompt(llm_inputs)
    llm_payload = call_mock_chatgpt(llm_inputs, iteration=iteration)
    settings = check_optimization_settings(llm_payload, llm_inputs)

    prompt_path = save_text(prompt, output_path / "prompt_to_llm.txt")
    raw_path = save_json(llm_payload, output_path / "raw_llm_response.txt")
    optimization_path = save_json({"optimization_settings": settings}, output_path / "optimization_settings.json")

    return {
        "prompt_path": prompt_path,
        "raw_response_path": raw_path,
        "optimization_settings_path": optimization_path,
    }


def run_matrad_only_test(
    *,
    optimization_json: str | Path,
    output_dir: str | Path,
    iteration: int = 1,
) -> Path:
    """Run only optimization_settings.json -> mock matRad -> plan_evaluation.json."""

    return call_mock_matrad(
        optimization_json=optimization_json,
        output_dir=output_dir,
        iteration=iteration,
    )


def _record_progress(
    status_file: str | Path | None,
    event_log_file: str | Path | None,
    stage: str,
    message: str,
    *,
    iteration: int | None = None,
    status: str = "running",
    current_file: str | None = None,
    error_message: str | None = None,
) -> None:
    if status_file is None or event_log_file is None:
        return
    write_status(
        status_file,
        stage=stage,
        message=message,
        iteration=iteration,
        status=status,
        current_file=current_file,
        error_message=error_message,
    )
    append_event_log(
        event_log_file,
        stage=stage,
        message=message,
        iteration=iteration,
        status=status,
        error_message=error_message,
    )
