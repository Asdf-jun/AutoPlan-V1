"""Simple plan-evaluation helpers used when feedback must be generated in Python."""

from __future__ import annotations

from typing import Any


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _actual_metric(dvh_metrics: dict[str, Any], structure: str, metric: str) -> float | None:
    structure_metrics = dvh_metrics.get(structure)
    if not isinstance(structure_metrics, dict):
        return None
    value = structure_metrics.get(metric)
    if isinstance(value, dict):
        for key in ("actual", "value", "dose", "volume"):
            actual = _as_float(value.get(key))
            if actual is not None:
                return actual
        return None
    return _as_float(value)


def _severity(actual: float, goal: float) -> str:
    gap = abs(actual - goal)
    relative_gap = gap / (abs(goal) if goal else 1.0)
    if relative_gap >= 0.10:
        return "severe"
    if relative_gap >= 0.05:
        return "moderate"
    return "mild"


def _constraint_items(prescription: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    for section, kind, default_operator, default_priority in (
        ("targets", "target", ">=", "high"),
        ("target_constraints", "target", ">=", "high"),
        ("oars", "oar", "<=", "medium"),
        ("organs_at_risk", "oar", "<=", "medium"),
        ("oar_constraints", "oar", "<=", "medium"),
    ):
        value = prescription.get(section)
        if not isinstance(value, dict):
            continue
        for structure, metrics in value.items():
            if not isinstance(metrics, dict):
                continue
            for metric, spec in metrics.items():
                if isinstance(spec, dict):
                    goal = _as_float(spec.get("goal", spec.get("limit", spec.get("value"))))
                    operator = spec.get("operator", default_operator)
                    priority = spec.get("priority", default_priority)
                else:
                    goal = _as_float(spec)
                    operator = default_operator
                    priority = default_priority
                if goal is None:
                    continue
                items.append(
                    {
                        "structure": str(structure),
                        "metric": str(metric),
                        "goal": goal,
                        "operator": str(operator),
                        "priority": str(priority),
                        "kind": kind,
                    }
                )

    constraints = prescription.get("constraints")
    if isinstance(constraints, list):
        for spec in constraints:
            if not isinstance(spec, dict):
                continue
            structure = spec.get("structure")
            metric = spec.get("metric")
            goal = _as_float(spec.get("goal", spec.get("limit", spec.get("value"))))
            if not isinstance(structure, str) or not isinstance(metric, str) or goal is None:
                continue
            kind = str(spec.get("kind", spec.get("type", "oar")))
            default_operator = ">=" if kind == "target" else "<="
            items.append(
                {
                    "structure": structure,
                    "metric": metric,
                    "goal": goal,
                    "operator": str(spec.get("operator", default_operator)),
                    "priority": str(spec.get("priority", "medium")),
                    "kind": kind,
                }
            )

    return items


def _violates(actual: float, goal: float, operator: str) -> bool:
    if operator == ">=":
        return actual < goal
    if operator == ">":
        return actual <= goal
    if operator == "<=":
        return actual > goal
    if operator == "<":
        return actual >= goal
    return False


def build_constraint_violations(
    dvh_metrics: dict[str, Any],
    prescription: dict[str, Any],
) -> list[dict[str, Any]]:
    """Find target underdose and OAR overdose from DVH metrics."""

    violations: list[dict[str, Any]] = []
    for item in _constraint_items(prescription):
        actual = _actual_metric(dvh_metrics, item["structure"], item["metric"])
        if actual is None or not _violates(actual, item["goal"], item["operator"]):
            continue
        violation_type = "underdose" if item["kind"] == "target" or item["operator"] in (">", ">=") else "overdose"
        violations.append(
            {
                "structure": item["structure"],
                "metric": item["metric"],
                "actual": actual,
                "goal": item["goal"],
                "operator": item["operator"],
                "type": violation_type,
                "priority": item["priority"],
                "severity": _severity(actual, item["goal"]),
                "delta": abs(actual - item["goal"]),
                "relative_delta": abs(actual - item["goal"]) / (abs(item["goal"]) if item["goal"] else 1.0),
            }
        )
    return violations


def _violations_from_evaluation(evaluation: dict[str, Any]) -> list[dict[str, Any]]:
    violations = evaluation.get("constraint_violations")
    if isinstance(violations, list):
        return [item for item in violations if isinstance(item, dict)]
    dvh_metrics = evaluation.get("dvh_metrics")
    prescription = evaluation.get("prescription")
    if isinstance(dvh_metrics, dict) and isinstance(prescription, dict):
        return build_constraint_violations(dvh_metrics, prescription)
    return []


def _penalty(violation: dict[str, Any]) -> int:
    severity = str(violation.get("severity", "mild")).lower()
    priority = str(violation.get("priority", "medium")).lower()

    if severity == "mild":
        return 5
    if priority == "high" and severity == "severe":
        return 30
    if priority == "high" and severity == "moderate":
        return 20
    if priority == "medium" and severity == "severe":
        return 15
    if priority == "medium" and severity == "moderate":
        return 10
    if severity == "severe":
        return 15
    if severity == "moderate":
        return 10
    return 5


def compute_plan_score(evaluation: dict[str, Any]) -> int:
    """Compute a simple 0-100 score from constraint violations."""

    return max(0, 100 - sum(_penalty(item) for item in _violations_from_evaluation(evaluation)))


def _sort_key(violation: dict[str, Any]) -> tuple[int, int, float]:
    priority_rank = {"high": 3, "medium": 2, "low": 1}
    severity_rank = {"severe": 3, "moderate": 2, "mild": 1}
    return (
        priority_rank.get(str(violation.get("priority", "")).lower(), 0),
        severity_rank.get(str(violation.get("severity", "")).lower(), 0),
        float(violation.get("relative_delta", 0.0)),
    )


def build_feedback_for_llm(evaluation: dict[str, Any]) -> dict[str, Any]:
    """Summarize plan problems in a compact form for the next LLM iteration."""

    violations = _violations_from_evaluation(evaluation)
    if not violations:
        return {
            "main_problem": "none",
            "recommended_direction": "当前计划满足约束，保持现有优化方向，避免不必要调整。",
            "avoid": "避免无依据地提高权重、改变已合格结构目标或降低处方剂量。",
            "priority_violations": [],
        }

    sorted_violations = sorted(violations, key=_sort_key, reverse=True)
    primary = sorted_violations[0]
    has_underdose = any(item.get("type") == "underdose" for item in violations)
    has_overdose = any(item.get("type") == "overdose" for item in violations)

    if has_underdose and has_overdose:
        main_problem = "mixed_target_underdose_and_oar_overdose"
        recommended_direction = (
            f"优先处理 {primary['structure']} {primary['metric']} 的 {primary['severity']} 级偏差；"
            "在靶区覆盖和 OAR 保护之间重新分配优化权重。"
        )
        avoid = "避免同时大幅提高互相冲突结构的权重；不要降低处方剂量。"
    elif has_underdose:
        main_problem = "target_underdose"
        recommended_direction = (
            f"提高 {primary['structure']} 覆盖相关优化函数的权重或目标剂量，优先修复 D95/D98 等靶区覆盖不足。"
        )
        avoid = "避免降低靶区目标剂量或削弱靶区覆盖相关权重。"
    else:
        main_problem = "oar_overdose"
        recommended_direction = (
            f"提高 {primary['structure']} 限量相关优化函数权重，优先降低超限 OAR 的高剂量体积或最大剂量。"
        )
        avoid = "避免单纯提高靶区权重导致 OAR 剂量进一步升高。"

    return {
        "main_problem": main_problem,
        "recommended_direction": recommended_direction,
        "avoid": avoid,
        "priority_violations": [
            {
                "structure": item["structure"],
                "metric": item["metric"],
                "type": item["type"],
                "severity": item["severity"],
                "priority": item["priority"],
                "actual": item["actual"],
                "goal": item["goal"],
            }
            for item in sorted_violations[:3]
        ],
    }

