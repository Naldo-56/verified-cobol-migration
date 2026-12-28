"""Saved attempts: each report is reproducible, and the final version matches."""

import json

import pytest

from compare import build_report
from conftest import ROOT

ATTEMPTS = sorted(p for p in (ROOT / "attempts").iterdir() if p.is_dir())


@pytest.mark.parametrize("attempt", ATTEMPTS, ids=lambda p: p.name)
def test_report_is_reproducible(attempt, cobol_bin, monkeypatch):
    if not (attempt / "loancalc.py").exists():
        pytest.skip("no code was extracted from this attempt")
    monkeypatch.chdir(ROOT)
    saved = json.loads((attempt / "report.json").read_text(encoding="utf-8"))
    rebuilt = build_report(attempt.relative_to(ROOT) / "loancalc.py",
                           ROOT.joinpath("data/loans.txt").relative_to(ROOT),
                           ROOT.joinpath("data/loans.json").relative_to(ROOT),
                           cobol_bin)
    assert rebuilt == saved


def test_first_attempt_is_saved_with_its_prompt():
    first = ROOT / "attempts" / "01"
    for name in ("prompt.md", "response.md", "meta.json", "report.json"):
        assert (first / name).exists(), name
    meta = json.loads((first / "meta.json").read_text(encoding="utf-8"))
    assert meta["round"] == 1 and meta["differences_shown"] == []


def test_final_python_matches_cobol_on_all_loans(cobol_bin, monkeypatch):
    monkeypatch.chdir(ROOT)
    report = build_report(ROOT / "python" / "loancalc.py", ROOT / "data" / "loans.txt",
                          ROOT / "data" / "loans.json", cobol_bin)
    assert report["run"]["outcome"] == "ok"
    assert report["identical_bytes"], report["total"]
    assert report["total"]["loans_matching"] == 300
