"""Run the COBOL reference and a Python candidate on the same loans and compare.

    python3 tools/compare.py --candidate attempts/01/loancalc.py \
        --report attempts/01/report.json

A crash or a timeout of the candidate is recorded in the report, never hidden:
whatever output it wrote before stopping is still compared.

Run candidates only inside the Docker container without network access
(see README): the candidate is generated code.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import D_AMOUNTS, H_AMOUNTS, parse_output_line  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TIMEOUT = 120
MAX_DIFFS_PER_LOAN = 5
MAX_DIFFS_TOTAL = 1000


# ---------------------------------------------------------------- running

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cobol(binary: Path, input_path: Path, output_path: Path) -> None:
    env = dict(os.environ, LOANIN=str(input_path), LOANOUT=str(output_path))
    subprocess.run([str(binary)], env=env, check=True, timeout=DEFAULT_TIMEOUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def run_candidate(script: Path, input_path: Path, output_path: Path,
                  timeout: int = DEFAULT_TIMEOUT) -> dict:
    """Run a Python candidate in an empty folder. Returns what happened."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "LOANIN": str(input_path.resolve()), "LOANOUT": str(output_path.resolve()),
           "LANG": "C.UTF-8"}
    with tempfile.TemporaryDirectory() as workdir:
        try:
            proc = subprocess.run([sys.executable, "-I", str(script.resolve())],
                                  cwd=workdir, env=env, timeout=timeout,
                                  capture_output=True, text=True)
            outcome = "ok" if proc.returncode == 0 else "crashed"
            returncode, stderr = proc.returncode, proc.stderr
        except subprocess.TimeoutExpired as exc:
            outcome, returncode = "timeout", None
            stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) \
                else (exc.stderr or "")
    return {"outcome": outcome, "returncode": returncode,
            "stderr_tail": stderr[-2000:], "timeout_s": timeout}


# ---------------------------------------------------------------- comparing

def read_lines(data: bytes) -> list[str]:
    text = data.decode("latin-1")
    return text.split("\n")[:-1] if text.endswith("\n") else text.split("\n") if text else []


def group_by_loan(lines: list[str]) -> "OrderedDict[str, list[str]]":
    groups: OrderedDict[str, list[str]] = OrderedDict()
    for line in lines:
        groups.setdefault(line[1:7], []).append(line)
    return groups


def field_diffs(expected: str, actual: str) -> tuple[list[dict], int | None]:
    """Differing fields of two lines, and the largest money difference in cents."""
    e, a = parse_output_line(expected), parse_output_line(actual)
    if e is None or a is None or e["type"] != a["type"]:
        return [{"name": "line", "expected": expected, "actual": actual}], None
    amounts = H_AMOUNTS if e["type"] == "H" else D_AMOUNTS
    diffs, worst = [], None
    for name in e:
        if e[name] == a[name]:
            continue
        item = {"name": name, "expected": e[name], "actual": a[name]}
        if name in amounts and e[name].isdigit() and a[name].isdigit():
            item["diff_cents"] = int(a[name]) - int(e[name])
            worst = max(worst or 0, abs(item["diff_cents"]))
        diffs.append(item)
    return diffs, worst


def empty_score() -> dict:
    return {"loans": 0, "loans_matching": 0, "lines": 0, "lines_matching": 0,
            "max_diff_cents": 0}


