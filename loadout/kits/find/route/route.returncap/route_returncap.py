"""route.returncap: a subagent report over 3,000 bytes is kept whole on disk; the parent gets its head and the path.

    SubagentStop hook:  python -S -B .claude/hooks/route_returncap.py --hook
    python route_returncap.py --selftest

Card 173, bred from route.reader x subagents.lean (heterosis): reader shapes the return after it lands; lean shapes the
brief before it; this child caps the return itself and spills the rest to a file. The report is the subagent's last
assistant text. Over 3,000 bytes it is written whole to scratch/route/returns/<agent id>.md in the git folder, and the
parent is told the first 1,500 bytes and the path. Silent at or under 3,000 bytes, with no transcript, or with no text.
Standard library only; never calls a model or the network. Cost every session: one hook run per subagent stop; 0 at
start. Measured: not measured.
Extended 2026-12-18 (idea #48): an agent that declares its own cap in .claude/agents/<agent_type>.md (a line
"Output cap: ... N characters") is held to N instead of 3,000, and the parent is told the agent broke its own cap.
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


CAP_LINE = re.compile(r"^Output cap:.*?(\d[\d,]*) characters", re.M)


def declared_cap(top: Path, agent: str) -> int:
    """The cap an agent's own file declares, else MAX."""
    name = re.sub(r"[^\w-]", "", agent or "")
    try:
        found = CAP_LINE.search((Path(top) / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8")) if name else None
    except OSError:
        found = None
    return int(found.group(1).replace(",", "")) if found else MAX


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SubagentStop":
        return None
    raw = report_text(kit.transcript(ev)).encode("utf-8")
    top = kit.root(ev)
    cap = declared_cap(top, str(ev.get("agent_type") or ""))
    if len(raw) <= cap:
        return None
    name = re.sub(r"[^\w-]", "", str(ev.get("agent_id") or "")) or "last"
    path = kit.home(top) / "scratch" / "route" / "returns" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    head = raw[:HEAD].decode("utf-8", "ignore")
    own = f" ({ev.get('agent_type')} broke its own declared cap of {cap})" if cap != MAX else ""
    return kit.context("SubagentStop", f"[returncap] the report is {len(raw)} bytes{own}; its first {HEAD}:\n{head}\n"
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
    (top / ".claude" / "agents").mkdir(parents=True, exist_ok=True)
    (top / ".claude" / "agents" / "tight.md").write_text("---\nname: tight\n---\nOutput cap: at most 200 characters.\n",
                                                         encoding="utf-8")
    bad += [f"declared cap not read: {declared_cap(top, 'tight')}"] * (declared_cap(top, "tight") != 200)
    bad += ["an agent with no file lost the default cap"] * (declared_cap(top, "none") != MAX)
    told = reply({**ended("x" * 500), "agent_type": "tight"})
    bad += ["a report over its agent's own cap was not told"] * (
        told is None or "broke its own declared cap of 200" not in told["hookSpecificOutput"]["additionalContext"])
    bad += ["the same report spoke for an agent with no cap"] * (reply(ended("x" * 500)) is not None)
    return kit.report("route.returncap", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
