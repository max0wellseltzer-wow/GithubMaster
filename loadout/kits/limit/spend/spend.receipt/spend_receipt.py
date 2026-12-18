"""spend.receipt: one line per session, appended to scratch/spend/receipts.csv at Stop.

    Stop hook:  python -S -B .claude/hooks/spend_receipt.py --hook [--to PATH]
    python spend_receipt.py --selftest

--to PATH writes the rows to PATH (relative to the workspace) instead: a tracked file, so a cloud session's row is
committed with its work and outlives the container (scratch/ is not tracked). Mark that file `merge=union` in
.gitattributes so sessions on different branches each add their row without a conflict.

Card 140 (bred: budget.bill x budget.tide, reassortment; budget.tide does not exist here, so this is the end receipt
only). Row: date,turns,tokens,top-tool,peak,breaks,preset,session. turns = user prompts (not tool results); tokens = the transcript's spend in
input-token equivalents (budget.bill's units, cache read 0.1, output 5); top-tool = the tool called most; peak = the largest context one call carried (tokens); breaks = calls that re-paid the
cache (budget.bill's cache_breaks); preset = .claude/preset.txt; session = the session id's first 8 characters. Stop fires
every turn, so the hook keeps the row it wrote for this session id (git folder, never tracked) and rewrites that same
line: one line per session, never doubled. The file is made with a header. Silent always (it prints nothing).
Cost every session: 0 at start; one hook run a turn that reads the transcript. Measured: not measured.
"""

from __future__ import annotations

import datetime
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "budget" / "budget.bill")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import bill  # noqa: E402

FILE, STATE = Path("scratch") / "spend" / "receipts.csv", "spend-receipt.json"
HEADER = "date,turns,tokens,top-tool,peak,breaks,preset,session"


def facts(path: str) -> tuple[int, int, str, int, int]:
    """(prompts, tokens, most-called tool, largest context, cache breaks) of a transcript."""
    turns, tools = 0, Counter()
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            msg = (json.loads(line).get("message") or {})
        except ValueError:
            continue
        body = msg.get("content")
        if msg.get("role") == "user" and (isinstance(body, str) or not any(b.get("type") == "tool_result" for b in body or [] if isinstance(b, dict))):
            turns += 1
        tools.update(b["name"] for b in (body if isinstance(body, list) else []) if isinstance(b, dict) and b.get("type") == "tool_use")
    calls = [bill.turn_of(r) for r in bill.requests(Path(path))]
    spent = bill.units(bill.add(calls), 5.0)
    peak = max((c["read"] + c["write_1h"] + c["write_5m"] + c["input"] for c in calls), default=0)
    return turns, round(spent), (tools.most_common(1) or [("none", 0)])[0][0], peak, len(bill.cache_breaks(calls))


def preset(top: Path) -> str:
    """The workspace's preset: the first line of .claude/preset.txt (later lines list the keys it set), or empty."""
    try:
        return ((top / ".claude" / "preset.txt").read_text(encoding="utf-8").splitlines() or [""])[0].strip().replace(",", " ")
    except OSError:
        return ""


def reply(ev: dict, to: str | None = None) -> dict | None:
    """Write or rewrite this session's row; `to` (relative to the workspace, or absolute) replaces FILE."""
    if ev.get("hook_event_name") != "Stop" or not ev.get("transcript_path"):
        return None
    try:
        turns, tokens, tool, peak, breaks = facts(ev["transcript_path"])
    except OSError:
        return None
    top = kit.root(ev)
    out = top / (to or FILE)
    sid = str(ev.get("session_id") or "")[:8]
    row = f"{datetime.date.today().isoformat()},{turns},{tokens},{tool},{peak},{breaks},{preset(top)},{sid}"
    old = kit.load(top, STATE, {})
    lines = out.read_text(encoding="utf-8").splitlines() if out.is_file() else [HEADER]
    lines[:1 if lines and lines[0].startswith("date,") else 0] = [HEADER]  # an older header is brought up to date
    mine = old.get("row") if old.get("session") == ev.get("session_id") else None
    lines = [row if x == mine else x for x in lines] if mine in lines else lines + [row]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    kit.save(top, STATE, {"session": ev.get("session_id"), "row": row})
    return None


def selftest() -> int:
    top = kit.sandbox()
    path = top / "t.jsonl"
    put = lambda *rows: path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ask = {"message": {"role": "user", "content": "hi"}}
    call = lambda n, name: {"type": "assistant", "message": {"id": f"m{n}", "role": "assistant", "model": "x", "usage": {"input_tokens": 10},
                                                              "content": [{"type": "tool_use", "name": name}]}}
    result = {"message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}
    ev = lambda sid: {"hook_event_name": "Stop", "cwd": str(top), "session_id": sid, "transcript_path": str(path)}
    put(ask, call(1, "Read"), result, call(2, "Bash"), call(3, "Bash"))
    bad = ["spoke"] * (reply(ev("a")) is not None)
    reply(ev("a"))
    rows = (top / FILE).read_text(encoding="utf-8").splitlines()
    bad += [f"one session, two turns, wanted header + 1 row: {rows}"] * (len(rows) != 2)
    bad += [f"row wrong: {rows[-1]}"] * (rows[-1].split(",")[1:] != ["1", "30", "Bash", "10", "0", "", "a"])
    bad += [f"header wrong: {rows[0]}"] * (rows[0] != HEADER)
    put(ask, call(1, "Read"), ask, call(4, "Read"))
    reply(ev("a"))
    bad += ["same session was not rewritten in place"] * (len((top / FILE).read_text(encoding="utf-8").splitlines()) != 2)
    reply(ev("b"))
    bad += ["a second session did not add a line"] * (len((top / FILE).read_text(encoding="utf-8").splitlines()) != 3)
    (top / ".claude").mkdir(exist_ok=True)
    (top / ".claude" / "preset.txt").write_text('spark-long\n["GHM_START", "X"]\n["promptCacheTtl"]\n', encoding="utf-8")
    kept = top / "kept" / "sessions.csv"
    reply(ev("c"), str(kept))
    rows = kept.read_text(encoding="utf-8").splitlines() if kept.is_file() else []
    bad += [f"--to did not write the tracked file with the preset: {rows}"] * (len(rows) != 2 or ",spark-long,c" not in rows[-1])
    olds = top / "old.csv"
    olds.write_text("date,turns,tokens,top-tool\n2026-01-01,1,2,Read\n", encoding="utf-8")
    reply(ev("d"), str(olds))
    rows = olds.read_text(encoding="utf-8").splitlines()
    bad += [f"an old header was not brought up to date, or its rows were lost: {rows}"] * (rows[0] != HEADER or len(rows) != 3)
    bad += ["spoke or wrote with no transcript"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("spend.receipt", bad)


if __name__ == "__main__":
    TO = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv[:-1] else None
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(lambda ev: reply(ev, TO))
