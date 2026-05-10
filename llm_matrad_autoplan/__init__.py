"""LLM-guided matRad auto-planning research toolkit."""

from .core.config import GROUP_MODE_INPUT_FIELDS, GROUP_MODES
from .core.workflow import run_closed_loop, run_feedback_iteration, run_initial_iteration
from .evaluation.plan_evaluator import (
    build_constraint_violations,
    compute_plan_score,
    summarize_feedback_for_llm,
)
from .io.io_utils import ensure_dir, load_json, read_optional_json, save_json
from .llm.client import build_mock_optimization_settings, generate_optimization_settings
from .llm.output_validator import LLMOutputValidationError, validate_llm_output
from .llm.prompt_builder import build_feedback_prompt, build_initial_planning_prompt
from .matrad.bridge import MatRadBridge
from .matrad.result_reader import (
    PlanEvaluationValidationError,
    assert_plan_evaluation_valid,
    read_plan_evaluation,
)

__all__ = [
    "GROUP_MODE_INPUT_FIELDS",
    "GROUP_MODES",
    "LLMOutputValidationError",
    "MatRadBridge",
    "PlanEvaluationValidationError",
    "assert_plan_evaluation_valid",
    "build_constraint_violations",
    "build_feedback_prompt",
    "build_initial_planning_prompt",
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

__version__ = "0.2.0"
