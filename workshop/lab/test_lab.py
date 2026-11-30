"""The lab's own tests: a trial file against a tiny local repo, every judge both ways, no network, no tokens."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import labGHM  # noqa: E402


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
    trials.write_text(
        "# comment\n\n"
        f"repo:{repo} | run: python hello.py | exit 0; has hello lab; lacks Traceback; under ms 30000; changed none | ok\n"
        f"repo:{repo} | run: echo x > made.txt | changed made.*; exit 0 | builds on the same copy\n"
        f"repo:{repo} | run: test -f made.txt | exit 0 | the line before left its file\n"
        f"repo:{repo} | run: python -c \"raise SystemExit(3)\" | exit 0 | must be open\n"
        f"repo:{repo} | run: true | nosuchjudge 1 | an unknown judge is a failed line\n"
        f"repo:{repo} | run: echo a\\|b | has a\\|b | an escaped bar stays in the field\n"
        f"repo:{repo} | run: echo 'x;y' | has x\\;y; exit 0 | an escaped semicolon stays in the want\n")
    rows, page = labGHM.trial(trials)
    assert [r["ok"] for r in rows] == [True, True, True, False, False, True, True]
    assert rows[-1]["wants"] == ["has x;y", "exit 0"]
    assert "exit 3" in page and "no judge called 'nosuchjudge'" in page
    assert "**5 of 7 held.**" in page
    assert not (repo / "made.txt").exists()          # the subject itself is never touched


def test_folder_that_is_not_git(tmp_path):
    folder = tmp_path / "plain"
    folder.mkdir()
    (folder / "a.txt").write_text("a")
    trials = tmp_path / "p.txt"
    trials.write_text(f"repo:{folder} | run: cat a.txt | has ^a$; changed none\n")
    rows, _ = labGHM.trial(trials)
    assert rows[0]["ok"], rows[0]


def test_main_writes_report_and_exit_code(tmp_path):
    repo = tiny_repo(tmp_path)
    trials = tmp_path / "m.txt"
    trials.write_text(f"repo:{repo} | run: false | exit 0\n")
    assert labGHM.main([str(trials)]) == 1
    assert "✗ **open**" in (tmp_path / "m.md").read_text(encoding="utf-8")


def test_listing_names_every_plugin():
    text = labGHM.listing()
    for name in ("repo", "claude", "run", "exit", "has", "lacks", "under", "changed", "is"):
        assert f" {name} " in text
