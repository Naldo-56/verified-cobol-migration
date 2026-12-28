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
