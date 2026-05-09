"""Chinese prompt builders for LLM-guided matRad auto-planning research."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


def _json_block(value: Any) -> str:
    return json.dumps(_to_jsonable(value), ensure_ascii=False, indent=2, sort_keys=True)


def _case_prompt_payload(case_inputs: dict[str, Any]) -> dict[str, Any]:
    return {
        "prescription": case_inputs.get("prescription"),
        "ct_info": case_inputs.get("ct_info"),
        "objective_library": case_inputs.get("objective_library"),
        "ct_slice": case_inputs.get("ct_slice", case_inputs.get("ct_slice_path")),
    }


def build_initial_planning_prompt(case_inputs: dict[str, Any]) -> str:
    """Build the initial Chinese planning prompt for the LLM."""

    payload = _case_prompt_payload(case_inputs)
    return f"""你是放疗自动计划研究中的计划指导者。

matRad 负责执行剂量优化、剂量计算和计划评估；你不直接计算剂量，也不替代临床判断。
你的职责只限于根据输入信息选择优化函数、剂量目标和权重，用于下一步 matRad 优化。

请根据以下研究输入生成 optimization_settings JSON：

```json
{_json_block(payload)}
```

输出要求：
- 只输出 JSON，不要输出 Markdown、解释、注释或多余文本。
- 顶层对象必须包含 optimization_settings。
- optimization_settings 中应包含 objectives 和 safety_checks。
- objectives 中每个条目应包含 structure、objective_type、target_dose 和 weight。
- objective_type 必须来自 objective_library。
- structure 必须来自输入中的结构名称。
- weight 必须在允许范围内。
- target_dose 不得低于 prescription 中的处方剂量。
- safety_checks 中所有检查项必须为 true。
"""


def build_feedback_prompt(
    case_inputs: dict[str, Any],
    last_optimization: dict[str, Any],
    plan_evaluation: dict[str, Any],
    iteration_history: list[dict[str, Any]] | dict[str, Any],
) -> str:
    """Build a Chinese feedback prompt after a failed optimization round."""

    payload = {
        **_case_prompt_payload(case_inputs),
        "last_optimization": last_optimization,
        "plan_evaluation": {
            "DVH": plan_evaluation.get(
                "DVH",
                plan_evaluation.get("dvh", plan_evaluation.get("dvh_metrics")),
            ),
            "constraint_violations": plan_evaluation.get(
                "constraint_violations",
                plan_evaluation.get("violations"),
            ),
            "feedback_for_llm": plan_evaluation.get("feedback_for_llm"),
        },
        "iteration_history": iteration_history,
    }

    return f"""上一轮 matRad 自动计划结果未达到研究评价标准，请进行反馈式调整。

你是放疗自动计划研究中的计划指导者。matRad 负责优化、剂量计算和评估；你只负责像物理师调计划一样，基于 DVH、约束违反项和反馈信息，修改优化函数、剂量目标和权重。

请重点关注：
- plan_evaluation 中的 DVH；
- constraint violations；
- feedback_for_llm；
- last_optimization 中上一轮使用的优化设置；
- iteration_history 中已有调整方向，避免无意义重复。

研究输入如下：

```json
{_json_block(payload)}
```

输出要求：
- 只输出 JSON，不要输出 Markdown、解释、注释或多余文本。
- 顶层对象必须包含 optimization_settings。
- optimization_settings 中应包含更新后的 objectives 和 safety_checks。
- objective_type 必须来自 objective_library。
- structure 必须来自输入中的结构名称。
- weight 必须在允许范围内。
- target_dose 不得低于 prescription 中的处方剂量。
- safety_checks 中所有检查项必须为 true。
"""
