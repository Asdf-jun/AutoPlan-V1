"""Simple script for testing optimization_settings.json -> matRad -> evaluation."""

from __future__ import annotations

from pathlib import Path

from llm_matrad_autoplan.matrad.bridge import MatRadBridge


# =============================================================================
# USER CONFIGURATION AREA
# 用户主要修改区：这个脚本只测试 optimization_settings.json -> matRad。
# =============================================================================

# CASE_DIR:
#   matRad 病例目录。mock 模式只记录该路径；真实 subprocess 模式下 MATLAB 会读取它。
CASE_DIR = Path("examples/case_001")

# OPTIMIZATION_JSON:
#   LLM 生成并校验后的 optimization_settings.json。
OPTIMIZATION_JSON = Path("outputs/propose_test/optimization_settings.json")

# OUTPUT_DIR:
#   matRad 或 mock 评价输出目录，最终会包含 plan_evaluation.json。
OUTPUT_DIR = Path("outputs/matrad_test")

# MATLAB_MODE:
#   "mock" 不调用 MATLAB；"subprocess" 调用 matlab -batch；"engine" 是预留接口。
MATLAB_MODE = "mock"


def run_matrad_only(
    *,
    case_dir: Path = CASE_DIR,
    optimization_json: Path = OPTIMIZATION_JSON,
    output_dir: Path = OUTPUT_DIR,
    matlab_mode: str = MATLAB_MODE,
) -> Path:
    """Run only the matRad bridge and return plan_evaluation.json path."""

    # 为了让新手可以直接运行本脚本：mock 模式下如果还没有
    # optimization_settings.json，就先用 dry-run LLM 生成一个。
    if not optimization_json.exists() and matlab_mode == "mock":
        from run_propose_objectives import propose_objectives

        propose_objectives(output_json=optimization_json)

    # MatRadBridge 内部根据 matlab_mode 选择 mock、subprocess 或 engine。
    bridge = MatRadBridge()
    return bridge.run_optimization(
        case_dir=case_dir,
        optimization_json=optimization_json,
        output_dir=output_dir,
        matlab_mode=matlab_mode,
    )


def main() -> int:
    """直接运行脚本时的入口。"""

    evaluation_path = run_matrad_only()
    print(f"plan_evaluation saved to: {evaluation_path}")
    return 0


# 被 import 时不自动运行，方便 pytest 测试 run_matrad_only()。
if __name__ == "__main__":
    raise SystemExit(main())
