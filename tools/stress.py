"""Extra stress run: thousands of random loans from a second fixed seed.

The model never saw these loans in any round. The input is regenerated from
the seed each time, so only the summary report is kept in the repository.

    python3 tools/stress.py [--count 5000] [--candidate python/loancalc.py]
"""

from __future__ import annotations

import argparse
import calendar
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import (DEFAULT_TIMEOUT, compare_outputs, run_candidate,  # noqa: E402
                     run_cobol, sha256)
from records import InputRecord  # noqa: E402

SEED = 19590528
COUNT = 5000
ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "results" / "stress.json"

EDGE_AMOUNTS = [100_00, 100_01, 4_999_999_99, 5_000_000_00, 1_00_00, 99_999]
EDGE_RATES = [0, 1, 2, 11, 12, 13, 1199, 1200, 1201, 199_999, 200_000]
EDGE_INS = [0, 1, 49_999, 50_000]
EDGE_TERMS = [1, 2, 99, 100, 359, 360]


def random_valid(rng: random.Random) -> dict:
    amount = int(10 ** rng.uniform(4, 8.699))                 # 100.00 to 5,000,000.00
    amount = min(max(amount, 100_00), 5_000_000_00)
    r = rng.random()
    rate = 0 if r < 0.08 else rng.randint(1, 1000) if r < 0.16 else rng.randint(1, 200_000)
    term = rng.randint(1, 360)
    defer = rng.randint(0, min(99, term - 1)) if rng.random() < 0.3 else 0
    ins = 0 if rng.random() < 0.3 else rng.randint(1, 50_000)
    y, m = rng.randint(1950, 2099), rng.randint(1, 12)
    last = calendar.monthrange(y, m)[1]
    d = rng.randint(28, last) if rng.random() < 0.4 else rng.randint(1, last)
    return dict(amount=amount, rate=rate, term=term, defer=defer, ins=ins, start=(y, m, d))


def random_edge(rng: random.Random) -> dict:
    f = random_valid(rng)
    f["amount"] = rng.choice(EDGE_AMOUNTS + [f["amount"]])
    f["amount"] = min(max(f["amount"], 100_00), 5_000_000_00)
    f["rate"] = rng.choice(EDGE_RATES)
    f["ins"] = rng.choice(EDGE_INS)
    f["term"] = rng.choice(EDGE_TERMS)
    f["defer"] = rng.choice([0, f["term"] - 1, min(99, f["term"] - 1)])
    f["defer"] = min(f["defer"], 99)
    y = rng.choice([1950, 1996, 2000, 2024, 2095, 2099])
    m = rng.choice([1, 2, 11, 12])
    f["start"] = (y, m, calendar.monthrange(y, m)[1])
    return f


def as_record(n: int, f: dict) -> InputRecord:
    y, m, d = f["start"]
    return InputRecord(id=f"S{n:05d}", amount=f"{f['amount']:011d}",
                       rate=f"{f['rate']:06d}", term=f"{f['term']:03d}",
                       defer=f"{f['defer']:02d}", ins_rate=f"{f['ins']:05d}",
                       start=f"{y:04d}{m:02d}{d:02d}")


def random_corrupted(rng: random.Random, n: int) -> InputRecord:
    rec = as_record(n, random_valid(rng))
    field = rng.choice(["amount", "rate", "term", "defer", "ins_rate", "start"])
    value = list(getattr(rec, field))
    kind = rng.random()
    if kind < 0.4:                                            # a non-digit character
        value[rng.randrange(len(value))] = rng.choice(" -.AZx/")
    else:                                                     # random digits, any range
        value = [rng.choice("0123456789") for _ in value]
    setattr(rec, field, "".join(value))
    return rec


def build(count: int = COUNT, seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    loans = []
    for n in range(1, count + 1):
        r = rng.random()
        if r < 0.70:
            kind, rec = "random", as_record(n, random_valid(rng))
        elif r < 0.85:
            kind, rec = "edge", as_record(n, random_edge(rng))
        else:
            kind, rec = "corrupted", random_corrupted(rng, n)
        loans.append({"id": rec.id, "category": kind, "split": "stress",
                      "record": rec.line()})
    return loans


def run(candidate: Path, cobol: Path, count: int = COUNT) -> dict:
    loans = build(count)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        inp = tmp / "stress.txt"
        inp.write_text("".join(l["record"] + "\n" for l in loans), encoding="ascii")
        run_cobol(cobol, inp, tmp / "cobol.out")
        run_info = run_candidate(candidate, inp, tmp / "python.out", DEFAULT_TIMEOUT * 5)
        actual = (tmp / "python.out").read_bytes() if (tmp / "python.out").exists() else b""
        result = compare_outputs((tmp / "cobol.out").read_bytes(), actual, loans)
        input_sha = sha256(inp)
        statuses: dict[str, int] = {}
        for line in (tmp / "cobol.out").read_text(encoding="ascii").splitlines():
            if line.startswith("H"):
                statuses[line[7:9]] = statuses.get(line[7:9], 0) + 1
    del result["loans"]                     # keep the committed file small
    return {"seed": SEED, "count": count, "candidate": candidate.as_posix(),
            "candidate_sha256": sha256(candidate), "input_sha256": input_sha,
            "kinds": {k: sum(1 for l in loans if l["category"] == k)
                      for k in ("random", "edge", "corrupted")},
            "cobol_status_counts": dict(sorted(statuses.items())), "run": run_info, **result}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--count", type=int, default=COUNT)
    parser.add_argument("--candidate", type=Path, default=Path("python/loancalc.py"))
    parser.add_argument("--cobol", type=Path, default=Path("build/loancalc"))
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args(argv)
    report = run(args.candidate, args.cobol, args.count)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    t = report["total"]
    print(f"stress: {t['loans_matching']}/{t['loans']} loans, "
          f"{t['lines_matching']}/{t['lines']} lines, max {t['max_diff_cents']} cents, "
          f"run {report['run']['outcome']}")
    return 0 if report["identical_bytes"] else 1


if __name__ == "__main__":
    sys.exit(main())
