"""Plan evaluation helpers for matRad auto-planning feedback."""

from __future__ import annotations

from typing import Any


SEVERITY_MILD = "mild"
SEVERITY_MODERATE = "moderate"
SEVERITY_SEVERE = "severe"

TARGET_KEYS = ("targets", "target_constraints")
OAR_KEYS = ("oars", "organs_at_risk", "oar_constraints")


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


def _metric_actual(dvh_metrics: dict[str, Any], structure: str, metric: str) -> float | None:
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
    denominator = abs(goal) if goal != 0 else 1.0
    relative_gap = gap / denominator

    if relative_gap >= 0.10:
        return SEVERITY_SEVERE
    if relative_gap >= 0.05:
        return SEVERITY_MODERATE
    return SEVERITY_MILD


def _normalize_constraint(
    structure: str | None,
    metric: str | None,
    spec: Any,
    *,
    default_kind: str,
    default_operator: str,
    default_priority: str,
) -> dict[str, Any] | None:
    if isinstance(spec, (int, float, str)):
        goal = _as_float(spec)
        if structure and metric and goal is not None:
            return {
                "structure": structure,
                "metric": metric,
                "operator": default_operator,
                "goal": goal,
                "kind": default_kind,
                "priority": default_priority,
            }
        return None

    if not isinstance(spec, dict):
        return None

    constraint_structure = spec.get("structure", structure)
    constraint_metric = spec.get("metric", metric)
    goal = None
    for key in ("goal", "limit", "dose", "value"):
        goal = _as_float(spec.get(key))
        if goal is not None:
            break

    if not isinstance(constraint_structure, str) or not isinstance(constraint_metric, str):
        return None
    if goal is None:
        return None

    kind = spec.get("kind", spec.get("type", default_kind))
    operator = spec.get("operator")
    if operator is None:
        operator = ">=" if kind == "target" else default_operator

    return {
        "structure": constraint_structure,
        "metric": constraint_metric,
        "operator": operator,
        "goal": goal,
        "kind": kind,
        "priority": spec.get("priority", default_priority),
    }


def _constraints_from_mapping(
    value: Any,
    *,
    default_kind: str,
    default_operator: str,
    default_priority: str,
) -> list[dict[str, Any]]:
    constraints: list[dict[str, Any]] = []
    if not isinstance(value, dict):
        return constraints

    for structure, metric_specs in value.items():
        if isinstance(metric_specs, list):
            constraints.extend(
                constraint
                for item in metric_specs
                if (
                    constraint := _normalize_constraint(
                        str(structure),
                        None,
                        item,
                        default_kind=default_kind,
                        default_operator=default_operator,
                        default_priority=default_priority,
                    )
                )
                is not None
            )
            continue

        if isinstance(metric_specs, dict) and {
            "metric",
            "goal",
        }.issubset(metric_specs.keys()):
            constraint = _normalize_constraint(
                str(structure),
                None,
                metric_specs,
                default_kind=default_kind,
                default_operator=default_operator,
                default_priority=default_priority,
            )
            if constraint is not None:
                constraints.append(constraint)
            continue

        if isinstance(metric_specs, dict):
            for metric, spec in metric_specs.items():
                constraint = _normalize_constraint(
                    str(structure),
                    str(metric),
                    spec,
                    default_kind=default_kind,
                    default_operator=default_operator,
                    default_priority=default_priority,
                )
                if constraint is not None:
                    constraints.append(constraint)

    return constraints


def _constraints_from_list(
    value: Any,
    *,
    default_kind: str,
    default_operator: str,
    default_priority: str,
) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []

    return [
        constraint
        for item in value
        if (
            constraint := _normalize_constraint(
                None,
                None,
                item,
                default_kind=default_kind,
                default_operator=default_operator,
                default_priority=default_priority,
            )
        )
        is not None
    ]


def _collect_constraints(prescription: dict[str, Any]) -> list[dict[str, Any]]:
    constraints: list[dict[str, Any]] = []

    for key in TARGET_KEYS:
        value = prescription.get(key)
        constraints.extend(
            _constraints_from_mapping(
                value,
                default_kind="target",
                default_operator=">=",
                default_priority="high",
            )
        )
        constraints.extend(
            _constraints_from_list(
                value,
                default_kind="target",
                default_operator=">=",
                default_priority="high",
            )
        )

    for key in OAR_KEYS:
        value = prescription.get(key)
        constraints.extend(
            _constraints_from_mapping(
                value,
                default_kind="oar",
                default_operator="<=",
                default_priority="medium",
            )
        )
        constraints.extend(
            _constraints_from_list(
                value,
                default_kind="oar",
                default_operator="<=",
                default_priority="medium",
            )
        )

    constraints.extend(
        _constraints_from_list(
            prescription.get("constraints"),
            default_kind="oar",
            default_operator="<=",
            default_priority="medium",
        )
    )
    return constraints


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


def _violation_type(kind: str, operator: str) -> str:
    if kind == "target" or operator in (">=", ">"):
        return "underdose"
    return "overdose"


