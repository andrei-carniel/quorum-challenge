"""The whole program on the provided data: regression values, invariants and CLI behaviour.

The expected values below were checked against an independent count (nested
loops over the raw CSV strings), not produced by this program.
"""

import csv
import logging

import pytest
from conftest import REAL_DATA_DIR

from quorum.main import BILLS_REPORT, LEGISLATORS_REPORT, main

EXPECTED_BILLS = [
    ["2952375", "H.R. 5376: Build Back Better Act", "6", "13", "Rep. John Yarmuth (D-KY-3)"],
    ["2900994", "H.R. 3684: Infrastructure Investment and Jobs Act", "13", "6", "Unknown"],
]

# Every legislator voted on both bills (one yea, one nay) except John Yarmuth,
# who sponsored a bill but cast no votes.
EXPECTED_LEGISLATOR_COUNTS = {
    904789: (1, 1), 1603850: (1, 1), 1852382: (1, 1), 904796: (1, 1), 15318: (1, 1),
    1269775: (1, 1), 412649: (1, 1), 412421: (1, 1), 15367: (1, 1), 412487: (1, 1),
    1269767: (1, 1), 905216: (1, 1), 1269778: (1, 1), 412393: (1, 1), 400380: (1, 1),
    1269790: (1, 1), 400414: (1, 1), 17941: (1, 1), 400440: (1, 1), 412211: (0, 0),
}  # fmt: skip

TOTAL_VOTE_RESULTS = 38


def read_dicts(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


@pytest.fixture
def reports(tmp_path):
    assert main(["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(tmp_path)]) == 0
    return read_dicts(tmp_path / LEGISLATORS_REPORT), read_dicts(tmp_path / BILLS_REPORT)


def test_bill_report_matches_expected_values(reports):
    _, bills = reports

    assert [list(row.values()) for row in bills] == EXPECTED_BILLS


def test_legislator_report_matches_expected_values(reports):
    legislators, _ = reports

    counts = {int(r["id"]): (int(r["num_supported_bills"]), int(r["num_opposed_bills"])) for r in legislators}
    assert counts == EXPECTED_LEGISLATOR_COUNTS


def test_every_vote_result_is_counted_exactly_once_in_each_report(reports):
    # Invariant: no vote is lost or double counted (holds while each legislator votes once per bill).
    legislators, bills = reports

    bill_total = sum(int(r["supporter_count"]) + int(r["opposer_count"]) for r in bills)
    legislator_total = sum(int(r["num_supported_bills"]) + int(r["num_opposed_bills"]) for r in legislators)
    assert bill_total == legislator_total == TOTAL_VOTE_RESULTS


def test_running_twice_produces_identical_files(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second, second):  # the repeated run also checks overwriting
        assert main(["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(output)]) == 0

    for report in (LEGISLATORS_REPORT, BILLS_REPORT):
        assert (first / report).read_bytes() == (second / report).read_bytes()


def test_reports_the_unknown_sponsor_as_a_warning(tmp_path, caplog):
    with caplog.at_level(logging.WARNING):
        main(["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(tmp_path)])

    assert "400100" in caplog.text


def test_inconsistent_data_fails_without_writing_reports(data_dir, tmp_path, caplog):
    folder = data_dir(votes="id,bill_id\n10,555\n")
    output = tmp_path / "output"

    assert main(["--data-dir", str(folder), "--output-dir", str(output)]) == 1
    assert "unknown bill id(s): 555" in caplog.text
    assert not output.exists()


def test_malformed_data_fails_with_exit_code_1(data_dir, tmp_path, caplog):
    folder = data_dir(vote_results="id,legislator_id,vote_id,vote_type\n1000,1,10,3\n")

    assert main(["--data-dir", str(folder), "--output-dir", str(tmp_path / "out")]) == 1
    assert "unknown vote type 3" in caplog.text


def test_missing_data_folder_fails_with_exit_code_1(tmp_path, caplog):
    assert main(["--data-dir", str(tmp_path / "nowhere"), "--output-dir", str(tmp_path / "out")]) == 1
    assert "nowhere" in caplog.text


def test_refuses_to_write_reports_into_the_data_folder(data_dir, caplog):
    # bills.csv is both an input and an output name, so this would overwrite the input.
    folder = data_dir()
    original = (folder / "bills.csv").read_text(encoding="utf-8")

    assert main(["--data-dir", str(folder), "--output-dir", str(folder)]) == 1
    assert (folder / "bills.csv").read_text(encoding="utf-8") == original
    assert "must be different" in caplog.text
