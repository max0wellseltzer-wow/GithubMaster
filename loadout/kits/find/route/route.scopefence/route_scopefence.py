"""route.scopefence: flags a write by a subagent to a path its delegation did not name.

    PreToolUse hook (matcher Write|Edit):  python -S -B .claude/hooks/route_scopefence.py --hook
    python route_scopefence.py --selftest

Card 175, bred from approval-under-delegation-gap x route.reader (pollination): the gap skill finds delegated decisions
nobody recorded; reader never limits writes; this child bounds where a worker may write. Inside a subagent (agent_id
set) it finds the [d:<id>] tag in the transcript, looks that id up in scratch/route/delegations.tsv (written by
route.delegid: id, time, brief head, model, paths), and checks the written file against those paths. A path outside
them prints one flag line; with GHM_SCOPE_STRICT=1 the write is denied instead (the card says exit 2; this build uses
hookkit's deny reply). Silent for the session's own writes (no agent_id), when no tag or row is found, when the row
names no paths, and for an in-scope write. Stdlib only; never calls a model or the network. Cost every session: one
hook run per write in a subagent; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TAG = re.compile(r"\[d:([0-9a-f]{8})\]")
ROWS = Path("scratch") / "route" / "delegations.tsv"


def named_paths(top: Path, delegation: str) -> list | None:
    try:
        lines = (kit.home(top) / ROWS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        cols = line.split("\t")
        if cols[0] == delegation:
            return [p.strip() for p in cols[4].split(",") if p.strip()] if len(cols) > 4 else []
    return None


def inside(written: str, named: str) -> bool:
    named = named.rstrip("/")
    return written == named or written.startswith(named + "/")


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Write", "Edit", "MultiEdit") or not ev.get("agent_id"):
        return None
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    target = str(ask.get("file_path") or "")
    if not target:
        return None
    top = kit.root(ev)
    try:
        written = Path(target).resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        written = target
    found = TAG.findall(json.dumps(kit.transcript(ev)))
    if not found:
        return None
    paths = named_paths(top, found[0])
    if not paths or any(inside(written, p) for p in paths):
        return None
    text = f"[scopefence] subagent {ev['agent_id']} wrote {written}, outside the paths delegation {found[0]} named."
    if os.environ.get("GHM_SCOPE_STRICT") == "1":
        return kit.deny(text)
    return kit.context("PreToolUse", text)


def selftest() -> int:
    top = kit.sandbox()
    rows = kit.home(top) / ROWS
    rows.parent.mkdir(parents=True, exist_ok=True)
    rows.write_text("abc12345\t2026-12-04T10:00:00\tRead src/a.py\tinherit\tsrc/a.py\n"
                    "bcd23456\t2026-12-04T10:01:00\tlook around\tinherit\t\n", encoding="utf-8")
    log = top / "worker.jsonl"
    log.write_text(json.dumps({"message": {"role": "user", "content": "Read it. [d:abc12345]"}}) + "\n", encoding="utf-8")
    untagged = top / "plain.jsonl"
    untagged.write_text(json.dumps({"message": {"role": "user", "content": "no tag here"}}) + "\n", encoding="utf-8")
    ev = lambda file, agent="w1", transcript=log: {"hook_event_name": "PreToolUse", "cwd": str(top), "agent_id": agent,
                                                   "tool_name": "Write", "tool_input": {"file_path": str(top / file)},
                                                   "transcript_path": str(transcript)}
    bad = []
    bad += ["an in-scope write was flagged"] * (reply(ev("src/a.py")) is not None)
    out = reply(ev("other/b.py"))
    bad += ["an out-of-scope write was not flagged"] * (out is None or "other/b.py" not in out["hookSpecificOutput"]["additionalContext"])
    bad += ["the session's own write was judged"] * (reply(ev("other/b.py", agent="")) is not None)
    bad += ["a worker with no tag was judged"] * (reply(ev("other/b.py", transcript=untagged)) is not None)
    os.environ["GHM_SCOPE_STRICT"] = "1"
    strict = reply(ev("other/b.py"))
    del os.environ["GHM_SCOPE_STRICT"]
    bad += ["strict mode did not refuse"] * (strict is None or strict["hookSpecificOutput"]["permissionDecision"] != "deny")
    return kit.report("route.scopefence", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
