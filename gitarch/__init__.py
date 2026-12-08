"""git-archaeology — read a repository's history and report how it changes."""

from __future__ import annotations

from .git import GitError, load_history, parse_log
from .models import Commit, FileChange, History

__version__ = "1.0.0"

__all__ = [
    "Commit",
    "FileChange",
    "History",
    "GitError",
    "load_history",
    "parse_log",
    "__version__",
]
