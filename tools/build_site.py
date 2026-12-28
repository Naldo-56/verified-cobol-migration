"""Turn the reports and program outputs into the data the static page reads.

    python3 tools/build_site.py            # writes site/data/

Every number on the page comes from the files written here, which are built
from attempts/*/report.json, results/stress.json, data/loans.json and fresh
runs of both programs. Nothing is typed in by hand.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, getcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import build_report, run_candidate, run_cobol  # noqa: E402
from records import parse_output_line  # noqa: E402

getcontext().prec = 50
ROOT = Path(__file__).resolve().parent.parent
SITE_DATA = ROOT / "site" / "data"
COBOL_SRC = ROOT / "cobol" / "LOANCALC.cbl"
COBOL_BIN = ROOT / "build" / "loancalc"
FINAL = ROOT / "python" / "loancalc.py"
REPO_URL = os.environ.get("REPO_URL", "https://github.com/Naldo-56/verified-cobol-migration")
CENT = Decimal("0.01")


# ---------------------------------------------------------------- inputs

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def attempts() -> list[Path]:
    return sorted(p for p in (ROOT / "attempts").iterdir()
                  if p.is_dir() and (p / "report.json").exists())


def score(report: dict) -> dict:
    keep = ("total", "by_category", "by_split", "identical_bytes",
            "missing_lines", "extra_lines")
    return {"outcome": report["run"]["outcome"], **{k: report[k] for k in keep}}


def run_both(input_path: Path, tmp: Path) -> tuple[list[str], list[str]]:
    run_cobol(COBOL_BIN, input_path, tmp / "cobol.out")
    run_candidate(FINAL, input_path, tmp / "python.out")
    py = tmp / "python.out"
    return ((tmp / "cobol.out").read_text(encoding="latin-1").splitlines(),
            py.read_text(encoding="latin-1").splitlines() if py.exists() else [])


def by_loan(lines: list[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for line in lines:
        groups.setdefault(line[1:7], []).append(line)
    return groups


# ---------------------------------------------------------------- code excerpts

def excerpt(path: Path, needle: str, count: int) -> dict:
    """The `count` lines starting at the first line containing `needle`."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if needle in line:
            chunk = lines[i:i + count]
            indent = min(len(l) - len(l.lstrip()) for l in chunk if l.strip())
            return {"file": path.relative_to(ROOT).as_posix(), "line": i + 1,
                    "code": "\n".join(l[indent:] for l in chunk)}
    raise SystemExit(f"{needle!r} not found in {path}: update the trap excerpts")


# ---------------------------------------------------------------- traps

def money(cents_text: str) -> str:
    return f"{Decimal(int(cents_text)) / 100:.2f}"


def fields(rec: str) -> dict:
    return {"amount": Decimal(int(rec[6:17])) / 100, "rate": Decimal(int(rec[17:23])) / 10_000,
            "term": int(rec[23:26]), "defer": int(rec[26:28]),
            "ins": Decimal(int(rec[28:33])) / 10_000, "start": rec[33:41]}


