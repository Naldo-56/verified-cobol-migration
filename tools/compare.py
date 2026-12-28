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
