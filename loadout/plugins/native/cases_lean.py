"""ghm-lean's parity cases: the events each port in lean.cpp is run on, beside its Python script. Written by hand.

parity.py imports CASES from here (same format as its own). Transcripts are written by a step just before the
events that read them, with times counted back from that moment, so no answer hangs on the second the test runs.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from parity import plain

SILENCE = "kits/watch/watch/watch.silence/watch_silence.py"


def iso(ago: float, form: str = "local") -> str:
    """A transcript timestamp `ago` seconds back, in one of the forms a transcript or a person might write."""
    t = time.time() - ago
    if form == "z":
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    if form == "naive":
        return datetime.fromtimestamp(t).isoformat()
    if form == "space":
        return datetime.fromtimestamp(t).astimezone().isoformat(sep=" ", timespec="seconds")
    if form == "minutes":
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M+00:00")
    return datetime.fromtimestamp(t).astimezone().isoformat()


def said(ago: float, form: str = "local", text="hi") -> dict:
    return {"timestamp": iso(ago, form), "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def tool(ago: float) -> dict:
    return {"timestamp": iso(ago), "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash"}]}}


def owner(ago: float, meta: bool = False) -> dict:
    return {"timestamp": iso(ago), "message": {"role": "user", "content": "go on"}, **({"isMeta": True} if meta else {})}


def queued(ago: float) -> dict:
    return {"timestamp": iso(ago), "type": "attachment", "attachment": {"type": "queued_command", "prompt": "x"}}


def post(path: Path, sid="s1") -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": "Bash", "transcript_path": str(path), "session_id": sid,
            "tool_input": {"command": "ls"}}


def silence_steps(t: Path) -> list:
    """Each transcript is written by a step, then read by one or two PostToolUse events (the second: no nudge twice)."""
    out, n = [], [0]

    def case(lines, sid=None, twice=False, raw=None):
        n[0] += 1
        path = t / f"t{n[0]}.jsonl"
        sid = sid or f"s{n[0]}"
        def write():
            path.write_bytes((raw() if callable(raw) else raw) if raw is not None else "\n".join(
                x if isinstance(x, str) else json.dumps(x) for x in lines()).encode("utf-8"))
        out.append(write)
        out.extend([post(path, sid)] * (2 if twice else 1))

    case(lambda: [said(60), tool(30)])                                   # spoke a minute ago: quiet
    case(lambda: [said(600), tool(300), tool(10)], twice=True)           # 10 minutes: nudged once, not twice
    case(lambda: [owner(900), tool(10)])                                 # the owner's words count
    case(lambda: [owner(120, meta=True), said(900), tool(5)])            # isMeta does not
    case(lambda: [queued(30), said(900)])                                # a queued command counts
    case(lambda: [said(700, "z"), tool(1)])                              # ...Z form
    case(lambda: [said(700, "naive"), tool(1)])                          # no offset: local time
    case(lambda: [said(100, "naive")])
    case(lambda: [said(700, "space")])                                   # space for T
    case(lambda: [said(700, "minutes")])                                 # HH:MM only
    case(lambda: [said(800), {**said(0), "timestamp": "yesterday"}])                                            # a bad stamp is passed over
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "assistant",
                                                               "content": [{"type": "text", "text": "  \n "}]}}])
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "assistant", "content": "plain str"}}])
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "user", "content": [{"type": "tool_result"}]}}])
    case(lambda: [said(800), "not json {", ""])                          # broken lines are skipped
    case(lambda: [said(800), [1, 2]])                                    # a list entry: Python raises, silent
    case(lambda: [said(800), {"message": "str"}])                        # message not a dict: raises
    case(lambda: [said(800), {"message": None, "attachment": 5}])        # attachment not a dict: raises
    case(lambda: [said(800), {"message": {"role": "assistant", "content": [5, None, {"type": "text", "text": 7}]},
                              "timestamp": iso(2)}])                     # text 7 is said
    case(lambda: [said(800), {"message": {"role": "user", "content": "x"}, "timestamp": 1234}])
    case(lambda: [tool(800)])                                            # never spoke: quiet
    case(lambda: [])                                                     # empty transcript
    case(None, raw=lambda: (json.dumps(said(800)) + "\r\n" + json.dumps(tool(1)) + " x").encode("utf-8"))
    case(None, raw=b"\xff\xfe" + json.dumps(said(800)).encode())        # bad bytes before the line: not JSON
    case(lambda: [said(800)], sid="shared")
    case(lambda: [said(800)], sid="shared")                              # nudged a moment ago under this id
    out.append(post(t / "missing.jsonl"))
    out.append(post(t))                                                  # a folder: silent
    out.append({"hook_event_name": "PostToolUse", "session_id": "x"})    # no transcript_path at all
    for k in range(22):                                                  # state keeps the newest 20
        case(lambda: [said(800)], sid=f"many{k}")
    return out


def env_steps(t: Path) -> list:
    out = []
    path = t / "e.jsonl"
    out.append(lambda: path.write_text("\n".join(json.dumps(x) for x in [said(130), tool(1)]), encoding="utf-8"))
    out.append(post(path))
    return out


CASES = {
    "watch_silence": (SILENCE, [], plain, silence_steps, {}),
    "watch_silence (2 minutes)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "2"}),
    "watch_silence (3 minutes)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": " 3 "}),
    "watch_silence (0.5)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "0.5"}),
    "watch_silence (word)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "soon"}),
    "watch_silence (empty)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": ""}),
}