def compare_outputs(expected: bytes, actual: bytes, loans: list[dict]) -> dict:
    """Compare two output files. `loans` lists id, category and split in input order."""
    exp_groups = group_by_loan(read_lines(expected))
    act_lines = read_lines(actual)
    act_groups = group_by_loan(act_lines)
    known = {l["id"] for l in loans}

    total = empty_score()
    by_category: dict[str, dict] = {}
    by_split: dict[str, dict] = {}
    per_loan, differences = [], []
    missing_lines = extra_lines = 0

    for meta in loans:
        exp = exp_groups.get(meta["id"], [])
        act = act_groups.get(meta["id"], [])
        same = sum(1 for e, a in zip(exp, act) if e == a)
        loan_worst = 0
        diffs = []
        for i in range(max(len(exp), len(act))):
            e = exp[i] if i < len(exp) else None
            a = act[i] if i < len(act) else None
            if e == a:
                continue
            if a is None:
                kind, fields, worst = "missing", [], None
                missing_lines += 1
            elif e is None:
                kind, fields, worst = "extra", [], None
                extra_lines += 1
            else:
                kind = "changed"
                fields, worst = field_diffs(e, a)
                loan_worst = max(loan_worst, worst or 0)
            diffs.append({"loan": meta["id"], "category": meta["category"],
                          "split": meta["split"], "line": i + 1, "kind": kind,
                          "expected": e, "actual": a, "fields": fields})
        matching = exp == act
        per_loan.append({"id": meta["id"], "match": matching, "lines": len(exp),
                         "lines_matching": same, "max_diff_cents": loan_worst})
        for score in (total,
                      by_category.setdefault(meta["category"], empty_score()),
                      by_split.setdefault(meta["split"], empty_score())):
            score["loans"] += 1
            score["loans_matching"] += matching
            score["lines"] += len(exp)
            score["lines_matching"] += same
            score["max_diff_cents"] = max(score["max_diff_cents"], loan_worst)
        if len(differences) < MAX_DIFFS_TOTAL:
            differences.extend(diffs[:MAX_DIFFS_PER_LOAN][:MAX_DIFFS_TOTAL - len(differences)])

    unknown = [line for line in act_lines if line[1:7] not in known]
    extra_lines += len(unknown)
    for line in unknown[:MAX_DIFFS_PER_LOAN]:
        if len(differences) < MAX_DIFFS_TOTAL:
            differences.append({"loan": None, "category": None, "split": None,
                                "line": None, "kind": "extra", "expected": None,
                                "actual": line, "fields": []})

    return {
        "identical_bytes": expected == actual,
        "total": total,
        "missing_lines": missing_lines,
        "extra_lines": extra_lines,
        "by_category": by_category,
        "by_split": by_split,
        "loans": per_loan,
        "differences": differences,
        "differences_truncated": len(differences) >= MAX_DIFFS_TOTAL,
    }


# ---------------------------------------------------------------- main

def load_loans(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [{"id": l["id"], "category": l["category"], "split": l["split"]}
            for l in data["loans"]]


def build_report(candidate: Path, input_path: Path, loans_path: Path, cobol: Path,
                 timeout: int = DEFAULT_TIMEOUT) -> dict:
    loans = load_loans(loans_path)
    with tempfile.TemporaryDirectory() as tmp:
        expected_path, actual_path = Path(tmp, "cobol.out"), Path(tmp, "python.out")
        run_cobol(cobol, input_path, expected_path)
        run = run_candidate(candidate, input_path, actual_path, timeout)
        actual = actual_path.read_bytes() if actual_path.exists() else b""
        run["output_written"] = actual_path.exists()
        result = compare_outputs(expected_path.read_bytes(), actual, loans)
        expected_sha = sha256(expected_path)
    return {
        "candidate": candidate.as_posix(),
        "candidate_sha256": sha256(candidate),
        "input": input_path.as_posix(),
        "input_sha256": sha256(input_path),
        "cobol_output_sha256": expected_sha,
        "run": run,
        **result,
    }


def summary(report: dict) -> str:
    t = report["total"]
    lines = [f"run: {report['run']['outcome']}",
             f"loans matching: {t['loans_matching']}/{t['loans']}",
             f"lines matching: {t['lines_matching']}/{t['lines']}"
             f" (missing {report['missing_lines']}, extra {report['extra_lines']})",
             f"largest difference: {t['max_diff_cents']} cents"]
    for name, s in report["by_split"].items():
        lines.append(f"  {name}: {s['loans_matching']}/{s['loans']} loans")
    for name, s in report["by_category"].items():
        lines.append(f"  {name}: {s['loans_matching']}/{s['loans']} loans,"
                     f" max {s['max_diff_cents']} cents")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--report", type=Path, help="where to write report.json")
    parser.add_argument("--input", type=Path, default=Path("data/loans.txt"))
    parser.add_argument("--loans", type=Path, default=Path("data/loans.json"))
    parser.add_argument("--cobol", type=Path, default=Path("build/loancalc"))
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = parser.parse_args(argv)

    report = build_report(args.candidate, args.input, args.loans, args.cobol, args.timeout)
    if args.report:
        args.report.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(summary(report))
    return 0 if report["identical_bytes"] else 1


if __name__ == "__main__":
    sys.exit(main())
