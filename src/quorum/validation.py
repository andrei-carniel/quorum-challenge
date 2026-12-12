"""Cross-file consistency checks.

Each file is already well-formed when it gets here (see ``loader.py``). This
module checks how the files relate to each other and sorts every problem into:

* errors: the counts would be wrong, so processing must stop;
* warnings: the counts are still correct, but the data has a gap worth reporting.
"""

from collections import Counter
from dataclasses import dataclass, field

from quorum.models import Dataset


@dataclass(frozen=True, slots=True)
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def _ids(values: set[int]) -> str:
    return ", ".join(map(str, sorted(values)))


def validate(dataset: Dataset) -> ValidationReport:
    report = ValidationReport()
    legislator_ids = {legislator.id for legislator in dataset.legislators}
    bill_ids = {bill.id for bill in dataset.bills}
    vote_ids = {vote.id for vote in dataset.votes}

    # A vote result we cannot attach to a bill would silently disappear from the counts.
    orphan_vote_ids = {result.vote_id for result in dataset.vote_results} - vote_ids
    if orphan_vote_ids:
        report.errors.append(f"vote_results.csv references unknown vote id(s): {_ids(orphan_vote_ids)}")

    orphan_bill_ids = {vote.bill_id for vote in dataset.votes} - bill_ids
    if orphan_bill_ids:
        report.errors.append(f"votes.csv references unknown bill id(s): {_ids(orphan_bill_ids)}")

    # The vote still happened, so it counts towards the bill; only the voter's name is missing.
    unknown_voter_ids = {result.legislator_id for result in dataset.vote_results} - legislator_ids
    if unknown_voter_ids:
        report.warnings.append(
            "vote_results.csv references legislator id(s) missing from legislators.csv "
            f"(counted in bill totals, absent from the legislator report): {_ids(unknown_voter_ids)}"
        )

    repeated = Counter((result.legislator_id, result.vote_id) for result in dataset.vote_results)
    repeated_voters = {legislator_id for (legislator_id, _), count in repeated.items() if count > 1}
    if repeated_voters:
        report.warnings.append(
            "legislator id(s) with more than one result in the same vote (counted once): "
            f"{_ids(repeated_voters)}"
        )

    unknown_sponsor_ids = {bill.sponsor_id for bill in dataset.bills} - legislator_ids
    if unknown_sponsor_ids:
        report.warnings.append(
            f"bills.csv sponsor id(s) missing from legislators.csv (reported as 'Unknown'): "
            f"{_ids(unknown_sponsor_ids)}"
        )

    return report
