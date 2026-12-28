"""Build the 300 test loans from a fixed seed.

Writes data/loans.txt (the COBOL input) and data/loans.json (the same loans
with a category, a visible/hidden split and a readable description).

    python3 tools/generate_loans.py [--out data]
"""

from __future__ import annotations

import argparse
import calendar
import json
import math
import random
import sys
from decimal import Decimal, getcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import InputRecord  # noqa: E402

SEED = 20261228
VISIBLE_TOTAL = 200

CATEGORIES = [
    # key, count, English label, French label
    ("ordinary", 120, "Ordinary", "Ordinaires"),
    ("rounding", 40, "Rounding", "Arrondis"),
    ("zero_rate", 25, "Zero or tiny rate", "Taux nul ou minuscule"),
    ("deferral", 35, "Deferral", "Différé"),
    ("dates", 35, "Dates", "Dates"),
    ("limits", 20, "Limits", "Limites"),
    ("rejected", 25, "Rejected", "Refusés"),
]

getcontext().prec = 60


# ---------------------------------------------------------------- helpers

def fmt_amount(cents: int) -> str:
    return f"{cents:011d}"


def fmt_rate(ten_thousandths: int) -> str:      # yearly %, 2+4 digits
    return f"{ten_thousandths:06d}"


def fmt_ins(ten_thousandths: int) -> str:       # yearly %, 1+4 digits
    return f"{ten_thousandths:05d}"


def fmt_date(y: int, m: int, d: int) -> str:
    return f"{y:04d}{m:02d}{d:02d}"


def loan(amount, rate, term, defer=0, ins=0, start=(2027, 1, 1), note=None):
    """A well-formed loan from integer fields (cents, 1/10000 %)."""
    return {
        "fields": dict(
            amount=fmt_amount(amount), rate=fmt_rate(rate), term=f"{term:03d}",
            defer=f"{defer:02d}", ins_rate=fmt_ins(ins), start=fmt_date(*start),
        ),
        "note": note,
    }


def raw(note, **overrides):
    """A record built from raw strings, used for rejected records."""
    base = loan(1_000_000, 35_000, 120)["fields"]
    base.update(overrides)
    return {"fields": base, "note": note}


def exact_payment(amount_cents: int, rate: int, n: int) -> Decimal:
    """Exact annuity payment in euros, used only to pick near-half-cent cases."""
    a = Decimal(amount_cents) / 100
    r = Decimal(rate) / Decimal(10_000) / 1200
    if r == 0:
        return a / n
    return a * r / (1 - (1 + r) ** -n)


def monthly_rate_units(rate: int) -> int:
    """Monthly rate truncated to 8 decimals, as an integer number of 1e-8."""
    return (rate * 100) // 12


def random_date(rng, y0=2015, y1=2030, max_day=28):
    return (rng.randint(y0, y1), rng.randint(1, 12), rng.randint(1, max_day))
