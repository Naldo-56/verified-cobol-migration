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


# ---------------------------------------------------------------- categories

def ordinary(rng, count):
    out = []
    terms = [60, 84, 120, 180, 240, 300, 360]
    while len(out) < count:
        amount = int(10 ** rng.uniform(4, 5.8)) * 100           # 10k to 630k euros
        if rng.random() < 0.3:
            amount += rng.randint(1, 99)                         # odd cents
        rate = rng.randint(80, 750) * 100                        # 0.80% to 7.50%
        if rng.random() < 0.25:
            rate += rng.randint(1, 99)                           # 3 to 4 decimals
        term = rng.choice(terms) if rng.random() < 0.8 else rng.randint(12, 360)
        defer = 0 if rng.random() < 0.85 else rng.randint(1, min(12, term - 1))
        ins = 0 if rng.random() < 0.3 else rng.randint(5, 40) * 100
        out.append(loan(amount, rate, term, defer, ins, random_date(rng)))
    return out


def rounding(rng, count):
    out = []

    # Insurance lands exactly on half a cent: amount * rate / 1200.
    # In cents that is amount * ins / 12,000,000, so amount * ins must be an
    # odd multiple of 6,000,000.
    while len(out) < 10:
        ins = rng.randint(1, 50_000)
        m = rng.randrange(1, 200, 2)
        if (6_000_000 * m) % ins == 0 and 10_000 <= 6_000_000 * m // ins <= 500_000:
            out.append(loan(6_000_000 * m // ins, rng.randint(100, 900) * 100,
                            rng.randint(6, 60), 0, ins, random_date(rng),
                            note="insurance is exactly half a cent"))

    # First month's interest lands exactly on half a cent: amount * R must be
    # 50,000,000 modulo 100,000,000, with R the truncated monthly rate in 1e-8.
    while len(out) < 20:
        s = rng.randint(1, 100)
        rate = 1200 * s                       # 0.12% steps, so R = 10,000 * s
        r_units = monthly_rate_units(rate)
        g = math.gcd(r_units, 100_000_000)
        if 50_000_000 % g:
            continue
        mod = 100_000_000 // g
        a0 = (50_000_000 // g) * pow(r_units // g, -1, mod) % mod if mod > 1 else 0
        choices = [a for a in range(a0, 500_001, mod) if a >= 10_000]
        if choices:
            out.append(loan(rng.choice(choices), rate, rng.randint(3, 48), 0,
                            rng.choice([0, 0, 1000, 2500]), random_date(rng),
                            note="first interest is exactly half a cent"))

    # Exact annuity payment within 0.02 cent of a half cent.
    while len(out) < 35:
        amount = rng.randint(10_000, 2_000_000)
        rate = rng.randint(50, 150_000)
        term = rng.randint(2, 120)
        p = exact_payment(amount, rate, term) * 100
        if abs((p - int(p)) - Decimal("0.5")) < Decimal("0.02"):
            out.append(loan(amount, rate, term, 0, rng.choice([0, 1500, 3000]),
                            random_date(rng),
                            note="payment is within 0.02 cent of a half cent"))

    # Very small loans with short terms.
    while len(out) < count:
        out.append(loan(rng.randint(10_000, 50_000), rng.randint(100, 200_000),
                        rng.randint(1, 18), 0, rng.choice([0, 3700, 9999]),
                        random_date(rng), note="small amount"))
    return out


def zero_rate(rng, count):
    out = [
        loan(100_001, 0, 2, note="zero rate, payment is exactly half a cent"),
        loan(1_234_565, 0, 10, note="zero rate, payment is exactly half a cent"),
        loan(5_000_000_00, 0, 360, note="zero rate, largest amount"),
        loan(99_999, 0, 7, start=(2028, 1, 31), note="zero rate, odd division"),
        loan(30_000_00, 0, 24, 6, 2500, note="zero rate with deferral"),
        loan(10_000, 0, 1, note="zero rate, one month"),
        loan(25_000_00, 0, 3, 0, 4000, note="zero rate with insurance"),
        loan(77_777_77, 0, 36, note="zero rate, repeating digits"),
    ]
    tiny = [1, 2, 11, 12, 13, 25, 99, 100, 101, 600, 1199, 1200, 1201, 5000, 9999,
            150, 333]
    for rate in tiny:
        if len(out) >= count:
            break
        out.append(loan(rng.randint(100_00, 900_000_00), rate,
                        rng.choice([12, 60, 120, 240, 360, rng.randint(2, 360)]),
                        0, rng.choice([0, 0, 2000]), random_date(rng),
                        note=f"tiny rate {Decimal(rate) / 10000}%"))
    return out[:count]


def deferral(rng, count):
    out = [
        loan(10_000_00, 3_0000, 2, 1, note="deferral of term minus 1"),
        loan(50_000_00, 4_5000, 13, 12, 3000, note="deferral of term minus 1"),
        loan(250_000_00, 3_8000, 100, 99, 2000, note="deferral of term minus 1"),
        loan(400_000_00, 2_9000, 360, 99, 3600, note="longest deferral"),
        loan(80_000_00, 0, 60, 12, note="deferral with zero rate"),
        loan(500_00, 19_9999, 25, 24, note="small loan, deferral of term minus 1"),
    ]
    while len(out) < count:
        term = rng.choice([24, 60, 120, 180, 240, 300, rng.randint(3, 360)])
        defer = rng.randint(1, min(99, term - 1))
        out.append(loan(rng.randint(5_000_00, 700_000_00), rng.randint(50, 900) * 100,
                        term, defer, rng.choice([0, 1500, 3000, 4500]),
                        random_date(rng)))
    return out


def dates(rng, count):
    fixed = [
        ((2028, 1, 31), 14, "starts on the 31st, goes through 29 February 2028"),
        ((2027, 1, 31), 14, "starts on the 31st, goes through 28 February 2027"),
        ((2027, 1, 30), 3, "starts on the 30th"),
        ((2027, 1, 29), 3, "starts on the 29th, February 2027 has 28 days"),
        ((2028, 1, 29), 3, "starts on the 29th in a leap year"),
        ((2024, 2, 29), 24, "starts on 29 February"),
        ((2000, 2, 29), 48, "29 February 2000, divisible by 400"),
        ((1996, 2, 29), 12, "29 February 1996"),
        ((2099, 12, 31), 3, "crosses into 2100, which is not a leap year"),
        ((2099, 1, 31), 360, "runs from 2099 to 2129"),
        ((2099, 11, 29), 6, "29th, February 2100 has 28 days"),
        ((1950, 1, 1), 12, "earliest accepted year"),
        ((2027, 12, 15), 2, "year change on the first instalment"),
        ((2027, 11, 30), 4, "30th across a year change and February"),
        ((2026, 8, 31), 24, "31st with many short months"),
        ((2095, 3, 31), 120, "crosses 2096 (leap) and 2100 (not leap)"),
        ((1999, 12, 31), 3, "crosses into 2000"),
        ((2027, 4, 30), 12, "starts on the last day of a 30-day month"),
        ((2027, 2, 28), 12, "starts on 28 February"),
        ((2031, 10, 31), 6, "31st, every second month is short"),
    ]
    out = []
    for start, term, note in fixed:
        out.append(loan(rng.randint(2_000_00, 300_000_00), rng.randint(100, 600) * 100,
                        term, 0, rng.choice([0, 2000]), start, note=note))
    while len(out) < count:
        y = rng.randint(1950, 2099)
        m = rng.randint(1, 12)
        d = rng.choice([29, 30, 31])
        d = min(d, calendar.monthrange(y, m)[1])
        term = rng.randint(2, 360)
        out.append(loan(rng.randint(2_000_00, 300_000_00), rng.randint(100, 600) * 100,
                        term, rng.choice([0, 0, rng.randint(1, min(99, term - 1))]),
                        rng.choice([0, 2000]), (y, m, d),
                        note="starts at the end of a month"))
    return out


def limits(rng, count):
    out = [
        loan(100_00, 5_0000, 1, note="smallest amount, one month"),
        loan(100_00, 0, 360, note="smallest amount, zero rate, 360 months"),
        loan(100_00, 20_0000, 360, 0, 5_0000, note="smallest amount, highest rates"),
        loan(5_000_000_00, 20_0000, 360, 0, 5_0000,
             note="largest amount, highest rates, longest term"),
        loan(5_000_000_00, 3_5000, 1, note="largest amount, one month"),
        loan(5_000_000_00, 0, 1, note="largest amount, zero rate, one month"),
        loan(5_000_000_00, 1, 360, 99, 1, note="largest amount, smallest rates"),
        loan(250_000_00, 20_0000, 240, note="rate exactly 20%"),
        loan(250_000_00, 4_0000, 240, 0, 5_0000, note="insurance exactly 5%"),
        loan(100_00, 20_0000, 1, 0, 5_0000, note="smallest amount, highest rates, one month"),
        loan(1_000_00, 6_0000, 360, 0, 0, (2099, 12, 31), note="latest start date"),
        loan(1_000_00, 6_0000, 360, 0, 0, (1950, 1, 1), note="earliest start date"),
        loan(100_00, 1, 1, note="smallest amount, smallest rate"),
        loan(4_999_999_99, 19_9999, 359, 98, 4_9999, note="just inside every limit"),
        loan(100_01, 12_3456, 2, 1, 1234, note="just above the smallest amount"),
        loan(5_000_000_00, 20_0000, 360, 99, 5_0000, note="every field at its maximum"),
        loan(1_000_000_00, 7_5000, 360, note="360 months"),
        loan(1_000_000_00, 7_5000, 1, note="1 month"),
        loan(5_000_000_00, 0, 360, 99, 5_0000, note="largest amount, zero rate, longest deferral"),
        loan(2_500_000_00, 10_0000, 180, 0, 2_5000, note="half of every limit"),
    ]
    return out[:count]


def rejected(rng, count):
    out = [
        # 10: non-numeric fields
        raw("amount contains letters", amount="ABCDEFGHIJK"),
        raw("rate contains a space", rate="03 500"),
        raw("term contains a letter", term="12O"),
        raw("insurance rate has a decimal point", ins_rate="0.300"),
        raw("date has dashes", start="2027-1-1"),
        # 20: amount out of range
        raw("amount 99.99", amount=fmt_amount(99_99)),
        raw("amount zero", amount=fmt_amount(0)),
        raw("amount 5,000,000.01", amount=fmt_amount(5_000_000_01)),
        # 25: rate too high
        raw("rate 20.0001%", rate=fmt_rate(20_0001)),
        raw("insurance rate 5.0001%", ins_rate=fmt_ins(5_0001)),
        raw("rate 99.9999%", rate=fmt_rate(99_9999)),
        # 30: term out of range
        raw("term 0", term="000"),
        raw("term 361", term="361"),
        raw("term 999", term="999", defer="99"),
        # 40: deferral too long
        raw("deferral equals the term", term="012", defer="12"),
        raw("deferral longer than the term", term="006", defer="07"),
        # 50: date
        raw("month 13", start="20271301"),
        raw("day 0", start="20270100"),
        raw("29 February in a non-leap year", start="20270229"),
        raw("year 1949", start="19491231"),
        raw("29 February 2100, not a leap year", start="21000229"),
        # several errors: the first check wins
        raw("letters in the rate and an invalid date", rate="ABCDEF", start="20271345"),
        raw("amount too small and rate too high", amount=fmt_amount(50_00),
            rate=fmt_rate(25_0000)),
        raw("rate too high, term 0 and deferral too long", rate=fmt_rate(30_0000),
            term="000", defer="05"),
        raw("deferral too long and 31 April", term="010", defer="10", start="20270431"),
    ]
    return out[:count]


BUILDERS = {
    "ordinary": ordinary, "rounding": rounding, "zero_rate": zero_rate,
    "deferral": deferral, "dates": dates, "limits": limits, "rejected": rejected,
}


# ---------------------------------------------------------------- descriptions

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
             "août", "septembre", "octobre", "novembre", "décembre"]


