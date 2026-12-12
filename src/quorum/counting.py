"""Business rules: build the two reports from a validated dataset.

These are pure functions (no file access), so every rule can be tested with a
handful of in-memory records. Both run in O(L + B + V + R) time, where the
letters are the number of legislators, bills, votes and vote results.

Counts use sets of distinct ids rather than plain counters. With the current
data (at most one vote per bill) the result is the same, but if a bill is ever
voted on more than once, a legislator still supports or opposes it only once.
"""

from collections import defaultdict

from quorum.models import BillSummary, Dataset, LegislatorSummary, VoteType

UNKNOWN_SPONSOR = "Unknown"


def summarize_legislators(dataset: Dataset) -> list[LegislatorSummary]:
    """One row per legislator in ``legislators.csv``, including those who never voted."""
    bill_by_vote = {vote.id: vote.bill_id for vote in dataset.votes}
    bills_by_type: dict[VoteType, defaultdict[int, set[int]]] = {
        vote_type: defaultdict(set) for vote_type in VoteType
    }
    for result in dataset.vote_results:
        bills_by_type[result.vote_type][result.legislator_id].add(bill_by_vote[result.vote_id])

    supported, opposed = bills_by_type[VoteType.YEA], bills_by_type[VoteType.NAY]
    return [
        LegislatorSummary(
            id=legislator.id,
            name=legislator.name,
            num_supported_bills=len(supported.get(legislator.id, set())),
            num_opposed_bills=len(opposed.get(legislator.id, set())),
        )
        for legislator in dataset.legislators
    ]


def summarize_bills(dataset: Dataset) -> list[BillSummary]:
    """One row per bill in ``bills.csv``, including bills that were never voted on."""
    bill_by_vote = {vote.id: vote.bill_id for vote in dataset.votes}
    name_by_legislator = {legislator.id: legislator.name for legislator in dataset.legislators}
    legislators_by_type: dict[VoteType, defaultdict[int, set[int]]] = {
        vote_type: defaultdict(set) for vote_type in VoteType
    }
    for result in dataset.vote_results:
        legislators_by_type[result.vote_type][bill_by_vote[result.vote_id]].add(result.legislator_id)

    supporters, opposers = legislators_by_type[VoteType.YEA], legislators_by_type[VoteType.NAY]
    return [
        BillSummary(
            id=bill.id,
            title=bill.title,
            supporter_count=len(supporters.get(bill.id, set())),
            opposer_count=len(opposers.get(bill.id, set())),
            primary_sponsor=name_by_legislator.get(bill.sponsor_id, UNKNOWN_SPONSOR),
        )
        for bill in dataset.bills
    ]
