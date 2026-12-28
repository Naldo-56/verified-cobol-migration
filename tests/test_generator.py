"""The loan generator is deterministic and matches the committed data."""

import collections
import json

import generate_loans
from conftest import ROOT


def test_generator_is_deterministic(tmp_path):
    generate_loans.main(["--out", str(tmp_path / "a")])
    generate_loans.main(["--out", str(tmp_path / "b")])
    for name in ("loans.txt", "loans.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_committed_data_is_up_to_date(tmp_path):
    generate_loans.main(["--out", str(tmp_path)])
    for name in ("loans.txt", "loans.json"):
        assert (tmp_path / name).read_bytes() == (ROOT / "data" / name).read_bytes(), name


def test_categories_and_split():
    data = json.loads((ROOT / "data" / "loans.json").read_text(encoding="utf-8"))
    loans = data["loans"]
    assert len(loans) == 300
    assert all(len(l["record"]) == 41 for l in loans)
    counts = collections.Counter(l["category"] for l in loans)
    assert counts == {c["key"]: c["count"] for c in data["categories"]}
    splits = collections.Counter(l["split"] for l in loans)
    assert splits == {"visible": 200, "hidden": 100}
    for c in data["categories"]:
        visible = sum(1 for l in loans if l["category"] == c["key"] and l["split"] == "visible")
        assert abs(visible - c["count"] * 2 / 3) < 1
