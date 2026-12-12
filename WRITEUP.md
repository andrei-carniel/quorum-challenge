# Write-up

Setup, design decisions, data contract and test strategy are in [README.md](README.md).

## 1. Time complexity and tradeoffs

> Discuss your solution's time complexity. What tradeoffs did you make?

Let L, B, V and R be the number of legislators, bills, votes and vote results.

**Overall: O(L + B + V + R) time**, linear in the size of the input.

- **Loading** reads each file once and converts each row once: O(L + B + V + R). The duplicate id check uses a `Counter`, also linear.
- **Validation** builds sets of ids and compares them: O(L + B + V + R).
- **Counting** first builds dictionary indexes (`vote_id → bill_id`, `legislator_id → name`) in O(V + L), then visits every vote result exactly once, with O(1) average lookups and set insertions: O(R). Building the report rows walks the legislator and bill lists once: O(L + B).
- **Writing** is proportional to the number of rows: O(L + B).

The key choice is the index. Finding the bill of each vote result by scanning the list of votes would cost O(R × V); a dictionary lookup makes it O(R) overall.

Space is also O(L + B + V + R). The README has measurements (about 168 bytes per vote result in memory) and the scaling options.

**Tradeoffs:**

- **Load everything, then process.** Simple, and it allows the whole dataset to be validated before any report is written, so a bad file never produces a partial result. The cost is memory proportional to the input. Streaming `vote_results.csv` would reduce space to O(L + B + V), at the price of validating while counting.
- **Fail fast on errors, warn on gaps.** Inconsistencies that would make totals wrong (a vote result for an unknown vote, an invalid vote type) stop the program with exit code 1. Gaps that leave totals correct (an unknown sponsor, a voter missing from the legislator list) are reported as warnings and processing continues. Silently skipping rows was ruled out.
- **Sets instead of counters.** Counting distinct ids costs slightly more memory than incrementing integers, but keeps the result correct if a bill is voted on more than once or a row is repeated.
- **Standard library instead of a dataframe library.** A dataframe would shorten the code, but would hide the join and aggregation behind library defaults (for example, a legislator with no votes silently disappears after a group-by). Plain Python keeps every rule explicit and testable, with zero runtime dependencies.
- **Explicit layers instead of a single script.** A single script would be shorter, but the separation (loader, validation, counting, writer) is what lets each rule be tested in isolation and keeps future changes local.

## 2. Supporting future columns such as "Bill Voted On Date" or "Co-Sponsors"

> How would you change your solution to account for future columns that might be requested, such as "Bill Voted On Date" or "Co-Sponsors"?

The extension point is the report dataclass in `models.py`: its fields define the CSV columns, and `writer.py` derives the header from them. A new column means a new field, the logic that fills it in `counting.py`, and its tests. The loader, validation and writer only change when a new input is involved.

**Bill Voted On Date.** The date belongs to a `Vote`, not to a `Bill`, because a bill can be voted on several times. Steps:

1. Add `date: datetime.date` to the `Vote` model. In `votes.csv` the value would be an ISO 8601 date (`YYYY-MM-DD`, e.g. `2021-11-05`), which avoids the ambiguity between U.S. `MM/DD/YYYY` and other `DD/MM/YYYY` conventions. A new `_Row.date()` accessor would parse it with `date.fromisoformat`, and an invalid or missing date would be rejected with file, line and field, like the other typed fields.
2. Add `voted_on_date: datetime.date | None` to `BillSummary` and fill it from the bill's vote through the existing `vote → bill` index. It is written back as `YYYY-MM-DD`, and left empty for a bill that was never voted on.

With at most one vote per bill this is direct. With several votes it becomes a product decision rather than a coding one: show the most recent vote, or move to one row per vote (in which case the support and opposition counts should also be per vote). I would confirm that with the team before implementing.

**Co-Sponsors.** A bill has one primary sponsor but can have any number of co-sponsors. In the U.S. House there has been no limit since 1979 ([Congressional Research Service, RS22477](https://www.everycrsreport.com/reports/RS22477.html)). So this is a many-to-many relationship and cannot be one column per co-sponsor. Steps:

1. A new input file, for example `bill_cosponsors.csv` with `bill_id` and `legislator_id`, a `Cosponsorship` model and a loader function.
2. Validation: unknown bills are errors; unknown legislators are warnings and appear as `Unknown`, consistent with the primary sponsor.
3. An index `bill_id → [legislator ids]`, built in one pass: still O(L + B + V + R + C), where C is the number of co-sponsorships.
4. A `co_sponsors` field in `BillSummary`, with names sorted and joined by `"; "` in a single cell. If the consumers need to analyse co-sponsorship, a separate long-format report (one row per bill and co-sponsor) is easier to use than a joined string.

In real data, co-sponsors join and withdraw over time, so a complete model would store the dates of each co-sponsorship.

Derived columns, such as a support percentage, need no new input at all: they are computed in `counting.py` from the existing counts.

## 3. Generating CSVs for a given list of legislators or bills

> How would you change your solution if instead of receiving CSVs of data, you were given a list of legislators or bills that you should generate a CSV for?

The counting rules would not change: they are pure functions over records, so they work the same on a subset.

**As a batch option**, I would add `--legislator-ids` and `--bill-ids` (or a file with one id per line) and filter before counting:

- For bills: keep only the votes of the requested bills and the vote results of those votes, then count.
- For legislators: keep only the vote results cast by the requested legislators, then count.
- Requested ids that do not exist in the data are reported, following the same error and warning policy as the rest of the program.

The worst case is still one pass over the vote results, O(R), but the work after filtering is proportional to the requested subset, and only the requested rows are written.

**If the lists arrive on demand** (for example, from a UI or an API), re-reading every CSV per request would waste time. I would load the data into a relational database with indexes on `vote_results(legislator_id)` and `vote_results(vote_id)`, so each request costs proportionally to the rows it touches, and the counts become a `JOIN` plus `GROUP BY` filtered by the requested ids. Frequently requested aggregates could be precomputed when new votes arrive.

At that point the tool becomes a service, and the operational concerns that are out of proportion for a batch script start to apply: health checks, request metrics and latency, alerts and caching.

## 4. Time spent

> How long did you spend working on the assignment?

About 3 hours, from 14:00 to roughly 17:00 (Brasília time), covering data exploration, implementation, tests and documentation. Setting up the development environment the evening before is not included.

I used an AI assistant (Claude) as a pair programmer for drafting code, tests and documentation. I reviewed every decision, ran the tests myself, deliberately broke the business rules to confirm the tests catch it, and can explain each part of the solution.

## What I would do with more time

- **Continuous integration:** a GitHub Actions workflow running `ruff`, `pytest` and a strict type check (`mypy --strict`) on every push.
- **Streaming loader** for large inputs, as described in question 1.
- **Property-based tests** (`hypothesis`) to check the counting invariant on randomly generated datasets, not only on the provided one.
- **Clarify the multiple-votes-per-bill rule** with the product team, since it affects both the counts and the "Bill Voted On Date" column.
- **Source adapters:** if data came from several sources, one adapter per source converting to the same models, so validation and counting stay unchanged.
- **Team workflow:** this was a short, single-author task, so I committed directly to the default branch in small steps. With a team, I would use feature branches, pull requests and required CI checks.
- **If this grew into a product:** move the data into a relational database (as in question 3) so it can be queried and kept over time, and feed a dashboard from it. Before building either, I would confirm who the users are and which questions they need answered, since that decides the schema, the indexes and what the dashboard shows.
