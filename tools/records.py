"""Fixed-width record layouts shared by the generator, comparator and tests.

The layouts mirror cobol/LOANCALC.cbl. Amounts carry 2 implied decimals.
"""

from __future__ import annotations

from dataclasses import dataclass

# (name, start, length) with 0-based start, for slicing.
INPUT_FIELDS = [
    ("id", 0, 6),
    ("amount", 6, 11),     # 9(09)V99
    ("rate", 17, 6),       # 9(02)V9(04), yearly %
    ("term", 23, 3),
    ("defer", 26, 2),
    ("ins_rate", 28, 5),   # 9(01)V9(04), yearly %
    ("start", 33, 8),      # YYYYMMDD
]
INPUT_LENGTH = 41

H_FIELDS = [
    ("type", 0, 1),
    ("id", 1, 6),
    ("status", 7, 2),
    ("payment", 9, 11),
    ("insurance", 20, 9),
    ("tot_interest", 29, 11),
    ("tot_insurance", 40, 11),
    ("tot_paid", 51, 12),
]
H_LENGTH = 63
H_AMOUNTS = ["payment", "insurance", "tot_interest", "tot_insurance", "tot_paid"]

D_FIELDS = [
    ("type", 0, 1),
    ("id", 1, 6),
    ("number", 7, 3),
    ("date", 10, 8),
    ("interest", 18, 11),
    ("principal", 29, 11),
    ("insurance", 40, 9),
    ("balance", 49, 11),
]
D_LENGTH = 60
D_AMOUNTS = ["interest", "principal", "insurance", "balance"]

STATUS_TEXT = {
    "00": "Accepted",
    "10": "A numeric field contains something other than digits",
    "20": "Amount below 100 or above 5,000,000",
    "25": "Yearly rate above 20% or insurance rate above 5%",
    "30": "Term outside 1 to 360 months",
    "40": "Deferral is not shorter than the term",
    "50": "Invalid date, or year outside 1950 to 2099",
}


def split_fields(line: str, layout) -> dict[str, str]:
    return {name: line[start:start + length] for name, start, length in layout}


def parse_output_line(line: str) -> dict[str, str] | None:
    """Return the fields of an H or D line, or None if it is not one."""
    if line.startswith("H") and len(line) == H_LENGTH:
        return split_fields(line, H_FIELDS)
    if line.startswith("D") and len(line) == D_LENGTH:
        return split_fields(line, D_FIELDS)
    return None


def cents(text: str) -> int | None:
    return int(text) if text.isdigit() else None


@dataclass
class InputRecord:
    id: str
    amount: str
    rate: str
    term: str
    defer: str
    ins_rate: str
    start: str

    def line(self) -> str:
        text = (self.id + self.amount + self.rate + self.term + self.defer
                + self.ins_rate + self.start)
        if len(text) != INPUT_LENGTH:
            raise ValueError(f"record {self.id!r} has length {len(text)}: {text!r}")
        return text

    @classmethod
    def from_line(cls, line: str) -> "InputRecord":
        return cls(**split_fields(line, INPUT_FIELDS))
