"""Write report rows to CSV, with columns taken from the row dataclass."""

import csv
from collections.abc import Sequence
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any


def write_csv(path: Path, rows: Sequence[Any], row_type: type) -> None:
    """Write ``rows`` (instances of the dataclass ``row_type``) to ``path``.

    ``row_type`` is passed explicitly so an empty report still gets its header.
    The file is overwritten, so running the program twice gives the same output.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=[f.name for f in fields(row_type)])
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)
