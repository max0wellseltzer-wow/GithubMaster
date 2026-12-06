"""SessionStart hook: names the notes whose words match this branch and the files it changed, up to 800 bytes.

    SessionStart hook:  python -S -B .claude/hooks/recall_firstturn.py --hook    startup|clear: the notes, else silent
    python recall_firstturn.py --selftest

Card 212 (recall.firstturn), bred from recall.situate (which notes belong to this place) x cache.handoff (the last
state): together they load only the notes for today's branch. The words of the branch name and of the changed paths
(split on every non-letter) are matched against each note's words; the notes with the most matches come first, each
as its first line, until 800 bytes. Core only: the branch and changed files come from git; no cache.handoff state is
read. Notes only; the words are not stemmed, so `recall` does not match `recalled`.
Cost every session: up to 800 bytes at start, one git call each for the branch and the diff. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 800
WORD = re.compile(r"[a-z0-9]+")
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def firstturn_terms(top: Path) -> set[str]:
    branch = kit.git(top, "branch", "--show-current").strip()
    changed = kit.git(top, "diff", "--name-only", "HEAD")
    return {word for word in WORD.findall(f"{branch} {changed}".lower()) if len(word) > 2}


def firstturn_pick(top: Path, terms: set[str]) -> list[tuple[int, str, str]]:
    rows = []
    for note in sorted(top.rglob("*.md")):
        if SKIP & set(note.relative_to(top).parts):
            continue
        text = note.read_text(encoding="utf-8", errors="replace")
        hits = len(terms & set(WORD.findall(text.lower())))
        first = next((line.strip("# ").strip() for line in text.splitlines() if line.strip()), "")
        if hits:
            rows.append((hits, note.relative_to(top).as_posix(), first[:120]))
    return sorted(rows, reverse=True)


def firstturn_text(top: Path) -> str:
    lines = ["[recall] notes for this branch:"]
    for _, path, first in firstturn_pick(top, firstturn_terms(top)):
        line = f"- {path}: {first}"
        if len("\n".join(lines + [line]).encode("utf-8")) > CAP:
            break
        lines.append(line)
    return "\n".join(lines) if len(lines) > 1 else ""


def reply(ev: dict) -> dict | None:
    text = firstturn_text(kit.root(ev))
    return kit.context("SessionStart", text) if text else None


def selftest() -> int:
    top = kit.sandbox()
    kit.git(top, "checkout", "-q", "-b", "recall-firstturn")
    (top / "a.md").write_text("# Branch helper\nfirstturn notes live here\n", encoding="utf-8")
    (top / "b.md").write_text("# Billing\nunrelated words only\n", encoding="utf-8")
    text = firstturn_text(top)
    bad = ["the note matching the branch was not named"] * ("a.md" not in text)
    bad += ["an unrelated note was named"] * ("b.md" in text)
    for n in range(40):
        (top / f"many{n}.md").write_text("# " + "padding words " * 8 + f"\nfirstturn {n}\n", encoding="utf-8")
    bad += ["the text is over 800 bytes"] * (len(firstturn_text(top).encode("utf-8")) > CAP)
    kit.git(top, "checkout", "-q", "-b", "zeta")
    for path in top.glob("*.md"):
        path.unlink()
    bad += ["a branch with no matching note said something"] * (reply({"cwd": str(top)}) is not None)
    return kit.report("RECALL.FIRSTTURN", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
