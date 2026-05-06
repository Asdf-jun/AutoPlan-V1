"""Validation helpers for LLM optimization_settings JSON."""

from __future__ import annotations

import json
from typing import Any


MIN_WEIGHT = 0.0
MAX_WEIGHT = 100.0


class LLMOutputValidationError(ValueError):
    """Raised when LLM optimization settings are invalid."""


def _as_json_object(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise LLMOutputValidationError(f"LLM output is not valid JSON: {exc}") from exc

    if not isinstance(value, dict):
        raise LLMOutputValidationError("LLM output must be a JSON object.")

    return value


def _extract_settings(llm_output: Any) -> dict[str, Any]:
    output = _as_json_object(llm_output)
    settings = output.get("optimization_settings", output)
    if not isinstance(settings, dict):
        raise LLMOutputValidationError("optimization_settings must be a JSON object.")
    return settings


def _extract_name(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("name", "structure", "id", "label"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                return candidate
    return None


def _collect_structure_names(value: Any) -> set[str]:
    names: set[str] = set()
    if value is None:
        return names
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        named = _extract_name(value)
        if named:
            names.add(named)
        names.update(str(key) for key in value.keys())
        for item in value.values():
            names.update(_collect_structure_names(item))
        return names
    if isinstance(value, (list, tuple, set)):
        for item in value:
            names.update(_collect_structure_names(item))
    return names


def _valid_structure_names(case_inputs: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for key in (
        "structures",
        "target_structures",
        "targets",
        "organs_at_risk",
        "oars",
    ):
        names.update(_collect_structure_names(case_inputs.get(key)))

    ct_info = case_inputs.get("ct_info")
    if isinstance(ct_info, dict):
        for key in ("structures", "target_structures", "organs_at_risk", "oars"):
            names.update(_collect_structure_names(ct_info.get(key)))

    return {name for name in names if name}


def _collect_objective_types(value: Any) -> set[str]:
    objective_types: set[str] = set()
    if value is None:
        return objective_types
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        for key in ("objective_type", "type", "name", "id"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                objective_types.add(candidate)

        for key in ("objective_types", "objectives", "available_objectives", "library"):
            if key in value:
                objective_types.update(_collect_objective_types(value[key]))

        if not objective_types:
            objective_types.update(str(key) for key in value.keys())
        return objective_types
    if isinstance(value, (list, tuple, set)):
        for item in value:
            objective_types.update(_collect_objective_types(item))
    return objective_types


def _prescription_dose(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    if isinstance(value, dict):
        for key in (
            "dose",
            "dose_gy",
            "total_dose",
            "total_dose_gy",
            "prescription_dose",
            "prescription_dose_gy",
            "target_dose",
            "target_dose_gy",
        ):
            dose = _prescription_dose(value.get(key))
            if dose is not None:
                return dose
        for key in ("targets", "target_prescriptions", "prescriptions"):
            nested = value.get(key)
            if nested is not None:
                dose = _prescription_dose(nested)
                if dose is not None:
                    return dose
    if isinstance(value, (list, tuple, set)):
        doses = [
            dose
            for item in value
            if (dose := _prescription_dose(item)) is not None
        ]
        if doses:
            return max(doses)
    return None


def _objective_target_dose(objective: dict[str, Any]) -> float | None:
    for key in ("target_dose", "target_dose_gy", "dose", "dose_gy"):
        if key in objective:
            dose = _prescription_dose(objective[key])
            if dose is not None:
                return dose
    return None


def _weight_range(case_inputs: dict[str, Any]) -> tuple[float, float]:
    range_value = case_inputs.get("weight_range")
    if isinstance(range_value, dict):
        min_weight = float(range_value.get("min", MIN_WEIGHT))
        max_weight = float(range_value.get("max", MAX_WEIGHT))
        return min_weight, max_weight
    if (
        isinstance(range_value, (list, tuple))
        and len(range_value) == 2
        and all(isinstance(item, (int, float)) for item in range_value)
    ):
        return float(range_value[0]), float(range_value[1])
    return MIN_WEIGHT, MAX_WEIGHT


def validate_llm_output(
    llm_output: Any,
    case_inputs: dict[str, Any],
) -> dict[str, Any]:
    """Validate and return the normalized optimization_settings object.

    The validator intentionally checks only the core contract needed at this
    stage: structure names, objective types, weight range, prescription target
    dose floor, and true safety checks.
    """

    settings = _extract_settings(llm_output)
    errors: list[str] = []

    valid_structures = _valid_structure_names(case_inputs)
    valid_objective_types = _collect_objective_types(case_inputs.get("objective_library"))
    prescription_dose = _prescription_dose(case_inputs.get("prescription"))
    min_weight, max_weight = _weight_range(case_inputs)

    objectives = settings.get("objectives")
    if not isinstance(objectives, list) or not objectives:
        errors.append("optimization_settings.objectives must be a non-empty list.")
        objectives = []

    if not valid_structures:
        errors.append("No valid structures were found in case_inputs.")
    if not valid_objective_types:
        errors.append("No objective types were found in objective_library.")
    if prescription_dose is None:
        errors.append("Prescription dose could not be determined.")

    for index, objective in enumerate(objectives):
        if not isinstance(objective, dict):
            errors.append(f"Objective {index} must be a JSON object.")
            continue

        structure = objective.get("structure")
        if not isinstance(structure, str) or structure not in valid_structures:
            errors.append(f"Objective {index} has invalid structure: {structure!r}.")

        objective_type = objective.get("objective_type")
        if (
            not isinstance(objective_type, str)
            or objective_type not in valid_objective_types
        ):
            errors.append(
                f"Objective {index} has invalid objective_type: {objective_type!r}."
            )

        weight = objective.get("weight")
        if not isinstance(weight, (int, float)) or isinstance(weight, bool):
            errors.append(f"Objective {index} weight must be numeric.")
        elif not min_weight <= float(weight) <= max_weight:
            errors.append(
                f"Objective {index} weight {weight!r} is outside "
                f"[{min_weight}, {max_weight}]."
            )

        target_dose = _objective_target_dose(objective)
        if target_dose is None:
            errors.append(f"Objective {index} target_dose is required.")
        elif prescription_dose is not None and target_dose < prescription_dose:
            errors.append(
                f"Objective {index} target_dose {target_dose} is below "
                f"prescription dose {prescription_dose}."
            )

    safety_checks = settings.get("safety_checks")
    if not isinstance(safety_checks, dict) or not safety_checks:
        errors.append("optimization_settings.safety_checks must be a non-empty object.")
    else:
        for key, value in safety_checks.items():
            if value is not True:
                errors.append(f"safety_checks.{key} must be true.")

    if errors:
        raise LLMOutputValidationError("; ".join(errors))

    return settings


def validate_optimization_settings(
    llm_output: Any,
    case_inputs: dict[str, Any],
) -> dict[str, Any]:
    """Alias for callers that prefer the optimization-settings wording."""

    return validate_llm_output(llm_output, case_inputs)
