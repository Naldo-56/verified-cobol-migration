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
