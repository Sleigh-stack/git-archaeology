from __future__ import annotations

from gitarch import metrics
from gitarch.git import parse_log


def test_summary_totals(fixture_log: str) -> None:
    summary = metrics.summarise(parse_log(fixture_log))

    assert summary.commits == 3
    assert summary.authors == 2
    assert summary.files == 3
    assert summary.added == 139
    assert summary.deleted == 6
    assert summary.churn == 145
    assert summary.span_days == 7


def test_empty_history_metrics_are_zero() -> None:
    empty = parse_log("")

    assert metrics.summarise(empty).commits == 0
    assert metrics.bus_factor(empty) == 0
    assert metrics.hotspots(empty) == []
    assert metrics.weekly_cadence(empty) == []
    assert metrics.ownership_by_directory(empty) == []


def test_hotspots_rank_by_frequency_and_churn(fixture_log: str) -> None:
    ranked = metrics.hotspots(parse_log(fixture_log))

    assert [stat.path for stat in ranked] == ["src/sampler.py", "README.md", "assets/logo.png"]
    assert ranked[0].changes == 3
    assert ranked[0].churn == 133
    assert ranked[2].churn == 0


def test_hotspot_score_matches_definition(fixture_log: str) -> None:
    stat = metrics.hotspots(parse_log(fixture_log))[0]
    expected = 3 * __import__("math").log2(1 + 133)

    assert stat.hotspot_score == expected


def test_top_limits_rows(fixture_log: str) -> None:
    assert len(metrics.hotspots(parse_log(fixture_log), top=1)) == 1
    assert metrics.hotspots(parse_log(fixture_log), top=0) == []


def test_author_counts_descending(fixture_log: str) -> None:
    counts = metrics.author_counts(parse_log(fixture_log))

    assert counts == [("Ada Lovelace", 2), ("Grace Hopper", 1)]


def test_bus_factor_needs_two_authors(fixture_log: str) -> None:
    # 2 of 3 commits belong to one author, which is already a majority.
    assert metrics.bus_factor(parse_log(fixture_log)) == 1


def test_bus_factor_counts_authors_until_half_is_covered() -> None:
    raw = "".join(
        f"\x01h{index}\x02{author}\x02{author}@example.com\x022026-01-0{index + 1}T00:00:00+00:00\x02c\n"
        f"1\t0\tsrc/{author}.py\n"
        for index, author in enumerate(["A", "B", "C", "D"])
    )

    assert metrics.bus_factor(parse_log(raw)) == 2


def test_single_author_files(fixture_log: str) -> None:
    # Grace only ever touched the artwork; Ada is the sole author of README.md.
    assert metrics.single_author_files(parse_log(fixture_log)) == ["README.md", "assets/logo.png"]


def test_weekly_cadence_is_ordered_and_bucketed(fixture_log: str) -> None:
    buckets = metrics.weekly_cadence(parse_log(fixture_log), weeks=3)

    # The window ends at the newest commit's ISO week (2026-03-09 is W11).
    assert [label for label, _count in buckets] == ["2026-W09", "2026-W10", "2026-W11"]
    assert dict(buckets)["2026-W10"] == 2
    assert sum(count for _label, count in buckets) == 3


def test_ownership_by_directory(fixture_log: str) -> None:
    rows = metrics.ownership_by_directory(parse_log(fixture_log))

    # depth=1 groups by the first path component: README.md stays in ".",
    # assets/logo.png lands in "assets", the sampler files in "src".
    assert rows == [
        (".", "Ada Lovelace", 1.0),
        ("assets", "Grace Hopper", 1.0),
        ("src", "Ada Lovelace", 2 / 3),
    ]


def test_ownership_depth_groups_nested_paths() -> None:
    raw = (
        "\x01h1\x02Solo\x02solo@example.com\x022026-01-01T00:00:00+00:00\x02c\n"
        "1\t0\tsrc/core/engine.py\n"
        "1\t0\tsrc/core/state.py\n"
    )

    assert metrics.ownership_by_directory(parse_log(raw), depth=2) == [("src/core", "Solo", 1.0)]


def test_describe_span(fixture_log: str) -> None:
    assert metrics.describe_span(parse_log(fixture_log)) == "2026-03-02 -> 2026-03-09"
    assert metrics.describe_span(parse_log("")) == "no commits"
