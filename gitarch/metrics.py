"""Metrics computed from a :class:`History`.

Every function is pure: same history in, same numbers out. That is deliberate —
repository analytics that cannot be reproduced are anecdotes.

Definitions used throughout:

* **churn** — lines added plus lines deleted.
* **hotspot score** — ``changes * log2(1 + churn)``. Files that change often
  *and* change a lot are the ones that break.
* **bus factor** — how many authors must disappear before fewer than half of the
  commits remain attributable.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Dict, Iterable, List, Sequence, Tuple

from .models import History

__all__ = [
    "Summary",
    "FileStat",
    "summarise",
    "file_stats",
    "hotspots",
    "author_counts",
    "bus_factor",
    "single_author_files",
    "weekly_cadence",
    "ownership_by_directory",
]


@dataclass(frozen=True)
class Summary:
    commits: int
    authors: int
    files: int
    span_days: int
    added: int
    deleted: int

    @property
    def churn(self) -> int:
        return self.added + self.deleted


@dataclass(frozen=True)
class FileStat:
    path: str
    changes: int
    added: int
    deleted: int

    @property
    def churn(self) -> int:
        return self.added + self.deleted

    @property
    def hotspot_score(self) -> float:
        return self.changes * math.log2(1 + self.churn)


def summarise(history: History) -> Summary:
    """High-level totals."""
    if not history:
        return Summary(commits=0, authors=0, files=0, span_days=0, added=0, deleted=0)

    stamps = [commit.timestamp for commit in history.commits]
    span = (max(stamps) - min(stamps)).days if len(stamps) > 1 else 0
    added = sum(change.added for commit in history.commits for change in commit.files)
    deleted = sum(change.deleted for commit in history.commits for change in commit.files)
    return Summary(
        commits=len(history),
        authors=len(history.authors),
        files=len(history.files),
        span_days=span,
        added=added,
        deleted=deleted,
    )


def file_stats(history: History) -> List[FileStat]:
    """Per-file change counts and line deltas, sorted by path."""
    totals: Dict[str, List[int]] = {}
    for commit in history.commits:
        for change in commit.files:
            row = totals.setdefault(change.path, [0, 0, 0])
            row[0] += 1
            row[1] += change.added
            row[2] += change.deleted
    return [
        FileStat(path=path, changes=values[0], added=values[1], deleted=values[2])
        for path, values in sorted(totals.items())
    ]


def hotspots(history: History, top: int = 10) -> List[FileStat]:
    """Files most likely to contain defects, highest score first."""
    ranked = sorted(file_stats(history), key=lambda stat: (-stat.hotspot_score, stat.path))
    return [stat for stat in ranked if stat.changes > 0][: max(0, top)]


def author_counts(history: History) -> List[Tuple[str, int]]:
    """Commit counts per author, descending."""
    counter = Counter(commit.author for commit in history.commits)
    return counter.most_common()


def bus_factor(history: History) -> int:
    """Authors covering at least half of all commits (0 for an empty history)."""
    if not history:
        return 0
    total = len(history)
    covered = 0
    for index, (_author, count) in enumerate(author_counts(history), start=1):
        covered += count
        if covered * 2 >= total:
            return index
    return len(history.authors)


def single_author_files(history: History) -> List[str]:
    """Files ever modified by exactly one author.

    These are the real continuity risk: when their author leaves, nobody has
    reviewed the code they contain.
    """
    owners: Dict[str, set] = defaultdict(set)
    for commit in history.commits:
        for change in commit.files:
            owners[change.path].add(commit.author)
    return sorted(path for path, authors in owners.items() if len(authors) == 1)


def weekly_cadence(history: History, weeks: int = 12) -> List[Tuple[str, int]]:
    """Commits per ISO week for the most recent ``weeks`` weeks, oldest first."""
    if not history:
        return []
    buckets: Counter = Counter(commit.timestamp.isocalendar()[:2] for commit in history.commits)
    newest = max(commit.timestamp for commit in history.commits).date()
    window = []
    for offset in range(weeks - 1, -1, -1):
        day = newest - timedelta(weeks=offset)
        year, week, _ = day.isocalendar()
        window.append((f"{year}-W{week:02d}", buckets.get((year, week), 0)))
    return window


def ownership_by_directory(history: History, depth: int = 1) -> List[Tuple[str, str, float]]:
    """Dominant author's share of changes per directory.

    Returns ``(directory, author, share)`` where share is in ``0.0..1.0``.
    """
    depth = max(1, depth)
    shares: Dict[str, Counter] = defaultdict(Counter)
    for commit in history.commits:
        for change in commit.files:
            directory = _directory_of(change.path, depth)
            shares[directory][commit.author] += 1

    rows: List[Tuple[str, str, float]] = []
    for directory in sorted(shares):
        counter = shares[directory]
        total = sum(counter.values())
        if total == 0:
            continue
        author, count = counter.most_common(1)[0]
        rows.append((directory, author, count / total))
    return rows


def _directory_of(path: str, depth: int) -> str:
    parts = [part for part in path.replace("\\", "/").split("/") if part]
    if len(parts) <= 1:
        return "."
    return "/".join(parts[:depth])


def counts_by(values: Iterable[str]) -> List[Tuple[str, int]]:
    """Small helper used by the report layer and tests."""
    return Counter(values).most_common()


def describe_span(history: History) -> str:
    """Human-readable date range, used in the summary report."""
    if not history:
        return "no commits"
    stamps: Sequence = sorted(commit.timestamp for commit in history.commits)
    return f"{stamps[0].date().isoformat()} -> {stamps[-1].date().isoformat()}"
