"""Properties of the COBOL results on the 300 test loans, checked independently."""

import json
from decimal import Decimal, getcontext

from conftest import ROOT
from records import parse_output_line

getcontext().prec = 50
LOANS = json.loads((ROOT / "data" / "loans.json").read_text(encoding="utf-8"))["loans"]


def by_loan(lines):
    groups = {}
    for line in lines:
        groups.setdefault(line[1:7], []).append(parse_output_line(line))
    return groups


def test_every_loan_has_one_header_in_input_order(cobol_output):
    ids = [line[1:7] for line in cobol_output if line.startswith("H")]
    assert ids == [loan["id"] for loan in LOANS]


def test_status_matches_category(cobol_output):
    groups = by_loan(cobol_output)
    for loan in LOANS:
        status = groups[loan["id"]][0]["status"]
        if loan["category"] == "rejected":
            assert status != "00", loan
        else:
            assert status == "00", loan


def test_ordinary_payment_close_to_exact_annuity(cobol_output):
    groups = by_loan(cobol_output)
    checked = 0
    for loan in LOANS:
        if loan["category"] != "ordinary":
            continue
        rec = loan["record"]
        amount = Decimal(int(rec[6:17])) / 100
        r = Decimal(int(rec[17:23])) / 10_000 / 1200
        n = int(rec[23:26]) - int(rec[26:28])
        exact = amount * r / (1 - (1 + r) ** -n)
        payment = Decimal(int(groups[loan["id"]][0]["payment"])) / 100
        assert abs(payment - exact) <= Decimal("0.01"), (loan["id"], payment, exact)
        checked += 1
    assert checked == 120


def test_principal_adds_up_and_balance_ends_at_zero(cobol_output):
    groups = by_loan(cobol_output)
    for loan in LOANS:
        lines = groups[loan["id"]]
        if lines[0]["status"] != "00":
            assert len(lines) == 1
            continue
        details = lines[1:]
        assert len(details) == int(loan["record"][23:26])
        assert sum(int(d["principal"]) for d in details) == int(loan["record"][6:17])
        assert details[-1]["balance"] == "0" * 11
