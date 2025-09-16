"""CSV export helpers for Assumption Ledger."""
from __future__ import annotations

import csv
import io
from typing import Iterable, List, Mapping

DEFAULT_FIELDS = [
    "assumption",
    "confidence",
    "risk",
    "priority",
    "test",
    "status",
    "owner",
    "due",
]


def normalise_row(row: Mapping[str, object]) -> List[str]:
    """Return row values as strings in export order."""
    values = []
    for field in DEFAULT_FIELDS:
        value = row.get(field, "")
        if isinstance(value, float):
            # Normalise floats for consistent output.
            value = f"{value:.2f}"
        values.append(str(value))
    return values


def to_csv(rows: Iterable[Mapping[str, object]]) -> bytes:
    """Serialise rows to CSV bytes."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(DEFAULT_FIELDS)
    for row in rows:
        writer.writerow(normalise_row(row))
    return buffer.getvalue().encode("utf-8")


__all__ = ["to_csv"]
