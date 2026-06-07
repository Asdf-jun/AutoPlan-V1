"""Validate optimization_settings JSON produced by the LLM."""

from __future__ import annotations

import json
from typing import Any


MIN_WEIGHT = 0.0
MAX_WEIGHT = 100.0


def _as_json_object(value: Any) -> dict[str, Any]:
    """Convert a JSON string or dict into a JSON object."""

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"LLM output is not valid JSON: {exc}") from exc

    if not isinstance(value, dict):
        raise ValueError("LLM output must be a JSON object.")

    return value


def _extract_settings(settings: Any) -> dict[str, Any]:
    """Accept either the full LLM response or the optimization_settings object."""

    data = _as_json_object(settings)
    extracted = data.get("optimization_settings", data)

    if not isinstance(extracted, dict):
        raise ValueError("optimization_settings must be a JSON object.")

    return extracted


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


def _name_from_value(value: Any) -> str | None:
    """Find a structure name inside a string or small JSON object."""

    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        for key in ("name", "structure", "id", "label"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                return candidate

    return None


def _collect_structure_names(value: Any) -> set[str]:
    """Recursively collect possible structure names from JSON-like data."""

    names: set[str] = set()

    if value is None:
        return names

    if isinstance(value, str):
        names.add(value)
        return names

    if isinstance(value, dict):
        named_value = _name_from_value(value)
        if named_value:
            names.add(named_value)

        for key in value.keys():
            names.add(str(key))

        for item in value.values():
            child_names = _collect_structure_names(item)
            for child_name in child_names:
                names.add(child_name)

        return names

    if isinstance(value, (list, tuple, set)):
        for item in value:
            child_names = _collect_structure_names(item)
            for child_name in child_names:
                names.add(child_name)

    return names


def _valid_structures(llm_inputs: dict[str, Any]) -> set[str]:
    """Collect all structure names allowed by prescription and ct_info."""

    names: set[str] = set()

    prescription = llm_inputs.get("prescription")
    if isinstance(prescription, dict):
        prescription_sections = (
            "targets",
            "target_constraints",
            "oars",
            "organs_at_risk",
            "constraints",
        )
        for key in prescription_sections:
            section_names = _collect_structure_names(prescription.get(key))
            for structure_name in section_names:
                names.add(structure_name)

    ct_info = llm_inputs.get("ct_info")
    if isinstance(ct_info, dict):
        ct_info_sections = (
            "available_structures",
            "structures",
            "target_structures",
            "organs_at_risk",
            "oars",
        )
        for key in ct_info_sections:
            section_names = _collect_structure_names(ct_info.get(key))
            for structure_name in section_names:
                names.add(structure_name)

    cleaned_names: set[str] = set()
    for name in names:
        if name:
            cleaned_names.add(name)

    return cleaned_names


def _objective_types(value: Any) -> set[str]:
    """Collect objective type names from the objective library."""

    types: set[str] = set()

    if value is None:
        return types

    if isinstance(value, str):
        types.add(value)
        return types

    if isinstance(value, dict):
        name_keys = ("objective_type", "type", "name", "id")
        for key in name_keys:
            candidate = value.get(key)
            if isinstance(candidate, str):
                types.add(candidate)

        nested_keys = ("objective_types", "objectives", "available_objectives", "library")
        for key in nested_keys:
            nested_types = _objective_types(value.get(key))
            for objective_type in nested_types:
                types.add(objective_type)

        if not types:
            for key in value.keys():
                types.add(str(key))

        return types

    if isinstance(value, (list, tuple, set)):
        for item in value:
            nested_types = _objective_types(item)
            for objective_type in nested_types:
                types.add(objective_type)

    return types


def _prescription_dose(value: Any) -> float | None:
    """Find the prescription dose from flexible JSON shapes."""

    direct_dose = _as_float(value)
    if direct_dose is not None:
        return direct_dose

    if isinstance(value, dict):
        dose_keys = (
            "dose",
            "dose_gy",
            "total_dose",
            "total_dose_gy",
            "prescription_dose",
            "prescription_dose_gy",
            "target_dose",
            "target_dose_gy",
        )
        for key in dose_keys:
            dose = _prescription_dose(value.get(key))
            if dose is not None:
                return dose

        nested_keys = ("targets", "target_prescriptions", "prescriptions")
        for key in nested_keys:
            dose = _prescription_dose(value.get(key))
            if dose is not None:
                return dose

    if isinstance(value, (list, tuple, set)):
        doses: list[float] = []
        for item in value:
            dose = _prescription_dose(item)
            if dose is not None:
                doses.append(dose)

        if doses:
            return max(doses)

    return None


def _target_dose(objective: dict[str, Any]) -> float | None:
    """Read the target dose from one objective."""

    for key in ("target_dose", "target_dose_gy", "dose", "dose_gy"):
        dose = _prescription_dose(objective.get(key))
        if dose is not None:
            return dose

    return None


def _weight_range(llm_inputs: dict[str, Any]) -> tuple[float, float]:
    """Read the allowed weight range from llm_inputs."""

    value = llm_inputs.get("weight_range")

    if isinstance(value, dict):
        min_value = value.get("min", MIN_WEIGHT)
        max_value = value.get("max", MAX_WEIGHT)
        return float(min_value), float(max_value)

    if isinstance(value, (list, tuple)):
        if len(value) == 2:
            min_weight = _as_float(value[0])
            max_weight = _as_float(value[1])
            if min_weight is not None:
                if max_weight is not None:
                    return min_weight, max_weight

    return MIN_WEIGHT, MAX_WEIGHT


def _all_true(value: Any) -> bool:
    """Return True only when every leaf value is the boolean True."""

    if isinstance(value, dict):
        for item in value.values():
            if not _all_true(item):
                return False
        return True

    if value is True:
        return True

    return False


def check_optimization_settings(settings: Any, llm_inputs: dict[str, Any]) -> dict[str, Any]:
    """Validate and return the normalized optimization_settings object."""

    # Step 1: Normalize the LLM response into an optimization_settings dict.
    optimization_settings = _extract_settings(settings)
    errors: list[str] = []

    # Step 2: Collect validation references from the input files.
    valid_structures = _valid_structures(llm_inputs)
    valid_objective_types = _objective_types(llm_inputs.get("objective_library"))
    prescription_dose = _prescription_dose(llm_inputs.get("prescription"))
    min_weight, max_weight = _weight_range(llm_inputs)

    # Step 3: Read the objective list.
    objectives = optimization_settings.get("objectives")
    if not isinstance(objectives, list):
        errors.append("optimization_settings.objectives must be a non-empty list.")
        objectives = []
    else:
        if not objectives:
            errors.append("optimization_settings.objectives must be a non-empty list.")

    if not valid_structures:
        errors.append("No valid structures were found in prescription or ct_info.")

    if not valid_objective_types:
        errors.append("No objective types were found in objective_library.")

    if prescription_dose is None:
        errors.append("Prescription dose could not be determined.")

    # Step 4: Validate each objective.
    for index, objective in enumerate(objectives):
        if not isinstance(objective, dict):
            errors.append(f"Objective {index} must be a JSON object.")
            continue

        structure = objective.get("structure")
        if not isinstance(structure, str):
            errors.append(f"Objective {index} has invalid structure: {structure!r}.")
        else:
            if structure not in valid_structures:
                errors.append(f"Objective {index} has invalid structure: {structure!r}.")

        objective_type = objective.get("objective_type")
        if not isinstance(objective_type, str):
            errors.append(f"Objective {index} has invalid objective_type: {objective_type!r}.")
        else:
            if objective_type not in valid_objective_types:
                errors.append(f"Objective {index} has invalid objective_type: {objective_type!r}.")

        weight = objective.get("weight")
        if isinstance(weight, bool):
            errors.append(f"Objective {index} weight must be numeric.")
        elif not isinstance(weight, (int, float)):
            errors.append(f"Objective {index} weight must be numeric.")
        else:
            weight_value = float(weight)
            if weight_value < min_weight:
                errors.append(
                    f"Objective {index} weight {weight!r} is outside [{min_weight}, {max_weight}]."
                )
            elif weight_value > max_weight:
                errors.append(
                    f"Objective {index} weight {weight!r} is outside [{min_weight}, {max_weight}]."
                )

        dose = _target_dose(objective)
        if dose is None:
            errors.append(f"Objective {index} target_dose is required.")
        else:
            if prescription_dose is not None:
                if dose < prescription_dose:
                    errors.append(
                        f"Objective {index} target_dose {dose} is below prescription dose {prescription_dose}."
                    )

    # Step 5: Validate safety checks.
    safety_checks = optimization_settings.get("safety_checks")
    if not isinstance(safety_checks, dict):
        errors.append("optimization_settings.safety_checks must be a non-empty object.")
    else:
        if not safety_checks:
            errors.append("optimization_settings.safety_checks must be a non-empty object.")
        elif not _all_true(safety_checks):
            errors.append("All safety_checks values must be true.")

    if errors:
        raise ValueError("; ".join(errors))

    return optimization_settings
