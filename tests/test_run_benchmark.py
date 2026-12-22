import os

import pytest

from run_benchmark import load_api_key_file


def test_load_api_key_file_returns_stripped_key_without_changing_environment(
    monkeypatch, tmp_path
):
    key_file = tmp_path / "model-token.txt"
    key_file.write_text("  one-run-key\n")
    monkeypatch.setenv("OPENAI_API_KEY", "judge-key")

    assert load_api_key_file(key_file) == "one-run-key"
    assert os.environ["OPENAI_API_KEY"] == "judge-key"


def test_load_api_key_file_rejects_empty_file(tmp_path):
    key_file = tmp_path / "empty-token.txt"
    key_file.write_text("\n")

    with pytest.raises(ValueError, match="api-key-file is empty"):
        load_api_key_file(key_file)
