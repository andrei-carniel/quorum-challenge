"""Shared helpers for building small, explicit test datasets."""

from collections.abc import Callable
from pathlib import Path

import pytest

from quorum.models import Bill, Dataset, Legislator, Vote, VoteResult, VoteType

YEA, NAY = VoteType.YEA, VoteType.NAY

REAL_DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def make_dataset(
    legislators: dict[int, str] | None = None,
    bills: list[tuple[int, str, int]] | None = None,
    votes: dict[int, int] | None = None,
    results: list[tuple[int, int, VoteType]] | None = None,
) -> Dataset:
    """Build a Dataset from compact literals.

    legislators: {id: name}; bills: [(id, title, sponsor_id)];
    votes: {vote_id: bill_id}; results: [(legislator_id, vote_id, vote_type)].
    Vote result ids are generated, since no rule depends on them.
    """
    return Dataset(
        legislators=[Legislator(id=i, name=n) for i, n in (legislators or {}).items()],
        bills=[Bill(id=i, title=t, sponsor_id=s) for i, t, s in (bills or [])],
        votes=[Vote(id=v, bill_id=b) for v, b in (votes or {}).items()],
        vote_results=[
            VoteResult(id=index, legislator_id=lid, vote_id=vid, vote_type=vtype)
            for index, (lid, vid, vtype) in enumerate(results or [], start=1)
        ],
    )


VALID_FILES = {
    "legislators.csv": "id,name\n1,Ana\n2,Bruno\n",
    "bills.csv": "id,title,sponsor_id\n100,Clean Water Act,1\n",
    "votes.csv": "id,bill_id\n10,100\n",
    "vote_results.csv": "id,legislator_id,vote_id,vote_type\n1000,1,10,1\n1001,2,10,2\n",
}


@pytest.fixture
def data_dir(tmp_path: Path) -> Callable[..., Path]:
    """Return a function that writes a data folder; keyword arguments override single files."""

    def _write(**overrides: str) -> Path:
        folder = tmp_path / "data"
        folder.mkdir(exist_ok=True)
        files = VALID_FILES | {f"{name}.csv": content for name, content in overrides.items()}
        for filename, content in files.items():
            (folder / filename).write_text(content, encoding="utf-8", newline="")
        return folder

    return _write
