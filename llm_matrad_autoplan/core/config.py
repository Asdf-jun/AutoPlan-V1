"""Configuration constants for dose-state JSON generation experiments.

The group modes are intentionally lightweight at this stage. They describe
which input fields should be available for each research condition, but they
do not implement any planning or optimization logic.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroupMode:
    """Input contract for one experimental group mode."""

    name: str
    description: str
    required_input_fields: tuple[str, ...]


GROUP_MODES: dict[str, GroupMode] = {
    "A": GroupMode(
        name="A",
        description="Prescription and structure-only baseline.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
        ),
    ),
    "B": GroupMode(
        name="B",
        description="Adds current dose summary metrics to mode A.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
            "dose_metrics",
        ),
    ),
    "C": GroupMode(
        name="C",
        description="Adds DVH-style dose-state information to mode B.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
            "dose_metrics",
            "dvh_summary",
        ),
    ),
    "D1": GroupMode(
        name="D1",
        description="Single-step feedback mode with optimization history.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
            "dose_metrics",
            "dvh_summary",
            "optimization_history",
        ),
    ),
    "D2": GroupMode(
        name="D2",
        description="Feedback mode with prior LLM response context.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
            "dose_metrics",
            "dvh_summary",
            "optimization_history",
            "previous_llm_outputs",
        ),
    ),
    "D3": GroupMode(
        name="D3",
        description="Full research context with evaluation summaries.",
        required_input_fields=(
            "case_id",
            "prescription",
            "target_structures",
            "organs_at_risk",
            "dose_metrics",
            "dvh_summary",
            "optimization_history",
            "previous_llm_outputs",
            "plan_evaluation_summary",
        ),
    ),
}

GROUP_MODE_INPUT_FIELDS: dict[str, tuple[str, ...]] = {
    mode: config.required_input_fields for mode, config in GROUP_MODES.items()
}


def get_required_fields(mode: str) -> tuple[str, ...]:
    """Return required input field names for a group mode."""

    try:
        return GROUP_MODES[mode].required_input_fields
    except KeyError as exc:
        valid_modes = ", ".join(GROUP_MODES)
        raise ValueError(f"Unknown group mode '{mode}'. Valid modes: {valid_modes}") from exc
