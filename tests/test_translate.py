"""Correction prompts never show hidden loans and stay within 10 differences."""

import json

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
