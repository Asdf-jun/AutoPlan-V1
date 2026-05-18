from __future__ import annotations

from pathlib import Path

from autoplan_core.read_json_files import (
    ensure_folder,
    load_llm_input_folder,
    read_json,
    save_json,
    save_text,
)


def _write_mock_llm_input(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    save_json({"dose_gy": 70.0, "targets": {"PTV": {"D95": {"operator": ">=", "goal": 70.0}}}}, folder / "prescription.json")
    save_json({"structures": ["PTV", "Rectum"], "selected_slice": {"image_path": "ct_slice.png"}}, folder / "ct_info.json")
    save_json({"objective_types": ["SquaredDeviation", "MaxDose"]}, folder / "objective_library.json")
    save_json({"optimization_settings": {"objectives": []}}, folder / "current_objectives.json")
    (folder / "ct_slice.png").write_bytes(b"mock png")
    return folder


def test_json_and_text_helpers(tmp_path: Path) -> None:
    output_dir = ensure_folder(tmp_path / "nested")
    json_path = output_dir / "data.json"
    text_path = output_dir / "note.txt"

    save_json({"中文": "可读", "value": 3}, json_path)
    save_text("hello", text_path)

    assert read_json(json_path)["中文"] == "可读"
    assert text_path.read_text(encoding="utf-8") == "hello"


def test_load_llm_input_folder(tmp_path: Path) -> None:
    input_dir = _write_mock_llm_input(tmp_path / "LLM_Input")

    llm_inputs = load_llm_input_folder(input_dir)

    assert llm_inputs["prescription"]["dose_gy"] == 70.0
    assert llm_inputs["ct_info"]["structures"] == ["PTV", "Rectum"]
    assert llm_inputs["objective_library"]["objective_types"][0] == "SquaredDeviation"
    assert Path(llm_inputs["ct_slice_path"]).name == "ct_slice.png"

