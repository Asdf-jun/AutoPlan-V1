"""Call ChatGPT for real runs, or return deterministic mock settings for tests."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import sys
import warnings
from pathlib import Path
from typing import Any

from .check_llm_output import _objective_types, _prescription_dose
from .read_json_files import save_text


TEXT_ONLY_MODEL_HINTS = (
    "embedding",
    "text-embedding",
    "whisper",
    "tts",
    "davinci",
    "curie",
    "babbage",
    "ada",
    "gpt-3.5",
)


def _warn(message: str) -> None:
    warnings.warn(message, RuntimeWarning, stacklevel=2)
    print(f"Warning: {message}", file=sys.stderr)


def _model_may_accept_image(model: str) -> bool:
    normalized = model.lower()
    return not any(hint in normalized for hint in TEXT_ONLY_MODEL_HINTS)


def _image_to_data_url(image_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(image_path)
    if mime_type is None:
        mime_type = "image/png"
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def _build_input(prompt: str, image_path: Path | None) -> list[dict[str, Any]]:
    content: list[dict[str, Any]] = [{"type": "input_text", "text": prompt}]
    if image_path is not None:
        content.append({"type": "input_image", "image_url": _image_to_data_url(image_path)})
    return [{"role": "user", "content": content}]


def _extract_response_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str):
        return output_text
    if isinstance(response, dict) and isinstance(response.get("output_text"), str):
        return response["output_text"]
    return str(response)


def _looks_like_image_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(term in message for term in ("image", "vision", "multimodal")) and any(
        term in message
        for term in ("unsupported", "not support", "does not support", "invalid content type")
    )


def call_real_chatgpt(
    prompt: str,
    image_path: str | Path | None,
    model: str,
    output_raw_path: str | Path,
) -> dict[str, Any]:
    """Call the real OpenAI API and parse the returned JSON.

    The API key is read from OPENAI_API_KEY. The key is never written to disk.
    If image input is unsupported, the function retries with text only.
    """

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Please set it before running run_autoplan_real.py."
        )

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("Please install the openai package: python -m pip install openai") from exc

    raw_path = Path(output_raw_path)
    selected_image = Path(image_path) if image_path else None
    if selected_image is not None and not selected_image.exists():
        _warn(f"CT slice image not found at {selected_image}; sending text-only prompt.")
        selected_image = None
    if selected_image is not None and not _model_may_accept_image(model):
        _warn(f"Model {model!r} is treated as text-only; sending text-only prompt.")
        selected_image = None

    client = OpenAI(api_key=api_key)

    def create_response(with_image: bool) -> Any:
        return client.responses.create(
            model=model,
            input=_build_input(prompt, selected_image if with_image else None),
            text={"format": {"type": "json_object"}},
        )

    try:
        response = create_response(with_image=selected_image is not None)
    except Exception as exc:
        if selected_image is None or not _looks_like_image_error(exc):
            raise
        _warn("Image input failed; retrying with text-only prompt.")
        response = create_response(with_image=False)

    response_text = _extract_response_text(response)
    save_text(response_text, raw_path)

    try:
        parsed = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"ChatGPT response was not valid JSON. Raw response saved to {raw_path}.") from exc

    if not isinstance(parsed, dict):
        raise ValueError(f"ChatGPT response JSON must be an object. Raw response saved to {raw_path}.")
    return parsed


def _first_structure(llm_inputs: dict[str, Any]) -> str:
    prescription = llm_inputs.get("prescription")
    if isinstance(prescription, dict):
        for key in ("targets", "target_constraints"):
            value = prescription.get(key)
            if isinstance(value, dict) and value:
                return str(next(iter(value.keys())))

    ct_info = llm_inputs.get("ct_info")
    if isinstance(ct_info, dict):
        structures = ct_info.get("structures") or ct_info.get("available_structures")
        if isinstance(structures, list) and structures:
            return str(structures[0])

    return "PTV"


def call_mock_chatgpt(llm_inputs: dict[str, Any], iteration: int = 1) -> dict[str, Any]:
    """Return a deterministic mock optimization_settings object for tests."""

    objective_types = sorted(_objective_types(llm_inputs.get("objective_library")))
    objective_type = "SquaredDeviation" if "SquaredDeviation" in objective_types else objective_types[0]
    target_dose = _prescription_dose(llm_inputs.get("prescription")) or 70.0

    return {
        "optimization_settings": {
            "objectives": [
                {
                    "structure": _first_structure(llm_inputs),
                    "objective_type": objective_type,
                    "target_dose": target_dose,
                    "weight": min(100.0, 1.0 + 0.25 * max(iteration - 1, 0)),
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

