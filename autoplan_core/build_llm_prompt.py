"""Build Chinese prompts for the LLM planning guide."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _to_jsonable(value: Any) -> Any:
    """Convert Path objects inside nested data so json.dumps can handle them."""

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, dict):
        converted: dict[str, Any] = {}
        for key, item in value.items():
            converted_key = str(key)
            converted[converted_key] = _to_jsonable(item)
        return converted

    if isinstance(value, (list, tuple)):
        converted_list: list[Any] = []
        for item in value:
            converted_list.append(_to_jsonable(item))
        return converted_list

    return value


def _json_block(value: Any) -> str:
    """Format data as readable UTF-8 JSON text for the prompt."""

    json_ready_value = _to_jsonable(value)
    return json.dumps(json_ready_value, ensure_ascii=False, indent=2)


def _basic_llm_payload(llm_inputs: dict[str, Any]) -> dict[str, Any]:
    """Collect the common input fields shown to the LLM."""

    payload: dict[str, Any] = {}
    payload["prescription"] = llm_inputs.get("prescription")
    payload["ct_info"] = llm_inputs.get("ct_info")
    payload["objective_library"] = llm_inputs.get("objective_library")
    payload["current_objectives"] = llm_inputs.get("current_objectives")
    payload["ct_slice_path"] = llm_inputs.get("ct_slice_path")
    return payload


def _output_rules() -> str:
    """Return the strict JSON-only output rules for the LLM."""
   # """代表是多行字符串
    return """输出要求：
1. 只输出 JSON，不输出 markdown，不输出解释文字，不输出代码块标记。
2. 顶层必须包含 optimization_settings。
3. optimization_settings.objectives 必须是非空数组。
4. 每个 objective 必须包含 structure、objective_type、target_dose、weight。
5. objective_type 必须来自 objective_library。
6. structure 必须来自 prescription 或 ct_info 中的结构名称。
7. weight 必须在允许范围内。
8. target_dose 不允许低于处方剂量。
9. safety_checks 中所有检查项必须为 true。"""


def build_first_prompt(llm_inputs: dict[str, Any]) -> str:
    """Build the first-round prompt from the LLM input folder."""

    # Step 1: Prepare the input payload shown inside the prompt.
    payload = _basic_llm_payload(llm_inputs)

    # Step 2: Write the Chinese instruction prompt.
    prompt = f"""你是一名经验丰富的放疗物理师，也是放疗自动计划科研实验中的计划指导者。

matRad 负责剂量优化、剂量计算和计划评价。你不直接计算剂量，也不替代临床判断。
你的任务是根据处方、CT 信息、优化函数库和关键 CT 断层图像，选择优化函数、剂量目标和权重，生成给 matRad 使用的 optimization_settings JSON。

计划原则：
1. 按照处方要求，先保证靶区覆盖，再保护危及器官 OAR。
2. 串联器官重点控制最大剂量。
3. 并联器官重点控制平均剂量或 Vx。
4. 不允许降低处方剂量来掩盖靶区覆盖不足。
5. 本项目仅用于科研实验，不用于临床直接决策。

输入信息：
{_json_block(payload)}

{_output_rules()}"""
    return prompt


def build_feedback_prompt(
    llm_inputs: dict[str, Any],
    previous_optimization: dict[str, Any],
    matrad_feedback: dict[str, Any],
    iteration_history: list[dict[str, Any]],
) -> str:
    """Build a feedback prompt when the previous matRad plan did not pass."""

    # Step 1: Start from the same basic case input used in the first prompt.
    payload = _basic_llm_payload(llm_inputs)

    # Step 2: Add the previous LLM decision and the latest matRad feedback.
    matrad_feedback_payload: dict[str, Any] = {}
    matrad_feedback_payload["dvh_metrics"] = matrad_feedback.get("dvh_metrics")
    matrad_feedback_payload["constraint_violations"] = matrad_feedback.get("constraint_violations")
    matrad_feedback_payload["feedback_for_llm"] = matrad_feedback.get("feedback_for_llm")
    matrad_feedback_payload["plan_score"] = matrad_feedback.get("plan_score")
    matrad_feedback_payload["pass"] = matrad_feedback.get("pass")

    payload["previous_optimization"] = previous_optimization
    payload["matrad_feedback"] = matrad_feedback_payload
    payload["iteration_history"] = iteration_history

    # Step 3: Write the Chinese feedback instruction prompt.
    prompt = f"""上一轮 matRad 计划评价未通过，请按物理师调计划的思路进行反馈式修改。

你仍然是放疗自动计划科研实验中的计划指导者。matRad 负责优化和评价；你只负责修改优化函数、剂量目标和权重。

调整原则：
1. 优先处理靶区欠量和高优先级约束违反。
2. 若 OAR 超限，应提高相关 OAR 限量目标的优化权重，或选择更合适的 MaxDose、MeanDose、MaxDVH 等函数。
3. 串联器官重点控制最大剂量；并联器官重点控制平均剂量或 Vx。
4. 不允许降低处方剂量。
5. 避免无依据地大幅修改已经合格的结构目标。

反馈输入：
{_json_block(payload)}

{_output_rules()}"""
    return prompt
