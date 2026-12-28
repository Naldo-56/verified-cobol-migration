"""Fill the generated parts of README.md and README.fr.md from the result files.

    python3 tools/readme_results.py          # rewrite the generated blocks
    python3 tools/readme_results.py --check  # fail if a README is out of date

Only the text between <!-- generated:NAME --> and <!-- /generated:NAME -->
is replaced. Every number in those blocks is read from attempts/*/report.json,
results/stress.json, data/loans.json and data/rates.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READMES = {"en": ROOT / "README.md", "fr": ROOT / "README.fr.md"}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def num(n: int, lang: str) -> str:
    s = f"{n:,}"
    return s.replace(",", "\u202f") if lang == "fr" else s


def facts() -> dict:
    attempts = sorted(p for p in (ROOT / "attempts").iterdir() if (p / "report.json").exists())
    first = load(attempts[0] / "report.json")
    last = load(attempts[-1] / "report.json")
    final_is_first = ((ROOT / "python" / "loancalc.py").read_bytes()
                      == (attempts[0] / "loancalc.py").read_bytes())
    return {"first": first, "last": last, "rounds": len(attempts),
            "final_is_first": final_is_first, "stress": load(ROOT / "results" / "stress.json"),
            "loans": load(ROOT / "data" / "loans.json"),
            "rates": load(ROOT / "data" / "rates.json")
            if (ROOT / "data" / "rates.json").exists() else None}
