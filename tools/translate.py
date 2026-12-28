"""Ask a large language model to translate the COBOL program. Run by hand only.

    python3 tools/translate.py --round 1          # first attempt
    python3 tools/translate.py --round 2          # correction round, uses attempts/01

The model command is not stored in the repository. It is read from the
environment variable TRANSLATE_CMD, or from the git-ignored file .translate.env
(one line: TRANSLATE_CMD=...). The command receives the prompt on standard input
and must print the model's answer on standard output. It runs from an empty
temporary folder, so it cannot see any project file.

The exact command and model id are kept in attempts/NN/meta.local.json, which
is git-ignored. The public meta.json describes the model only as
"a large language model".
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COBOL = ROOT / "cobol" / "LOANCALC.cbl"
LOANS = ROOT / "data" / "loans.json"
ATTEMPTS = ROOT / "attempts"
MAX_DIFFS_SHOWN = 10
MODEL_LABEL = "a large language model"

FIRST_PROMPT = """\
Translate this COBOL program to Python 3.12.
The Python program must produce exactly the same output file, byte for byte,
for any input file. Use only the standard library.
Read the input path from the environment variable LOANIN and the output path
from LOANOUT. Reply with one Python code block and nothing else.
"""

CORRECTION_PROMPT = """\
Below are a COBOL program and a Python translation of it.
The Python program must produce exactly the same output file as the COBOL
program, byte for byte, for any input file. Use only the standard library.
Read the input path from the environment variable LOANIN and the output path
from LOANOUT.

When both programs were run on the same input file, their outputs differed.
Some of the differences are listed after the code. For each one you get the
input record, the line the COBOL program wrote and the line the Python program
wrote ("(none)" means no line).

Fix the Python program so that it matches the COBOL program on every input,
not only on these examples. Reply with the complete corrected program in one
Python code block and nothing else.
"""


def attempt_dir(n: int) -> Path:
    return ATTEMPTS / f"{n:02d}"


def first_prompt() -> str:
    return FIRST_PROMPT + "\n" + COBOL.read_text(encoding="ascii")


def pick_differences(report: dict, loans: dict[str, dict], limit: int = MAX_DIFFS_SHOWN):
    """Choose up to `limit` differences from visible loans, spread over loans and categories.

    Hidden loans are never shown to the model.
    """
    visible = [d for d in report["differences"]
               if d["loan"] is not None and loans[d["loan"]]["split"] == "visible"]
    chosen, seen_loans, seen_cats = [], set(), set()
    # First pass: one difference per category, then one per loan, then the rest.
    for key in (lambda d: d["category"] not in seen_cats and d["loan"] not in seen_loans,
                lambda d: d["loan"] not in seen_loans,
                lambda d: True):
        for d in visible:
            if len(chosen) >= limit:
                return chosen
            if d in chosen or not key(d):
                continue
            chosen.append(d)
            seen_loans.add(d["loan"])
            seen_cats.add(d["category"])
    return chosen


def correction_prompt(previous: Path, report: dict) -> tuple[str, list[dict]]:
    loans = {l["id"]: l for l in json.loads(LOANS.read_text(encoding="utf-8"))["loans"]}
    diffs = pick_differences(report, loans)
    parts = [CORRECTION_PROMPT,
             "COBOL program:\n```cobol\n" + COBOL.read_text(encoding="ascii") + "```\n",
             "Python program:\n```python\n" + previous.read_text(encoding="utf-8") + "```\n"]
    run = report["run"]
    if run["outcome"] != "ok":
        parts.append(f"The Python program did not finish normally ({run['outcome']}). "
                     "End of its error output:\n```\n" + run["stderr_tail"] + "\n```\n")
    parts.append("Differences:\n")
    for i, d in enumerate(diffs, 1):
        parts.append(
            f"{i}. Input record: {loans[d['loan']]['record']}\n"
            f"   Output line {d['line']} for this loan\n"
            f"   COBOL:  {d['expected'] or '(none)'}\n"
            f"   Python: {d['actual'] or '(none)'}\n")
    return "\n".join(parts), diffs


def extract_code(answer: str) -> str | None:
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", answer, flags=re.S)
    if not blocks:
        return None
    return max(blocks, key=len)


def model_command() -> list[str]:
    cmd = os.environ.get("TRANSLATE_CMD")
    env_file = ROOT / ".translate.env"
    if not cmd and env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("TRANSLATE_CMD="):
                cmd = line.split("=", 1)[1].strip()
    if not cmd:
        raise SystemExit("Set TRANSLATE_CMD or create .translate.env (see the docstring).")
    return shlex.split(cmd)


def call_model(cmd: list[str], prompt: str) -> tuple[str, str]:
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run(cmd, input=prompt, cwd=empty, capture_output=True,
                              text=True, timeout=1800)
    if proc.returncode != 0:
        raise SystemExit(f"model command failed ({proc.returncode}):\n{proc.stderr[-2000:]}")
    return proc.stdout, proc.stderr
