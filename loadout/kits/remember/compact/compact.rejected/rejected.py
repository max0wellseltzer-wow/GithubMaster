"""The counterfactual ledger: ideas a session weighed and turned down, kept through compaction so it does not weigh them again.

    a command      python .claude/hooks/rejected.py add "<the idea>" "<why not>"
                   python .claude/hooks/rejected.py list
    a hook         SessionStart and PreCompact:  python -S -B .claude/hooks/rejected.py
    python rejected.py --selftest

A summary keeps what was done, and drops what was decided against: the library ruled out, the fix tried and undone,
the design turned down and why. After a compaction or a /clear the session meets the same question with none of the
reasons and pays to weigh it all again, sometimes to pick the idea it already refused. This piece keeps those calls
outside the context: the session writes one with `add` (an idea and why not, at most SIZE characters each), into
.claude/state/rejected.jsonl in the repo. At a compaction the summary is told to carry them word for word
(PreCompact prints instructions for the summary); after a compaction or a /clear (SessionStart compact, clear) the
ones of the last HOURS hours are given back, newest last, at most SHOWN, so a reason that went with the summary is
still there. At a fresh start the session is told the command in one line (RULE) and nothing else: an old refusal is
not shown to a new task. nearest: goal.line (the one goal, kept through compaction) and memory.base (what is true
for good); delta: here it is what was ruled out, for the task at hand only. Cost every session: RULE at start (about
50 tokens); after a compaction, the ledger's lines. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

HOURS = 24
SHOWN = 15
SIZE = 300
RULE = ('[compact.rejected: when you turn an approach down after weighing it, record it in one call: '
        '`python .claude/hooks/rejected.py add "<idea>" "<why not>"`. It comes back after a compaction or /clear.]')


def ledger(root: Path | None = None) -> Path:
    return Path(root or os.environ.get("CLAUDE_PROJECT_DIR") or ".") / ".claude" / "state" / "rejected.jsonl"


def recent(root: Path | None = None, now: float | None = None) -> list[dict]:
    edge = (now or time.time()) - HOURS * 3600
    try:
        rows = [json.loads(line) for line in ledger(root).read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        return []
    return [row for row in rows if row.get("t", 0) >= edge][-SHOWN:]


def add(idea: str, why: str, root: Path | None = None, now: float | None = None) -> Path:
    path = ledger(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"t": now or time.time(), "idea": " ".join(idea.split())[:SIZE],
                                 "why": " ".join(why.split())[:SIZE]}) + "\n")
    return path


def shown(rows: list[dict]) -> str:
    return "\n".join(f"- {row['idea']}  -- no, because: {row['why']}" for row in rows)


def reply(told: dict, root: Path | None = None, now: float | None = None) -> str:
    event, source = told.get("hook_event_name"), told.get("source")
    rows = recent(root, now)
    if event == "PreCompact":
        return ("compact.rejected: carry these word for word into the summary; they are approaches already turned down:\n"
                + shown(rows)) if rows else ""
    if event == "SessionStart" and source in ("compact", "clear"):
        return (f"[compact.rejected: approaches this work already weighed and turned down. Do not reopen one unless "
                f"something it depended on has changed:\n{shown(rows)}]\n{RULE}") if rows else RULE
    return RULE if event == "SessionStart" else ""


def selftest() -> int:
    import tempfile
    bad, root, now = [], Path(tempfile.mkdtemp()), time.time()
    bad += ["a fresh start was not told the rule"] * (reply({"hook_event_name": "SessionStart", "source": "startup"}, root) != RULE)
    bad += ["an empty ledger gave the summary instructions"] * bool(reply({"hook_event_name": "PreCompact"}, root))
    add("use sqlite for the cache", "two writers lock it on Windows", root, now - 60)
    add("old idea", "from days ago", root, now - (HOURS + 1) * 3600)
    before = reply({"hook_event_name": "PreCompact"}, root, now)
    bad += ["the summary was not told to carry the refusal"] * ("use sqlite for the cache" not in before)
    after = reply({"hook_event_name": "SessionStart", "source": "compact"}, root, now)
    bad += ["the refusal was not given back after a compaction"] * ("two writers lock it" not in after)
    bad += ["an old refusal was given back"] * ("old idea" in after)
    bad += ["a fresh start was shown old refusals"] * ("sqlite" in reply({"hook_event_name": "SessionStart", "source": "startup"}, root, now))
    add("x" * 1000, "y", root, now)
    bad += ["a long idea was not cut"] * any(len(row["idea"]) > SIZE for row in recent(root, now))
    for item in bad:
        print("  " + item)
    print("COMPACT REJECTED FAILED" if bad else "COMPACT REJECTED OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["add"]:
        if len(sys.argv) < 4:
            sys.exit('usage: rejected.py add "<the idea>" "<why not>"')
        print(f"recorded in {add(sys.argv[2], sys.argv[3])}")
        sys.exit(0)
    if sys.argv[1:2] == ["list"]:
        print(shown(recent()) or "nothing turned down in the last day")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        said = reply(event)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # the session goes on without the ledger
        pass
    sys.exit(0)
