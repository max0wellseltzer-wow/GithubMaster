"""route.retrylimit: counts failed subagent reports per job, and says stop and ask at the third.

    SubagentStop hook:  python -S -B .claude/hooks/route_retrylimit.py --hook
    python route_retrylimit.py --selftest

Card 176, bred from route.bargain x broadcast-spawn (meiosis): bargain picks a cheaper try; broadcast-spawn spawns again
on failure; this child bounds the retries per job. A job is the first line of its brief. If the subagent's last report
holds FAIL or FAILED as a word, that job's count goes up by one, kept in route/retries.json in the git folder. From 3 on
it says stop and ask. Silent for a report with no fail word (the count is not changed), for the first and second fail,
and with no transcript. Stdlib only; never calls a model or the network. Cost every session: one hook run per subagent
stop; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FAIL = re.compile(r"\bFAIL(?:ED)?\b")
LIMIT = 3
BOOK = "route/retries.json"


def flat(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(str(p.get("text", "")) for p in content or [] if isinstance(p, dict)) if isinstance(content, list) else ""


def job_of(rows: list) -> str:
    for row in rows:
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if msg.get("role") == "user":
            lines = flat(msg.get("content")).strip().splitlines()
            if lines:
                return lines[0][:200]
    return ""


def last_said(rows: list) -> str:
    for row in reversed(rows):
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if msg.get("role") == "assistant" and flat(msg.get("content")).strip():
            return flat(msg.get("content"))
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SubagentStop":
        return None
    rows = kit.transcript(ev)
    if not FAIL.search(last_said(rows)):
        return None
    name = job_of(rows)
    if not name:
        return None
    top = kit.root(ev)
    book = kit.load(top, BOOK, {})
    book[name] = int(book.get(name, 0)) + 1
    kit.save(top, BOOK, book)
    if book[name] < LIMIT:
        return None
    return kit.context("SubagentStop", f"[retrylimit] this job has failed {book[name]} times: stop and ask the user "
                                       f"before another try. Job: {name}")


def selftest() -> int:
    import json
    top = kit.sandbox()
    log = top / "worker.jsonl"

    def stop_event(brief: str, report: str) -> dict:
        rows = [{"message": {"role": "user", "content": brief}},
                {"message": {"role": "assistant", "content": [{"type": "text", "text": report}]}}]
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return {"hook_event_name": "SubagentStop", "cwd": str(top), "transcript_path": str(log), "agent_type": "worker"}

    bad = []
    job = "Build the parser."
    bad += ["the first fail spoke"] * (reply(stop_event(job, "FAILED: tests red")) is not None)
    bad += ["the second fail spoke"] * (reply(stop_event(job, "FAILED: tests red again")) is not None)
    third = reply(stop_event(job, "FAIL: still red"))
    bad += ["the third fail did not say stop and ask"] * (third is None or "stop and ask" not in third["hookSpecificOutput"]["additionalContext"])
    bad += ["a passing report was counted"] * (reply(stop_event(job, "all green")) is not None)
    bad += ["the count moved on a pass"] * (kit.load(top, BOOK, {}).get(job) != 3)
    bad += ["another job shared the count"] * (reply(stop_event("Write the docs.", "FAILED")) is not None)
    bad += ["a missing transcript spoke"] * (reply({"hook_event_name": "SubagentStop", "cwd": str(top),
                                                    "transcript_path": str(top / "none.jsonl")}) is not None)
    return kit.report("route.retrylimit", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
