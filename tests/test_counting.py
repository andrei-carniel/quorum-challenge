"""Business rules for both reports, tested on small in-memory datasets."""

from conftest import NAY, YEA, make_dataset

from quorum.counting import UNKNOWN_SPONSOR, summarize_bills, summarize_legislators
from quorum.models import BillSummary, LegislatorSummary


class TestSummarizeLegislators:
    def test_counts_supported_and_opposed_bills(self):
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Bill A", 1), (200, "Bill B", 1), (300, "Bill C", 1)],
            votes={10: 100, 20: 200, 30: 300},
            results=[(1, 10, YEA), (1, 20, YEA), (1, 30, NAY)],
        )

        assert summarize_legislators(dataset) == [
            LegislatorSummary(id=1, name="Ana", num_supported_bills=2, num_opposed_bills=1)
        ]

    def test_legislator_who_never_voted_appears_with_zero_counts(self):
        dataset = make_dataset(
            legislators={1: "Ana", 2: "Bruno"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100},
            results=[(1, 10, YEA)],
        )

        bruno = summarize_legislators(dataset)[1]

        assert (bruno.num_supported_bills, bruno.num_opposed_bills) == (0, 0)

    def test_keeps_the_order_of_legislators_csv(self):
        dataset = make_dataset(legislators={3: "Caio", 1: "Ana", 2: "Bruno"})

        assert [row.id for row in summarize_legislators(dataset)] == [3, 1, 2]

    def test_bill_voted_on_twice_counts_once_per_vote_type(self):
        # The challenge data has at most one vote per bill, but real bills can have several.
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100, 11: 100},
            results=[(1, 10, YEA), (1, 11, YEA)],
        )

        assert summarize_legislators(dataset)[0].num_supported_bills == 1

    def test_voter_missing_from_legislators_is_not_added_to_the_report(self):
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100},
            results=[(1, 10, YEA), (99, 10, NAY)],
        )

        assert [row.id for row in summarize_legislators(dataset)] == [1]

    def test_no_legislators_gives_empty_report(self):
        assert summarize_legislators(make_dataset()) == []


class TestSummarizeBills:
    def test_counts_supporters_and_opposers(self):
        dataset = make_dataset(
            legislators={1: "Ana", 2: "Bruno", 3: "Caio"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100},
            results=[(1, 10, YEA), (2, 10, YEA), (3, 10, NAY)],
        )

        assert summarize_bills(dataset) == [
            BillSummary(id=100, title="Bill A", supporter_count=2, opposer_count=1, primary_sponsor="Ana")
        ]

    def test_sponsor_missing_from_legislators_is_unknown(self):
        dataset = make_dataset(legislators={1: "Ana"}, bills=[(100, "Bill A", 999)])

        assert summarize_bills(dataset)[0].primary_sponsor == UNKNOWN_SPONSOR == "Unknown"

    def test_sponsor_is_not_counted_as_a_supporter(self):
        dataset = make_dataset(legislators={1: "Ana"}, bills=[(100, "Bill A", 1)], votes={10: 100})

        bill = summarize_bills(dataset)[0]

        assert (bill.supporter_count, bill.opposer_count, bill.primary_sponsor) == (0, 0, "Ana")

    def test_bill_never_voted_on_appears_with_zero_counts(self):
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Voted", 1), (200, "Never voted", 1)],
            votes={10: 100},
            results=[(1, 10, YEA)],
        )

        never_voted = summarize_bills(dataset)[1]

        assert (never_voted.supporter_count, never_voted.opposer_count) == (0, 0)

    def test_votes_are_attributed_to_the_right_bill(self):
        dataset = make_dataset(
            legislators={1: "Ana", 2: "Bruno"},
            bills=[(100, "Bill A", 1), (200, "Bill B", 2)],
            votes={10: 100, 20: 200},
            results=[(1, 10, YEA), (2, 10, YEA), (1, 20, NAY)],
        )

        counts = {bill.id: (bill.supporter_count, bill.opposer_count) for bill in summarize_bills(dataset)}

        assert counts == {100: (2, 0), 200: (0, 1)}

    def test_voter_missing_from_legislators_still_counts_for_the_bill(self):
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100},
            results=[(1, 10, YEA), (99, 10, NAY)],
        )

        assert summarize_bills(dataset)[0].opposer_count == 1

    def test_repeated_result_for_the_same_voter_counts_once(self):
        dataset = make_dataset(
            legislators={1: "Ana"},
            bills=[(100, "Bill A", 1)],
            votes={10: 100},
            results=[(1, 10, YEA), (1, 10, YEA)],
        )

        assert summarize_bills(dataset)[0].supporter_count == 1
