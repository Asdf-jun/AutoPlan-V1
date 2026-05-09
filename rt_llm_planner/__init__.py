"""Utilities for research-oriented LLM dose-state JSON generation."""

from .config import GROUP_MODES, GROUP_MODE_INPUT_FIELDS
from .io_utils import ensure_dir, load_json, read_optional_json, save_json
from .llm_client import build_mock_optimization_settings, generate_optimization_settings
from .llm_output_validator import LLMOutputValidationError, validate_llm_output
from .llm_prompt_builder import build_feedback_prompt, build_initial_planning_prompt
from .matrad_bridge import MatRadBridge
from .matrad_result_reader import (
    PlanEvaluationValidationError,
    assert_plan_evaluation_valid,
    read_plan_evaluation,
)
from .plan_evaluator import (
    build_constraint_violations,
    compute_plan_score,
    summarize_feedback_for_llm,
)
from .workflow import run_closed_loop, run_feedback_iteration, run_initial_iteration

__all__ = [
    "GROUP_MODES",
    "GROUP_MODE_INPUT_FIELDS",
    "LLMOutputValidationError",
    "MatRadBridge",
    "PlanEvaluationValidationError",
    "assert_plan_evaluation_valid",
    "build_feedback_prompt",
    "build_initial_planning_prompt",
    "build_constraint_violations",
    "build_mock_optimization_settings",
    "compute_plan_score",
    "ensure_dir",
    "generate_optimization_settings",
    "load_json",
    "read_optional_json",
    "read_plan_evaluation",
    "run_closed_loop",
    "run_feedback_iteration",
    "run_initial_iteration",
    "save_json",
    "summarize_feedback_for_llm",
    "validate_llm_output",
]

__version__ = "0.1.0"
