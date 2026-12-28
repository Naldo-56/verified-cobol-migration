"""The page data, model name included, is built from the reports and attempt metadata."""

import json
from decimal import Decimal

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
    meta = json.loads((ROOT / "attempts" / "01" / "meta.json").read_text(encoding="utf-8"))
    assert summary["model"] == meta["model"]
    assert summary["rounds"] == len([p for p in (ROOT / "attempts").iterdir() if p.is_dir()])


def test_every_loan_has_both_schedules(cobol_bin):
    loans = json.loads((DATA / "loans.json").read_text(encoding="utf-8"))
    assert len(loans) == 300
    for loan in loans:
        detail = json.loads((DATA / "loan" / f"{loan['id']}.json").read_text(encoding="utf-8"))
        assert detail["cobol"] and detail["cobol"][0][1:7] == loan["id"]


def test_trap_examples_point_at_real_code_and_loans(cobol_bin):
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    ids = {l["id"] for l in json.loads((DATA / "loans.json").read_text(encoding="utf-8"))}
    assert len(summary["traps"]) == 6
    for trap in summary["traps"]:
        assert trap["loan"] in ids
        for ex in trap["cobol"] + trap["python"]:
            lines = (ROOT / ex["file"]).read_text().splitlines()
            assert ex["code"].splitlines()[0].strip() == lines[ex["line"] - 1].strip()


def test_decimal_default_rounding_is_half_to_even():
    assert Decimal("0.765").quantize(Decimal("0.01")) == Decimal("0.76")