def find_traps(loans: list[dict], out: dict[str, list[str]], py_src: Path) -> list[dict]:
    """One card per trap: the COBOL lines, the Python lines and a loan where it shows."""
    accepted = [l for l in loans if parse_output_line(out[l["id"]][0])["status"] == "00"]
    traps = []

    # 1. Monthly rate truncated to 8 decimals.
    def trunc_differs(l):
        m = fields(l["record"])["rate"] / 1200
        return (m.quantize(Decimal("1e-8"), rounding="ROUND_DOWN")
                != m.quantize(Decimal("1e-8"), rounding=ROUND_HALF_UP))
    loan = next(l for l in accepted if l["category"] == "ordinary" and trunc_differs(l))
    f = fields(loan["record"])
    exact = f["rate"] / 1200
    traps.append({
        "key": "rate_truncated", "loan": loan["id"],
        "cobol": [excerpt(COBOL_SRC, "WS-MONTH-RATE      PIC", 1),
                  excerpt(COBOL_SRC, "COMPUTE WS-MONTH-RATE", 1)],
        "python": [excerpt(py_src, "mr = fit(qdiv(rate", 1)],
        "values": {"rate": str(f["rate"]), "exact": f"{exact:.12f}",
                   "stored": f"{exact.quantize(Decimal('1e-8'), rounding='ROUND_DOWN'):.8f}",
                   "rounded": f"{exact.quantize(Decimal('1e-8'), rounding=ROUND_HALF_UP):.8f}"},
    })

    # 2. Compound factor truncated at every step: payment differs from the
    #    exact annuity formula rounded to the cent.
    best = None
    for l in accepted:
        f = fields(l["record"])
        n = f["term"] - f["defer"]
        r = f["rate"] / 1200
        if r == 0 or l["category"] != "ordinary":
            continue
        exact = f["amount"] * r / (1 - (1 + r) ** -n)
        paid = Decimal(int(parse_output_line(out[l["id"]][0])["payment"])) / 100
        gap = abs(exact.quantize(CENT, ROUND_HALF_UP) - paid)
        if best is None or gap > best[0]:
            best = (gap, l, exact, paid)
    gap, loan, exact, paid = best
    traps.append({
        "key": "factor_truncated", "loan": loan["id"],
        "cobol": [excerpt(COBOL_SRC, "PERFORM VARYING WS-I", 4)],
        "python": [excerpt(py_src, "for _ in range(amort)", 4)],
        "values": {"exact": f"{exact:.6f}", "exact_rounded": f"{exact.quantize(CENT, ROUND_HALF_UP)}",
                   "cobol": f"{paid:.2f}", "diff_cents": int(gap * 100)},
    })

    # 3. Half a cent rounds away from zero, where round() would round to even.
    for l in accepted:
        f = fields(l["record"])
        exact = f["amount"] * f["ins"] / 1200
        up, even = exact.quantize(CENT, ROUND_HALF_UP), exact.quantize(CENT, ROUND_HALF_EVEN)
        if up != even:
            head = parse_output_line(out[l["id"]][0])
            traps.append({
                "key": "half_away", "loan": l["id"],
                "cobol": [excerpt(COBOL_SRC, "COMPUTE WS-INSURANCE ROUNDED", 2)],
                "python": [excerpt(py_src, "q = (2 * a + den) // (2 * den)", 1)],
                "values": {"exact": f"{exact.normalize():f}", "cobol": money(head["insurance"]),
                           "half_even": f"{even}", "diff_cents": int((up - even) * 100),
                           "months": f["term"]},
            })
            break

    # 4. The last instalment repays the whole remaining balance.
    for l in accepted:
        details = [parse_output_line(x) for x in out[l["id"]][1:]]
        f = fields(l["record"])
        if f["term"] - f["defer"] < 3:
            continue
        regular, last = details[-2], details[-1]
        head = parse_output_line(out[l["id"]][0])
        expected_last = int(head["payment"]) - int(last["interest"])
        if int(last["principal"]) != expected_last and l["category"] == "ordinary":
            traps.append({
                "key": "last_instalment", "loan": l["id"],
                "cobol": [excerpt(COBOL_SRC, "ELSE IF WS-N = LN-TERM", 2)],
                "python": [excerpt(py_src, "elif n == term:", 2)],
                "values": {"payment": money(head["payment"]),
                           "regular_principal": money(regular["principal"]),
                           "last_interest": money(last["interest"]),
                           "last_principal": money(last["principal"]),
                           "diff_cents": int(last["principal"]) - expected_last},
            })
            break

    # 5. The due day comes from the original start day.
    for l in accepted:
        if l["record"][39:41] == "31" and l["record"][37:39] == "01":
            details = [parse_output_line(x) for x in out[l["id"]][1:4]]
            traps.append({
                "key": "due_day", "loan": l["id"],
                "cobol": [excerpt(COBOL_SRC, "IF LN-START-DD > WS-LAST-DAY", 4)],
                "python": [excerpt(py_src, "d = ld if sd > ld else sd", 1)],
                "values": {"start": l["record"][33:41], "dates": [d["date"] for d in details]},
            })
            break

    # 6. A zero rate takes a separate branch, with its own rounding.
    for l in accepted:
        f = fields(l["record"])
        n = f["term"] - f["defer"]
        if f["rate"] == 0 and (f["amount"] / n * 100) % 1 == Decimal("0.5"):
            head = parse_output_line(out[l["id"]][0])
            exact = f["amount"] / n
            traps.append({
                "key": "zero_rate", "loan": l["id"],
                "cobol": [excerpt(COBOL_SRC, "IF WS-MONTH-RATE = ZERO", 2)],
                "python": [excerpt(py_src, "if mr == 0:", 2)],
                "values": {"exact": f"{exact.normalize():f}", "cobol": money(head["payment"]),
                           "half_even": f"{exact.quantize(CENT, ROUND_HALF_EVEN)}",
                           "diff_cents": int((exact.quantize(CENT, ROUND_HALF_UP)
                                              - exact.quantize(CENT, ROUND_HALF_EVEN)) * 100)},
            })
            break
    return traps


