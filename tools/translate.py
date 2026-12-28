"""Ask a large language model to translate the COBOL program. Run by hand only.

    python3 tools/translate.py --round 1          # first attempt
    python3 tools/translate.py --round 2          # correction round, uses attempts/01

The model command is not stored in the repository. It is read from the
environment variable TRANSLATE_CMD, or from the git-ignored file .translate.env
(one line: TRANSLATE_CMD=...). The command receives the prompt on standard input
and must print the model's answer on standard output. It runs from an empty
temporary folder, so it cannot see any project file.

The command must name the model with --model ID. That id is recorded in the
public attempts/NN/meta.json, after checking it against the model usage that
the command reports, if any. The full command and its raw output are kept in
attempts/NN/meta.local.json, which is git-ignored and never published.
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


def model_id(cmd: list[str]) -> str:
    for i, arg in enumerate(cmd):
        if arg == "--model" and i + 1 < len(cmd):
            return cmd[i + 1]
        if arg.startswith("--model="):
            return arg.split("=", 1)[1]
    raise SystemExit("The model id cannot be found: TRANSLATE_CMD must contain --model ID.")


def check_model_id(expected: str, wrapper) -> None:
    usage = wrapper.get("modelUsage") if isinstance(wrapper, dict) else None
    if not usage:
        return
    writer = max(usage, key=lambda m: usage[m].get("outputTokens", 0))
    if writer != expected:
        raise SystemExit(f"The answer came from {writer!r}, not {expected!r} as asked with "
                         "--model. meta.json was not written; see meta.local.json.")


def call_model(cmd: list[str], prompt: str) -> tuple[str, str]:
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run(cmd, input=prompt, cwd=empty, capture_output=True,
                              text=True, timeout=1800)
    if proc.returncode != 0:
        raise SystemExit(f"model command failed ({proc.returncode}):\n{proc.stderr[-2000:]}")
    return proc.stdout, proc.stderr


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--dry-run", action="store_true",
                        help="write prompt.md only, do not call the model")
    args = parser.parse_args(argv)

    out = attempt_dir(args.round)
    if (out / "response.md").exists():
        raise SystemExit(f"{out} already has a response; attempts are never overwritten.")

    shown = []
    if args.round == 1:
        prompt = first_prompt()
    else:
        prev = attempt_dir(args.round - 1)
        report = json.loads((prev / "report.json").read_text(encoding="utf-8"))
        if report["identical_bytes"]:
            raise SystemExit(f"{prev} already matches; no correction round needed.")
        prompt, shown = correction_prompt(prev / "loancalc.py", report)

    out.mkdir(parents=True, exist_ok=True)
    (out / "prompt.md").write_text(prompt, encoding="utf-8")
    if args.dry_run:
        print(f"wrote {out / 'prompt.md'} (dry run)")
        return 0

    cmd = model_command()
    model = model_id(cmd)
    started = datetime.now(timezone.utc)
    stdout, stderr = call_model(cmd, prompt)
    # Commands with a JSON output format wrap the answer; keep the wrapper locally
    # and save only the answer text publicly.
    wrapper = None
    try:
        wrapper = json.loads(stdout)
        answer = wrapper["result"]
    except (ValueError, TypeError, KeyError):
        answer = stdout
    (out / "response.md").write_text(answer, encoding="utf-8")

    code = extract_code(answer)
    if code is not None:
        (out / "loancalc.py").write_text(code, encoding="utf-8")

    local = {"command": cmd, "started_utc": started.isoformat(), "stderr": stderr[-4000:]}
    if wrapper is not None:
        local["command_output"] = wrapper
    (out / "meta.local.json").write_text(json.dumps(local, indent=1) + "\n", encoding="utf-8")
    check_model_id(model, wrapper)

    meta = {
        "round": args.round,
        "model": model,
        "date": started.strftime("%Y-%m-%d"),
        "tools_available_to_model": "none",
        "context": "prompt.md only, sent from an empty temporary folder",
        "differences_shown": [{"loan": d["loan"], "line": d["line"]} for d in shown],
        "code_extracted": code is not None,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")

    print(f"saved {out}. Read loancalc.py before running it, then run the comparison "
          f"in Docker without network access.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
