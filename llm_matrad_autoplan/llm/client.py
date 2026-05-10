"""LLM client interface with dry-run and OpenAI API implementations."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import sys
import warnings
from pathlib import Path
from typing import Any

from ..io.io_utils import load_json, save_json
from .output_validator import _collect_objective_types, _prescription_dose

VISION_TEXT_ONLY_HINTS = (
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


def _warn(message: str) -> None:
    warnings.warn(message, RuntimeWarning, stacklevel=2)
    print(f"Warning: {message}", file=sys.stderr)


def model_supports_image_input(model: str) -> bool:
    """Return whether this model name is known to be suitable for image input."""

    normalized = model.lower()
    return not any(hint in normalized for hint in VISION_TEXT_ONLY_HINTS)


def _ct_info_path_from_case_inputs(case_inputs: dict[str, Any]) -> Path | None:
    for key in ("ct_info_json", "ct_info_json_path", "ct_info_path"):
        value = case_inputs.get(key)
        if value:
            return Path(value)
    return None


def _load_ct_info_from_path(path: Path | None) -> tuple[dict[str, Any] | None, Path | None]:
    if path is None:
        return None, None
    if not path.exists():
        _warn(f"ct_info.json not found at {path}; falling back to case_inputs only.")
        return None, None
    data = load_json(path)
    if not isinstance(data, dict):
        _warn(f"ct_info.json at {path} is not a JSON object; ignoring it.")
        return None, path.parent
    return data, path.parent


def _selected_slice_image_path(ct_info: dict[str, Any] | None) -> str | None:
    if not isinstance(ct_info, dict):
        return None
    selected_slice = ct_info.get("selected_slice")
    if isinstance(selected_slice, dict):
        image_path = selected_slice.get("image_path")
        if isinstance(image_path, str) and image_path:
            return image_path
    return None


def _resolve_path(path_value: str | Path, base_dir: Path | None = None) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    if base_dir is not None:
        candidate = base_dir / path
        if candidate.exists():
            return candidate
    return path


def find_ct_image_path(
    case_inputs: dict[str, Any] | None = None,
    *,
    ct_info_path: str | Path | None = None,
) -> Path | None:
    """Find the CT key slice image path from ct_info.json or case inputs."""

    case_inputs = case_inputs or {}
    explicit_ct_info_path = Path(ct_info_path) if ct_info_path else _ct_info_path_from_case_inputs(case_inputs)
    loaded_ct_info, ct_info_base_dir = _load_ct_info_from_path(explicit_ct_info_path)

    ct_info = loaded_ct_info
    if ct_info is None and isinstance(case_inputs.get("ct_info"), dict):
        ct_info = case_inputs["ct_info"]

    candidates: list[tuple[str | Path, Path | None]] = []
    selected_image_path = _selected_slice_image_path(ct_info)
    if selected_image_path:
        candidates.append((selected_image_path, ct_info_base_dir))

    for key in ("ct_slice_path", "ct_slice"):
        value = case_inputs.get(key)
        if isinstance(value, (str, Path)) and value:
            candidates.append((value, None))

    for value, base_dir in candidates:
        path = _resolve_path(value, base_dir)
        if path.exists():
            return path
        _warn(f"CT slice image not found at {path}; trying text-only fallback.")

    return None


def _image_to_data_url(image_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(image_path)
    if mime_type is None:
        mime_type = "image/png"

    with image_path.open("rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")

    return f"data:{mime_type};base64,{encoded}"


def _build_openai_input(
    prompt: str,
    *,
    image_path: Path | None = None,
    image_detail: str = "auto",
) -> list[dict[str, Any]]:
    content: list[dict[str, Any]] = [{"type": "input_text", "text": prompt}]
    if image_path is not None:
        content.append(
            {
                "type": "input_image",
                "image_url": _image_to_data_url(image_path),
                "detail": image_detail,
            }
        )

    return [{"role": "user", "content": content}]


def _extract_response_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str):
        return output_text
    if isinstance(response, dict):
        output_text = response.get("output_text")
        if isinstance(output_text, str):
            return output_text
    return str(response)


def _response_to_jsonable(response: Any) -> Any:
    if hasattr(response, "model_dump"):
        return response.model_dump(mode="json")
    if hasattr(response, "to_dict"):
        return response.to_dict()
    return str(response)


def _save_raw_response(
    response: Any,
    *,
    output_text: str,
    raw_response_path: str | Path | None,
    model: str,
    used_image: bool,
    image_path: Path | None,
) -> None:
    if raw_response_path is None:
        return

    payload = {
        "model": model,
        "used_image": used_image,
        "image_path": str(image_path) if image_path else None,
        "output_text": output_text,
        "response": _response_to_jsonable(response),
    }
    save_json(payload, raw_response_path)


def _parse_json_response(
    response_text: str,
    *,
    raw_response_path: str | Path | None = None,
) -> Any:
    try:
        return json.loads(response_text)
    except json.JSONDecodeError as exc:
        location = f" Raw response saved to {raw_response_path}." if raw_response_path else ""
        raise ValueError(f"OpenAI response was not valid JSON.{location}") from exc


def _looks_like_image_input_error(exc: Exception) -> bool:
    message = str(exc).lower()
    image_terms = ("image", "input_image", "vision", "multimodal")
    unsupported_terms = (
        "unsupported",
        "not support",
        "does not support",
        "invalid content type",
        "text only",
        "only supports text",
    )
    return any(term in message for term in image_terms) and any(
        term in message for term in unsupported_terms
    )


def call_openai_api(
    prompt: str,
    *,
    model: str = "gpt-4.1",
    case_inputs: dict[str, Any] | None = None,
    ct_info_path: str | Path | None = None,
    raw_response_path: str | Path | None = None,
    allow_image: bool = True,
    image_detail: str = "auto",
    json_mode: bool = True,
    **kwargs: Any,
) -> dict[str, Any]:
    """Call the OpenAI Responses API and parse the JSON model output.

    The API key is read from ``OPENAI_API_KEY``. When a CT slice image is
    available and the model appears to support image input, the request is sent
    as text plus one image. If image input is not available or rejected, the
    function retries with text only and prints a warning.
    """

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not set in the environment.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError(
            "The openai package is required for real API calls. "
            "Install it with: python -m pip install openai"
        ) from exc

    client = OpenAI(api_key=api_key)
    image_path: Path | None = None
    used_image = False

    if allow_image:
        image_path = find_ct_image_path(case_inputs, ct_info_path=ct_info_path)
        if image_path is None:
            _warn("No CT key-slice image was found; sending text-only prompt.")
        elif not model_supports_image_input(model):
            _warn(f"Model {model!r} is treated as text-only; sending text-only prompt.")
            image_path = None

    def create_response(with_image: bool) -> Any:
        request_input = _build_openai_input(
            prompt,
            image_path=image_path if with_image else None,
            image_detail=image_detail,
        )
        request_kwargs: dict[str, Any] = {
            "model": model,
            "input": request_input,
        }
        if json_mode:
            request_kwargs["text"] = {"format": {"type": "json_object"}}
        request_kwargs.update(kwargs)
        return client.responses.create(**request_kwargs)

    try:
        response = create_response(with_image=image_path is not None)
        used_image = image_path is not None
    except Exception as exc:
        if image_path is None or not _looks_like_image_input_error(exc):
            raise
        _warn(
            "Image input was rejected by the model or environment; "
            "retrying with text-only prompt."
        )
        response = create_response(with_image=False)
        used_image = False

    output_text = _extract_response_text(response)
    _save_raw_response(
        response,
        output_text=output_text,
        raw_response_path=raw_response_path,
        model=model,
        used_image=used_image,
        image_path=image_path if used_image else None,
    )
    return _parse_json_response(output_text, raw_response_path=raw_response_path)


def call_openai_api_text_only(
    prompt: str,
    *,
    model: str = "gpt-4.1",
    raw_response_path: str | Path | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Convenience wrapper for a real text-only OpenAI API call."""

    return call_openai_api(
        prompt,
        model=model,
        raw_response_path=raw_response_path,
        allow_image=False,
        **kwargs,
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
    return call_openai_api(prompt, model=model, case_inputs=case_inputs, **kwargs)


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