# ---------------------------------------------------------------- main

def main() -> int:
    if not COBOL_BIN.exists():
        raise SystemExit("build/loancalc is missing: run `make build` first")
    loans_meta = load_json(ROOT / "data" / "loans.json")
    loans = loans_meta["loans"]
    rounds = attempts()
    first = load_json(rounds[0] / "report.json")
    final = build_report(FINAL.relative_to(ROOT), Path("data/loans.txt"),
                         Path("data/loans.json"), COBOL_BIN)
    stress = load_json(ROOT / "results" / "stress.json")

    with tempfile.TemporaryDirectory() as tmp:
        cobol_lines, python_lines = run_both(ROOT / "data" / "loans.txt", Path(tmp))
    cobol_by, python_by = by_loan(cobol_lines), by_loan(python_lines)

    if SITE_DATA.exists():
        shutil.rmtree(SITE_DATA)
    (SITE_DATA / "loan").mkdir(parents=True)

    first_code = rounds[0] / "loancalc.py"
    summary = {
        "repo_url": REPO_URL,
        "model": load_json(rounds[0] / "meta.json")["model"],
        "first_attempt_date": load_json(rounds[0] / "meta.json")["date"],
        "rounds": len(rounds),
        "final_is_first_attempt": FINAL.read_bytes() == first_code.read_bytes(),
        "categories": loans_meta["categories"],
        "first": score(first),
        "final": score(final),
        "attempts": [{"round": int(p.name), **score(load_json(p / "report.json"))}
                     for p in rounds],
        "first_differences": [d for d in first["differences"]][:50],
        "stress": {k: stress[k] for k in ("seed", "count", "kinds", "cobol_status_counts",
                                          "identical_bytes", "total", "missing_lines",
                                          "extra_lines")} | {"outcome": stress["run"]["outcome"]},
        "traps": find_traps(loans, cobol_by, first_code),
        "cobol_lines": len(COBOL_SRC.read_text().splitlines()),
        "python_lines": len(FINAL.read_text().splitlines()),
    }
    rates = ROOT / "data" / "rates.json"
    if rates.exists():
        summary["rates"] = load_json(rates)
    (SITE_DATA / "summary.json").write_text(json.dumps(summary, ensure_ascii=False) + "\n",
                                           encoding="utf-8")

    index = []
    for l in loans:
        head = parse_output_line(cobol_by[l["id"]][0])
        index.append({"id": l["id"], "category": l["category"], "split": l["split"],
                      "status": head["status"], "description": l["description"],
                      "record": l["record"]})
        detail = {"id": l["id"], "record": l["record"],
                  "cobol": cobol_by.get(l["id"], []), "python": python_by.get(l["id"], [])}
        (SITE_DATA / "loan" / f"{l['id']}.json").write_text(json.dumps(detail) + "\n",
                                                           encoding="utf-8")
    (SITE_DATA / "loans.json").write_text(json.dumps(index, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    print(f"wrote site data for {len(index)} loans and {len(summary['traps'])} trap cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
