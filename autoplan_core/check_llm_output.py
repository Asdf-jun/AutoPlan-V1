"""Validate optimization_settings JSON produced by the LLM."""

from __future__ import annotations

import json
from typing import Any


MIN_WEIGHT = 0.0
MAX_WEIGHT = 100.0


def _as_json_object(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"LLM output is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("LLM output must be a JSON object.")
    return value


def _extract_settings(settings: Any) -> dict[str, Any]:
    data = _as_json_object(settings)
    extracted = data.get("optimization_settings", data)
    if not isinstance(extracted, dict):
        raise ValueError("optimization_settings must be a JSON object.")
    return extracted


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


def _name_from_value(value: Any) -> str | None:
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
        named = _name_from_value(value)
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


def _valid_structures(llm_inputs: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    prescription = llm_inputs.get("prescription")
    if isinstance(prescription, dict):
        for key in ("targets", "target_constraints", "oars", "organs_at_risk", "constraints"):
            names.update(_collect_structure_names(prescription.get(key)))

    ct_info = llm_inputs.get("ct_info")
    if isinstance(ct_info, dict):
        for key in ("available_structures", "structures", "target_structures", "organs_at_risk", "oars"):
            names.update(_collect_structure_names(ct_info.get(key)))

    return {name for name in names if name}


def _objective_types(value: Any) -> set[str]:
    types: set[str] = set()
    if value is None:
        return types
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        for key in ("objective_type", "type", "name", "id"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                types.add(candidate)
        for key in ("objective_types", "objectives", "available_objectives", "library"):
            types.update(_objective_types(value.get(key)))
        if not types:
            types.update(str(key) for key in value.keys())
        return types
    if isinstance(value, (list, tuple, set)):
        for item in value:
            types.update(_objective_types(item))
    return types


def _prescription_dose(value: Any) -> float | None:
    direct = _as_float(value)
    if direct is not None:
        return direct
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
            dose = _prescription_dose(value.get(key))
            if dose is not None:
                return dose
    if isinstance(value, (list, tuple, set)):
        doses = [dose for item in value if (dose := _prescription_dose(item)) is not None]
        if doses:
            return max(doses)
    return None


def _target_dose(objective: dict[str, Any]) -> float | None:
    for key in ("target_dose", "target_dose_gy", "dose", "dose_gy"):
        dose = _prescription_dose(objective.get(key))
        if dose is not None:
            return dose
    return None


def _weight_range(llm_inputs: dict[str, Any]) -> tuple[float, float]:
    value = llm_inputs.get("weight_range")
    if isinstance(value, dict):
        return float(value.get("min", MIN_WEIGHT)), float(value.get("max", MAX_WEIGHT))
    if isinstance(value, (list, tuple)) and len(value) == 2:
        min_weight = _as_float(value[0])
        max_weight = _as_float(value[1])
        if min_weight is not None and max_weight is not None:
            return min_weight, max_weight
    return MIN_WEIGHT, MAX_WEIGHT


def _all_true(value: Any) -> bool:
    if isinstance(value, dict):
        return all(_all_true(item) for item in value.values())
    return value is True


def check_optimization_settings(settings: Any, llm_inputs: dict[str, Any]) -> dict[str, Any]:
    """Validate and return the normalized optimization_settings object."""

    optimization_settings = _extract_settings(settings)
    errors: list[str] = []

    valid_structures = _valid_structures(llm_inputs)
    valid_objective_types = _objective_types(llm_inputs.get("objective_library"))
    prescription_dose = _prescription_dose(llm_inputs.get("prescription"))
    min_weight, max_weight = _weight_range(llm_inputs)

    objectives = optimization_settings.get("objectives")
    if not isinstance(objectives, list) or not objectives:
        errors.append("optimization_settings.objectives must be a non-empty list.")
        objectives = []

    if not valid_structures:
        errors.append("No valid structures were found in prescription or ct_info.")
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
        if not isinstance(objective_type, str) or objective_type not in valid_objective_types:
            errors.append(f"Objective {index} has invalid objective_type: {objective_type!r}.")

        weight = objective.get("weight")
        if not isinstance(weight, (int, float)) or isinstance(weight, bool):
            errors.append(f"Objective {index} weight must be numeric.")
        elif not min_weight <= float(weight) <= max_weight:
            errors.append(
                f"Objective {index} weight {weight!r} is outside [{min_weight}, {max_weight}]."
            )

        dose = _target_dose(objective)
        if dose is None:
            errors.append(f"Objective {index} target_dose is required.")
        elif prescription_dose is not None and dose < prescription_dose:
            errors.append(
                f"Objective {index} target_dose {dose} is below prescription dose {prescription_dose}."
            )

    safety_checks = optimization_settings.get("safety_checks")
    if not isinstance(safety_checks, dict) or not safety_checks:
        errors.append("optimization_settings.safety_checks must be a non-empty object.")
    elif not _all_true(safety_checks):
        errors.append("All safety_checks values must be true.")

    if errors:
        raise ValueError("; ".join(errors))

    return optimization_settings

