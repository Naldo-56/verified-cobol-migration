"""Monthly rate refresh: latest euro-area mortgage rate, run on 12 typical loans.

    python3 tools/ecb_rates.py            # writes data/rates.json

Fetches the European Central Bank's "cost of borrowing for households for
house purchase" (MIR dataset, no API key), builds 12 typical loans at that
rate, runs both programs and compares them. If the API fails or the programs
disagree, it exits with an error and writes nothing.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import tempfile
import time
import urllib.request
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import compare_outputs, run_candidate, run_cobol
from records import InputRecord, parse_output_line

ROOT = Path(__file__).resolve().parent.parent
API = "https://data-api.ecb.europa.eu/service/data"
SERIES = "MIR/M.U2.B.A2C.AM.R.A.2250.EUR.N"
SOURCE = "European Central Bank, MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N"
OUT = ROOT / "data" / "rates.json"

# (amount in euros, term in months, deferral in months, insurance in % a year)
TYPICAL = [
    (150_000, 180, 0, "0"), (150_000, 240, 0, "0.25"), (150_000, 300, 0, "0"),
    (200_000, 180, 0, "0.30"), (200_000, 240, 0, "0"), (200_000, 300, 6, "0.30"),
    (250_000, 240, 0, "0.20"), (250_000, 300, 0, "0"), (250_000, 360, 12, "0.25"),
    (300_000, 240, 0, "0"), (300_000, 300, 0, "0.35"), (300_000, 360, 0, "0.20"),
]


def parse_csv(text: str) -> tuple[str, Decimal, str]:
    """Return (month, rate, title) of the latest observation in an ECB CSV answer."""
    rows = [r for r in csv.DictReader(io.StringIO(text)) if r.get("OBS_VALUE")]
    if not rows:
        raise ValueError("no observation in the ECB answer")
    last = max(rows, key=lambda r: r["TIME_PERIOD"])
    rate = Decimal(last["OBS_VALUE"])
    if not Decimal("0") < rate < Decimal("20"):
        raise ValueError(f"implausible rate {rate}")
    return last["TIME_PERIOD"], rate, last.get("TITLE", "")


def fetch(timeout: int = 120, tries: int = 3) -> tuple[str, Decimal, str]:
    url = f"{API}/{SERIES}?lastNObservations=1&format=csvdata"
    req = urllib.request.Request(url, headers={"Accept": "text/csv",
                                               "User-Agent": "verified-cobol-migration"})
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return parse_csv(res.read().decode("utf-8"))
        except OSError as exc:
            if attempt == tries:
                raise
            print(f"ECB API try {attempt} failed ({exc}), retrying", file=sys.stderr)
            time.sleep(30)


def typical_loans(rate: Decimal, month: str) -> list[InputRecord]:
    """12 typical loans at `rate`, starting on the 1st of the month after `month`."""
    y, m = int(month[:4]), int(month[5:7])
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    rate_units = int((rate * 10_000).to_integral_value())
    loans = []
    for n, (amount, term, defer, ins) in enumerate(TYPICAL, start=1):
        loans.append(InputRecord(
            id=f"R{n:05d}", amount=f"{amount * 100:011d}", rate=f"{rate_units:06d}",
            term=f"{term:03d}", defer=f"{defer:02d}",
            ins_rate=f"{int(Decimal(ins) * 10_000):05d}", start=f"{y:04d}{m:02d}01"))
    return loans


def check(rate: Decimal, month: str, cobol: Path, candidate: Path) -> dict:
    loans = typical_loans(rate, month)
    meta = [{"id": l.id, "category": "typical", "split": "rates"} for l in loans]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        inp = tmp / "rates.txt"
        inp.write_text("".join(l.line() + "\n" for l in loans), encoding="ascii")
        run_cobol(cobol, inp, tmp / "cobol.out")
        run = run_candidate(candidate, inp, tmp / "python.out")
        expected = (tmp / "cobol.out").read_bytes()
        actual = (tmp / "python.out").read_bytes() if (tmp / "python.out").exists() else b""
    result = compare_outputs(expected, actual, meta)
    heads = [parse_output_line(l) for l in expected.decode("ascii").splitlines()
             if l.startswith("H")]
    return {
        "loans": len(loans), "agree": result["total"]["loans_matching"],
        "identical_bytes": result["identical_bytes"], "run": run["outcome"],
        "examples": [{"id": l.id, "amount": int(l.amount) // 100, "term": int(l.term),
                      "defer": int(l.defer), "payment_cents": int(h["payment"])}
                     for l, h in zip(loans, heads)],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cobol", type=Path, default=ROOT / "build" / "loancalc")
    parser.add_argument("--candidate", type=Path, default=ROOT / "python" / "loancalc.py")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        month, rate, title = fetch()
    except Exception as exc:                       # any API failure stops the run
        print(f"ECB API failed: {exc}", file=sys.stderr)
        return 1
    result = check(rate, month, args.cobol, args.candidate)
    if not result["identical_bytes"]:
        print(f"programs disagree on {result['loans'] - result['agree']} loans", file=sys.stderr)
        return 1
    data = {"month": month, "rate": f"{rate}", "title": title, "source": SOURCE,
            "url": "https://data.ecb.europa.eu/data/datasets/MIR/" + SOURCE.split(", ")[1],
            **{k: result[k] for k in ("loans", "agree", "examples")}}
    args.out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"{month}: {rate}%, programs agree on {result['agree']}/{result['loans']} loans")
    return 0


if __name__ == "__main__":
    sys.exit(main())
