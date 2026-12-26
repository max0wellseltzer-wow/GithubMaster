"""A line no one reads (minified code, base64, a hex dump, one-line JSON) reaches the session as a tag and a path.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_blob.py
    python trim_blob.py --selftest

A `grep` that hits a minified bundle, a `git diff` of a lockfile, a `cat` of a data URI: one line of LONG characters
or more (WORDS for JSON and plain text, which a session may well have asked for: a 3 KB answer costs less than the
turn that fetches it) costs as many tokens as a page, says nothing a session can use, and is written to the prompt cache and read
back on every later turn. This hook replaces each such line, and each run of RUN or more base64 or hex characters
inside a shorter line, with a tag: `<blob 8f3a2c1d: 48,213 bytes, minified>`; before the tag of a JSON or text line stand its first HEAD
characters. The whole output is saved first, so
nothing is lost: the tag line at the top says where (scratch/blob/<sha>.txt in the workspace), and grep or Read with
offset and limit get any part of it back. Every other line is kept in place, so a session still sees where in the
output the blob was. Nothing changes when the tags save under MIN bytes, for an image or an interrupted command, or
when the command ends with ` # all`. nearest: trim.pointer (a long output cut to head and tail); delta: here the
cut is inside the lines, and the short lines around a blob are kept whole. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

LONG = 2000                                                # characters: a line this long is a blob
WORDS = 10_000                                             # the same for JSON and for text that is no code
HEAD = 300                                                 # characters of such a line shown before its tag
RUN = 400                                                  # characters of base64 or hex in one run: a blob
MIN = 2000                                                 # bytes the tags must save, or nothing changes
ENCODED = re.compile(r"[A-Za-z0-9+/=_-]{%d,}" % RUN)


def kind(text: str) -> str:
    if re.fullmatch(r"[0-9a-fA-F\s]+", text[:2000]):
        return "hex"
    if re.fullmatch(r"[A-Za-z0-9+/=_-]+", text[:2000]):
        return "base64"
    if text.lstrip()[:1] in ("[", "{") and re.match(r"\s*(\[|\{\s*[\"}])", text):
        return "JSON"
    some = text[:20_000]                                   # code packed on one line is dense with its signs; prose is not
    return "minified" if sum(some.count(c) for c in ";{}()=,") >= 0.06 * len(some) else "text"


def tag(text: str) -> str:
    return f"<blob {hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()[:8]}: {len(text.encode('utf-8', 'replace')):,} bytes, {kind(text)}>"


def cut(text: str) -> str:
    out = []
    for line in text.split("\n"):
        if len(line) >= LONG:
            lead = re.match(r"[^\s:\"'{}\[\]()]+:\d+:|[^\s:\"'{}\[\]()]*[./][^\s:\"'{}\[\]()]*:", line[:200])   # a grep hit keeps its file and line number
            head = lead.group(0) if lead else ""
            rest = line[len(head):]
            if kind(rest) in ("JSON", "text"):
                out.append(line if len(rest) < WORDS else head + rest[:HEAD] + " ... " + tag(rest))
            else:
                out.append(head + tag(rest))
        else:
            out.append(ENCODED.sub(lambda m: tag(m.group(0)), line))
    return "\n".join(out)


def reply(told: dict, root: Path | None = None) -> dict | None:
    out, command = told.get("tool_response"), str((told.get("tool_input") or {}).get("command") or "")
    if (told.get("hook_event_name") != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell")
            or not isinstance(out, dict) or not isinstance(out.get("stdout"), str) or out.get("isImage")
            or out.get("interrupted") or command.rstrip().endswith("# all")):
        return None
    text = out["stdout"]
    short = cut(text)
    saved = len(text.encode("utf-8", "replace")) - len(short.encode("utf-8", "replace"))
    if saved < MIN:
        return None
    root = Path(root or told.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    path = root / "scratch" / "blob" / (hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16] + ".txt")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", errors="replace")
    head = (f"[trim.blob: {saved:,} bytes of lines no one reads are tags here; the whole output is in "
            f"{path.as_posix()}. grep it, or Read it with offset and limit; do not print it whole.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": head + "\n" + short}}}


def selftest() -> int:
    import tempfile
    bad, root = [], Path(tempfile.mkdtemp())
    def run(stdout, command="grep -rn init .", **more):
        return reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": command},
                      "tool_response": {"stdout": stdout, **more}}, root)
    bundle = "dist/app.min.js:1:" + "function(a){return a+1};" * 300
    text = "src/a.py:3:def init():\n" + bundle + "\nsrc/b.py:9:    init()\n"
    done = run(text)
    shown = done and done["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["a minified line passed whole"] * (not shown)
    bad += ["a short line around the blob was lost"] * (bool(shown) and ("src/a.py:3:def init():" not in shown or "src/b.py:9:" not in shown))
    bad += ["the blob's file and line were lost"] * (bool(shown) and "dist/app.min.js:1:<blob" not in shown)
    saved = sorted((root / "scratch" / "blob").glob("*.txt"))
    bad += ["the whole output was not saved"] * (not saved or saved[0].read_text(encoding="utf-8") != text)
    data = "".join(f"img {n}: data:image/png;base64," + "QUJD" * 300 + " end\n" for n in range(3))
    b64 = run(data)
    bad += ["a base64 run passed whole"] * (not b64 or "base64>" not in b64["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
                                            or " end" not in b64["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["' # all' did not pass whole"] * (run(text, "cat x # all") is not None)
    bad += ["an ordinary output was changed"] * (run("".join(f"line {n}\n" for n in range(500))) is not None)
    bad += ["an interrupted command was changed"] * (run(text, interrupted=True) is not None)
    answer = json.dumps({"scripts": {f"step{n}": f"node tools/build-{n}.js --all" for n in range(60)}})
    bad += ["a one-line JSON answer of 3 KB was hidden"] * (not 2000 < len(answer) < 4000 or run(answer) is not None)
    bad += ["a long line of plain words was hidden"] * (run("the plumber comes at nine and leaves at ten " * 80) is not None)
    big = run("[" + ", ".join(json.dumps({"id": n, "name": f"user {n}"}) for n in range(900)) + "]")
    text = big["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if big else ""
    bad += ["a big one-line JSON does not show its start"] * ('[{"id": 0, "name": "user 0"}, {"id": 1' not in text or "JSON>" not in text or len(text) > 700)
    bad += ["the start of a JSON line was taken for a grep hit"] * ('\n[{"id":<blob' in text or '\n[{"id": <blob' in text)
    bad += ["plain words were called minified"] * (kind("the plumber comes at nine and leaves at ten " * 80) != "text" or kind("function(a){return a+1};" * 90) != "minified")
    bad += ["a hit in one-line code without a line number was not cut"] * (run("function(a){return a+1};" * 300) is None)
    for item in bad:
        print("  " + item)
    print("TRIM BLOB FAILED" if bad else "TRIM BLOB OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
