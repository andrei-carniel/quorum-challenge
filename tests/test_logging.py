"""Run summary and the optional rotating log file."""

import logging
import os
import time

from conftest import REAL_DATA_DIR

from quorum.main import main


def run_with_log(output_dir, log_file):
    return main(
        ["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(output_dir), "--log-file", str(log_file)]
    )


def test_logs_a_summary_of_what_was_processed(tmp_path, caplog):
    with caplog.at_level(logging.INFO):
        main(["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(tmp_path)])

    assert "Loaded 20 legislators, 2 bills, 2 votes, 38 vote results" in caplog.text
    assert "Wrote 20 rows" in caplog.text
    assert "Wrote 2 rows" in caplog.text
    assert "Finished with 1 warning(s)" in caplog.text


def test_no_log_file_is_written_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    main(["--data-dir", str(REAL_DATA_DIR), "--output-dir", str(tmp_path / "out")])

    assert not list(tmp_path.rglob("*.log"))


def test_log_file_is_created_with_timestamps(tmp_path):
    log_file = tmp_path / "logs" / "quorum.log"  # the folder does not exist yet

    assert run_with_log(tmp_path / "out", log_file) == 0

    content = log_file.read_text(encoding="utf-8")
    assert "INFO: Loaded 20 legislators" in content
    assert "WARNING: bills.csv sponsor id(s) missing" in content
    assert content[:4].isdigit()  # lines start with the date, e.g. 2026-12-12 15:30:02


def test_log_file_keeps_the_history_of_previous_runs(tmp_path):
    log_file = tmp_path / "quorum.log"

    run_with_log(tmp_path / "out", log_file)
    run_with_log(tmp_path / "out", log_file)

    assert log_file.read_text(encoding="utf-8").count("Loaded 20 legislators") == 2


def test_errors_are_written_to_the_log_file(data_dir, tmp_path):
    folder = data_dir(votes="id,bill_id\n10,555\n")
    log_file = tmp_path / "quorum.log"

    main(["--data-dir", str(folder), "--output-dir", str(tmp_path / "out"), "--log-file", str(log_file)])

    assert "ERROR: votes.csv references unknown bill id(s): 555" in log_file.read_text(encoding="utf-8")


def test_log_older_than_a_week_is_rotated_into_a_dated_file(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    log_file = logs / "quorum.log"
    log_file.write_text("old run\n", encoding="utf-8")
    eight_days_ago = time.time() - 8 * 24 * 3600
    os.utime(log_file, (eight_days_ago, eight_days_ago))

    run_with_log(tmp_path / "out", log_file)

    rotated = [path for path in logs.iterdir() if path.name != "quorum.log"]
    assert len(rotated) == 1
    assert rotated[0].read_text(encoding="utf-8") == "old run\n"
    assert "Loaded 20 legislators" in log_file.read_text(encoding="utf-8")
