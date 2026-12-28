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
