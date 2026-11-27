"""A file read again after it changed reaches the session as its diff against the copy already in the context.

    PostToolUse hook for Read, and SessionStart / PreCompact:  python -S -B .claude/hooks/trim_diff.py
    python trim_diff.py --selftest

reads.once answers a re-read of an unchanged file with one line. A re-read of a changed file (the session's own
edits, a script's, a pull) still brings the whole file again. This hook keeps, per session and per agent, the text
each Read returned for one (file, offset, limit), keyed as reads.once keys it. When the same read returns different
text, the session is given the unified diff against the kept copy instead, its hunk line numbers the file's own
(the read's startLine added), when the diff is at most half the text. A first read, an unchanged one (reads.once's
job), an image, a notebook, a text over CAP bytes pass untouched. A compaction or a /clear takes the kept copy out
of the context, so SessionStart (compact, clear) and PreCompact forget, as reads.once does. The line always says how
to get the whole text: Read with another offset or limit. State: one folder per session in the system temp folder,
one file per read key holding its text, written whole beside it and swapped in (os.replace): Read hooks run in
parallel, and a sibling read never writes back another key's old text; nothing is written in the repo. Standard library and reads.once's read_once.py (copied beside it).
"""

import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed, None: all sits beside HERE
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('reads.once',)] if LOADOUT else [])   # installed, then in GithubMaster
import read_once  # noqa: E402

CAP = 1_000_000
HOME = Path(tempfile.gettempdir()) / "ghm-trim-diff"


def reply(told: dict, home: Path = HOME) -> dict | None:
    read_once.HOME = home                                    # reads.once's ledger and loader, on this piece's own folder
    session = str(told.get("session_id") or "")
    if told.get("hook_event_name") in ("PreCompact", "SessionStart"):
        if told.get("hook_event_name") == "PreCompact" or told.get("source") in ("compact", "clear"):
            shutil.rmtree(read_once.ledger(session), ignore_errors=True)
        return None
    out, ask = told.get("tool_response"), told.get("tool_input") or {}
    if told.get("tool_name") != "Read" or not isinstance(out, dict) or out.get("type") != "text":
        return None
    file = out.get("file")
    if not isinstance(file, dict) or not isinstance(file.get("content"), str) or len(file["content"]) > CAP:
        return None
    text = file["content"]
    key = json.dumps([str(told.get("agent_id") or ""), os.path.normcase(str(file.get("filePath") or ask.get("file_path"))),
                      ask.get("offset"), ask.get("limit")])
    path = read_once.ledger(session) / hashlib.sha1(key.encode()).hexdigest()
    before = read_once.load(path).get("text")
    path.parent.mkdir(parents=True, exist_ok=True)
    whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    whole.write_text(json.dumps({"text": text}), encoding="utf-8")
    os.replace(whole, path)
    if before is None or before == text:
        return None
    shift = int(file.get("startLine") or 1) - 1
    hunks = "".join(difflib.unified_diff(before.splitlines(True), text.splitlines(True), "before", "now", n=2))
    hunks = re.sub(r"^@@ -(\d+)(.*?) \+(\d+)", lambda m: f"@@ -{int(m[1]) + shift}{m[2]} +{int(m[3]) + shift}", hunks, flags=re.M)
    if len(hunks) > len(text) // 2:
        return None
    note = (f"[trim.diff: {Path(str(file.get('filePath'))).name} changed since you last read it in this context "
            f"({file.get('numLines', '?')} lines now). Below is the diff against that copy; the file now is that copy "
            f"with it applied. If that copy is not in your context, Read it with another offset or limit.]\n")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "file": {**file, "content": note + hunks}}}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())

    def read(content, session="s1", agent=None, offset=None, start=1):
        told = {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": "Read",
                "tool_input": {"file_path": "C:/r/a.py", **({"offset": offset} if offset else {})},
                "tool_response": {"type": "text", "file": {"filePath": "C:/r/a.py", "content": content, "numLines": 9, "startLine": start}}}
        if agent:
            told["agent_id"] = agent
        got = reply(told, home)
        return got and got["hookSpecificOutput"]["updatedToolOutput"]["file"]
    body = "".join(f"line {i}\n" for i in range(1, 201))
    changed = body.replace("line 150\n", "line 150 edited\n")
    bad += ["a first read was changed"] * (read(body) is not None)
    bad += ["an unchanged read was changed (reads.once's job)"] * (read(body) is not None)
    got = read(changed) or {}
    shown = got.get("content", "")
    bad += ["a changed re-read was not given as its diff"] * ("+line 150 edited" not in shown or "-line 150\n" not in shown)
    bad += ["the hunk does not carry the file's line numbers"] * ("@@ -148,5 +148,5 @@" not in shown)
    bad += ["the way to get the whole text is not said"] * ("another offset or limit" not in shown)
    bad += ["the file's other fields were lost"] * (got.get("numLines") != 9 or got.get("filePath") != "C:/r/a.py")
    sliced = read(body[:900], offset=101, start=101) or read(body[:900].replace("line 5\n", "line 5 x\n"), offset=101, start=101) or {}
    bad += ["a read with an offset did not shift its hunk to the file's lines"] * ("@@ -103," not in sliced.get("content", ""))
    bad += ["a subagent was given the parent's copy"] * (read(body, agent="sub1") is not None)
    bad += ["another session was given this one's copy"] * (read(body, session="s2") is not None)
    third = (read(changed.replace("line 60\n", "line 60 again\n")) or {}).get("content", "")
    bad += ["a third read was not diffed against the second"] * ("-line 150" in third or "+line 60 again" not in third)
    halved = "".join(f"line {i}{' x' * (i % 2)}\n" for i in range(1, 201))     # a diff of about 1.5 times the text
    bad += ["a rewrite was given as a diff bigger than half the text"] * (read(halved) is not None or read(body.upper()) is not None)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the copy was still assumed"] * (read(changed) is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (read(body) is not None)
    for item in bad:
        print("  " + item)
    print("TRIM DIFF FAILED" if bad else f"TRIM DIFF OK ({len(changed.encode())} bytes -> {len(shown.encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
