"""Domain models for the legislative dataset and for the generated reports."""

from dataclasses import dataclass
from enum import IntEnum


class VoteType(IntEnum):
    """How a legislator voted, as encoded in ``vote_results.csv``."""

    YEA = 1
    NAY = 2


# --- Input models (one per CSV file) -------------------------------------------


@dataclass(frozen=True, slots=True)
class Legislator:
    id: int
    name: str


@dataclass(frozen=True, slots=True)
class Bill:
    id: int
    title: str
    sponsor_id: int


@dataclass(frozen=True, slots=True)
class Vote:
    id: int
    bill_id: int


@dataclass(frozen=True, slots=True)
class VoteResult:
    id: int
    legislator_id: int
    vote_id: int
    vote_type: VoteType


@dataclass(frozen=True, slots=True)
class Dataset:
    """All input records loaded from the data directory."""

    legislators: list[Legislator]
    bills: list[Bill]
    votes: list[Vote]
    vote_results: list[VoteResult]


# --- Output models (one per report) ---------------------------------------------
# Field names and order define the CSV columns exactly, so adding a column to a
# report means adding a field here and filling it in ``counting.py``.


@dataclass(frozen=True, slots=True)
class LegislatorSummary:
    id: int
    name: str
    num_supported_bills: int
    num_opposed_bills: int


@dataclass(frozen=True, slots=True)
class BillSummary:
    id: int
    title: str
    supporter_count: int
    opposer_count: int
    primary_sponsor: str
