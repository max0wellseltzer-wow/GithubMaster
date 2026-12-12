"""scoreGHM - the scoreboard week by week: Deep Work's lead measures as numbers that move. On command only: no hook,
no model, nothing written anywhere.

    python <GithubMaster>/loadout/scoreGHM.py <repo>               # the last 8 weeks
    python <GithubMaster>/loadout/scoreGHM.py <repo> --weeks 20
    python <GithubMaster>/loadout/scoreGHM.py --selftest

Why it exists. Newport (after 4DX) says to watch lead measures, the things a session can change today, on a
scoreboard you look at every week. goal.line and shutdown.stub already leave the facts behind; usageGHM.py reads
them per session. This puts them one row per week, oldest first, so a habit that is taking hold (or slipping)
shows as a number moving. It reports and judges nothing: the lines to hold them to are the owner's.

Where it reads. Everything comes from usageGHM.py (the same transcripts, the same counts; see its docstring) and,
for "said what is left", shutdown.stub's own reader of a session's last reply (open_block in shutdown_stub.py).
It adds no second way of reading a transcript.

Per week (a week starts on Monday):
    sessions           sessions that began that week
    one goal           % that set exactly one `goal:` (goal.line): one task, one session
    2+ goals           % that switched tasks inside one session
    stub               % that ended with a shutdown stub written
    said what is left  % whose last reply had an OPEN / Next / Not done / Waiting on line (what shutdown.stub
                       carries to the next session, and what shutdown.stub+ask asks for)
    cold               cold resumes: a gap longer than the cache's life, the whole history written again
    rewritten          the tokens those cold resumes wrote
    sent back          times a Stop hook sent a session back (the gate's checks failing)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import usageGHM  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "shutdown_stub", HERE / "kits" / "remember" / "shutdown" / "shutdown.stub" / "shutdown_stub.py")
shutdown_stub = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shutdown_stub)
SAID_LEFT = "what the last reply says is open"      # open_block's label when the last reply named what is left


def scored(paths: list[Path], done_stubs: set[str]) -> list[dict]:
    """usageGHM's row for each transcript, with the scoreboard's yes/no counts added as numbers, so usageGHM's
    by_week adds them up per week like every other count."""
    rows = []
    for path in paths:
        row = usageGHM.session_row(path, done_stubs)
        said = shutdown_stub.open_block(usageGHM.read_jsonl(path)[0])[0]
        row.update(one=int(row["goals"] == 1), many=int(row["goals"] > 1), said=int(said == SAID_LEFT))
        rows.append(row)
    return sorted(rows, key=lambda row: row["began"].timestamp() if row["began"] else 0)


def board(rows: list[dict], weeks: int = 8) -> list[str]:
    shown = [week for week in usageGHM.by_week(rows) if week["label"] != "undated"][-weeks:]
    pct = lambda part, week: f"{100 * part // week['count']}%"      # noqa: E731
    out = [f"Scoreboard week by week ({usageGHM.settings_merge.owner()} sets any line to hold them to):", "",
           "| week of | sessions | one goal | 2+ goals | stub | said what is left | cold | rewritten | sent back |",
           "|---|---|---|---|---|---|---|---|---|"]
    for week in shown:
        out.append(f"| {week['label'][8:]} | {week['count']} | {pct(week['one'], week)} | {pct(week['many'], week)} | "
                   f"{pct(week['stub'], week)} | {pct(week['said'], week)} | {week['cold']} | "
                   f"{usageGHM.k(week['rewritten'])} | {week['back']} |")
    if len(shown) >= 2:
        now, was = shown[-1], shown[-2]
        moved = [f"{name} {pct(now[key], now)} (was {pct(was[key], was)})" for name, key in
                 (("one goal", "one"), ("stub", "stub"), ("said what is left", "said"))]
        out += ["", f"Week of {now['label'][8:]} against week of {was['label'][8:]} (the last week before it with "
                f"sessions): " + ", ".join(moved) + f"; cold resumes {now['cold']} (was {was['cold']})."]
    return out


def selftest() -> int:
    import tempfile
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        def session(name: str, day: str, goals: list[str], last: str) -> Path:
            lines = [{"type": "user", "timestamp": f"{day}T08:00:00Z", "message": {"content": g}} for g in goals]
            lines.append({"type": "assistant", "timestamp": f"{day}T08:01:00Z", "message": {
                "id": name, "model": "claude-opus-5-5", "content": [{"type": "text", "text": last}],
                "usage": {"input_tokens": 3, "output_tokens": 5}}})
            path = Path(tmp) / f"{name}.jsonl"
            path.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")
            return path
        paths = [session("aaaaaaaa1", "2026-11-17", ["goal: one | done: x"], "Built.\n\nOPEN: none\nNext: bench it"),
                 session("bbbbbbbb2", "2026-11-18", ["goal: a", "goal: b"], "Done, all green."),
                 session("cccccccc3", "2026-11-24", ["goal: one"], "RESULT: works\nNext: merge"),
                 session("dddddddd4", "2026-12-25", ["hi"], "hello")]
        rows = scored(paths, {"aaaaaaaa", "cccccccc"})
        if [row["said"] for row in rows] != [1, 0, 1, 0]:
            problems.append(f"said what is left came out {[row['said'] for row in rows]}, not [1, 0, 1, 0]")
        text = "\n".join(board(rows, weeks=2))
        for want in ("| 2026-11-23 | 1 | 100% | 0% | 100% | 100% | 0 | 0 | 0 |",
                     "| 2026-12-21 | 1 | 0% | 0% | 0% | 0% | 0 | 0 | 0 |",
                     "one goal 0% (was 100%), stub 0% (was 100%), said what is left 0% (was 100%)",
                     "Week of 2026-12-21 against week of 2026-11-23 (the last week before it with sessions)"):
            if want not in text:
                problems.append(f"the board does not say {want!r}")
        if "2026-11-16" in text:
            problems.append("--weeks 2 still showed the oldest week")
        whole = "\n".join(board(rows))
        if "| 2026-11-16 | 2 | 50% | 50% | 50% | 50% |" not in whole:
            problems.append("the first week's two sessions were not counted as one each way")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SCORE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(description="the scoreboard week by week, from Claude Code's transcripts")
    ap.add_argument("repo")
    ap.add_argument("--weeks", type=int, default=8, help="weeks shown, newest last (default 8)")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    paths = [path for folder in usageGHM.project_dirs(repo) for path in folder.glob("*.jsonl")]
    if not paths:
        print(f"No Claude Code transcripts found for {repo.as_posix()} or its worktrees.")
        return 0
    print("\n".join(board(scored(paths, usageGHM.stubs(repo)), a.weeks)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
