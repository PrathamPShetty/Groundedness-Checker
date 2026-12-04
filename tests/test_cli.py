"""Tests for the command-line entry point."""

import json
from pathlib import Path

import pytest

from groundedness_checker.__main__ import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
POLICY = str(EXAMPLES / "policy.txt")


def test_text_output_runs_and_reports_verdict(capsys):
    exit_code = main(["--reference", POLICY, "--answer", str(EXAMPLES / "supported.txt")])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "[SUPPORTED]" in out


def test_json_output_is_valid_and_structured(capsys):
    exit_code = main(
        ["--reference", POLICY, "--answer", str(EXAMPLES / "partially_supported.txt"), "--json"]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert isinstance(payload, list) and len(payload) == 1
    item = payload[0]
    assert set(item) == {"claim", "verdict", "explanation", "evidence"}
    assert item["verdict"] == "PARTIALLY_SUPPORTED"
    assert item["explanation"]


def test_missing_file_triggers_parser_error():
    with pytest.raises(SystemExit) as excinfo:
        main(["--reference", POLICY, "--answer", str(EXAMPLES / "does_not_exist.txt")])
    assert excinfo.value.code != 0


def test_empty_answer_file_triggers_parser_error(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n\n", encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        main(["--reference", POLICY, "--answer", str(empty)])
    assert excinfo.value.code != 0
