"""CSV output: exact columns as specified in the challenge."""

import csv

from quorum.models import BillSummary, LegislatorSummary
from quorum.writer import write_csv


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.reader(file))


def test_legislator_report_has_the_specified_columns(tmp_path):
    path = tmp_path / "out.csv"

    write_csv(path, [LegislatorSummary(1, "Ana", 2, 0)], LegislatorSummary)

    assert read_rows(path) == [
        ["id", "name", "num_supported_bills", "num_opposed_bills"],
        ["1", "Ana", "2", "0"],
    ]


def test_bill_report_has_the_specified_columns(tmp_path):
    path = tmp_path / "out.csv"

    write_csv(path, [BillSummary(100, "Taxes, Jobs Act", 3, 1, "Unknown")], BillSummary)

    assert read_rows(path) == [
        ["id", "title", "supporter_count", "opposer_count", "primary_sponsor"],
        ["100", "Taxes, Jobs Act", "3", "1", "Unknown"],
    ]


def test_empty_report_still_has_a_header(tmp_path):
    path = tmp_path / "out.csv"

    write_csv(path, [], BillSummary)

    assert read_rows(path) == [["id", "title", "supporter_count", "opposer_count", "primary_sponsor"]]


def test_creates_the_output_folder(tmp_path):
    path = tmp_path / "new" / "folder" / "out.csv"

    write_csv(path, [], LegislatorSummary)

    assert path.exists()
