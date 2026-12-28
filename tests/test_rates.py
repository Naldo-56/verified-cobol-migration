"""Rate refresh: parsing the ECB answer and checking both programs, without network."""

import json
from decimal import Decimal

import pytest

import ecb_rates
from conftest import ROOT

SAMPLE = (
    "KEY,FREQ,TIME_PERIOD,OBS_VALUE,TITLE\n"
    "MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N,M,2026-09,3.62,Cost of borrowing\n"
    "MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N,M,2026-10,3.71,Cost of borrowing\n"
)


def test_parse_takes_the_latest_month():
    assert ecb_rates.parse_csv(SAMPLE) == ("2026-10", Decimal("3.71"), "Cost of borrowing")


@pytest.mark.parametrize("text", ["KEY,TIME_PERIOD,OBS_VALUE\n", SAMPLE.replace("3.71", "45")])
def test_parse_rejects_empty_or_implausible_answers(text):
    with pytest.raises(ValueError):
        ecb_rates.parse_csv(text)


def test_typical_loans_are_valid_records():
    loans = ecb_rates.typical_loans(Decimal("3.71"), "2026-12")
    assert len(loans) == 12
    assert all(l.rate == "037100" and l.start == "20270101" for l in loans)


def test_both_programs_agree_at_a_fixed_rate(cobol_bin):
    result = ecb_rates.check(Decimal("3.71"), "2026-10", cobol_bin,
                             ROOT / "python" / "loancalc.py")
    assert result["identical_bytes"] and result["agree"] == 12


def test_committed_rates_file_is_complete():
    data = json.loads((ROOT / "data" / "rates.json").read_text(encoding="utf-8"))
    assert data["agree"] == data["loans"] == 12
    assert len(data["month"]) == 7 and Decimal(data["rate"]) > 0
