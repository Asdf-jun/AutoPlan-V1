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

    model_looks_text_only = False
    for hint in TEXT_ONLY_MODEL_HINTS:
        if hint in normalized:
            model_looks_text_only = True
            break

    if model_looks_text_only:
        return False

    return True


def _image_to_data_url(image_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(image_path)
    if mime_type is None:
        mime_type = "image/png"

    image_bytes = image_path.read_bytes()
    encoded_bytes = base64.b64encode(image_bytes)
    encoded_text = encoded_bytes.decode("ascii")

    return f"data:{mime_type};base64,{encoded_text}"


def _build_input(prompt: str, image_path: Path | None) -> list[dict[str, Any]]:
    content: list[dict[str, Any]] = []
    text_item = {"type": "input_text", "text": prompt}
    content.append(text_item)

    if image_path is not None:
        image_url = _image_to_data_url(image_path)
        image_item = {"type": "input_image", "image_url": image_url}
        content.append(image_item)

    return [{"role": "user", "content": content}]


def _extract_response_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str):
        return output_text

    if isinstance(response, dict):
        dict_output_text = response.get("output_text")
        if isinstance(dict_output_text, str):
            return dict_output_text

    return str(response)


def _looks_like_image_error(exc: Exception) -> bool:
    message = str(exc).lower()

    mentions_image = False
    for term in ("image", "vision", "multimodal"):
        if term in message:
            mentions_image = True
            break

    mentions_unsupported = False
    unsupported_terms = (
        "unsupported",
        "not support",
        "does not support",
        "invalid content type",
    )
    for term in unsupported_terms:
        if term in message:
            mentions_unsupported = True
            break

    if mentions_image and mentions_unsupported:
        return True

    return False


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

    # Step 1: Read and validate the API key.
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Please set it before running run_autoplan_real.py."
        )

    # Step 2: Import the OpenAI client only when a real call is requested.
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("Please install the openai package: python -m pip install openai") from exc

    # Step 3: Prepare output path and optional CT image path.
    raw_path = Path(output_raw_path)
    selected_image = None

    if image_path:
        selected_image = Path(image_path)

    image_file_exists = False
    if selected_image is not None:
        if selected_image.exists():
            image_file_exists = True

    if selected_image is not None:
        if not image_file_exists:
            _warn(f"CT slice image not found at {selected_image}; sending text-only prompt.")
            selected_image = None

    model_can_use_image = _model_may_accept_image(model)
    if selected_image is not None:
        if not model_can_use_image:
            _warn(f"Model {model!r} is treated as text-only; sending text-only prompt.")
            selected_image = None

    # Step 4: Create the API client.
    client = OpenAI(api_key=api_key)

    def create_response(with_image: bool) -> Any:
        input_image_path = None

        if with_image:
            input_image_path = selected_image

        request_input = _build_input(prompt, input_image_path)

        return client.responses.create(
            model=model,
            input=request_input,
            text={"format": {"type": "json_object"}},
        )

    # Step 5: Call ChatGPT. If image input fails, retry once with text only.
    try:
        with_image = False
        if selected_image is not None:
            with_image = True

        response = create_response(with_image=with_image)
    except Exception as exc:
        image_error = _looks_like_image_error(exc)
        if selected_image is None:
            raise
        if not image_error:
            raise

        _warn("Image input failed; retrying with text-only prompt.")
        response = create_response(with_image=False)

    # Step 6: Save the raw response text for debugging.
    response_text = _extract_response_text(response)
    save_text(response_text, raw_path)

    # Step 7: Parse the response as JSON and return the JSON object.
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
        structures = ct_info.get("structures")
        if structures is None:
            structures = ct_info.get("available_structures")

        if isinstance(structures, list) and structures:
            return str(structures[0])

    return "PTV"


def call_mock_chatgpt(llm_inputs: dict[str, Any], iteration: int = 1) -> dict[str, Any]:
    """Return a deterministic mock optimization_settings object for tests."""

    # Step 1: Pick an objective type from the input objective library.
    objective_types = sorted(_objective_types(llm_inputs.get("objective_library")))

    if "SquaredDeviation" in objective_types:
        objective_type = "SquaredDeviation"
    else:
        objective_type = objective_types[0]

    # Step 2: Use the prescription dose when available. Otherwise use 70 Gy.
    prescription_dose = _prescription_dose(llm_inputs.get("prescription"))
    if prescription_dose is None:
        target_dose = 70.0
    else:
        target_dose = prescription_dose

    # Step 3: Make the mock weight deterministic across iterations.
    previous_iteration_count = iteration - 1
    if previous_iteration_count < 0:
        previous_iteration_count = 0

    mock_weight = 1.0 + 0.25 * previous_iteration_count
    if mock_weight > 100.0:
        mock_weight = 100.0

    return {
        "optimization_settings": {
            "objectives": [
                {
                    "structure": _first_structure(llm_inputs),
                    "objective_type": objective_type,
                    "target_dose": target_dose,
                    "weight": mock_weight,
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
