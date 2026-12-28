"""The stress run is reproducible and matches the committed summary."""

import json

import stress
from conftest import ROOT


def test_stress_input_is_deterministic():
    assert stress.build(50) == stress.build(50)
    loans = stress.build(1000)
    assert all(len(l["record"]) == 41 for l in loans)
    assert {l["category"] for l in loans} == {"random", "edge", "corrupted"}


def test_stress_report_is_reproducible(cobol_bin, monkeypatch):
    monkeypatch.chdir(ROOT)
    saved = json.loads((ROOT / "results" / "stress.json").read_text(encoding="utf-8"))
    rebuilt = stress.run(ROOT.joinpath("python/loancalc.py").relative_to(ROOT), cobol_bin,
                         saved["count"])
    assert rebuilt == saved
    assert saved["identical_bytes"]
