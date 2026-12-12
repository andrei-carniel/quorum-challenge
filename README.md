# Quorum Coding Challenge: Legislative Votes

Summarizes legislative voting data into two CSV reports: how many bills each legislator supported or opposed, and how many legislators supported or opposed each bill, with its primary sponsor.

Repository: https://github.com/andrei-carniel/quorum-challenge

Answers to the challenge questions are in [WRITEUP.md](WRITEUP.md).

## Requirements

- Python 3.11 or newer (the test suite passes on 3.11, 3.12 and 3.13).
- No runtime dependencies. The program uses only the standard library (`csv`, `collections`, `dataclasses`, `logging`), so the join and aggregation logic is written out explicitly and covered by tests, instead of being delegated to a dataframe library.
- Development tools (`pytest`, `pytest-cov`, `ruff`) are declared as the `dev` extra in `pyproject.toml`. There is no `requirements.txt` on purpose: with zero runtime dependencies it would only repeat `pyproject.toml`, and two sources for the same information tend to drift apart.

## Setup

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
python -m quorum
```

This reads the four CSVs from `data/` and writes the reports to `output/`:

| Report | Content |
|---|---|
| `output/legislators-support-oppose-count.csv` | One row per legislator |
| `output/bills.csv` | One row per bill |

Options:

| Option | Default | Purpose |
|---|---|---|
| `--data-dir` | `data` | Folder with the input CSVs |
| `--output-dir` | `output` | Folder for the reports (must differ from the data folder) |
| `--log-file` | none | Also append the log to this file, for example `--log-file logs/quorum.log` |

Any folder can be used, for example on another drive (quote paths that contain spaces):

```powershell
python -m quorum --data-dir "D:\datasets\house 2021" --output-dir C:\reports\quorum
```

By default the log goes only to the terminal. To also keep it in a file:

```bash
python -m quorum --log-file logs/quorum.log
```

The folder is created if needed, every line gets a timestamp, and each run is appended, so the file keeps a history of runs. The file is rotated weekly and old files are deleted after 52 weeks. The `logs/` folder is ignored by git.

The reports are rewritten on every run, so they always reflect the current input. Running twice produces byte-identical files.

The exit code is `0` on success and `1` when the input is missing, malformed or inconsistent, so a scheduler or script can react to failures.

Example output:

```
INFO: Loaded 20 legislators, 2 bills, 2 votes, 38 vote results
WARNING: bills.csv sponsor id(s) missing from legislators.csv (reported as 'Unknown'): 400100
INFO: Wrote 20 rows to output/legislators-support-oppose-count.csv
INFO: Wrote 2 rows to output/bills.csv
INFO: Finished with 1 warning(s)
```

## Results

| Bill | Supporters | Opposers | Primary sponsor |
|---|---|---|---|
| H.R. 5376: Build Back Better Act | 6 | 13 | Rep. John Yarmuth (D-KY-3) |
| H.R. 3684: Infrastructure Investment and Jobs Act | 13 | 6 | Unknown |

Nineteen legislators supported one bill and opposed the other. Rep. John Yarmuth cast no votes and appears with 0 and 0.

## Tests

```bash
pytest                          # 51 tests, coverage report in the terminal
pytest -v                       # list every test by name
pytest --cov-report=html        # browsable report in htmlcov/index.html
ruff check . && ruff format --check .   # lint and formatting
```

Line and branch coverage is 100%, and the run fails if it drops below 95%. Coverage is a side effect here, not the goal: the tests were derived from the requirements, from the problems found in the data, and from the ways this program could be **silently wrong** (comparing string ids with integers, dropping legislators who never voted, counting a vote twice, overwriting the input `bills.csv`).

| Layer | File | Tests | What it proves |
|---|---|---|---|
| Business rules | `test_counting.py` | 13 | Counts per legislator and per bill; legislators and bills without votes appear with zeros; unknown sponsor becomes `Unknown`; a sponsor is not counted as a supporter; repeated results count once |
| Input boundary | `test_loader.py` | 13 | Ids become integers; CRLF, missing final newline, BOM and quoted commas are handled; missing columns or values, non-integer ids, unknown vote types and duplicate ids are rejected with file, line and field |
| Cross-file consistency | `test_validation.py` | 6 | Which problems stop processing (errors) and which are only reported (warnings) |
| Output contract | `test_writer.py` | 4 | Exact columns and order required by the challenge, header even when empty |
| End to end | `test_end_to_end.py` | 9 | Regression against expected values, the counting invariant, idempotency, exit codes, protection of the input folder |
| Operations | `test_logging.py` | 6 | Run summary, optional log file, history across runs, weekly rotation |

### How correctness was proven

1. **Independent expected values.** The expected numbers in the end-to-end tests were computed with a different method (nested loops over the raw CSV strings), not produced by this program, so the regression test is not circular.
2. **Invariant.** The sum of supporters and opposers over all bills, and of supported and opposed bills over all legislators, must both equal the number of vote results (38). This checks a law rather than a single value: if any vote is lost or double counted, it fails.
3. **Negative tests.** Malformed or inconsistent input must fail loudly, with a clear message and exit code 1, and never produce a partial or wrong report.
4. **Mutation check.** Deliberately changing the business rule (renaming the `Unknown` sponsor) makes the tests fail, which shows they verify behaviour and do not merely execute lines.
5. **Reproducibility.** Besides the automated idempotency test, the reports were deleted and regenerated from scratch, and git showed no difference from the committed files.

Not tested on purpose: the standard library itself (CSV quoting rules, log file deletion by `TimedRotatingFileHandler`), only the way this code uses it. There are no load or benchmark tests, because the program runs in milliseconds on this data. Scaling is discussed below.

## Architecture

```
data/*.csv ──► loader ──► validation ──► counting ──► writer ──► output/*.csv
              (types)    (consistency)  (pure rules)  (exact columns)
```

```
src/quorum/
├── models.py       Dataclasses for input records and report rows; report fields define the CSV columns
├── loader.py       Reads the CSVs, converts types at the boundary, rejects malformed rows
├── validation.py   Cross-file checks, sorted into errors and warnings
├── counting.py     Business rules as pure functions (no file access), easy to test in isolation
├── writer.py       Writes any report dataclass to CSV
├── errors.py       DataValidationError, so data problems are told apart from programming bugs
├── main.py         Command-line interface, logging and exit codes
└── __main__.py     Enables `python -m quorum`
tests/              One test file per layer, plus end to end and logging
```

Each layer has one responsibility, so a change stays local: a new input source changes only the loader, a new rule only `counting.py`, a new column only a dataclass and the rule that fills it.

## Data contract

Input (all files are required and must have a header row):

| File | Column | Type | Validation |
|---|---|---|---|
| `legislators.csv` | `id` | integer | required, unique |
| | `name` | string | required |
| `bills.csv` | `id` | integer | required, unique |
| | `title` | string | required |
| | `sponsor_id` | integer | required; if not in `legislators.csv`, reported as `Unknown` (warning) |
| `votes.csv` | `id` | integer | required, unique |
| | `bill_id` | integer | required; must exist in `bills.csv` (error) |
| `vote_results.csv` | `id` | integer | required, unique |
| | `legislator_id` | integer | required; if not in `legislators.csv`, counted in bill totals only (warning) |
| | `vote_id` | integer | required; must exist in `votes.csv` (error) |
| | `vote_type` | integer | required; `1` (yea) or `2` (nay), anything else is an error |

Output (columns in this exact order):

| Report | Column | Type | Description |
|---|---|---|---|
| `legislators-support-oppose-count.csv` | `id` | integer | The id of the legislator |
| | `name` | string | The name of the legislator |
| | `num_supported_bills` | integer | Number of distinct bills the legislator voted yea on (0 if none) |
| | `num_opposed_bills` | integer | Number of distinct bills the legislator voted nay on (0 if none) |
| `bills.csv` | `id` | integer | The id of the bill |
| | `title` | string | The title of the bill |
| | `supporter_count` | integer | Number of distinct legislators who voted yea on the bill (0 if never voted on) |
| | `opposer_count` | integer | Number of distinct legislators who voted nay on the bill (0 if never voted on) |
| | `primary_sponsor` | string | Name of the primary sponsor, or `Unknown` if the sponsor is not in `legislators.csv` |

Every legislator in `legislators.csv` and every bill in `bills.csv` appears exactly once, in the order of the input file.

## Design decisions

**Data problems are classified, never ignored.** Silent skipping is the worst outcome, because the numbers would be wrong and nobody would know.

| Problem | Behaviour | Reason |
|---|---|---|
| Sponsor not in `legislators.csv` | `Unknown` + warning | Required by the challenge |
| Legislator or bill without votes | Row with zero counts | The challenge asks for every legislator and every bill |
| Voter not in `legislators.csv` | Counted for the bill + warning | The vote happened; only the name is missing |
| Same legislator twice in one vote | Counted once + warning | Avoids double counting |
| Vote result for an unknown vote, or vote for an unknown bill | Error, no reports written | The vote cannot be attributed, so any total would be wrong |
| Vote type other than 1 or 2, bad or missing value, duplicate id, missing column | Error with file, line and field | Malformed input cannot be trusted |

**Other decisions:**

- **Types are converted at the boundary.** The `csv` module returns strings. Ids become integers when loaded, so a string `"412211"` is never compared with an integer `412211`, a mismatch that would fail silently.
- **Counts use sets of distinct ids.** With at most one vote per bill (as in this dataset) the result equals a plain count, but if a bill is voted on more than once, a legislator still supports it once, and repeated rows do not inflate totals.
- **Reports follow the input order** of `legislators.csv` and `bills.csv`, which keeps output deterministic and easy to compare with the source.
- **Output folder is protected.** The challenge suggests `bills.csv` as an output name, which is also an input name, so the program refuses to write reports into the data folder.
- **Logging is proportional to a batch tool.** The terminal gets a run summary, warnings and errors. `--log-file` keeps a history, rotated weekly and retained for 52 weeks by the standard library. In a deployed service, retention would normally be the platform's job (logrotate, cloud log retention). Health checks, alerts and latency metrics belong to a long-running service; here the exit code and the run summary are the equivalent.
- **Data quirks found while exploring the input:** the PDF calls the sponsor column "Primary Sponsor" but the file uses `sponsor_id` (the code follows the file); sponsor `400100` does not exist; Rep. John Yarmuth sponsored a bill but cast no votes; files use CRLF line endings and most lack a final newline.

### Complexity and scaling

Time complexity is O(L + B + V + R), linear in the number of legislators (L), bills (B), votes (V) and vote results (R). The analysis is in [WRITEUP.md](WRITEUP.md#1-time-complexity-and-tradeoffs).

Space complexity is also O(L + B + V + R), because all records are loaded into memory. Measured on Python 3.11, 3.12 and 3.13 (same result on all three), one `VoteResult` takes about 168 bytes in memory, against about 28 bytes per row on disk:

| Vote results | Approximate memory |
|---|---|
| 38 (this dataset) | negligible |
| 1 million | ~170 MB |
| 10 million | ~1.7 GB (linear estimate) |

If memory became the limit, `vote_results.csv` could be streamed row by row while keeping only the small indexes (legislators, bills, votes) and the counters in memory, reducing space to O(L + B + V). I kept full loading because it allows complete validation before any output is written, and the code stays simpler at this size.

For scale: the U.S. House reached roll call 724 in 2023 ([Clerk of the House](https://clerk.house.gov/evs/2023/index.asp)). With 435 members, that is roughly 315,000 vote results in a single year, and tens of millions over decades, before adding state legislatures.

| Approach | When it fits | Cost |
|---|---|---|
| In memory (this solution) | Batch runs where the data fits in RAM (up to a few million vote results) | Reloads everything on each run; no efficient queries for a single legislator or bill |
| Relational database (e.g. PostgreSQL) | Growing data, queries for specific legislators or bills, many users | Infrastructure, schema migrations, operations |
| Distributed processing (e.g. Spark) | Data that no longer fits one machine, very large batch jobs | High operational complexity and startup latency |

Even the full history of Congress is database scale rather than distributed-processing scale. Because the business rules are pure functions over plain records, they translate directly to SQL (`JOIN` plus `GROUP BY`) or to a distributed join and aggregation, without changing the rules themselves.