def _num(text: str, decimals: int) -> Decimal | None:
    return Decimal(int(text)) / (10 ** decimals) if text.isdigit() else None


def _money(value: Decimal, lang: str) -> str:
    s = f"{value:,.2f}"
    if lang == "fr":
        s = s.replace(",", " ").replace(".", ",")
        return f"{s} €"
    return f"€{s}"


def _pct(value: Decimal, lang: str) -> str:
    s = format(value.normalize(), "f") if value else "0"
    return (s.replace(".", ",") + " %") if lang == "fr" else s + "%"


def describe(f: dict[str, str], lang: str) -> str | None:
    amount, rate = _num(f["amount"], 2), _num(f["rate"], 4)
    ins = _num(f["ins_rate"], 4)
    if None in (amount, rate, ins) or not (f["term"].isdigit() and f["defer"].isdigit()
                                           and f["start"].isdigit()):
        return None
    term, defer = int(f["term"]), int(f["defer"])
    y, m, d = int(f["start"][:4]), int(f["start"][4:6]), int(f["start"][6:])
    month_ok = 1 <= m <= 12
    if lang == "fr":
        start = f"{d} {MONTHS_FR[m - 1]} {y}" if month_ok else f["start"]
        text = f"{_money(amount, lang)} sur {term} mois à {_pct(rate, lang)}"
        if defer:
            text += f", {defer} mois de différé"
        if ins:
            text += f", assurance {_pct(ins, lang)}"
        return text + f", début le {start}"
    start = f"{d} {MONTHS_EN[m - 1]} {y}" if month_ok else f["start"]
    text = f"{_money(amount, lang)} over {term} months at {_pct(rate, lang)}"
    if defer:
        text += f", {defer} months interest-only"
    if ins:
        text += f", insurance {_pct(ins, lang)}"
    return text + f", starts {start}"


