"""traps.py - the traps this repo paid for, each with the rule that stops the next session paying again.

    python traps.py add "<what went wrong>" "<what it cost>" "<the rule for next time>"
    python traps.py list [N]                 the newest N traps (default 10), newest first
    python traps.py --selftest

Each trap is one line in <git dir>/ghm-traps.jsonl: the date, the trap, its cost, the rule. The file is in the git
folder, so it is never tracked and never committed by accident. Each field is at most 300 characters, and a trap
already written (same text) is refused. This is not a retro: a retro is a whole review; a trap is one paid mistake
with its one rule. Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SIZE = 300


def ledger(repo: Path) -> Path | None:
    try:
        found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=repo, capture_output=True,
                               text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return Path(found) / "ghm-traps.jsonl" if found else None


def rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def add(repo: Path, trap: str, cost: str, rule: str) -> str:
    """Writes one trap. Returns a reason to refuse, or '' when it was written."""
    path = ledger(repo)
    if path is None:
        return "REFUSED: not a git repo, so there is no git folder to keep the ledger in"
    for name, text in (("trap", trap), ("cost", cost), ("rule", rule)):
        if not text.strip():
            return f"REFUSED: the {name} is empty"
        if len(text) > SIZE:
            return f"REFUSED: the {name} is over {SIZE} characters"
    if any(row["trap"] == trap for row in rows(path)):
        return "REFUSED: this trap is already in the ledger"
    entry = {"date": time.strftime("%Y-%m-%d"), "trap": trap, "cost": cost, "rule": rule}
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps(entry) + "\n")   # ascii: \u2028 and \x85 escaped, which rows()' splitlines() would cut
    return ""


def show(repo: Path, count: int) -> str:
    path = ledger(repo)
    if path is None:
        return "no git folder here, so no ledger"
    found = rows(path)[-count:][::-1]
    if not found:
        return "no traps yet"
    return "\n".join(f"{row['date']}  {row['trap']}\n    cost: {row['cost']}\n    rule: {row['rule']}" for row in found)


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        if add(repo, "pushed to main by accident", "a revert and an hour", "push only the feature branch"):
            problems.append("a good trap was refused")
        if add(repo, "edited the guarded folder", "a lost diff", "work in the worktree only"):
            problems.append("a second good trap was refused")
        if not add(repo, "pushed to main by accident", "again", "again"):
            problems.append("a repeated trap was written twice")
        if not add(repo, "", "cost", "rule") or not add(repo, "t" * (SIZE + 1), "c", "r"):
            problems.append("an empty or over-long field was written")
        for cut in ("\u2028", "\u2029", "\x85", "\x0b", "\x1c"):  # one JSON row a line: a raw break splits a row mid-string
            if add(repo, f"broke{cut}line", "c", "r"):
                problems.append(f"a trap with {cut!r} was refused")
        try:
            if sum(row["trap"].startswith("broke") for row in rows(ledger(repo))) != 5:
                problems.append("a trap with a line break did not read back whole")
        except ValueError as err:
            problems.append(f"a trap with a line break bricked the ledger: {err}")
        text = show(repo, 10)
        if text.index("edited the guarded") > text.index("pushed to main") or "rule: push only" not in text:
            problems.append("the list is not newest first, or lost a rule")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("TRAPS LEDGER " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["add"] and len(argv) == 4:
        reason = add(Path("."), argv[1], argv[2], argv[3])
        print(reason or "written to the traps ledger in the git folder")
        return 1 if reason else 0
    if argv[:1] == ["list"]:
        count = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 10
        print(show(Path("."), count))
        return 0
    print(__doc__.split("\n\n")[1])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
