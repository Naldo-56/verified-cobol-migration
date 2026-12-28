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


def summary_block(f: dict, lang: str) -> str:
    t, s = f["last"]["total"], f["stress"]["total"]
    n = lambda x: num(x, lang)  # noqa: E731
    all_match = t["loans_matching"] == t["loans"]
    if lang == "fr":
        when = "dès son premier essai" if f["rounds"] == 1 else f"après {f['rounds']} tours"
        head = (f"**{n(t['loans_matching'])} prêts sur {n(t['loans'])} identiques au centime près** : "
                f"{when}, un grand modèle de langage a traduit un calculateur de prêts COBOL en "
                f"Python qui donne les mêmes {n(t['lines_matching'])} lignes de sortie que l'original")
        tail = (f", et les mêmes résultats sur {n(s['loans_matching'])} des {n(s['loans'])} "
                "prêts aléatoires d'un test de charge supplémentaire.")
        return head + ("" if all_match else " sur ces prêts") + tail
    when = "On its first attempt" if f["rounds"] == 1 else f"After {f['rounds']} rounds"
    head = (f"**{n(t['loans_matching'])} of {n(t['loans'])} loans identical to the cent.** "
            f"{when}, a large language model translated a COBOL loan calculator into Python "
            f"that writes the same {n(t['lines_matching'])} output lines as the original")
    tail = (f", and matches on {n(s['loans_matching'])} of {n(s['loans'])} random loans "
            "in an extra stress run.")
    return head + ("" if all_match else " for those loans") + tail
