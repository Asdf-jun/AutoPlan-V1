from pathlib import Path

from llm_matrad_autoplan.io.io_utils import (
    ensure_dir,
    load_json,
    read_optional_json,
    save_json,
)


def test_save_and_load_json_roundtrip(tmp_path: Path) -> None:
    data = {
        "case_id": "demo-001",
        "note": "科研测试",
        "dose_metrics": {"ptv_d95": 70.0, "cord_max": 41.2},
    }
    output_path = tmp_path / "nested" / "dose_state.json"

    returned_path = save_json(data, output_path)

    assert returned_path == output_path
    assert output_path.exists()
    assert load_json(output_path) == data


def test_ensure_dir_creates_nested_directory(tmp_path: Path) -> None:
    directory = tmp_path / "a" / "b" / "c"

    returned_path = ensure_dir(directory)

    assert returned_path == directory
    assert directory.is_dir()


def test_read_optional_json_returns_default_for_missing_file(tmp_path: Path) -> None:
    default = {"status": "missing"}

    result = read_optional_json(tmp_path / "missing.json", default=default)

    assert result is default


def test_read_optional_json_loads_existing_file(tmp_path: Path) -> None:
    data = {"history": [{"iteration": 1, "accepted": True}]}
    input_path = tmp_path / "history.json"
    save_json(data, input_path)

    assert read_optional_json(input_path) == data


def test_read_optional_json_accepts_none_path() -> None:
    default = []

    result = read_optional_json(None, default=default)

    assert result is default
