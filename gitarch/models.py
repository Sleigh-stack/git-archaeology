"""Immutable data structures for repository history.

Everything downstream of :func:`gitarch.git.load_history` operates on these
values, which is what makes the metrics pure and testable without a repository.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Tuple

__all__ = ["Commit", "FileChange", "History"]


@dataclass(frozen=True)
class FileChange:
    """One file's line delta inside a commit."""

    path: str
    added: int
    deleted: int
    binary: bool = False

    @property
    def churn(self) -> int:
        return self.added + self.deleted


@dataclass(frozen=True)
class Commit:
    """A commit and the files it touched."""

    hash: str
    author: str
    email: str
    timestamp: datetime
    subject: str
    files: Tuple[FileChange, ...] = ()

    @property
    def churn(self) -> int:
        return sum(change.churn for change in self.files)


@dataclass
class History:
    """A parsed commit log."""

    commits: List[Commit] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.commits)

    def __bool__(self) -> bool:
        return bool(self.commits)

    @property
    def files(self) -> Dict[str, List[FileChange]]:
        """Every change, grouped by path."""
        grouped: Dict[str, List[FileChange]] = {}
        for commit in self.commits:
            for change in commit.files:
                grouped.setdefault(change.path, []).append(change)
        return grouped

    @property
    def authors(self) -> List[str]:
        seen: Dict[str, None] = {}
        for commit in self.commits:
            seen.setdefault(commit.author, None)
        return list(seen)
