"""subagents.bots: three Haiku helpers with one job each: a red check to fix, a function to test, a wrong line to find.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.bots/install.py <repo>
    python install.py --selftest

Copies bot-fixer.md, bot-tester.md and bot-spotter.md into <repo>/.claude/agents/; a session started after that offers them as subagent_type
those names. Nothing else changes, and an agent file with other text is left as it is and said.
Exam (2026-12-26, workshop/research/2026-12-26_haiku-bots/exam.py: GithubMaster's own modules with one planted bug; the card
went to a lean-worker on Haiku as its brief, not yet as an agent file of its own): bot-fixer 4/4 in practice and 8/8 on
held-out questions, bot-tester 8/8 held out after its first card left 2 of 4 practice tests red, bot-spotter 4/4 and 7/8:
one clean file called wrong. (The grader first said 6/8: its key did not follow a line that moved up. Fixed in exam.py.)
Not measured: files of other repos, bugs of more than one line, languages other than Python.
nearest: subagents.lean's apex-worker, any bounded change by Sonnet; delta: one job, Haiku, steps for that job.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOTS = ("bot-fixer.md", "bot-tester.md", "bot-spotter.md")


def install(repo: Path) -> list:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    dest, said = Path(repo).resolve() / ".claude" / "agents", []
    dest.mkdir(parents=True, exist_ok=True)
    for name in BOTS:
        target, text = dest / name, (HERE / name).read_text(encoding="utf-8")
        if target.is_file() and target.read_text(encoding="utf-8") != text:
            said.append(f"kept       {target} (it differs from this piece's; not overwritten)")
            continue
        target.write_text(text, encoding="utf-8")
        said.append(f"agent      {target}")
    return said


def selftest() -> int:
    for name in BOTS:
        head = (HERE / name).read_text(encoding="utf-8").split("---")[1]
        said = next(line for line in head.splitlines() if line.startswith("description: "))[len("description: "):]
        assert f"name: {name[:-3]}\n" in head and "model: haiku" in head, name
        assert ": " not in said and len(said) <= 250, f"{name}: a colon and a space breaks the file, and a listing keeps 250 bytes"
    with tempfile.TemporaryDirectory() as t:
        install(Path(t))
        mine = Path(t) / ".claude" / "agents" / BOTS[0]
        mine.write_text("mine", encoding="utf-8")
        assert install(Path(t))[0].startswith("kept") and mine.read_text(encoding="utf-8") == "mine"
    print("SUBAGENTS BOTS OK")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if len(a) != 1 or a[0].startswith("-"):
        sys.exit(__doc__)
    print("\n".join(install(Path(a[0]))))
