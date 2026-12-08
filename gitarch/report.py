"""Render metrics for a terminal or for machines.

The text report is plain ASCII tables with no dependency, because this tool is
meant to run in a pipeline on a machine that has git and nothing else.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Tuple

from . import metrics
from .models import History

__all__ = ["render_summary", "render_hotspots", "render_bus_factor", "render_cadence", "render_ownership", "as_dict"]


def _table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    materialised = [[str(cell) for cell in row] for row in rows]
    widths = [len(header) for header in headers]
    for row in materialised:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    line = "  ".join(header.ljust(widths[index]) for index, header in enumerate(headers))
    divider = "  ".join("-" * width for width in widths)
    body = [
        "  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row))
        for row in materialised
    ]
    return "\n".join([line, divider, *body])


def render_summary(history: History) -> str:
    summary = metrics.summarise(history)
    if not summary.commits:
        return "No commits found in range."
    return "\n".join(
        [
            "Repository summary",
            "------------------",
            f"  commits        {summary.commits}",
            f"  authors        {summary.authors}",
            f"  files touched  {summary.files}",
            f"  span           {metrics.describe_span(history)} ({summary.span_days} days)",
            f"  lines added    {summary.added}",
            f"  lines deleted  {summary.deleted}",
        ]
    )


def render_hotspots(history: History, top: int = 10) -> str:
    rows = [
        (stat.path, stat.changes, stat.added, stat.deleted, f"{stat.hotspot_score:.1f}")
        for stat in metrics.hotspots(history, top)
    ]
    if not rows:
        return "No file changes found."
    return "Hotspots (change frequency × churn)\n\n" + _table(
        ["file", "changes", "+", "-", "score"], rows
    )


def render_bus_factor(history: History) -> str:
    factor = metrics.bus_factor(history)
    counts = metrics.author_counts(history) or [("—", 0)]
    total = max(1, len(history))
    rows = [(author, count, f"{count / total:.0%}") for author, count in counts]
    single = metrics.single_author_files(history)
    parts = [
        f"Bus factor: {factor} (authors covering at least half of {total} commits)",
        "",
        _table(["author", "commits", "share"], rows),
    ]
    if single:
        sample = "\n".join(f"  {path}" for path in single[:10])
        parts.append(f"\nFiles owned by a single author ({len(single)}):\n{sample}")
    return "\n".join(parts)


def render_cadence(history: History, weeks: int = 12) -> str:
    buckets = metrics.weekly_cadence(history, weeks)
    if not buckets:
        return "No commits found."
    peak = max(count for _label, count in buckets) or 1
    rows = []
    for label, count in buckets:
        bar = "#" * int(round(count / peak * 30))
        rows.append((label, count, bar or "."))
    return "Weekly cadence\n\n" + _table(["week", "commits", ""], rows)


def render_ownership(history: History, depth: int = 1) -> str:
    rows = [
        (directory, author, f"{share:.0%}")
        for directory, author, share in metrics.ownership_by_directory(history, depth)
    ]
    if not rows:
        return "No file changes found."
    return "Dominant author per directory\n\n" + _table(["directory", "author", "share"], rows)


def as_dict(history: History, top: int = 10) -> Dict[str, Any]:
    """Machine-readable form of every metric."""
    summary = metrics.summarise(history)
    return {
        "summary": {
            "commits": summary.commits,
            "authors": summary.authors,
            "files": summary.files,
            "span_days": summary.span_days,
            "added": summary.added,
            "deleted": summary.deleted,
            "churn": summary.churn,
        },
        "bus_factor": metrics.bus_factor(history),
        "authors": [{"author": author, "commits": count} for author, count in metrics.author_counts(history)],
        "hotspots": [
            {
                "path": stat.path,
                "changes": stat.changes,
                "added": stat.added,
                "deleted": stat.deleted,
                "score": round(stat.hotspot_score, 2),
            }
            for stat in metrics.hotspots(history, top)
        ],
        "single_author_files": metrics.single_author_files(history),
        "cadence": [{"week": label, "commits": count} for label, count in metrics.weekly_cadence(history)],
        "ownership": [
            {"directory": directory, "author": author, "share": round(share, 4)}
            for directory, author, share in metrics.ownership_by_directory(history)
        ],
    }
