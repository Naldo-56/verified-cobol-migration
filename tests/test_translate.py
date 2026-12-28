"""Correction prompts never show hidden loans, and the model id comes from the command."""

import json

import pytest

import translate
from conftest import ROOT

LOANS = {l["id"]: l for l in
         json.loads((ROOT / "data" / "loans.json").read_text(encoding="utf-8"))["loans"]}


def fake_report():
    diffs = [{"loan": l["id"], "category": l["category"], "split": l["split"], "line": 1,
              "kind": "changed", "expected": "x", "actual": "y", "fields": []}
             for l in LOANS.values()]
    return {"differences": diffs, "run": {"outcome": "ok"}}


def test_only_visible_loans_and_at_most_ten():
    chosen = translate.pick_differences(fake_report(), LOANS)
    assert len(chosen) == 10
    assert all(LOANS[d["loan"]]["split"] == "visible" for d in chosen)
    assert len({d["category"] for d in chosen}) == 7      # spread over categories


def test_prompt_contains_no_hidden_record(tmp_path):
    prev = tmp_path / "loancalc.py"
    prev.write_text("print('hello')\n")
    prompt, shown = translate.correction_prompt(prev, fake_report())
    for loan in LOANS.values():
        if loan["split"] == "hidden":
            assert loan["record"] not in prompt


def test_first_prompt_is_the_brief_prompt_plus_cobol_only():
    prompt = translate.first_prompt()
    assert prompt.startswith("Translate this COBOL program to Python 3.12.")
    assert prompt.endswith((ROOT / "cobol" / "LOANCALC.cbl").read_text())


def test_extract_code():
    assert translate.extract_code("```python\nx = 1\n```") == "x = 1\n"
    assert translate.extract_code("no code here") is None


def test_model_id_comes_from_the_command():
    assert translate.model_id(["cli", "-p", "--model", "m-1", "--json"]) == "m-1"
    assert translate.model_id(["cli", "--model=m-2"]) == "m-2"


def test_missing_model_id_fails_clearly():
    with pytest.raises(SystemExit, match="--model ID"):
        translate.model_id(["cli", "-p"])


def test_model_id_must_match_the_model_that_answered():
    usage = {"modelUsage": {"small": {"outputTokens": 24}, "m-1": {"outputTokens": 14979}}}
    translate.check_model_id("m-1", usage)
    translate.check_model_id("m-1", None)
    with pytest.raises(SystemExit, match="not 'small'"):
        translate.check_model_id("small", usage)
