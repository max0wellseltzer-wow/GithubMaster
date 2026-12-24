"""streak.return: one line when a session comes back to a file it keeps adding to; it advises and never blocks.

    PostToolUse hook:  python -S -B .claude/hooks/streak_return.py --hook
    python streak_return.py --backtest [REPO]    the rule replayed on REPO's git history (default: here)
    python streak_return.py --selftest

The primordial soup's history champion `mizueth` (workshop/research/2026-12-14_primordial-soup), made a piece. The
rule: the file is in 2 or more of the last 10 commits (streak) and the working tree adds 4 or more lines to it
against HEAD (added). Then, once per file per session, one line: finish it now, or note what is left.
What it predicts (README.md here, measured on GHM's own history): mostly that the file is edited again within 8
commits (about 2 in 3 against 1 in 14); a fix commit follows more often than the base rate, but hardly more often than
after any file with a streak. It is a "you will be back here" note, not a bug alarm.
Cost: 0 bytes at start; two cheap git calls per edit; when it fires, once per file per session, 146 bytes plus
the path (277 as hook JSON for a 50-character path).
Opt-in: in no preset or stack. Fails open: any error, no git, no HEAD, a file outside the checkout: nothing.
"""

from __future__ import annotations

import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STREAK, ADDED, WINDOW, HORIZON = 2, 4, 10, 8    # mizueth's DNA (added>=4 & streak>=2); the soup's 8-commit horizon
SEEN = "streak-return-seen.json"
FIX = re.compile(r"\b(fix|fixes|fixed|revert|reverts|repair|repairs|broke|broken|restore|restores|regression|"
                 r"hotfix|undo|put back|wrong)\b", re.I)   # primordial.py's FIX: the backtest counts what the soup did


def checkout_rel(top: Path, raw: str) -> str | None:
    """`raw` as git names it in the checkout; None outside it (or on another drive)."""
    try:
        rel = Path(os.path.relpath(Path(top, raw).resolve(), top.resolve())).as_posix()
    except ValueError:
        return None
    return None if rel == ".." or rel.startswith("../") else rel


def streak(top: Path, rel: str) -> int:
    """In how many of the last WINDOW non-merge commits `rel` was changed."""
    log = kit.git(top, "log", "--no-merges", f"-n{WINDOW}", "--format=tformat:@@", "--name-only", "--no-renames")
    return sum(rel in block.splitlines() for block in log.split("@@"))


def added(top: Path, rel: str) -> int:
    """Lines the working tree adds to `rel` against HEAD."""
    rows = kit.git(top, "diff", "--numstat", "--no-renames", "HEAD", "--", rel).splitlines()
    return sum(int(row.split("\t")[0]) for row in rows if row.split("\t")[0].isdigit())


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse":
        return None
    top = kit.root(ev)
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    seen, sid = kit.load(top, SEEN, {}), str(ev.get("session_id") or "")
    mine = set(seen.get(sid, [])) if isinstance(seen, dict) else set()
    told = []
    for raw in kit.writes(str(ev.get("tool_name") or ""), ask):
        rel = checkout_rel(top, raw)
        if not rel or rel in mine:
            continue
        s = streak(top, rel)
        if s < STREAK:
            continue
        a = added(top, rel)
        if a >= ADDED:
            mine.add(rel)
            told.append((rel, s, a))
    if not told:
        return None
    kit.save(top, SEEN, {sid: sorted(mine)})          # one session's list kept: the file never grows
    rel, s, a = told[0]
    return kit.context("PostToolUse", f"streak.return: {rel}: in {s} of the last {WINDOW} commits, +{a} lines now; "
                       "2 in 3 such files are edited again within 8 commits. Finish it, or note what is left.")


def history(top: Path) -> list:
    """[(epoch, subject, [(file, added)])] oldest first, non-merge commits: primordial.history's reading."""
    out = kit.git(top, "log", "--reverse", "--no-merges", "--format=@@%H|%at|%s", "--numstat", "--no-renames")
    commits = []
    for block in ("\n" + out).split("\n@@")[1:]:
        lines = block.splitlines()
        head = (lines[0].split("|", 2) + ["0", ""])[:3]
        rows = [ln.split("\t") for ln in lines[1:]]
        files = [(p[2], int(p[0]) if p[0].isdigit() else 0) for p in rows if len(p) == 3]
        if files:
            commits.append((int(head[1] or 0), head[2], files))
    return commits


