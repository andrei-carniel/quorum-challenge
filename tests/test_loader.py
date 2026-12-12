"""Parsing of the input CSVs: types, formats and malformed files."""

import pytest

from quorum.errors import DataValidationError
from quorum.loader import load_bills, load_dataset, load_legislators, load_vote_results
from quorum.models import Bill, Legislator, VoteType


def test_loads_all_files_with_integer_ids(data_dir):
    dataset = load_dataset(data_dir())

    assert dataset.legislators == [Legislator(id=1, name="Ana"), Legislator(id=2, name="Bruno")]
    assert dataset.bills == [Bill(id=100, title="Clean Water Act", sponsor_id=1)]
    assert dataset.votes[0].bill_id == 100
    assert [r.vote_type for r in dataset.vote_results] == [VoteType.YEA, VoteType.NAY]


def test_handles_windows_line_endings_without_final_newline(data_dir):
    # The provided files use CRLF and most of them lack a trailing newline.
    folder = data_dir(legislators="id,name\r\n1,Ana\r\n2,Bruno")

    assert [legislator.id for legislator in load_legislators(folder / "legislators.csv")] == [1, 2]


def test_handles_byte_order_mark(data_dir):
    folder = data_dir(legislators="﻿id,name\n1,Ana\n")

    assert load_legislators(folder / "legislators.csv") == [Legislator(id=1, name="Ana")]


def test_keeps_commas_inside_quoted_titles(data_dir):
    folder = data_dir(bills='id,title,sponsor_id\n100,"Taxes, Jobs and Growth Act",1\n')

    assert load_bills(folder / "bills.csv")[0].title == "Taxes, Jobs and Growth Act"


def test_header_only_file_gives_no_records(data_dir):
    folder = data_dir(votes="id,bill_id\n")

    assert load_dataset(folder).votes == []


def test_missing_column_is_rejected(data_dir):
    folder = data_dir(bills="id,title\n100,Clean Water Act\n")

    with pytest.raises(DataValidationError, match=r"bills\.csv: missing required column\(s\): sponsor_id"):
        load_bills(folder / "bills.csv")


def test_non_integer_id_is_rejected_with_its_location(data_dir):
    folder = data_dir(legislators="id,name\n1,Ana\nabc,Bruno\n")

    with pytest.raises(
        DataValidationError, match=r"legislators\.csv, line 3, field 'id': expected an integer"
    ):
        load_legislators(folder / "legislators.csv")


def test_missing_value_is_rejected(data_dir):
    folder = data_dir(bills="id,title,sponsor_id\n100,Clean Water Act\n")

    with pytest.raises(DataValidationError, match=r"line 2, field 'sponsor_id': value is missing"):
        load_bills(folder / "bills.csv")


@pytest.mark.parametrize("vote_type", ["0", "3", "-1"])
def test_unknown_vote_type_is_rejected(data_dir, vote_type):
    folder = data_dir(vote_results=f"id,legislator_id,vote_id,vote_type\n1000,1,10,{vote_type}\n")

    with pytest.raises(DataValidationError, match=f"unknown vote type {vote_type}"):
        load_vote_results(folder / "vote_results.csv")


def test_duplicate_ids_are_rejected(data_dir):
    folder = data_dir(legislators="id,name\n1,Ana\n1,Ana Again\n")

    with pytest.raises(DataValidationError, match=r"legislators\.csv: duplicate id\(s\): 1"):
        load_legislators(folder / "legislators.csv")


def test_missing_file_raises_file_not_found(data_dir):
    folder = data_dir()
    (folder / "votes.csv").unlink()

    with pytest.raises(FileNotFoundError):
        load_dataset(folder)
