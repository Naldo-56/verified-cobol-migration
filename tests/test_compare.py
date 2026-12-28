"""The comparator detects every kind of difference and records crashes."""

import json

from compare import build_report, compare_outputs
from conftest import ROOT

REF = ROOT / "tests" / "reference"
EXPECTED_LINES = [l for l in (REF / "expected_h.txt").read_text().splitlines()]
# Put the sample D lines after their loan's H line to form a small output file.
D_LINES = (REF / "expected_d_sample.txt").read_text().splitlines()
OUTPUT = []
for h in EXPECTED_LINES:
    OUTPUT.append(h)
    OUTPUT.extend(d for d in D_LINES if d[1:7] == h[1:7])
LOANS = [{"id": h[1:7], "category": "ordinary" if i < 5 else "rejected",
          "split": "visible" if i % 2 else "hidden"} for i, h in enumerate(EXPECTED_LINES)]


def encode(lines):
    return "".join(l + "\n" for l in lines).encode()


def test_identical_outputs_match():
    r = compare_outputs(encode(OUTPUT), encode(OUTPUT), LOANS)
    assert r["identical_bytes"]
    assert r["total"]["loans_matching"] == 11
    assert r["total"]["lines_matching"] == r["total"]["lines"] == len(OUTPUT)
    assert r["differences"] == []


def test_detects_one_changed_cent():
    changed = list(OUTPUT)
    line = changed[1]                      # D line, loan 1, instalment 1
    interest = int(line[18:29]) + 1
    changed[1] = line[:18] + f"{interest:011d}" + line[29:]
    r = compare_outputs(encode(OUTPUT), encode(changed), LOANS)
    assert not r["identical_bytes"]
    assert r["total"]["loans_matching"] == 10
    assert r["total"]["lines_matching"] == len(OUTPUT) - 1
    assert r["total"]["max_diff_cents"] == 1
    [diff] = r["differences"]
    assert diff["kind"] == "changed" and diff["loan"] == "L00001"
    assert diff["fields"] == [{"name": "interest", "expected": line[18:29],
                               "actual": f"{interest:011d}", "diff_cents": 1}]


def test_detects_missing_line():
    r = compare_outputs(encode(OUTPUT), encode(OUTPUT[:2] + OUTPUT[3:]), LOANS)
    assert r["missing_lines"] == 1
    assert r["total"]["loans_matching"] == 10
    assert any(d["kind"] == "missing" for d in r["differences"])


def test_detects_extra_line():
    r = compare_outputs(encode(OUTPUT), encode(OUTPUT + [OUTPUT[-1]]), LOANS)
    assert r["extra_lines"] == 1
    assert not r["identical_bytes"]
    assert any(d["kind"] == "extra" for d in r["differences"])


def test_detects_line_with_unknown_loan():
    r = compare_outputs(encode(OUTPUT), encode(OUTPUT + ["HZZZZZZ" + "0" * 56]), LOANS)
    assert r["extra_lines"] == 1
    assert r["total"]["loans_matching"] == 11


def test_detects_trailing_space_and_order():
    spaced = [OUTPUT[0] + " "] + OUTPUT[1:]
    r = compare_outputs(encode(OUTPUT), encode(spaced), LOANS)
    assert r["total"]["loans_matching"] == 10
    swapped = OUTPUT[5:] + OUTPUT[:5]
    r = compare_outputs(encode(OUTPUT), encode(swapped), LOANS)
    assert r["total"]["loans_matching"] == 11 and not r["identical_bytes"]


def test_scores_split_by_category_and_visibility():
    changed = list(OUTPUT)
    changed[0] = changed[0][:-1] + "9"
    r = compare_outputs(encode(OUTPUT), encode(changed), LOANS)
    assert r["by_category"]["ordinary"]["loans_matching"] == 4
    assert r["by_category"]["rejected"]["loans_matching"] == 6
    assert r["by_split"]["hidden"]["loans_matching"] == r["by_split"]["hidden"]["loans"] - 1


def _write_loans(tmp_path):
    path = tmp_path / "loans.json"
    path.write_text(json.dumps({"loans": LOANS}))
    return path


def test_records_a_crash(cobol_bin, tmp_path):
    script = tmp_path / "crash.py"
    script.write_text("raise RuntimeError('boom')\n")
    r = build_report(script, REF / "input.txt", _write_loans(tmp_path), cobol_bin)
    assert r["run"]["outcome"] == "crashed"
    assert "boom" in r["run"]["stderr_tail"]
    assert r["total"]["loans_matching"] == 0
    assert r["missing_lines"] == r["total"]["lines"]


def test_records_a_timeout(cobol_bin, tmp_path):
    script = tmp_path / "slow.py"
    script.write_text("import time\ntime.sleep(30)\n")
    r = build_report(script, REF / "input.txt", _write_loans(tmp_path), cobol_bin, timeout=1)
    assert r["run"]["outcome"] == "timeout"


def test_perfect_candidate_scores_full(cobol_bin, tmp_path):
    """A candidate that copies the COBOL output exactly is scored as a full match."""
    script = tmp_path / "copy.py"
    script.write_text(
        "import os, subprocess\n"
        f"subprocess.run([{str(cobol_bin)!r}], check=True)\n")
    r = build_report(script, REF / "input.txt", _write_loans(tmp_path), cobol_bin)
    assert r["run"]["outcome"] == "ok"
    assert r["identical_bytes"]
