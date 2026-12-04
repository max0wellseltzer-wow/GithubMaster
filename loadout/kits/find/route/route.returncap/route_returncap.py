"""route.returncap: a subagent report over 3,000 bytes is kept whole on disk; the parent gets its head and the path.

    SubagentStop hook:  python -S -B .claude/hooks/route_returncap.py --hook
    python route_returncap.py --selftest

Card 173, bred from route.reader x subagents.lean (heterosis): reader shapes the return after it lands; lean shapes the
brief before it; this child caps the return itself and spills the rest to a file. The report is the subagent's last
assistant text. Over 3,000 bytes it is written whole to scratch/route/returns/<agent id>.md in the git folder, and the
parent is told the first 1,500 bytes and the path. Silent at or under 3,000 bytes, with no transcript, or with no text.
Standard library only; never calls a model or the network. Cost every session: one hook run per subagent stop; 0 at
start. Measured: not measured.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MAX, HEAD = 3000, 1500


def report_text(rows: list) -> str:
    for row in reversed(rows):
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        if isinstance(content, str):
            text = content
        else:
            text = "\n".join(str(p.get("text", "")) for p in content or [] if isinstance(p, dict) and p.get("type") == "text")
        if text.strip():
            return text
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SubagentStop":
        return None
    raw = report_text(kit.transcript(ev)).encode("utf-8")
    if len(raw) <= MAX:
        return None
    top = kit.root(ev)
    name = re.sub(r"[^\w-]", "", str(ev.get("agent_id") or "")) or "last"
    path = kit.home(top) / "scratch" / "route" / "returns" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    head = raw[:HEAD].decode("utf-8", "ignore")
    return kit.context("SubagentStop", f"[returncap] the report is {len(raw)} bytes; its first {HEAD}:\n{head}\n"
                                       f"...the whole text is at {path}")


def selftest() -> int:
    top = kit.sandbox()
    log = top / "agent.jsonl"
    bad = []

    def ended(report: str) -> dict:
        rows = [{"message": {"role": "user", "content": "Survey the repo."}},
                {"message": {"role": "assistant", "content": [{"type": "text", "text": report}]}}]
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return {"hook_event_name": "SubagentStop", "cwd": str(top), "agent_id": "a9", "transcript_path": str(log)}

    bad += ["a short report spoke"] * (reply(ended("short answer")) is not None)
    long_text = "".join(f"row {n:04d} of the survey\n" for n in range(300))
    said = reply(ended(long_text))
    bad += ["a long report was not capped"] * (said is None)
    if said:
        ctx = said["hookSpecificOutput"]["additionalContext"]
        kept = top / ".git" / "scratch" / "route" / "returns" / "a9.md"
        bad += ["the whole text was not kept on disk"] * (not kept.is_file() or kept.read_bytes() != long_text.encode("utf-8"))
        bad += ["the parent's head is over 1,500 bytes"] * (len(ctx.split("...the whole")[0].encode("utf-8")) > 1700)
        bad += ["the path was not given to the parent"] * ("a9.md" not in ctx)
    bad += ["a missing transcript spoke"] * (reply({"hook_event_name": "SubagentStop", "cwd": str(top),
                                                    "transcript_path": str(top / "none.jsonl")}) is not None)
    return kit.report("route.returncap", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
