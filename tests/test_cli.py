from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from gitarch.cli import main
from gitarch.git import GitError, load_history


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "sample"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "Test Author")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "commit.gpgsign", "false")

    (repo / "app.py").write_text("print('one')\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Initial commit")

    (repo / "app.py").write_text("print('one')\nprint('two')\n", encoding="utf-8")
    (repo / "lib.py").write_text("VALUE = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Add a second line and a module")

    return repo


def test_load_history_reads_a_real_repository(sample_repo: Path) -> None:
    history = load_history(sample_repo)

    assert len(history) == 2
    assert history.commits[0].subject == "Add a second line and a module"
    assert {change.path for change in history.commits[0].files} == {"app.py", "lib.py"}
    assert history.authors == ["Test Author"]


def test_load_history_honours_limit(sample_repo: Path) -> None:
    history = load_history(sample_repo, limit=1)

    assert len(history) == 1
    assert history.commits[0].subject == "Add a second line and a module"


def test_load_history_rejects_non_repository(tmp_path: Path) -> None:
    with pytest.raises(GitError, match="not a git repository"):
        load_history(tmp_path)


def test_load_history_rejects_missing_path(tmp_path: Path) -> None:
    with pytest.raises(GitError, match="does not exist"):
        load_history(tmp_path / "nope")


def test_cli_text_report(sample_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(sample_repo)]) == 0
    output = capsys.readouterr().out

    assert "Repository summary" in output
    assert "Hotspots" in output
    assert "Bus factor: 1" in output
    assert "app.py" in output


def test_cli_json_report(sample_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(sample_repo), "--json", "--top", "2"]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["summary"]["commits"] == 2
    assert len(payload["hotspots"]) == 2
    assert payload["bus_factor"] == 1


def test_cli_single_command(sample_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["cadence", "--repo", str(sample_repo), "--weeks", "2"]) == 0
    output = capsys.readouterr().out

    assert "Weekly cadence" in output
    assert "Repository summary" not in output


def test_cli_reports_git_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(tmp_path)]) == 2
    assert "not a git repository" in capsys.readouterr().err
