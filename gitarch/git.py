"""Read history from Git without a dependency on a Git library.

Two responsibilities: run ``git`` safely, and parse a well-defined log format
into :class:`History`. The parser is a pure function over text so it can be
tested with fixed fixtures instead of repositories.
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Sequence

from .models import Commit, FileChange, History

__all__ = ["GitError", "run_git", "parse_log", "load_history", "LOG_FORMAT"]

LOG_FORMAT = "%x01%H%x02%an%x02%ae%x02%aI%x02%s"

_FIELD = "\x02"
_RECORD = "\x01"


class GitError(RuntimeError):
    """A git command failed or the path is not a repository."""


def run_git(repo: Path, args: Sequence[str]) -> str:
    """Run a git command in ``repo`` and return stdout.

    Raises :class:`GitError` with git's own stderr attached, because a bare
    "command failed" tells the user nothing.
    """
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:  # pragma: no cover - environment specific
        raise GitError("git is not installed or not on PATH") from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise GitError(f"git {' '.join(args)} failed: {detail or 'unknown error'}")
    return completed.stdout


def is_repository(path: Path) -> bool:
    """True when ``path`` is inside a git work tree."""
    try:
        run_git(path, ["rev-parse", "--is-inside-work-tree"])
    except GitError:
        return False
    return True


def parse_log(output: str) -> History:
    """Parse ``git log --numstat`` output produced with :data:`LOG_FORMAT`."""
    history = History()
    for block in output.split(_RECORD):
        block = block.strip("\r\n")
        if not block:
            continue

        header, _, body = block.partition("\n")
        fields = header.split(_FIELD)
        if len(fields) < 5:
            continue

        commit_hash, author, email, stamp, subject = fields[:5]
        try:
            timestamp = _parse_stamp(stamp)
        except ValueError:
            continue

        history.commits.append(
            Commit(
                hash=commit_hash.strip(),
                author=author.strip(),
                email=email.strip(),
                timestamp=timestamp,
                subject=subject.strip(),
                files=tuple(_parse_numstat(body)),
            )
        )
    return history


def _parse_stamp(stamp: str) -> datetime:
    """Parse git's strict ISO-8601 date, including the ``Z`` form.

    ``%aI`` emits ``2026-12-08T09:38:31Z`` for commits made in UTC, and
    ``datetime.fromisoformat`` only accepts ``Z`` from Python 3.11. Dropping
    those records would make every UTC-authored repository look empty, so the
    suffix is normalised instead of skipped.
    """
    text = stamp.strip()
    if text[-1:] in ("Z", "z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def _parse_numstat(body: str) -> List[FileChange]:
    changes: List[FileChange] = []
    for line in body.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        if added == "-" or deleted == "-":
            changes.append(FileChange(path=path.strip(), added=0, deleted=0, binary=True))
            continue
        try:
            changes.append(
                FileChange(path=path.strip(), added=int(added), deleted=int(deleted))
            )
        except ValueError:
            continue
    return changes


def load_history(
    repo: Path,
    *,
    limit: Optional[int] = None,
    since: Optional[str] = None,
    include_merges: bool = False,
) -> History:
    """Read history from ``repo``.

    ``limit`` caps the number of commits (most recent first); ``since`` accepts
    any value git understands, e.g. ``"12 months ago"``.
    """
    if not repo.exists():
        raise GitError(f"path does not exist: {repo}")
    if not is_repository(repo):
        raise GitError(f"not a git repository: {repo}")

    # --no-pager is a git-wide flag, so it must precede the subcommand.
    args = ["--no-pager", "log", f"--format={LOG_FORMAT}", "--date=iso-strict", "--numstat", "--no-color"]
    if not include_merges:
        args.append("--no-merges")
    if limit:
        args.extend(["-n", str(limit)])
    if since:
        args.append(f"--since={since}")

    return parse_log(run_git(repo, args))
