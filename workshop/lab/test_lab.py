"""The lab's own tests: a trial file against a tiny local repo, every judge both ways, no network, no tokens.
Every probe runs Python itself, so the tests pass the same on Windows, macOS and Linux."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import labGHM  # noqa: E402

PY = f'"{sys.executable}"'


def py(code: str) -> str:
    """A probe that runs one line of Python; `code` uses single quotes only."""
    return f'run: {PY} -c "{code}"'


def tiny_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "tiny"
    repo.mkdir()
    (repo / "hello.py").write_text("print('hello lab')\n")
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    return repo


def test_trial_holds_and_fails_honestly(tmp_path):
    repo = tiny_repo(tmp_path)
    trials = tmp_path / "t.txt"
    lines = [
        "# comment", "",
        f"repo:{repo} | run: {PY} hello.py | exit 0; has hello lab; lacks Traceback; under ms 30000; changed none | ok",
        f"repo:{repo} | {py(chr(39) + 'x' + chr(39))} | exit 0 | warm-up",
        f"repo:{repo} | {py('open(' + repr('made.txt') + ', ' + repr('w') + ').write(' + repr('x') + ')')} "
        "| changed made.*; exit 0 | builds on the same copy",
        f"repo:{repo} | {py('import os, sys; sys.exit(not os.path.isfile(' + repr('made.txt') + '))')} "
        "| exit 0 | the line before left its file",
        f"repo:{repo} | {py('raise SystemExit(3)')} | exit 0 | must be open",
        f"repo:{repo} | {py('pass')} | nosuchjudge 1 | an unknown judge is a failed line",
        f"repo:{repo} | {py('print(' + repr('a|b').replace('|', chr(92) + '|') + ')')} | has a\\|b "
        "| an escaped bar stays in the field",
        f"repo:{repo} | {py('print(' + repr('x;y') + ')')} | has x\\;y; exit 0 | an escaped semicolon stays in the want",
    ]
    trials.write_text("\n".join(lines) + "\n")
    rows, page = labGHM.trial(trials)
    assert [r["ok"] for r in rows] == [True, True, True, True, False, False, True, True], \
        [(r["probe"], r["error"], r["results"]) for r in rows if not r["ok"]]
    assert rows[-1]["wants"] == ["has x;y", "exit 0"]
    assert "exit 3" in page and "no judge called 'nosuchjudge'" in page
    assert "**6 of 8 held.**" in page
    assert not (repo / "made.txt").exists()          # the subject itself is never touched


def test_folder_that_is_not_git(tmp_path):
    folder = tmp_path / "plain"
    folder.mkdir()
    (folder / "a.txt").write_text("a")
    trials = tmp_path / "p.txt"
    trials.write_text(f"repo:{folder} | {py('print(open(' + repr('a.txt') + ').read())')} | has ^a$; changed none\n")
    rows, _ = labGHM.trial(trials)
    assert rows[0]["ok"], rows[0]


def test_main_writes_report_and_exit_code(tmp_path):
    repo = tiny_repo(tmp_path)
    trials = tmp_path / "m.txt"
    trials.write_text(f"repo:{repo} | {py('raise SystemExit(1)')} | exit 0\n")
    assert labGHM.main([str(trials)]) == 1
    assert "✗ **open**" in (tmp_path / "m.md").read_text(encoding="utf-8")


def test_listing_names_every_plugin():
    text = labGHM.listing()
    for name in ("repo", "claude", "run", "exit", "has", "lacks", "under", "changed", "is"):
        assert f" {name} " in text
