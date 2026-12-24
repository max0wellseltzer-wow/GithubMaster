"""spend.perturn: Per-turn token estimate from the transcript, appended to a csv.

    Stop hook:  python -S -B .claude/hooks/spend_perturn.py --hook
    python spend_perturn.py --selftest

What: at the end of a turn it takes the transcript lines after the last real prompt, estimates tokens as bytes/4,
and appends `turn,tokens,tag,session` to scratch/spend/turns.csv (tag = META or WORK when the prompt names one, else -;
session = the first 8 characters of its id: until 2026-12-24 there was none, so spend.burn counted every session ever run
here against one budget, and a new session's turn was lost when the last one had ended on the same turn number).
Silent always; a turn already logged is not logged twice. Builds the core only: an estimate, no usage reconciliation.
Why: card 121, bred from budget.meter (a session total only) x brain `turn-cost-by-tag` (tagged turns only);
this gives the meter a per-turn figure that spend.tags, spend.burn, meter.glance and meter.spark read.
Cost every session: 0 at start; one hook run per turn (Stop).
Measured: not measured. Floor: within 25% of the logged usage on 20 turns.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CSV = Path("scratch") / "spend" / "turns.csv"


def prompt_text(line: str):
    """The text of a real user prompt on this transcript line, else None (tool results are not prompts)."""
    try:
        d = json.loads(line)
        c = d["message"]["content"] if d.get("type") == "user" else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if isinstance(c, str):
        return c
    if isinstance(c, list) and c and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
        return " ".join(str(b.get("text", "")) for b in c if isinstance(b, dict))
    return None


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    try:
        lines = Path(ev.get("transcript_path") or "").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    turn, start, text = 0, 0, ""
    for i, line in enumerate(lines):
        got = prompt_text(line)
        if got is not None:
            turn, start, text = turn + 1, i, got
    if not turn:
        return None
    path, sid = kit.root(ev) / CSV, re.sub(r"\W", "", str(ev.get("session_id") or ""))[:8]
    if path.is_file() and any(r.startswith(f"{turn},") and (r.split(",") + [""])[3] == sid
                              for r in path.read_text(encoding="utf-8").splitlines()[1:] if r.count(",") > 1):
        return None
    tokens = sum(len(x.encode("utf-8")) + 1 for x in lines[start + 1:]) // 4
    tag = (re.search(r"\b(META|WORK)\b", text) or [None, "-"])[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write("" if path.stat().st_size else "turn,tokens,tag,session\n")
        out.write(f"{turn},{tokens},{tag},{sid}\n")
    return None


def selftest() -> int:
    top = kit.sandbox()
    tr = top / "t.jsonl"
    user = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})
    res = json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": "x"}]}})
    asst = json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "y" * 400}]}})
    ev = {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(tr), "session_id": "aaaa-1111-x"}
    bad = []
    tr.write_text("\n".join([user("first"), asst, user("META plan it"), res, asst]) + "\n", encoding="utf-8")
    out = reply(ev)
    rows = (top / CSV).read_text(encoding="utf-8").splitlines()
    bad += ["spoke"] * (out is not None)
    bad += [f"row wrong: {rows}"] * (len(rows) != 2 or not rows[1].startswith("2,") or not rows[1].endswith(",META,aaaa1111"))
    bad += ["estimate off"] * (len(rows) == 2 and not 100 < int(rows[1].split(",")[1]) < 300)
    reply(ev)
    bad += ["logged a turn twice"] * (len((top / CSV).read_text(encoding="utf-8").splitlines()) != 2)
    reply({**ev, "session_id": "bbbb2222"})
    bad += ["another session's turn 2 was taken for this one's"] * (
        [r.split(",")[3] for r in (top / CSV).read_text(encoding="utf-8").splitlines()[1:]] != ["aaaa1111", "bbbb2222"])
    tr.write_text("", encoding="utf-8")
    bad += ["not silent on an empty transcript"] * (reply(ev) is not None)
    bad += ["acted on a PreToolUse"] * (reply({**ev, "hook_event_name": "PreToolUse"}) is not None)
    return kit.report("spend.perturn", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
