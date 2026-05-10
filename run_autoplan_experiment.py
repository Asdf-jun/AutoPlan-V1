"""Newcomer-friendly main program for one AutoPlan experiment.

Edit the USER CONFIGURATION AREA below, then run:

    python run_autoplan_experiment.py

The core workflow lives in ``llm_matrad_autoplan.core.workflow``. This file
only collects common experiment parameters in one place, similar to a deep
learning project's train.py.
"""

from __future__ import annotations

import argparse
import os
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Sequence

from llm_matrad_autoplan.core.workflow import run_closed_loop
from llm_matrad_autoplan.io.io_utils import ensure_dir, save_json


# =============================================================================
# USER CONFIGURATION AREA
# 参数修改区
# =============================================================================

# PROJECT_NAME 只用于记录和打印，不影响算法逻辑。
PROJECT_NAME = "case_001_llm_matrad_autoplan"

# CASE_INPUTS_JSON:
#   病例输入 JSON，包含处方、CT 信息、结构列表、objective_library 等。
#   默认 examples/case_001 是 mock 示例，不含真实患者数据。
CASE_INPUTS_JSON = Path("examples/case_001/input/case_inputs.json")

# CASE_DIR:
#   matRad 病例目录。mock 模式只检查目录存在；subprocess 模式下 MATLAB 会从这里加载病例。
CASE_DIR = Path("examples/case_001")

# OUTPUT_DIR:
#   实验输出目录。每轮迭代会写入 iteration_001、iteration_002 等子目录。
OUTPUT_DIR = Path("outputs/case_001_experiment")

# MODEL:
#   真实 OpenAI API 调用时使用的模型名；dry-run 模式下仅记录配置，不会联网。
MODEL = "gpt-4.1"

# DRY_RUN_LLM:
#   True 表示使用本地 mock LLM 输出，适合首次跑通流程和 pytest。
DRY_RUN_LLM = True

# REAL_LLM:
#   True 时会覆盖 DRY_RUN_LLM，并尝试真实调用 OpenAI API。
#   使用前必须在环境变量中设置 OPENAI_API_KEY，不要把 key 写入代码。
REAL_LLM = False

# MATLAB_MODE:
#   控制 matRad 调用方式。科研调试建议先用 "mock"，确认流程跑通后再切换。
MATLAB_MODE = "mock"
# Options:
# "mock"        Do not call MATLAB; useful for tests and first dry-runs.
# "subprocess" Call matlab -batch.
# "engine"      Reserved MATLAB Engine interface.

# MAX_ITERATIONS:
#   最大闭环轮数。若某一轮 plan_evaluation.pass=True，会提前停止。
MAX_ITERATIONS = 3

# SAVE_PROMPTS:
#   是否保留每轮 prompt.txt，建议科研调试时保持 True，方便复盘 LLM 输入。
SAVE_PROMPTS = True

# SAVE_RAW_LLM_RESPONSE:
#   真实 LLM 模式下是否保留 raw_llm_response.json；dry-run 下通常不会生成该文件。
SAVE_RAW_LLM_RESPONSE = True

# SAVE_CONFIG_COPY:
#   是否保存 experiment_config.json，建议保持 True，方便追踪每次实验参数。
SAVE_CONFIG_COPY = True

# CHECK_INPUTS_BEFORE_RUN:
#   运行前检查输入路径和关键参数，避免实验跑到一半才发现路径错误。
CHECK_INPUTS_BEFORE_RUN = True

# PRINT_SUMMARY:
#   运行结束后是否在终端打印简要结果。
PRINT_SUMMARY = True


