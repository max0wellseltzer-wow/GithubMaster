"""recall.palimpsest: prints each earlier layer of a note from git history, and marks the lines a rewrite lost.

    python -S -B .claude/hooks/palimpsest.py <note>        one block per commit that touched the note, newest first
    python -S -B .claude/hooks/palimpsest.py --selftest    proves it on a temp git repo; exit 0 means it works

A line removed in some commit and absent from the note's current text is marked LOST: a fact a rewrite dropped. A line
removed and later put back is not marked. Read only: git log -p --follow, nothing is written. A note git has never
seen prints one line saying so.
Why: card 219 of breed batch 03, bred from memory.changelog (the note's own history) and archaeology layering (an
older layer stays visible, so a lost fact can be found). Parents: memory.changelog, git history.
Cost every session: 0 at start; runs only when someone calls it. Measured: not measured.
"""

import subprocess
import sys
from pathlib import Path

SPLIT = "COMMIT\x1f"


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout if done.returncode == 0 else ""


def layers(note: Path) -> list:
    """(date, subject, removed lines) for each commit that touched the note, newest first."""
    text = git(note.parent, "log", "-p", "--follow", "--date=short", f"--format={SPLIT}%ad\x1f%s", "--", note.name)
    out = []
    for chunk in text.split(SPLIT)[1:]:
        head, _, body = chunk.partition("\n")
        date, _, subject = head.partition("\x1f")
        removed = [line[1:] for line in body.splitlines() if line.startswith("-") and not line.startswith("---")]
        out.append((date, subject, removed))
    return out


def lost_lines(note: Path, found: list) -> set:
    """Lines some layer removed that the note's current text does not have."""
    now = set(note.read_text(encoding="utf-8", errors="replace").splitlines())
    return {line for _, _, removed in found for line in removed if line not in now}


def main(argv: list) -> int:
    note = Path(argv[1]).resolve()
    found = layers(note)
    if not found:
        print(f"palimpsest: git has no history for {note}")
        return 0
    lost = lost_lines(note, found)
    for date, subject, removed in found:
        print(f"{date}  {subject}")
        for line in removed:
            print(f"  - {line}" + ("   LOST" if line in lost else ""))
    return 0


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    import contextlib
    import io
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    note = repo / "facts.md"

    def commit(text: str, message: str) -> None:
        note.write_text(text, encoding="utf-8")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                        "add", "facts.md"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", message], cwd=repo, check=True, capture_output=True)

    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    commit("keep A\nport 8080\nretry 3\n", "first")
    commit("keep A\nport 9090\nretry 3\n", "port moved")
    commit("keep A\nport 9090\n", "retry dropped")
    commit("keep A\nport 9090\nretry 3\n", "retry back")
    found = layers(note)
    bad += ["the commits were not all listed"] * (len(found) != 4)
    bad += ["the lost line is not exactly the port fact"] * (lost_lines(note, found) != {"port 8080"})
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        main(["palimpsest.py", str(note)])
    bad += ["the output does not mark the lost line"] * ("- port 8080   LOST" not in shown.getvalue())
    bad += ["a line put back was marked lost"] * ("retry 3   LOST" in shown.getvalue())
    quiet = io.StringIO()
    stray = Path(tempfile.mkdtemp()) / "none.md"
    stray.write_text("x\n", encoding="utf-8")
    with contextlib.redirect_stdout(quiet):
        main(["palimpsest.py", str(stray)])
    bad += ["a note with no history did not say so"] * ("no history" not in quiet.getvalue())
    for item in bad:
        print("  " + item)
    print("recall.palimpsest FAILED" if bad else "recall.palimpsest OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))
