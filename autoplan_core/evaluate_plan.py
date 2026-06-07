"""Simple plan-evaluation helpers used when feedback must be generated in Python."""

from __future__ import annotations

from typing import Any


def _as_float(value: Any) -> float | None:
    """Convert simple numeric values to float."""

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
    """Read one actual DVH metric value for one structure."""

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
    """Convert the relative miss into mild, moderate, or severe."""

    gap = abs(actual - goal)
    denominator = abs(goal)
    if denominator == 0:
        denominator = 1.0

    relative_gap = gap / denominator

    if relative_gap >= 0.10:
        return "severe"

    if relative_gap >= 0.05:
        return "moderate"

    return "mild"


def _goal_from_constraint_spec(spec: Any) -> float | None:
    """Read a constraint goal from either a dict or a direct number."""

    if isinstance(spec, dict):
        goal = _as_float(spec.get("goal"))
        if goal is not None:
            return goal

        limit = _as_float(spec.get("limit"))
        if limit is not None:
            return limit

        value = _as_float(spec.get("value"))
        if value is not None:
            return value

        return None

    return _as_float(spec)


def _constraint_items(prescription: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten prescription target/OAR constraints into one list."""

    items: list[dict[str, Any]] = []

    section_specs = (
        ("targets", "target", ">=", "high"),
        ("target_constraints", "target", ">=", "high"),
        ("oars", "oar", "<=", "medium"),
        ("organs_at_risk", "oar", "<=", "medium"),
        ("oar_constraints", "oar", "<=", "medium"),
    )

    for section, kind, default_operator, default_priority in section_specs:
        value = prescription.get(section)
        if not isinstance(value, dict):
            continue

        for structure, metrics in value.items():
            if not isinstance(metrics, dict):
                continue

            for metric, spec in metrics.items():
                goal = _goal_from_constraint_spec(spec)
                if goal is None:
                    continue

                operator = default_operator
                priority = default_priority
                if isinstance(spec, dict):
                    operator = str(spec.get("operator", default_operator))
                    priority = str(spec.get("priority", default_priority))

                items.append(
                    {
                        "structure": str(structure),
                        "metric": str(metric),
                        "goal": goal,
                        "operator": operator,
                        "priority": priority,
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
            goal = _goal_from_constraint_spec(spec)

            if not isinstance(structure, str):
                continue
            if not isinstance(metric, str):
                continue
            if goal is None:
                continue

            kind = spec.get("kind")
            if kind is None:
                kind = spec.get("type", "oar")
            kind = str(kind)

            default_operator = "<="
            if kind == "target":
                default_operator = ">="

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
    """Check whether a metric violates its operator/goal pair."""

    if operator == ">=":
        return actual < goal

    if operator == ">":
        return actual <= goal

    if operator == "<=":
        return actual > goal

    if operator == "<":
        return actual >= goal

    return False


def _violation_type(item: dict[str, Any]) -> str:
    """Classify target misses as underdose and OAR misses as overdose."""

    if item["kind"] == "target":
        return "underdose"

    if item["operator"] == ">":
        return "underdose"

    if item["operator"] == ">=":
        return "underdose"

    return "overdose"


def build_constraint_violations(
    dvh_metrics: dict[str, Any],
    prescription: dict[str, Any],
) -> list[dict[str, Any]]:
    """Find target underdose and OAR overdose from DVH metrics."""

    violations: list[dict[str, Any]] = []

    for item in _constraint_items(prescription):
        actual = _actual_metric(dvh_metrics, item["structure"], item["metric"])
        if actual is None:
            continue

        has_violation = _violates(actual, item["goal"], item["operator"])
        if not has_violation:
            continue

        delta = abs(actual - item["goal"])
        denominator = abs(item["goal"])
        if denominator == 0:
            denominator = 1.0
        relative_delta = delta / denominator

        violations.append(
            {
                "structure": item["structure"],
                "metric": item["metric"],
                "actual": actual,
                "goal": item["goal"],
                "operator": item["operator"],
                "type": _violation_type(item),
                "priority": item["priority"],
                "severity": _severity(actual, item["goal"]),
                "delta": delta,
                "relative_delta": relative_delta,
            }
        )

    return violations


def _violations_from_evaluation(evaluation: dict[str, Any]) -> list[dict[str, Any]]:
    """Read violations, or build them from DVH metrics plus prescription."""

    violations = evaluation.get("constraint_violations")
    if isinstance(violations, list):
        valid_violations: list[dict[str, Any]] = []
        for item in violations:
            if isinstance(item, dict):
                valid_violations.append(item)
        return valid_violations

    dvh_metrics = evaluation.get("dvh_metrics")
    prescription = evaluation.get("prescription")
    if isinstance(dvh_metrics, dict):
        if isinstance(prescription, dict):
            return build_constraint_violations(dvh_metrics, prescription)

    return []


def _penalty(violation: dict[str, Any]) -> int:
    """Convert one violation into a score penalty."""

    severity = str(violation.get("severity", "mild")).lower()
    priority = str(violation.get("priority", "medium")).lower()

    if severity == "mild":
        return 5

    if priority == "high":
        if severity == "severe":
            return 30
        if severity == "moderate":
            return 20

    if priority == "medium":
        if severity == "severe":
            return 15
        if severity == "moderate":
            return 10

    if severity == "severe":
        return 15

    if severity == "moderate":
        return 10

    return 5


def compute_plan_score(evaluation: dict[str, Any]) -> int:
    """Compute a simple 0-100 score from constraint violations."""

    total_penalty = 0
    violations = _violations_from_evaluation(evaluation)

    for item in violations:
        total_penalty = total_penalty + _penalty(item)

    score = 100 - total_penalty
    if score < 0:
        score = 0

    return score


def _sort_key(violation: dict[str, Any]) -> tuple[int, int, float]:
    """Sort high-priority and severe violations first."""

    priority_rank = {"high": 3, "medium": 2, "low": 1}
    severity_rank = {"severe": 3, "moderate": 2, "mild": 1}

    priority_text = str(violation.get("priority", "")).lower()
    severity_text = str(violation.get("severity", "")).lower()
    relative_delta = float(violation.get("relative_delta", 0.0))

    priority_score = priority_rank.get(priority_text, 0)
    severity_score = severity_rank.get(severity_text, 0)

    return priority_score, severity_score, relative_delta


def _has_violation_type(violations: list[dict[str, Any]], violation_type: str) -> bool:
    for item in violations:
        if item.get("type") == violation_type:
            return True
    return False


def _top_priority_violations(sorted_violations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only the most important fields for the LLM feedback payload."""

    priority_violations: list[dict[str, Any]] = []

    for item in sorted_violations[:3]:
        priority_violations.append(
            {
                "structure": item["structure"],
                "metric": item["metric"],
                "type": item["type"],
                "severity": item["severity"],
                "priority": item["priority"],
                "actual": item["actual"],
                "goal": item["goal"],
            }
        )

    return priority_violations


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

    has_underdose = _has_violation_type(violations, "underdose")
    has_overdose = _has_violation_type(violations, "overdose")

    if has_underdose:
        if has_overdose:
            main_problem = "mixed_target_underdose_and_oar_overdose"
            recommended_direction = (
                f"优先处理 {primary['structure']} {primary['metric']} 的 "
                f"{primary['severity']} 级偏差；在靶区覆盖和 OAR 保护之间重新分配优化权重。"
            )
            avoid = "避免同时大幅提高互相冲突结构的权重；不要降低处方剂量。"
        else:
            main_problem = "target_underdose"
            recommended_direction = (
                f"提高 {primary['structure']} 覆盖相关优化函数的权重或目标剂量，"
                "优先修复 D95/D98 等靶区覆盖不足。"
            )
            avoid = "避免降低靶区目标剂量或削弱靶区覆盖相关权重。"
    else:
        main_problem = "oar_overdose"
        recommended_direction = (
            f"提高 {primary['structure']} 限量相关优化函数权重，"
            "优先降低超限 OAR 的高剂量体积或最大剂量。"
        )
        avoid = "避免单纯提高靶区权重导致 OAR 剂量进一步升高。"

    return {
        "main_problem": main_problem,
        "recommended_direction": recommended_direction,
        "avoid": avoid,
        "priority_violations": _top_priority_violations(sorted_violations),
    }