@dataclass
class AutoPlanExperimentConfig:
    """单次 AutoPlan 实验的集中配置。

    这个 dataclass 的字段基本对应文件顶部 USER CONFIGURATION AREA。
    测试和其他 Python 脚本也可以直接构造它，而不用依赖命令行。
    """

    # 实验标识，只用于记录、打印和区分输出。
    project_name: str

    # 输入 JSON 路径，内部会传给 workflow 读取。
    case_inputs_json: Path

    # 病例目录，真实 matRad 模式下应包含 MATLAB 需要的 case 文件。
    case_dir: Path

    # 输出目录，保存每轮 prompt、optimization_settings、plan_evaluation 和 summary。
    output_dir: Path

    # LLM 模型名。dry_run_llm=True 时不会真正请求该模型。
    model: str = "gpt-4.1"

    # True 使用本地 mock LLM；False 调用真实 OpenAI API。
    dry_run_llm: bool = True

    # matRad 调用模式：mock / subprocess / engine。
    matlab_mode: str = "mock"

    # 最大迭代轮数，必须 >= 1。
    max_iterations: int = 3

    # 是否保留每轮 prompt 文件。
    save_prompts: bool = True

    # 是否保留真实 LLM 的原始响应文件。
    save_raw_llm_response: bool = True

    # 是否把当前配置另存为 experiment_config.json。
    save_config_copy: bool = True

    # 是否运行前检查输入路径和参数。
    check_inputs_before_run: bool = True

    # 是否在终端打印简要结果。
    print_summary: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable config dictionary."""

        data = asdict(self)
        # Path 对象不能直接稳定写入 JSON；这里统一转为字符串。
        for key in ("case_inputs_json", "case_dir", "output_dir"):
            data[key] = str(data[key])
        return data

    def validate(self) -> None:
        """Validate paths and execution options before running an experiment."""

        # 输入 JSON 和病例目录是闭环运行的最低要求。
        if not self.case_inputs_json.exists():
            raise FileNotFoundError(f"case_inputs_json not found: {self.case_inputs_json}")
        if not self.case_dir.exists():
            raise FileNotFoundError(f"case_dir not found: {self.case_dir}")

        # matRad 模式必须是当前桥接层支持的三种之一。
        if self.matlab_mode not in {"mock", "subprocess", "engine"}:
            raise ValueError(
                "matlab_mode must be one of: 'mock', 'subprocess', 'engine'."
            )

        # max_iterations=0 会导致没有任何计划轮次，因此提前拦截。
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be >= 1.")

        # 真实 LLM 调用只从环境变量读取 key；这里仅提示，不保存、不打印 key。
        if not self.dry_run_llm and not os.environ.get("OPENAI_API_KEY"):
            raise ValueError(
                "dry_run_llm=False requires OPENAI_API_KEY in the environment. "
                "Do not write the API key into code or README files."
            )


# CONFIG 是脚本默认使用的配置对象。
# 如果通过命令行传入少量覆盖参数，会基于 CONFIG 临时生成一个新配置。
CONFIG = AutoPlanExperimentConfig(
    project_name=PROJECT_NAME,
    case_inputs_json=CASE_INPUTS_JSON,
    case_dir=CASE_DIR,
    output_dir=OUTPUT_DIR,
    model=MODEL,
    dry_run_llm=False if REAL_LLM else DRY_RUN_LLM,
    matlab_mode=MATLAB_MODE,
    max_iterations=MAX_ITERATIONS,
    save_prompts=SAVE_PROMPTS,
    save_raw_llm_response=SAVE_RAW_LLM_RESPONSE,
    save_config_copy=SAVE_CONFIG_COPY,
    check_inputs_before_run=CHECK_INPUTS_BEFORE_RUN,
    print_summary=PRINT_SUMMARY,
)


def _final_plan_score(summary: dict[str, Any]) -> Any:
    """从闭环 summary 中尽量提取最后一轮计划评分。"""

    history = summary.get("history")
    if not isinstance(history, list) or not history:
        return None
    last = history[-1]
    if not isinstance(last, dict):
        return None
    evaluation = last.get("plan_evaluation")
    if isinstance(evaluation, dict):
        return evaluation.get("plan_score")
    return last.get("plan_score")


def _apply_save_preferences(config: AutoPlanExperimentConfig) -> None:
    """根据保存偏好清理可选输出文件。

    workflow 默认会保存 prompt；真实 LLM 模式还可能保存 raw response。
    对新手而言建议保留，若配置关闭，则在运行结束后删除对应文件。
    """

    if config.save_prompts and config.save_raw_llm_response:
        return

    for iteration_dir in config.output_dir.glob("iteration_*"):
        # prompt.txt 是 LLM 每轮输入，关掉 SAVE_PROMPTS 时删除。
        if not config.save_prompts:
            prompt_path = iteration_dir / "prompt.txt"
            if prompt_path.exists():
                prompt_path.unlink()

        # raw_llm_response.json 只在真实 LLM 模式下有意义。
        if not config.save_raw_llm_response:
            raw_response_path = iteration_dir / "raw_llm_response.json"
            if raw_response_path.exists():
                raw_response_path.unlink()


def _print_summary(config: AutoPlanExperimentConfig, summary: dict[str, Any]) -> None:
    """打印适合实验记录复制粘贴的简要结果。"""

    print("\nAutoPlan experiment finished")
    print(f"project_name: {config.project_name}")
    print(f"output_dir: {config.output_dir}")
    print(f"stopped_reason: {summary.get('stopped_reason')}")
    print(f"total_iterations: {summary.get('iterations_run')}")
    print(f"final_pass: {summary.get('pass')}")
    print(f"final_plan_score: {_final_plan_score(summary)}")


def run_experiment(config: AutoPlanExperimentConfig) -> dict[str, Any]:
    """Run the full AutoPlan closed loop with a file-based experiment config."""

    # 1. 先创建输出目录，后续配置、summary、每轮结果都会写到这里。
    ensure_dir(config.output_dir)

    # 2. 可选输入检查。真实实验建议保持 True。
    if config.check_inputs_before_run:
        config.validate()

    # 3. 保存配置副本，便于之后追踪“这次实验到底用了什么参数”。
    if config.save_config_copy:
        save_json(config.to_dict(), config.output_dir / "experiment_config.json")

    # 4. 调用现有核心闭环，不在主程序里重写 workflow 逻辑。
    summary = run_closed_loop(
        case_inputs=config.case_inputs_json,
        case_dir=config.case_dir,
        output_dir=config.output_dir,
        max_iterations=config.max_iterations,
        dry_run_llm=config.dry_run_llm,
        llm_model=config.model,
        matlab_mode=config.matlab_mode,
    )

    # 5. 根据用户保存偏好处理可选输出，并保存最终 summary。
    _apply_save_preferences(config)
    save_json(summary, config.output_dir / "final_summary.json")

    # 6. 可选打印简要结果。
    if config.print_summary:
        _print_summary(config, summary)

    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    """构建少量临时覆盖参数。

    这些 argparse 参数不是主要使用方式；主要配置仍然在文件顶部。
    它们适合临时跑一次不同输出目录或不同迭代数。
    """

    parser = argparse.ArgumentParser(
        description=(
            "Run one LLM-matRad AutoPlan experiment. Most users should edit "
            "the USER CONFIGURATION AREA at the top of this file."
        )
    )
    llm_group = parser.add_mutually_exclusive_group()
    llm_group.add_argument(
        "--dry-run-llm",
        action="store_true",
        help="Temporarily force dry-run LLM mode.",
    )
    llm_group.add_argument(
        "--real-llm",
        action="store_true",
        help="Temporarily call the real OpenAI API.",
    )
    parser.add_argument(
        "--matlab-mode",
        choices=("mock", "subprocess", "engine"),
        help="Temporarily override MATLAB mode.",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        help="Temporarily override max_iterations.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Temporarily override output_dir.",
    )
    return parser


def apply_cli_overrides(
    config: AutoPlanExperimentConfig,
    argv: Sequence[str] | None = None,
) -> AutoPlanExperimentConfig:
    """把命令行临时参数覆盖到默认 CONFIG 上。"""

    args = build_arg_parser().parse_args(argv)
    updates: dict[str, Any] = {}

    # --real-llm 与 --dry-run-llm 互斥；只改变 dry_run_llm 一个字段。
    if args.real_llm:
        updates["dry_run_llm"] = False
    if args.dry_run_llm:
        updates["dry_run_llm"] = True

    # 其余参数只在用户显式传入时覆盖。
    if args.matlab_mode is not None:
        updates["matlab_mode"] = args.matlab_mode
    if args.max_iterations is not None:
        updates["max_iterations"] = args.max_iterations
    if args.output_dir is not None:
        updates["output_dir"] = args.output_dir

    return replace(config, **updates)


def main(argv: Sequence[str] | None = None) -> int:
    """脚本入口：应用临时覆盖参数，然后运行实验。"""

    config = apply_cli_overrides(CONFIG, argv)
    run_experiment(config)
    return 0


# 只有直接运行 python run_autoplan_experiment.py 时才执行实验。
# 被 pytest 或其他模块 import 时不会自动启动。
if __name__ == "__main__":
    raise SystemExit(main())
