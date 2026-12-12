"""Command-line entry point: ``python -m quorum``."""

import argparse
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from quorum.counting import summarize_bills, summarize_legislators
from quorum.errors import DataValidationError
from quorum.loader import load_dataset
from quorum.models import BillSummary, LegislatorSummary
from quorum.validation import validate
from quorum.writer import write_csv

LEGISLATORS_REPORT = "legislators-support-oppose-count.csv"
BILLS_REPORT = "bills.csv"

# The log file starts a new segment every week and keeps one year of history.
# In a deployed service this is usually the platform's job (logrotate, cloud retention).
LOG_ROTATION = "W0"  # every Monday
LOG_RETENTION_WEEKS = 52

logger = logging.getLogger("quorum")


def run(data_dir: Path, output_dir: Path) -> None:
    """Load, validate, summarize and write both reports. Raises on invalid input."""
    if data_dir.resolve() == output_dir.resolve():
        # bills.csv is both an input and an output name: writing here would destroy the input.
        raise DataValidationError("output directory must be different from the data directory")

    dataset = load_dataset(data_dir)
    logger.info(
        "Loaded %d legislators, %d bills, %d votes, %d vote results",
        len(dataset.legislators),
        len(dataset.bills),
        len(dataset.votes),
        len(dataset.vote_results),
    )

    report = validate(dataset)
    for warning in report.warnings:
        logger.warning(warning)
    if not report.is_valid:
        raise DataValidationError("; ".join(report.errors))

    reports = [
        (output_dir / LEGISLATORS_REPORT, summarize_legislators(dataset), LegislatorSummary),
        (output_dir / BILLS_REPORT, summarize_bills(dataset), BillSummary),
    ]
    for path, rows, row_type in reports:
        write_csv(path, rows, row_type)
        logger.info("Wrote %d rows to %s", len(rows), path)
    logger.info("Finished with %d warning(s)", len(report.warnings))


def _close_handlers() -> None:
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def configure_logging(log_file: Path | None) -> None:
    """Log to the terminal and, if ``log_file`` is given, also to a rotating file."""
    _close_handlers()
    logger.setLevel(logging.INFO)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(console)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = TimedRotatingFileHandler(
            log_file, when=LOG_ROTATION, backupCount=LOG_RETENTION_WEEKS, encoding="utf-8"
        )
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        )
        logger.addHandler(file_handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize legislative votes into CSV reports.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="folder with the input CSVs")
    parser.add_argument("--output-dir", type=Path, default=Path("output"), help="folder for the reports")
    parser.add_argument(
        "--log-file", type=Path, default=None, help="also append the log to this file (rotated weekly)"
    )
    args = parser.parse_args(argv)

    configure_logging(args.log_file)
    try:
        run(args.data_dir, args.output_dir)
    except (DataValidationError, FileNotFoundError) as error:
        logger.error(error)
        return 1
    finally:
        _close_handlers()
    return 0
