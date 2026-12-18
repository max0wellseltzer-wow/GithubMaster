"""route.readonce: tells a Task worker which files in its brief the lead already read this session, so it need not read them again.

Card 180, bred from route.reader x subagent-loadout-trim (grafting): the reader counts what the parent reads, the loadout
trim decides what the worker gets; this child stops the worker re-reading what the parent read.

Hook: PreToolUse, matcher Task (wired by install.py). It reads the parent's transcript for Read calls, finds the files
named in the brief that were among them, and answers with updatedInput: the brief plus one line naming those files. It
does not offer a digest path: no digest is built in this piece, so the line names the files only. Silent when the
transcript is missing or the brief names no file already read. Cost every session: one hook run per spawn, reading the
transcript file; 0 at start. Measured: not measured. Builds the core only: the digest is not built here.
"""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

NOTE = "[route.readonce] already read this session by the lead, no need to re-read: "


def read_paths(ev: dict) -> set:
    rows = kit.transcript(ev)
    return {str(Path(ask["file_path"]).resolve()) for _, name, ask in kit.tool_uses(rows)
            if name == "Read" and ask.get("file_path")}


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if ev.get("hook_event_name") != "PreToolUse" or not isinstance(ask, dict) or not isinstance(ask.get("prompt"), str):
        return None
    seen = read_paths(ev)
    cwd = Path(ev.get("cwd") or os.getcwd()).resolve()
    named = []
    for word in ask["prompt"].split():
        token = word.strip("`'\"(),:;[]")
        if "/" not in token and "." not in token:
            continue
        found = str((cwd / token).resolve())
        if found in seen and found not in named:
            named.append(found)
    if not named:
        return None
    text = ask["prompt"] + "\n\n" + NOTE + ", ".join(named)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**ask, "prompt": text}}}


def selftest() -> int:
    top = kit.sandbox()
    (top / "src").mkdir()
    for name in ("a.py", "b.py"):
        (top / "src" / name).write_text("x = 1\n", encoding="utf-8")
    transcript = top / "session.jsonl"
    call = {"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Read",
                                                          "input": {"file_path": str(top / "src" / "a.py")}}]}}
    transcript.write_text(json.dumps(call) + "\n", encoding="utf-8")
    ev = lambda prompt, path=str(transcript): {"hook_event_name": "PreToolUse", "tool_name": "Task", "cwd": str(top),
                                               "transcript_path": path, "tool_input": {"prompt": prompt}}
    bad = []
    said = reply(ev("Check src/a.py for the bug."))
    text = said["hookSpecificOutput"]["updatedInput"]["prompt"] if said else ""
    bad += ["an already-read file was not named"] * (NOTE not in text or "src/a.py" not in text)
    bad += ["a file not read was named"] * ("src/b.py" in text)
    bad += ["spoke about a file not read"] * (reply(ev("Check src/b.py.")) is not None)
    bad += ["spoke with no transcript"] * (reply(ev("Check src/a.py.", str(top / "missing.jsonl"))) is not None)
    return kit.report("ROUTE READONCE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
