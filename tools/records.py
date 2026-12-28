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
