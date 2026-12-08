"""Command line entry point for git-archaeology."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from . import metrics, report
from .git import GitError, load_history

__all__ = ["build_parser", "main"]

COMMANDS = ("summary", "hotspots", "bus-factor", "cadence", "ownership", "all")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="git-arch",
        description="Read a repository's history and report how it actually changes.",
    )
    parser.add_argument("command", nargs="?", default="all", choices=COMMANDS, help="which report to print")
    parser.add_argument("--repo", default=".", help="path inside the repository (default: .)")
    parser.add_argument("--since", default=None, help="git date expression, e.g. '12 months ago'")
    parser.add_argument("--limit", type=int, default=None, help="consider only the N most recent commits")
    parser.add_argument("--top", type=int, default=10, help="rows in the hotspot table (default: 10)")
    parser.add_argument("--weeks", type=int, default=12, help="weeks shown in the cadence chart (default: 12)")
    parser.add_argument("--depth", type=int, default=1, help="directory depth for ownership (default: 1)")
    parser.add_argument("--include-merges", action="store_true", help="count merge commits")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    repo = Path(args.repo)

    try:
        history = load_history(
            repo,
            limit=args.limit,
            since=args.since,
            include_merges=args.include_merges,
        )
    except GitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if not history:
        print("No commits found in range.", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report.as_dict(history, args.top), indent=2))
        return 0

    blocks: List[str] = []
    if args.command in ("summary", "all"):
        blocks.append(report.render_summary(history))
    if args.command in ("hotspots", "all"):
        blocks.append(report.render_hotspots(history, args.top))
    if args.command in ("bus-factor", "all"):
        blocks.append(report.render_bus_factor(history))
    if args.command == "cadence":
        blocks.append(report.render_cadence(history, args.weeks))
    if args.command == "ownership":
        blocks.append(report.render_ownership(history, args.depth))

    print("\n\n".join(blocks))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
