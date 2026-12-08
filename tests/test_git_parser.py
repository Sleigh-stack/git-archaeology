from __future__ import annotations

from datetime import datetime, timedelta, timezone

from gitarch.git import parse_log


def _log(*blocks: str) -> str:
    return "".join(blocks)


def test_parses_commit_header_and_numstat(fixture_log: str) -> None:
    history = parse_log(fixture_log)

    assert len(history) == 3
    first = history.commits[0]
    assert first.hash == "a1b2c3d"
    assert first.author == "Ada Lovelace"
    assert first.email == "ada@example.com"
    assert first.subject == "Add the sampler"
    assert [(f.path, f.added, f.deleted) for f in first.files] == [
        ("src/sampler.py", 120, 0),
        ("README.md", 8, 2),
    ]
    assert first.timestamp == datetime(2026, 3, 2, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))


def test_parses_a_zulu_timestamp() -> None:
    # git writes %aI with a trailing Z for commits made in UTC, and Python 3.10
    # cannot parse that form natively. Dropping the record would make a
    # UTC-authored repository look empty.
    raw = (
        "\x01abc123\x02Dev\x02dev@example.com\x022026-12-08T09:38:31Z\x02Work\n"
        "5\t1\tsrc/a.py\n"
    )
    history = parse_log(raw)

    assert len(history) == 1
    assert history.commits[0].timestamp == datetime(2026, 12, 8, 9, 38, 31, tzinfo=timezone.utc)


def test_binary_files_report_zero_line_counts(fixture_log: str) -> None:
    history = parse_log(fixture_log)
    binary = [f for f in history.commits[1].files if f.binary]

    assert len(binary) == 1
    assert binary[0].path == "assets/logo.png"
    assert binary[0].churn == 0


def test_malformed_records_are_skipped_not_raised() -> None:
    broken = "\x01not-a-commit\n\x01deadbeef\x02Who\x02who@example.com\x02not-a-date\x02Nope\n"
    assert len(parse_log(broken)) == 0


def test_empty_output_yields_empty_history() -> None:
    history = parse_log("")
    assert len(history) == 0
    assert not history


def test_numstat_lines_without_three_fields_are_ignored() -> None:
    raw = (
        "\x01abc123\x02Dev\x02dev@example.com\x022026-01-01T10:00:00+00:00\x02Work\n"
        "garbage line\n"
        "5\t1\tsrc/a.py\n"
    )
    history = parse_log(raw)

    assert [f.path for f in history.commits[0].files] == ["src/a.py"]
