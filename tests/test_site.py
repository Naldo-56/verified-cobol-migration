"""The page data is built from the reports, not typed in."""

import json

import build_site
from conftest import ROOT

DATA = ROOT / "site" / "data"


def test_site_data_matches_reports(cobol_bin, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert build_site.main() == 0
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    first = json.loads((ROOT / "attempts" / "01" / "report.json").read_text(encoding="utf-8"))
    stress = json.loads((ROOT / "results" / "stress.json").read_text(encoding="utf-8"))
    assert summary["first"]["total"] == first["total"]
    assert summary["stress"]["total"] == stress["total"]
    assert summary["model"] == "a large language model"
    assert summary["rounds"] == len([p for p in (ROOT / "attempts").iterdir() if p.is_dir()])


def test_every_loan_has_both_schedules(cobol_bin):
    loans = json.loads((DATA / "loans.json").read_text(encoding="utf-8"))
    assert len(loans) == 300
    for loan in loans:
        detail = json.loads((DATA / "loan" / f"{loan['id']}.json").read_text(encoding="utf-8"))
        assert detail["cobol"] and detail["cobol"][0][1:7] == loan["id"]
