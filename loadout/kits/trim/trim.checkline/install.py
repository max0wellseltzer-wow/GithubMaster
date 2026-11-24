"""A check line for compressed notes: code counts three facts of a note and a later reader can recount them.

    python <GithubMaster>/loadout/kits/trim/trim.checkline/install.py <repo>
    python install.py --selftest

Copies check_line.py to .claude/hooks/ (its docstring gives the two commands, the line and what it cannot catch).
Why: compressing a note removes the repetition that lets a reader notice a misreading; the owner's write-up
reports a decision that was read back flipped. The line is made by code, so it costs no model
output, and a note that lost a "not" or changed a digit fails verify with the field named.
Cost every session: nothing. No hook, nothing read at start; each checked note is one line (about 50 bytes) longer.
Quality floor: on the selftest's notes, verify never passes a note with a changed digit or a removed negation
word, never fails an untouched one, and never calls a note without a check line valid. Not measured on the bench.
Refuses a folder that does not exist. Stacks on anything. Safe to run again.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_line  # noqa: E402

TOOL = ".claude/hooks/check_line.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"trim.checkline: {repo} is not a folder; nothing installed")
    (repo / TOOL).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "check_line.py", repo / TOOL)


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    note = repo / "note.md"
    text = "cache: keep 5 min, not 60\nuse rtk; never raw logs\nbudget 12.5k\n"

    def run(command: str, body: str | None = None) -> tuple:
        if body is not None:
            note.write_text(body, encoding="utf-8")
        done = subprocess.run([sys.executable, "-S", "-B", "-I", str(repo / TOOL), command, str(note)],
                              capture_output=True, text=True)
        return done.returncode, done.stdout

    code, out = run("verify", text)
    bad += ["a note with no check line was not reported as unchecked"] * (code != 2 or "UNCHECKED" not in out)
    run("add")
    run("add")
    checked = note.read_text(encoding="utf-8")
    bad += ["the check line was written twice or the note changed"] * (
        checked != text + "check: decisions=2 sum=155/2 neg=never:1,not:1\n")
    bad += ["an untouched note did not verify"] * (run("verify")[0] != 0)
    code, out = run("verify", checked.replace("60", "90", 1))
    bad += ["a changed digit was not caught"] * (code != 1 or "sum was 155/2" not in out)
    code, out = run("verify", checked.replace(", not 60", " 60", 1))
    bad += ["a removed not was not caught"] * (code != 1 or "neg was never:1,not:1" not in out)
    bad += ["the three fields were counted wrong"] * (check_line.fields(text) != ("2", "155/2", "never:1,not:1"))
    try:
        install(repo / "absent")
        bad.append("a missing folder was not refused")
    except SystemExit:
        bad += ["a refused install wrote something"] * (repo / "absent").exists()
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("TRIM CHECKLINE FAILED" if bad else "TRIM CHECKLINE OK (7 cases)")
    return 1 if bad else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if args.repo is None:
        parser.error("give the workspace folder, or --selftest")
    install(args.repo)
    print("trim.checkline installed")
