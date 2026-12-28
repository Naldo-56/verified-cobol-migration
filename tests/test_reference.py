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


def test_line_lengths_and_order(cobol_bin, tmp_path):
    out = run_program(cobol_bin, REF / "input.txt", tmp_path)
    for line in out:
        assert len(line) == (63 if line[0] == "H" else 60), line
    ids = [line[1:7] for line in out if line[0] == "H"]
    assert ids == [f"L{n:05d}" for n in range(1, 12)]