def backtest(top: Path) -> int:
    """Replay the rule on every commit's edits: does a fix commit, or any commit, touch the file again within
    HORIZON commits? The newest HORIZON commits have no future yet and are left out."""
    commits = history(top)
    if len(commits) <= HORIZON + WINDOW:
        print(f"streak.return backtest: {len(commits)} commits, too few")
        return 1
    touched = defaultdict(list)
    for i, (_, msg, files) in enumerate(commits):
        for f, _ in files:
            touched[f].append((i, bool(FIX.search(msg))))
    tally = {"all": [0, 0, 0], "fires": [0, 0, 0]}
    fix_commits, first, last = set(), None, None
    for i, (at, _, files) in enumerate(commits[: len(commits) - HORIZON]):
        for f, a in files:
            past = sum(1 for j, _ in touched[f] if i - WINDOW <= j < i)
            ahead = [(j, fx) for j, fx in touched[f] if i < j <= i + HORIZON]
            fixes = {j for j, fx in ahead if fx}
            rows = ("all", "fires") if past >= STREAK and a >= ADDED else ("all",)
            for name in rows:
                tally[name][0] += 1
                tally[name][1] += bool(fixes)
                tally[name][2] += bool(ahead)
            if len(rows) == 2:
                fix_commits |= fixes
                first, last = first or at, at
    days = max((last or 0) - (first or 0), 1) / 86400
    pct = lambda k, n: f"{100 * k / max(n, 1):.1f}%"  # noqa: E731
    for name, (n, fx, again) in tally.items():
        print(f"{name:6} {n:6} edits  a fix within {HORIZON}: {pct(fx, n):>6}  "
              f"edited again within {HORIZON}: {pct(again, n):>6}")
    print(f"fires came from {len(fix_commits)} distinct fix commits; {tally['fires'][0] / days:.1f} fires a day over "
          f"{days:.1f} days ({time.strftime('%Y-%m-%d', time.gmtime(first or 0))} on)")
    return 0


def selftest() -> int:
    bad = []
    top = kit.sandbox()

    def commit(name, text):
        (top / name).write_text(text, encoding="utf-8")
        kit.git(top, "add", name)
        kit.git(top, "commit", "-q", "--no-verify", "-m", f"edit {name}")

    def ev(path, sid="s1", tool="Edit"):
        return {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool,
                "tool_input": {"file_path": str(top / path)}}

    commit("hot.py", "a = 1\n")
    commit("hot.py", "a = 1\nb = 2\n")
    commit("cold.py", "c = 1\n")
    (top / "hot.py").write_text("a = 1\nb = 2\n" + "".join(f"x{n} = {n}\n" for n in range(5)), encoding="utf-8")
    (top / "cold.py").write_text("c = 1\n" + "".join(f"y{n} = {n}\n" for n in range(9)), encoding="utf-8")
    first = reply(ev("hot.py")) or {}
    said = str(first.get("hookSpecificOutput", {}).get("additionalContext", ""))
    if any(k in first for k in ("decision", "continue", "reason")):
        bad.append(f"it blocked: it may only advise: {first}")
    if "hot.py: in 2 of the last 10 commits, +5 lines now" not in said:
        bad.append(f"a file with a streak of 2 and +5 lines got no line: {said!r}")
    if len(said.encode()) > 240:
        bad.append(f"the line is {len(said.encode())} bytes, over 240")
    if reply(ev("hot.py")) is not None:
        bad.append("the same file was told twice in one session")
    if reply(ev("hot.py", sid="s2")) is None:
        bad.append("a new session was not told")
    if reply(ev("cold.py")) is not None:
        bad.append("a file in only 1 of the last 10 commits got a line")
    (top / "hot.py").write_text("a = 1\nb = 2\nz = 3\n", encoding="utf-8")
    if reply(ev("hot.py", sid="s3")) is not None:
        bad.append("a file the tree adds only 1 line to got a line")
    if reply(ev("new.py", sid="s4", tool="Write")) is not None:
        bad.append("a file with no history got a line")
    if reply({**ev("hot.py", sid="s5"), "hook_event_name": "PreToolUse"}) is not None:
        bad.append("a PreToolUse event got a line")
    if reply({**ev("hot.py", sid="s6"), "tool_input": {"file_path": "/elsewhere/hot.py"}}) is not None:
        bad.append("a file outside the checkout got a line")
    return kit.report("STREAK.RETURN", bad)


if __name__ == "__main__":
    if "--hook" in sys.argv:
        kit.run(reply)
    elif "--backtest" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--backtest"]
        sys.exit(backtest(Path(rest[0]) if rest else Path.cwd()))
    else:
        sys.exit(selftest())
