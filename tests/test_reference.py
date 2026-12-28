"""The compiled COBOL program reproduces the reference results from the brief."""

from conftest import ROOT, run_program

REF = ROOT / "tests" / "reference"


def test_header_lines_match_reference(cobol_bin, tmp_path):
    out = run_program(cobol_bin, REF / "input.txt", tmp_path)
    headers = [line for line in out if line.startswith("H")]
    assert headers == (REF / "expected_h.txt").read_text().splitlines()


def test_detail_sample_matches_reference(cobol_bin, tmp_path):
    out = set(run_program(cobol_bin, REF / "input.txt", tmp_path))
    for line in (REF / "expected_d_sample.txt").read_text().splitlines():
        assert line in out, line
