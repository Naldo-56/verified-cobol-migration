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
