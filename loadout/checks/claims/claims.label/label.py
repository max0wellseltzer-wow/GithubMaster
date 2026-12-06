"""Tag each claim line (one with a number or a path) RAN, READ or ABSENT by a transcript's tool log.

    python label.py FILE [TRANSCRIPT]     prints 'TAG line' per claim line, then the ABSENT ones
    python label.py --selftest

RAN: the token is in a tool_result of the log. READ: the path is in a Read/Grep/Glob call's input. Else ABSENT.
Without a TRANSCRIPT every claim line is ABSENT. Reads only; refuses nothing.
"""

import json
import re
import sys
import tempfile
from pathlib import Path

TOKEN = re.compile(r"[\w./-]+\.\w{1,5}(?::\d+)?|\b\d+(?:\.\d+)?\b")
READERS = ("Read", "Grep", "Glob")


def log(lines: list) -> tuple:
    """(text of every tool result, text of every read-type call's input) in a transcript."""
    ran, read = [], []
    for line in lines:
        try:
            parts = (json.loads(line).get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        for p in parts if isinstance(parts, list) else []:
            if isinstance(p, dict) and p.get("type") == "tool_result":
                ran.append(json.dumps(p.get("content")))
            elif isinstance(p, dict) and p.get("name") in READERS:
                read.append(json.dumps(p.get("input")))
    return "\n".join(ran), "\n".join(read)


def label(text: str, ran: str, read: str) -> list:
    out = []
    for line in text.splitlines():
        toks = [t.split(":")[0] if "/" in t or "." in t else t for t in TOKEN.findall(line)]
        if not toks:
            continue
        out.append(("RAN" if any(t in ran for t in toks) else "READ" if any(t in read for t in toks) else "ABSENT", line))
    return out


def selftest() -> int:
    use = {"message": {"role": "user", "content": [{"type": "tool_result", "content": "12 passed"}]}}
    rd = {"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "/a/b/core.py"}}]}}
    ran, read = log([json.dumps(use), json.dumps(rd), "junk{"])
    got = label("12 passed\nsee core.py here\n999 users\nplain words", ran, read)
    bad = [] if got == [("RAN", "12 passed"), ("READ", "see core.py here"), ("ABSENT", "999 users")] else [f"wrong tags {got}"]
    bad += ["no log tagged something"] * any(t != "ABSENT" for t, _ in label("12 passed", "", ""))
    bad += ["plain line tagged"] * bool(label("nothing numeric", ran, read))
    for b in bad:
        print("  " + b)
    print("LABEL FAILED" if bad else "LABEL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: label.py FILE [TRANSCRIPT]")
    ran, read = log(Path(args[1]).read_text(encoding="utf-8").splitlines()) if args[1:] else ("", "")
    rows = label(Path(args[0]).read_text(encoding="utf-8"), ran, read)
    print("\n".join(f"{t} {x}" for t, x in rows))
    print("ABSENT: " + str(sum(t == "ABSENT" for t, _ in rows)))
