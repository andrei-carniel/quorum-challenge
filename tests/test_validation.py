"""Cross-file consistency: what stops processing and what only warns."""

from conftest import YEA, make_dataset

from quorum.validation import validate


def consistent_dataset(**overrides):
    base = {
        "legislators": {1: "Ana"},
        "bills": [(100, "Bill A", 1)],
        "votes": {10: 100},
        "results": [(1, 10, YEA)],
    }
    return make_dataset(**(base | overrides))


def test_consistent_data_has_no_errors_or_warnings():
    report = validate(consistent_dataset())

    assert report.is_valid
    assert report.errors == report.warnings == []


def test_result_for_unknown_vote_is_an_error():
    report = validate(consistent_dataset(results=[(1, 10, YEA), (1, 77, YEA)]))

    assert not report.is_valid
    assert "unknown vote id(s): 77" in report.errors[0]


def test_vote_for_unknown_bill_is_an_error():
    report = validate(consistent_dataset(votes={10: 100, 20: 555}))

    assert not report.is_valid
    assert "unknown bill id(s): 555" in report.errors[0]


def test_voter_missing_from_legislators_is_a_warning():
    report = validate(consistent_dataset(results=[(1, 10, YEA), (99, 10, YEA)]))

    assert report.is_valid
    assert "missing from legislators.csv" in report.warnings[0]
    assert "99" in report.warnings[0]


def test_repeated_result_in_the_same_vote_is_a_warning():
    report = validate(consistent_dataset(results=[(1, 10, YEA), (1, 10, YEA)]))

    assert report.is_valid
    assert "more than one result in the same vote" in report.warnings[0]


def test_unknown_sponsor_is_a_warning():
    report = validate(consistent_dataset(bills=[(100, "Bill A", 400100)]))

    assert report.is_valid
    assert "'Unknown'" in report.warnings[0]
    assert "400100" in report.warnings[0]
