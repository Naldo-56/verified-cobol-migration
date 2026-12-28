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
            "model": load(attempts[0] / "meta.json")["model"],
            "final_is_first": final_is_first, "stress": load(ROOT / "results" / "stress.json"),
            "loans": load(ROOT / "data" / "loans.json"),
            "rates": load(ROOT / "data" / "rates.json")
            if (ROOT / "data" / "rates.json").exists() else None}


def summary_block(f: dict, lang: str) -> str:
    t, s = f["last"]["total"], f["stress"]["total"]
    n = lambda x: num(x, lang)
    all_match = t["loans_matching"] == t["loans"]
    if lang == "fr":
        when = "dès son premier essai" if f["rounds"] == 1 else f"après {f['rounds']} tours"
        head = (f"**{n(t['loans_matching'])} prêts sur {n(t['loans'])} identiques au centime près** : "
                f"{when}, le grand modèle de langage `{f['model']}` a traduit un calculateur de prêts COBOL en "
                f"Python qui donne les mêmes {n(t['lines_matching'])} lignes de sortie que l'original")
        tail = (f", et les mêmes résultats sur {n(s['loans_matching'])} des {n(s['loans'])} "
                "prêts aléatoires d'un test de charge supplémentaire.")
        return head + ("" if all_match else " sur ces prêts") + tail
    when = "On its first attempt" if f["rounds"] == 1 else f"After {f['rounds']} rounds"
    head = (f"**{n(t['loans_matching'])} of {n(t['loans'])} loans identical to the cent.** "
            f"{when}, the large language model `{f['model']}` translated a COBOL loan calculator into Python "
            f"that writes the same {n(t['lines_matching'])} output lines as the original")
    tail = (f", and matches on {n(s['loans_matching'])} of {n(s['loans'])} random loans "
            "in an extra stress run.")
    return head + ("" if all_match else " for those loans") + tail


def results_block(f: dict, lang: str) -> str:
    first, last, stress = f["first"], f["last"], f["stress"]
    n = lambda x: num(x, lang)
    labels = {c["key"]: c["label"][lang] for c in f["loans"]["categories"]}
    sc = lambda s: f"{n(s['loans_matching'])} / {n(s['loans'])}"
    fr = lang == "fr"
    rows = [("| Catégorie | Prêts | Premier essai | Version finale | Plus grand écart |" if fr else
             "| Category | Loans | First attempt | Final version | Largest gap |"),
            "| --- | ---: | ---: | ---: | ---: |"]
    for key, label in labels.items():
        a, b = first["by_category"][key], last["by_category"][key]
        rows.append(f"| {label} | {n(b['loans'])} | {sc(a)} | {sc(b)} | "
                    f"{n(b['max_diff_cents'])} {'ct' if fr else '¢'} |")
    for split, en_label, fr_label in (("visible", "Visible loans", "Prêts visibles"),
                                      ("hidden", "Hidden loans (never shown to the model)",
                                       "Prêts cachés (jamais montrés au modèle)")):
        a, b = first["by_split"][split], last["by_split"][split]
        rows.append(f"| {fr_label if fr else en_label} | {n(b['loans'])} | {sc(a)} | {sc(b)} | "
                    f"{n(b['max_diff_cents'])} {'ct' if fr else '¢'} |")
    a, b = first["total"], last["total"]
    rows.append(f"| **Total** | **{n(b['loans'])}** | **{sc(a)}** | **{sc(b)}** | "
                f"**{n(b['max_diff_cents'])} {'ct' if fr else '¢'}** |")
    lines_note = (f"Lignes de sortie identiques : {n(b['lines_matching'])} sur {n(b['lines'])}"
                  f" (fichier identique octet par octet : {'oui' if last['identical_bytes'] else 'non'})."
                  if fr else
                  f"Output lines identical: {n(b['lines_matching'])} of {n(b['lines'])}"
                  f" (byte-identical file: {'yes' if last['identical_bytes'] else 'no'}).")
    rounds = (f"Tours au total : {n(f['rounds'])}. Version finale identique au premier essai : "
              f"{'oui' if f['final_is_first'] else 'non'}." if fr else
              f"Rounds in total: {n(f['rounds'])}. Final version identical to the first attempt: "
              f"{'yes' if f['final_is_first'] else 'no'}.")
    st = stress["total"]
    k = stress["kinds"]
    stress_line = (f"Test de charge (graine {stress['seed']}) : {sc(st)} prêts, "
                   f"{n(st['lines_matching'])} / {n(st['lines'])} lignes identiques "
                   f"({n(k['random'])} aléatoires, {n(k['edge'])} aux limites, "
                   f"{n(k['corrupted'])} corrompus)." if fr else
                   f"Stress run (seed {stress['seed']}): {sc(st)} loans, "
                   f"{n(st['lines_matching'])} / {n(st['lines'])} lines identical "
                   f"({n(k['random'])} random, {n(k['edge'])} at edge values, "
                   f"{n(k['corrupted'])} corrupted).")
    parts = ["\n".join(rows), lines_note, rounds, stress_line]
    r = f["rates"]
    if r:
        rate = r["rate"].replace(".", ",") if fr else r["rate"]
        parts.append(f"Taux BCE le plus récent ({r['month']}) : {rate} %, les deux programmes "
                     f"concordent sur {n(r['agree'])} des {n(r['loans'])} prêts types." if fr else
                     f"Latest ECB rate ({r['month']}): {rate}%, both programs agree on "
                     f"{n(r['agree'])} of {n(r['loans'])} typical loans.")
    return "\n\n".join(parts)


BLOCKS = {"summary": summary_block, "results": results_block}


def render(text: str, f: dict, lang: str) -> str:
    for name, fn in BLOCKS.items():
        pattern = re.compile(rf"(<!-- generated:{name} -->\n)(?:.*?\n)?(<!-- /generated:{name} -->)", re.S)
        if not pattern.search(text):
            raise SystemExit(f"missing generated:{name} block")
        text = pattern.sub(lambda m: m.group(1) + fn(f, lang) + "\n" + m.group(2), text)
    return text


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    f = facts()
    stale = []
    for lang, path in READMES.items():
        old = path.read_text(encoding="utf-8")
        new = render(old, f, lang)
        if new != old:
            stale.append(path.name)
            if not args.check:
                path.write_text(new, encoding="utf-8")
    if args.check and stale:
        print("out of date: " + ", ".join(stale) + " (run tools/readme_results.py)")
        return 1
    print("READMEs up to date" if args.check else "READMEs written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
