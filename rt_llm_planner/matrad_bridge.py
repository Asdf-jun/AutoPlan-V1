"""Bridge utilities for running matRad optimization from Python."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .io_utils import ensure_dir, save_json
from .matrad_result_reader import read_plan_evaluation


class MatRadBridge:
    """Run matRad optimization through mock, subprocess, or future engine modes."""

    def __init__(
        self,
        *,
        matlab_executable: str = "matlab",
        matlab_dir: str | Path | None = None,
    ) -> None:
        self.matlab_executable = matlab_executable
        self.matlab_dir = (
            Path(matlab_dir)
            if matlab_dir is not None
            else Path(__file__).resolve().parents[1] / "matlab"
        )

    def run_optimization(
        self,
        case_dir: str | Path,
        optimization_json: str | Path,
        output_dir: str | Path,
        matlab_mode: str = "subprocess",
    ) -> Path:
        """Run one optimization and return the resulting plan_evaluation path."""

        mode = matlab_mode.lower()
        case_path = Path(case_dir)
        optimization_path = Path(optimization_json)
        output_path = ensure_dir(output_dir)

        if mode == "mock":
            return self._run_mock(case_path, optimization_path, output_path)
        if mode == "subprocess":
            return self._run_subprocess(case_path, optimization_path, output_path)
        if mode == "engine":
            return self._run_engine(case_path, optimization_path, output_path)

        raise ValueError(
            f"Unsupported matlab_mode {matlab_mode!r}. "
            "Expected 'mock', 'subprocess', or 'engine'."
        )

    def build_subprocess_command(
        self,
        case_dir: str | Path,
        optimization_json: str | Path,
        output_dir: str | Path,
    ) -> list[str]:
        """Build the MATLAB subprocess command for testable command construction."""

        batch_call = (
            "run_matrad_optimization_from_json("
            f"{_matlab_string(case_dir)},"
            f"{_matlab_string(optimization_json)},"
            f"{_matlab_string(output_dir)})"
        )
        return [self.matlab_executable, "-batch", batch_call]

    def _run_mock(
        self,
        case_dir: Path,
        optimization_json: Path,
        output_dir: Path,
    ) -> Path:
        evaluation = {
            "pass": True,
            "dvh_metrics": {
                "PTV": {"D95": 70.0},
                "Rectum": {"V45": 25.0},
            },
            "constraint_violations": [],
            "plan_score": 100,
            "feedback_for_llm": {
                "main_problem": "none",
                "recommended_direction": (
                    "mock 模式生成的计划满足约束；真实 matRad 评价将在 subprocess "
                    "或 engine 模式中替换。"
                ),
                "avoid": "不要将 mock 结果用于临床或正式科研结论。",
            },
            "metadata": {
                "mode": "mock",
                "case_dir": str(case_dir),
                "optimization_json": str(optimization_json),
            },
        }
        evaluation_path = output_dir / "plan_evaluation.json"
        save_json(evaluation, evaluation_path)
        read_plan_evaluation(evaluation_path)
        return evaluation_path

    def _run_subprocess(
        self,
        case_dir: Path,
        optimization_json: Path,
        output_dir: Path,
    ) -> Path:
        command = self.build_subprocess_command(case_dir, optimization_json, output_dir)
        completed = subprocess.run(
            command,
            cwd=str(self.matlab_dir),
            capture_output=True,
            text=True,
        )

        stdout_path = output_dir / "matlab_stdout.txt"
        stderr_path = output_dir / "matlab_stderr.txt"
        stdout_path.write_text(completed.stdout or "", encoding="utf-8")
        stderr_path.write_text(completed.stderr or "", encoding="utf-8")

        if completed.returncode != 0:
            raise RuntimeError(
                "MATLAB optimization failed with return code "
                f"{completed.returncode}. stdout: {stdout_path}; stderr: {stderr_path}"
            )

        evaluation_path = output_dir / "plan_evaluation.json"
        if not evaluation_path.exists():
            raise FileNotFoundError(
                "MATLAB completed successfully but did not write "
                f"{evaluation_path}."
            )

        read_plan_evaluation(evaluation_path)
        return evaluation_path

    def _run_engine(
        self,
        case_dir: Path,
        optimization_json: Path,
        output_dir: Path,
    ) -> Path:
        try:
            import matlab.engine  # type: ignore[import-not-found] # noqa: F401
        except ImportError as exc:
            raise NotImplementedError(
                "matlab.engine is not available. Use matlab_mode='subprocess' "
                "or matlab_mode='mock' for now."
            ) from exc

        raise NotImplementedError(
            "matlab.engine integration is reserved for a later implementation stage."
        )


def _matlab_string(path: str | Path) -> str:
    value = str(Path(path).resolve()).replace("\\", "/").replace("'", "''")
    return f"'{value}'"


__all__ = ["MatRadBridge"]
