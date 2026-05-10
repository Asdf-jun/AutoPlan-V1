"""Simple script for testing LLM -> optimization_settings.json only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from llm_matrad_autoplan.io.io_utils import load_json, save_json
from llm_matrad_autoplan.llm.client import generate_optimization_settings
from llm_matrad_autoplan.llm.output_validator import validate_llm_output
from llm_matrad_autoplan.llm.prompt_builder import build_initial_planning_prompt


# =============================================================================
# USER CONFIGURATION AREA
# 用户主要修改区：这个脚本只测试 LLM -> optimization_settings.json。
# =============================================================================

# CASE_INPUTS_JSON:
#   输入病例 JSON，至少应包含 prescription、ct_info、objective_library、
#   target_structures / organs_at_risk 等 validator 需要的信息。
CASE_INPUTS_JSON = Path("examples/case_001/input/case_inputs.json")

# OUTPUT_JSON:
#   LLM 输出经过校验后保存的位置。
OUTPUT_JSON = Path("outputs/propose_test/optimization_settings.json")

# PROMPT_OUTPUT:
#   保存发给 LLM 的中文 prompt，便于人工检查和复现实验。
PROMPT_OUTPUT = Path("outputs/propose_test/prompt.txt")

# MODEL:
#   真实 LLM 调用时使用；dry-run 模式下不会联网。
MODEL = "gpt-4.1"

# DRY_RUN_LLM:
#   True 使用 mock optimization_settings，不需要 OPENAI_API_KEY。
DRY_RUN_LLM = True


def propose_objectives(
    *,
    case_inputs_json: Path = CASE_INPUTS_JSON,
    output_json: Path = OUTPUT_JSON,
    prompt_output: Path = PROMPT_OUTPUT,
    model: str = MODEL,
    dry_run_llm: bool = DRY_RUN_LLM,
) -> dict[str, Any]:
    """Generate and validate optimization_settings without calling matRad."""

    # 1. 读取病例输入。该 JSON 是 prompt 和 validator 的共同输入。
    case_inputs = load_json(case_inputs_json)
    if not isinstance(case_inputs, dict):
        raise ValueError("case_inputs_json must contain a JSON object.")

    # 2. 构建 initial planning prompt，并保存到文件方便人工查看。
    prompt = build_initial_planning_prompt(case_inputs)
    prompt_output.parent.mkdir(parents=True, exist_ok=True)
    prompt_output.write_text(prompt, encoding="utf-8")

    # 3. 调用 LLM。dry-run 下返回本地 mock；真实调用时保存 raw response。
    raw_response_path = None if dry_run_llm else output_json.parent / "raw_llm_response.json"
    llm_output = generate_optimization_settings(
        prompt,
        case_inputs,
        dry_run=dry_run_llm,
        model=model,
        raw_response_path=raw_response_path,
    )

    # 4. 校验 LLM 输出，防止非法结构、非法 objective 或不安全参数进入 matRad。
    optimization_settings = validate_llm_output(llm_output, case_inputs)

    # 5. 保存为 workflow 和 matRad 桥接层都能读取的 JSON 格式。
    payload = {"optimization_settings": optimization_settings}
    save_json(payload, output_json)
    return payload


def main() -> int:
    """直接运行脚本时的入口。"""

    propose_objectives()
    print(f"prompt saved to: {PROMPT_OUTPUT}")
    print(f"optimization_settings saved to: {OUTPUT_JSON}")
    return 0


# 被 import 时不自动运行，方便 pytest 测试 propose_objectives()。
if __name__ == "__main__":
    raise SystemExit(main())
