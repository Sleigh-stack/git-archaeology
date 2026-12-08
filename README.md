<div align="center">
  <img src="assets/banner.svg" alt="git-archaeology" width="100%">
</div>

<div align="center">

[![CI](https://github.com/Sleigh-stack/git-archaeology/actions/workflows/ci.yml/badge.svg)](https://github.com/Sleigh-stack/git-archaeology/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-26%20passing-2dd4bf)](tests)
[![Python](https://img.shields.io/badge/python-3.10%2B-4f8ef7)](https://www.python.org)
[![Dependencies](https://img.shields.io/badge/runtime%20deps-none-e0a458)](#design-notes)
[![License](https://img.shields.io/badge/license-MIT-22c55e)](LICENSE)

</div>

## What this is

Every repository tells you what the code does. Almost none tell you how the code *got there* — which files are
load-bearing, which ones only one person has ever touched, whether the project is accelerating or coasting.

`git-archaeology` answers those questions from the commit log alone: no service, no database, no Python
dependencies, and no interpretation of your code.

```console
$ git-arch summary

Repository summary
------------------
  commits        41
  authors        1
  files touched  32
  span           2026-09-15 -> 2026-12-02 (78 days)
  lines added    2463
  lines deleted  666

Hotspots (change frequency × churn)

file                changes  +     -     score
------------------  -------  ----  ----  -----
ultron/assistant.py 6        420   260   52.1
ultron/config.py    5        180   96    44.0
tests/test_dsp.py   4        300    120   42.6
```

## Why the metrics are defined the way they are

Analytics that cannot be reproduced are anecdotes, so each number has one definition and one implementation:

| Metric | Definition | Why it is useful |
|---|---|---|
| **Hotspot score** | `changes × log2(1 + churn)` | Files that change often *and* change a lot are where defects concentrate. The logarithm stops one giant generated file from owning the table. |
| **Bus factor** | Authors needed to account for ≥ 50% of commits | The number of people who can disappear before institutional knowledge is gone. |
| **Single-author files** | Files with exactly one author, ever | The sharper version of bus factor: a file nobody else has opened is a file nobody else has reviewed. |
| **Weekly cadence** | Commits per ISO week, window ending at the newest commit | Shows whether the project is alive, bursty or abandoned. |
| **Ownership share** | Dominant author's fraction of changes per directory | Reveals silos — a directory at 100% is one person's private domain. |

## Install

```bash
pip install git+https://github.com/Sleigh-stack/git-archaeology.git
```

Python 3.10 or newer. The only requirement is `git` on your `PATH`.

## Usage

```bash
git-arch                      # summary + hotspots + bus factor
git-arch hotspots --top 15    # the files that break most
git-arch bus-factor           # who the project depends on
git-arch cadence --weeks 26   # a year of commit rhythm
git-arch ownership --depth 2  # silos, one level deeper
git-arch --repo ../other-project --json
```

| Flag | Meaning |
|---|---|
| `--repo PATH` | Any path inside a work tree (default: `.`) |
| `--since EXPR` | Any git date expression, e.g. `"6 months ago"` |
| `--limit N` | Consider only the N most recent commits |
| `--top N` | Rows in the hotspot table |
| `--weeks N` | Width of the cadence window |
| `--depth N` | Directory grouping depth for ownership |
| `--include-merges` | Count merge commits too |
| `--json` | Machine-readable output for dashboards |

### JSON output

```json
{
  "summary": { "commits": 41, "authors": 1, "files": 32, "span_days": 78, "churn": 3129 },
  "bus_factor": 1,
  "hotspots": [{ "path": "ultron/assistant.py", "changes": 6, "added": 420, "deleted": 260, "score": 52.1 }],
  "single_author_files": ["ultron/assistant.py"],
  "cadence": [{ "week": "2026-W49", "commits": 7 }]
}
```

## Architecture

```mermaid
flowchart LR
  A["git log --numstat"] --> B["git.py<br/>subprocess + parser"]
  B --> C["models.py<br/>Commit · FileChange · History"]
  C --> D["metrics.py<br/>pure functions"]
  D --> E["report.py<br/>text tables + JSON"]
  E --> F["cli.py"]
```

The parser is a pure function over text, so it is tested with fixed fixtures rather than by building
repositories. Only `git.py` touches the outside world, which is why 26 tests run in about four seconds.

## Tests

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

```
26 passed in 4.42s
```

The suite covers the log parser (including malformed input and binary files), every metric against a
hand-computed fixture, and the CLI end-to-end against a temporary repository created with real `git` calls.

## Design notes

- **No dependencies.** A tool that measures your repository should not add four hundred packages to it.
- **`--no-merges` by default.** Merge commits carry no file changes and inflate author counts.
- **Binary files are counted as changes with zero churn.** They still indicate maintenance hotspots, but line
  counts would be fiction.
- **Renames are not followed.** Git reports them as a delete plus an add; following them would require plumbing
  `--follow` per path, which is a per-file walk. This is documented rather than silently approximated.
- **Ownership is a signal, not a verdict.** A directory at 100% may mean a silo, or a one-person project.

## Licence

MIT — see [LICENSE](LICENSE).
