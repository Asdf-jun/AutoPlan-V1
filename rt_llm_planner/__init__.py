"""Utilities for research-oriented LLM dose-state JSON generation."""

from .config import GROUP_MODES, GROUP_MODE_INPUT_FIELDS
from .io_utils import ensure_dir, load_json, read_optional_json, save_json
from .llm_client import build_mock_optimization_settings, generate_optimization_settings
from .llm_output_validator import LLMOutputValidationError, validate_llm_output
from .llm_prompt_builder import build_feedback_prompt, build_initial_planning_prompt

__all__ = [
    "GROUP_MODES",
    "GROUP_MODE_INPUT_FIELDS",
    "LLMOutputValidationError",
    "build_feedback_prompt",
    "build_initial_planning_prompt",
    "build_mock_optimization_settings",
    "ensure_dir",
    "generate_optimization_settings",
    "load_json",
    "read_optional_json",
    "save_json",
    "validate_llm_output",
]

__version__ = "0.1.0"