def build_constraint_violations(
    dvh_metrics: dict[str, Any],
    prescription: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build constraint violation records from DVH metrics and prescription."""

    violations: list[dict[str, Any]] = []
    for constraint in _collect_constraints(prescription):
        structure = constraint["structure"]
        metric = constraint["metric"]
        operator = constraint["operator"]
        goal = constraint["goal"]
        actual = _metric_actual(dvh_metrics, structure, metric)
        if actual is None or not _violates(actual, goal, operator):
            continue

        severity = _severity(actual, goal)
        violation_type = _violation_type(str(constraint["kind"]), str(operator))
        violations.append(
            {
                "structure": structure,
                "metric": metric,
                "actual": actual,
                "goal": goal,
                "operator": operator,
                "type": violation_type,
                "priority": constraint["priority"],
                "severity": severity,
                "delta": abs(actual - goal),
                "relative_delta": abs(actual - goal) / (abs(goal) if goal != 0 else 1.0),
            }
        )

    return violations


def _evaluation_violations(evaluation: dict[str, Any]) -> list[dict[str, Any]]:
    violations = evaluation.get("constraint_violations", evaluation.get("violations"))
    if isinstance(violations, list):
        return [item for item in violations if isinstance(item, dict)]

    dvh_metrics = evaluation.get("dvh_metrics")
    prescription = evaluation.get("prescription")
    if isinstance(dvh_metrics, dict) and isinstance(prescription, dict):
        return build_constraint_violations(dvh_metrics, prescription)

    return []


def _penalty(violation: dict[str, Any]) -> int:
    severity = str(violation.get("severity", SEVERITY_MILD)).lower()
    priority = str(violation.get("priority", "medium")).lower()

    if severity == SEVERITY_MILD:
        return 5
    if priority == "high" and severity == SEVERITY_SEVERE:
        return 30
    if priority == "high" and severity == SEVERITY_MODERATE:
        return 20
    if priority == "medium" and severity == SEVERITY_SEVERE:
        return 15
    if priority == "medium" and severity == SEVERITY_MODERATE:
        return 10
    if severity == SEVERITY_SEVERE:
        return 15
    if severity == SEVERITY_MODERATE:
        return 10
    return 5


def compute_plan_score(evaluation: dict[str, Any]) -> int:
    """Compute a simple plan score from constraint violations."""

    score = 100 - sum(_penalty(violation) for violation in _evaluation_violations(evaluation))
    return max(0, score)


def _sort_key(violation: dict[str, Any]) -> tuple[int, int, float]:
    priority_rank = {"high": 3, "medium": 2, "low": 1}
    severity_rank = {SEVERITY_SEVERE: 3, SEVERITY_MODERATE: 2, SEVERITY_MILD: 1}
    return (
        priority_rank.get(str(violation.get("priority", "")).lower(), 0),
        severity_rank.get(str(violation.get("severity", "")).lower(), 0),
        float(violation.get("relative_delta", 0.0)),
    )


def summarize_feedback_for_llm(evaluation: dict[str, Any]) -> dict[str, Any]:
    """Summarize evaluation failures into LLM-facing planning feedback."""

    violations = _evaluation_violations(evaluation)
    if not violations:
        return {
            "main_problem": "none",
            "recommended_direction": "当前计划满足约束，保持现有优化方向并避免不必要调整。",
            "avoid": "避免无依据地提高权重、改变已满足结构目标或降低处方剂量。",
            "priority_violations": [],
        }

    sorted_violations = sorted(violations, key=_sort_key, reverse=True)
    primary = sorted_violations[0]
    has_underdose = any(item.get("type") == "underdose" for item in violations)
    has_overdose = any(item.get("type") == "overdose" for item in violations)

    if has_underdose and has_overdose:
        main_problem = "mixed_target_underdose_and_oar_overdose"
        recommended_direction = (
            f"优先处理 {primary['structure']} {primary['metric']} 的 "
            f"{primary['severity']} 级偏差；在提高靶区覆盖和保护 OAR 之间重新分配优化权重。"
        )
        avoid = "避免同时大幅提高相互冲突结构的权重；避免降低处方剂量来掩盖靶区不足。"
    elif has_underdose:
        main_problem = "target_underdose"
        recommended_direction = (
            f"提高 {primary['structure']} 的覆盖相关优化函数权重或目标剂量，"
            "优先修复 D95、D98 等靶区覆盖不足。"
        )
        avoid = "避免继续降低靶区目标剂量或削弱靶区覆盖相关权重。"
    else:
        main_problem = "oar_overdose"
        recommended_direction = (
            f"提高 {primary['structure']} 的限量或降剂量相关优化函数权重，"
            "优先降低超限 OAR 的高剂量体积或最大剂量。"
        )
        avoid = "避免单纯提高靶区权重导致 OAR 剂量进一步升高。"

    priority_violations = [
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
    ]

    return {
        "main_problem": main_problem,
        "recommended_direction": recommended_direction,
        "avoid": avoid,
        "priority_violations": priority_violations,
    }
