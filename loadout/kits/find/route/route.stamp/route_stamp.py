"""route.stamp: Records the model and effort at each session start, and says one line when a resumed session differs.

    SessionStart hook (all sources):  python -S -B .claude/hooks/route_stamp.py --hook
    python -S -B .claude/hooks/route_stamp.py --selftest

Card 162, bred from route.ladder x model-at-resume-check (crossover: the ladder picks a setting and never records it; the
resume check records nothing at start; this stores and compares). The stamp is kept in the git folder through hookkit's
load/save, never in tracked files. On a resume, the stamp from the last start is compared with the model and effort the
event names; a difference is printed as one line (about 200 bytes), and every start rewrites the stamp. Silent otherwise.
Builds the core only: the model and effort come from the event's "model" and "effort" fields when Claude Code gives them;
when it does not, both read as "" and a resume is compared as "" against "". Cost every session: one hook run at start;
about 200 bytes printed only on a mismatch. Measured: not measured.
Carries the open-helper line at PreCompact from route.handoff (folded 2026-12-18): at PreCompact the Task calls with no
result yet are kept (route-stamp-open.json); at the next SessionStart with source "compact" they print as one line.
Carries the price line from route.resumepin (folded 2026-12-18): on a resume to another model, when prices.json beside
this script (model -> rate, ships empty) knows both models and the rates differ by 20% or more, the mismatch line adds
"rate xN". Cost: one more hook run per compaction (PreCompact); a line of at most 200 bytes after a compaction with open helpers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "route-stamp.json"
OPEN = "route-stamp-open.json"
LIMIT = 0.20
TABLE = HERE / "prices.json"


def prices(path: Path) -> dict:
    try:
        got = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: float(v) for k, v in got.items() if isinstance(v, (int, float))} if isinstance(got, dict) else {}


def open_helpers(rows: list) -> list:
    calls, done = {}, set()
    for row in rows:
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        for part in msg.get("content") if isinstance(msg.get("content"), list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_result":
                done.add(part.get("tool_use_id"))
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Task":
                ask = part.get("input") if isinstance(part.get("input"), dict) else {}
                calls[part.get("id")] = str(ask.get("subagent_type") or "agent")
    return [f"{kind} {tid}" for tid, kind in calls.items() if tid not in done]


def setting(ev: dict) -> dict:
    return {"model": str(ev.get("model") or ""), "effort": str(ev.get("effort") or "")}


def reply(ev: dict, table: Path = TABLE) -> dict | None:
    if ev.get("hook_event_name") == "PreCompact":
        kit.save(kit.root(ev), OPEN, {"open": open_helpers(kit.transcript(ev))})
        return None
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    if ev.get("source") == "compact":
        held = kit.load(top, OPEN, {}).get("open") or []
        kit.save(top, OPEN, {})
        return kit.context("SessionStart", "route.stamp: open helpers before the compaction: " + "; ".join(held)) if held else None
    now, before = setting(ev), kit.load(top, NAME, {})
    kit.save(top, NAME, now)
    if ev.get("source") != "resume" or not before or before == now:
        return None
    text = (f"route.stamp: resumed on model {now['model'] or '?'} effort {now['effort'] or '?'}; the last start "
            f"was model {before.get('model') or '?'} effort {before.get('effort') or '?'}. Check it fits the job.")
    old, new = prices(table).get(before.get("model", "")), prices(table).get(now["model"])
    if old and new is not None and abs(new / old - 1) >= LIMIT:
        text += f" The price rate is x{new / old:.2f}."
    return kit.context("SessionStart", text)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda source, model="opus", effort="high", name="SessionStart": {
        "hook_event_name": name, "source": source, "model": model, "effort": effort, "cwd": str(top)}
    bad = []
    bad += ["a first start was answered"] * (reply(ev("startup")) is not None)
    bad += ["a resume on the same model was answered"] * (reply(ev("resume")) is not None)
    got = reply(ev("resume", model="haiku"))
    bad += ["a resume on another model was silent"] * (got is None)
    bad += ["the mismatch line names no model"] * (got is None or "haiku" not in str(got) or "opus" not in str(got))
    bad += ["a clear start was answered"] * (reply(ev("clear", model="haiku")) is not None)
    bad += ["a Stop event was answered"] * (reply(ev("resume", name="Stop", model="sonnet")) is not None)
    table = top / "prices.json"
    table.write_text(json.dumps({"haiku": 1.0, "opus": 5.0}), encoding="utf-8")
    kit.save(top, NAME, {"model": "haiku", "effort": "high"})
    got = reply(ev("resume", model="opus"), table)
    bad += ["no price ratio on a 5x rate change"] * (got is None or "x5.00" not in str(got))
    kit.save(top, NAME, {"model": "haiku", "effort": "high"})
    got = reply(ev("resume", model="other"), table)
    bad += ["a price line for an unknown model"] * (got is None or "price rate" in str(got))
    log = top / "s.jsonl"
    rows = [{"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Task",
                                                           "input": {"subagent_type": "reviewer"}},
                                                          {"type": "tool_use", "id": "t2", "name": "Task", "input": {}}]}},
            {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t2"}]}}]
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    bad += ["PreCompact spoke"] * (reply({"hook_event_name": "PreCompact", "cwd": str(top), "transcript_path": str(log)}) is not None)
    got = reply(ev("compact"))
    bad += ["the open helper line was not shown after a compaction"] * (got is None or "reviewer t1" not in str(got) or "t2" in str(got))
    bad += ["the open helper line was shown twice"] * (reply(ev("compact")) is not None)
    bad += ["the stamp was not rewritten at start"] * (kit.load(top, NAME, {}).get("model") != "other")
    return kit.report("route.stamp", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
