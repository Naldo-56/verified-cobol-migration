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
