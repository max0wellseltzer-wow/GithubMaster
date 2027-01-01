"""frames: a Python traceback comes with the source around each of its frames in this repo; no Read turn needed.
What it removes: the Read (often two or three) a session makes after a failing run to see the lines a traceback
names. After a Bash call whose output holds a Python traceback, the last FRAMES frames that point at files inside the
session's repo (not site-packages, not the standard library) get AROUND lines either side, the failing line marked,
added as context. At most CAP bytes. Pytest's "path.py:12: in name" lines count as frames too.
Source: CPU branch prediction (the read that always follows is done ahead); idea 4 of the offload doc.
"""
import os
import re

from . import common

NAME = "frames"
ABOUT = "a Python traceback comes with the source around each frame in this repo (no Read turn)"
FRAMES, AROUND, CAP = 3, 8, 1500
PY = re.compile(r'File "([^"]+)", line (\d+)')
PYTEST = re.compile(r"^([\w./\\-]+\.py):(\d+): (?:in [\w<>.]+|[\w.]*(?:Error|Exception|Exit|Interrupt|Failed)\b)",
                    re.M)  # pytest's frame lines only: `grep -n` output (path.py:12:    code) is not a traceback


def frames(text: str, cwd: str) -> list:
    top = common.root(cwd) or cwd
    if not top or ("Traceback (most recent call last)" not in text and not PYTEST.search(text)):
        return []
    hits = [(m.group(1), int(m.group(2))) for m in PY.finditer(text)] + \
           [(m.group(1), int(m.group(2))) for m in PYTEST.finditer(text)]
    out, seen = [], set()
    for f, n in reversed(hits):
        p = os.path.normpath(os.path.join(cwd or top, f))
        if not p.startswith(os.path.normpath(top) + os.sep) or "site-packages" in p or (p, n) in seen:
            continue
        if not os.path.isfile(p):
            continue
        seen.add((p, n))
        out.append((p, n))
        if len(out) >= FRAMES:
            break
    return out[::-1]


def snippet(p: str, n: int, top: str) -> str:
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return ""
    a, b = max(n - AROUND, 1), min(n + AROUND, len(lines))
    body = "\n".join(f"{'>' if i == n else ' '}{i:5} {lines[i - 1]}" for i in range(a, b + 1))
    return f"{os.path.relpath(p, top)}:{n}\n{body}"


def post_tool(ev):
    if ev.tool not in ("Bash", "PowerShell"):
        return None
    return _join(ev)


def post_fail(ev):
    return _join(ev) if ev.tool in ("Bash", "PowerShell") else None


def _join(ev):
    fr = frames(ev.text_out()[-20000:], ev.cwd)
    if not fr:
        return None
    top = common.root(ev.cwd) or ev.cwd
    parts, used = [], 0
    for p, n in fr:
        s = snippet(p, n, top)
        if used + len(s) > CAP:
            s = s[:max(CAP - used, 0)]
        if s:
            parts.append(s)
            used += len(s)
        if used >= CAP:
            break
    if not parts:
        return None
    return {"context": "DECK frames (source at the traceback's frames in this repo; no need to Read them):\n"
                       + "\n\n".join(parts)}


def cli(args: list) -> int:
    print("frames: acts on tracebacks in Bash output; nothing to configure")
    return 0
