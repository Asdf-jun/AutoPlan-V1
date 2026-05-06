"""LLM client interface with a dry-run implementation."""

from __future__ import annotations

from typing import Any

from .llm_output_validator import _collect_objective_types, _prescription_dose


def _first_item(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("name", "structure", "id", "label"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                return candidate
        for key in value.keys():
            return str(key)
    if isinstance(value, (list, tuple, set)):
        for item in value:
            candidate = _first_item(item)
            if candidate:
                return candidate
    return None


def _first_structure(case_inputs: dict[str, Any]) -> str:
    for key in ("target_structures", "targets", "structures", "organs_at_risk", "oars"):
        candidate = _first_item(case_inputs.get(key))
        if candidate:
            return candidate

    ct_info = case_inputs.get("ct_info")
    if isinstance(ct_info, dict):
        for key in ("target_structures", "structures", "organs_at_risk", "oars"):
            candidate = _first_item(ct_info.get(key))
            if candidate:
                return candidate

    return "PTV"


def build_mock_optimization_settings(
    case_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return deterministic mock optimization_settings for dry runs."""

    case_inputs = case_inputs or {}
    objective_types = sorted(_collect_objective_types(case_inputs.get("objective_library")))
    objective_type = objective_types[0] if objective_types else "SquaredDeviation"
    target_dose = _prescription_dose(case_inputs.get("prescription")) or 60.0

    return {
        "optimization_settings": {
            "objectives": [
                {
                    "structure": _first_structure(case_inputs),
                    "objective_type": objective_type,
                    "target_dose": target_dose,
                    "weight": 1.0,
                }
            ],
            "safety_checks": {
                "all_structures_verified": True,
                "objectives_from_library": True,
                "weights_in_range": True,
                "target_dose_not_below_prescription": True,
                "research_use_only": True,
            },
        }
    }


def call_openai_api(
    prompt: str,
    *,
    model: str = "gpt-4.1",
    **kwargs: Any,
) -> dict[str, Any]:
    """Placeholder for a future real OpenAI API call."""

    raise NotImplementedError(
        "Real OpenAI API calls are reserved for a later stage. "
        "Use dry_run=True in this stage."
    )


def generate_optimization_settings(
    prompt: str,
    case_inputs: dict[str, Any] | None = None,
    *,
    dry_run: bool = True,
    model: str = "gpt-4.1",
    **kwargs: Any,
) -> dict[str, Any]:
    """Generate optimization settings, using a mock response in dry-run mode."""

    if dry_run:
        return build_mock_optimization_settings(case_inputs)
    return call_openai_api(prompt, model=model, **kwargs)


def call_llm(
    prompt: str,
    case_inputs: dict[str, Any] | None = None,
    *,
    dry_run: bool = True,
    model: str = "gpt-4.1",
    **kwargs: Any,
) -> dict[str, Any]:
    """Compatibility alias for the current LLM entrypoint."""

    return generate_optimization_settings(
        prompt,
        case_inputs,
        dry_run=dry_run,
        model=model,
        **kwargs,
    )