# ---------------------------------------------------------------- main

def visible_quota(counts: dict[str, int]) -> dict[str, int]:
    """Split each category in the same proportion, totalling VISIBLE_TOTAL."""
    total = sum(counts.values())
    exact = {k: Decimal(c * VISIBLE_TOTAL) / total for k, c in counts.items()}
    quota = {k: int(v) for k, v in exact.items()}
    leftover = VISIBLE_TOTAL - sum(quota.values())
    for k in sorted(exact, key=lambda k: (exact[k] - quota[k], k), reverse=True)[:leftover]:
        quota[k] += 1
    return quota


def build():
    rng = random.Random(SEED)
    pool = []
    for key, count, _, _ in CATEGORIES:
        items = BUILDERS[key](rng, count)
        if len(items) != count:
            raise SystemExit(f"{key}: built {len(items)} loans, expected {count}")
        for item in items:
            item["category"] = key
        pool.extend(items)

    quota = visible_quota({k: c for k, c, _, _ in CATEGORIES})
    for key, _, _, _ in CATEGORIES:
        members = [p for p in pool if p["category"] == key]
        order = list(range(len(members)))
        rng.shuffle(order)
        for rank, idx in enumerate(order):
            members[idx]["split"] = "visible" if rank < quota[key] else "hidden"

    rng.shuffle(pool)
    loans = []
    for n, item in enumerate(pool, start=1):
        rec = InputRecord(id=f"L{n:05d}", **item["fields"])
        loans.append({
            "id": rec.id,
            "category": item["category"],
            "split": item["split"],
            "record": rec.line(),
            "note": item["note"],
            "description": {"en": describe(item["fields"], "en"),
                            "fr": describe(item["fields"], "fr")},
        })
    return loans


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="data", help="output folder")
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    loans = build()
    (out / "loans.txt").write_text("".join(l["record"] + "\n" for l in loans),
                                   encoding="ascii")
    meta = {
        "seed": SEED,
        "categories": [{"key": k, "count": c, "label": {"en": en, "fr": fr}}
                       for k, c, en, fr in CATEGORIES],
        "loans": loans,
    }
    (out / "loans.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n",
                                    encoding="utf-8")
    print(f"wrote {len(loans)} loans to {out}/loans.txt and {out}/loans.json")


if __name__ == "__main__":
    main()
