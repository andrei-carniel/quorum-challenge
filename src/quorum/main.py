"""Command-line entry point: ``python -m quorum``."""

import argparse
import logging
from pathlib import Path

from quorum.counting import summarize_bills, summarize_legislators
from quorum.errors import DataValidationError
from quorum.loader import load_dataset
from quorum.models import BillSummary, LegislatorSummary
from quorum.validation import validate
from quorum.writer import write_csv

LEGISLATORS_REPORT = "legislators-support-oppose-count.csv"
BILLS_REPORT = "bills.csv"

logger = logging.getLogger("quorum")


def run(data_dir: Path, output_dir: Path) -> None:
    """Load, validate, summarize and write both reports. Raises on invalid input."""
    if data_dir.resolve() == output_dir.resolve():
        # bills.csv is both an input and an output name: writing here would destroy the input.
        raise DataValidationError("output directory must be different from the data directory")

    dataset = load_dataset(data_dir)
    report = validate(dataset)
    for warning in report.warnings:
        logger.warning(warning)
    if not report.is_valid:
        raise DataValidationError("; ".join(report.errors))

    write_csv(output_dir / LEGISLATORS_REPORT, summarize_legislators(dataset), LegislatorSummary)
    write_csv(output_dir / BILLS_REPORT, summarize_bills(dataset), BillSummary)
    logger.info("Reports written to %s", output_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize legislative votes into CSV reports.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="folder with the input CSVs")
    parser.add_argument("--output-dir", type=Path, default=Path("output"), help="folder for the reports")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        run(args.data_dir, args.output_dir)
    except (DataValidationError, FileNotFoundError) as error:
        logger.error(error)
        return 1
    return 0
