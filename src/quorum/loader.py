"""Read the input CSV files into typed domain models.

Every value is converted at the boundary (ids to ``int``, vote types to
``VoteType``), so the rest of the program never compares strings with integers.
Malformed input fails fast with a message naming the file, line and field.
"""

import csv
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Protocol, TypeVar

from quorum.errors import DataValidationError
from quorum.models import Bill, Dataset, Legislator, Vote, VoteResult, VoteType

LEGISLATORS_FILE = "legislators.csv"
BILLS_FILE = "bills.csv"
VOTES_FILE = "votes.csv"
VOTE_RESULTS_FILE = "vote_results.csv"


class _HasId(Protocol):
    @property
    def id(self) -> int: ...


RecordT = TypeVar("RecordT", bound=_HasId)


class _Row:
    """One CSV row, with typed accessors that report where a bad value came from."""

    def __init__(self, path: Path, line_number: int, values: dict[str, str | None]) -> None:
        self._path = path
        self._line_number = line_number
        self._values = values

    def text(self, field: str) -> str:
        value = self._values.get(field)
        if value is None:
            raise self._error(field, "value is missing")
        return value.strip()

    def integer(self, field: str) -> int:
        value = self.text(field)
        try:
            return int(value)
        except ValueError:
            raise self._error(field, f"expected an integer, got {value!r}") from None

    def vote_type(self, field: str) -> VoteType:
        value = self.integer(field)
        try:
            return VoteType(value)
        except ValueError:
            allowed = ", ".join(f"{member.value} ({member.name.lower()})" for member in VoteType)
            raise self._error(field, f"unknown vote type {value}; expected {allowed}") from None

    def _error(self, field: str, problem: str) -> DataValidationError:
        return DataValidationError(f"{self._path.name}, line {self._line_number}, field '{field}': {problem}")


def _read_rows(path: Path, required_columns: tuple[str, ...]) -> Iterator[_Row]:
    # newline="" lets the csv module handle CRLF line endings; utf-8-sig drops a BOM if present.
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = set(required_columns) - set(reader.fieldnames or [])
        if missing:
            raise DataValidationError(
                f"{path.name}: missing required column(s): {', '.join(sorted(missing))}"
            )
        for line_number, values in enumerate(reader, start=2):  # line 1 is the header
            yield _Row(path, line_number, values)


def _load(path: Path, required_columns: tuple[str, ...], build: Callable[[_Row], RecordT]) -> list[RecordT]:
    records = [build(row) for row in _read_rows(path, required_columns)]
    duplicates = sorted(record_id for record_id, count in Counter(r.id for r in records).items() if count > 1)
    if duplicates:
        raise DataValidationError(f"{path.name}: duplicate id(s): {', '.join(map(str, duplicates))}")
    return records


def load_legislators(path: Path) -> list[Legislator]:
    return _load(path, ("id", "name"), lambda row: Legislator(id=row.integer("id"), name=row.text("name")))


def load_bills(path: Path) -> list[Bill]:
    return _load(
        path,
        ("id", "title", "sponsor_id"),
        lambda row: Bill(id=row.integer("id"), title=row.text("title"), sponsor_id=row.integer("sponsor_id")),
    )


def load_votes(path: Path) -> list[Vote]:
    return _load(
        path, ("id", "bill_id"), lambda row: Vote(id=row.integer("id"), bill_id=row.integer("bill_id"))
    )


def load_vote_results(path: Path) -> list[VoteResult]:
    return _load(
        path,
        ("id", "legislator_id", "vote_id", "vote_type"),
        lambda row: VoteResult(
            id=row.integer("id"),
            legislator_id=row.integer("legislator_id"),
            vote_id=row.integer("vote_id"),
            vote_type=row.vote_type("vote_type"),
        ),
    )


def load_dataset(data_dir: Path) -> Dataset:
    return Dataset(
        legislators=load_legislators(data_dir / LEGISLATORS_FILE),
        bills=load_bills(data_dir / BILLS_FILE),
        votes=load_votes(data_dir / VOTES_FILE),
        vote_results=load_vote_results(data_dir / VOTE_RESULTS_FILE),
    )
