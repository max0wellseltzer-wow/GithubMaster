"""Has this exact line already been in this context? A Bloom filter of every line of tool output a session was given.

    PostToolUse hook on every tool, and SessionStart / PreCompact:  python -S -B .claude/hooks/seen_bloom.py
    python .claude/hooks/seen_bloom.py report        per session and helper: lines and bytes given, and the share seen before

Each line of a tool's output (every text in the tool's response, split into lines and stripped; a line under LINE
characters says nothing and is skipped) is looked up in the context's filter, then added. A line found counts as
seen before. A Bloom filter can say "seen" of a line it never saw (a false "seen"), never the other way; no line
and no copy of the output is kept, only bits. The first filter holds FIRST lines; when it is full a filter twice as
large is added at half the rate, so all of them together stay under RATE however long the session runs. Each
session and each helper (agent id) has its own filters, in the system temp folder; a compaction or a /clear takes
the lines out of the context, so SessionStart (compact, clear) and PreCompact empty the filters and keep the counts.
Parallel tool calls run their hooks at once: each takes the context's lock file (O_EXCL; one left over 10 s by a dead
process is broken) for its load, count and save, and saves whole beside the file and swaps it in (os.replace).
It only counts: the session's output is never changed. Standard library only.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time
from pathlib import Path

RATE = 0.005           # the false "seen" rate all filters of a context together are sized for
FIRST = 4096           # lines the first filter holds
LINE = 8               # characters a line needs to be looked up
HOME = Path(tempfile.gettempdir()) / "ghm-seen-bloom"


def texts(value) -> list:
    """Every string inside a tool's response, however the tool shaped it."""
    if isinstance(value, str):
        return [value]
    inner = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return [text for item in inner for text in texts(item)]


def lines_of(response) -> list:
    return [line for text in texts(response) for line in (part.strip() for part in text.splitlines()) if len(line) >= LINE]


def grown(filters: list) -> list:
    """The filters with room for one more line: a new one, twice the last at half its rate, when the last is full."""
    if not filters or filters[-1]["n"] >= filters[-1]["cap"]:
        at = len(filters)
        cap, rate = FIRST << at, RATE / 2 ** (at + 1)
        size = math.ceil(-cap * math.log(rate) / math.log(2) ** 2)
        filters.append({"cap": cap, "n": 0, "k": max(1, round(size / cap * math.log(2))), "m": size, "bits": bytearray((size + 7) // 8)})
    return filters


def seen(filters: list, line: str) -> bool:
    """Look the line up, then add it. True when some filter already had every one of its bits."""
    digest = hashlib.blake2b(line.encode("utf-8", "replace"), digest_size=16).digest()
    one, two = int.from_bytes(digest[:8], "big"), int.from_bytes(digest[8:], "big") | 1
    # the hot path (every line of every tool output): bit i of a filter is (one + i * two) % m, walked by adding two,
    # and a filter is left at its first bit not set; same bits and answers as building every spot first
    for f in filters:
        m, bits, at = f["m"], f["bits"], one
        for _ in range(f["k"]):
            s = at % m
            if not bits[s >> 3] >> (s & 7) & 1:
                break
            at += two
        else:
            return True
    last = grown(filters)[-1]
    m, bits, at = last["m"], last["bits"], one
    for _ in range(last["k"]):
        s = at % m
        bits[s >> 3] |= 1 << (s & 7)
        at += two
    last["n"] += 1
    return False


def place(told: dict, home: Path) -> Path:
    return home / re.sub(r"[^A-Za-z0-9_-]", "", f"{told.get('session_id') or 'none'}-{told.get('agent_id') or 'lead'}")[:120]


def load(path: Path) -> dict:
    try:
        kept = json.loads(path.read_text(encoding="utf-8"))
        for f in kept["filters"]:
            f["bits"] = bytearray(base64.b64decode(f["bits"]))
        return kept
    except (OSError, ValueError, KeyError):
        return {"filters": [], "calls": 0, "lines": 0, "seen": 0, "bytes": 0, "seen_bytes": 0}


def save(path: Path, kept: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = {**kept, "filters": [{**f, "bits": base64.b64encode(bytes(f["bits"])).decode()} for f in kept["filters"]]}
    whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    whole.write_text(json.dumps(out), encoding="utf-8")
    for _ in range(200):          # Windows: a replace while another hook reads the file is PermissionError; wait it out
        try:
            os.replace(whole, path)
            return
        except PermissionError:
            time.sleep(0.01)
    os.replace(whole, path)


def lock(path: Path) -> Path | None:
    """The context's lock, taken within 5 s, or None (then the call is not counted)."""
    held = path.with_name(path.name + ".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(500):
        try:
            os.close(os.open(held, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return held
        except (FileExistsError, PermissionError):     # Windows: a lock file still being deleted is PermissionError
            try:
                if time.time() - held.stat().st_mtime > 10:
                    held.unlink()
            except OSError:
                pass
            time.sleep(0.01)
    return None


def record(told: dict, home: Path = HOME) -> dict:
    """What one hook call adds to its context's count; the filters as they are after it."""
    path, event = place(told, home), told.get("hook_event_name")
    if event not in ("PreCompact", "SessionStart", "PostToolUse") or not (held := lock(path)):
        return load(path)
    try:
        return counted(told, path, event)
    finally:
        held.unlink(missing_ok=True)


def counted(told: dict, path: Path, event: str) -> dict:
    kept = load(path)
    if event == "PreCompact" or (event == "SessionStart" and told.get("source") in ("compact", "clear")):
        kept["filters"] = []
    elif event == "PostToolUse":
        kept["calls"] += 1
        for line in lines_of(told.get("tool_response")):
            size = len(line.encode("utf-8", "replace"))
            hit = seen(kept["filters"], line)
            kept["lines"], kept["seen"] = kept["lines"] + 1, kept["seen"] + hit
            kept["bytes"], kept["seen_bytes"] = kept["bytes"] + size, kept["seen_bytes"] + size * hit
    else:
        return kept
    save(path, kept)
    return kept


def report(home: Path = HOME) -> list:
    out = []
    for path in sorted((p for p in home.glob("*") if "." not in p.name), key=lambda p: p.stat().st_mtime):
        kept = load(path)
        share = lambda part, whole: f"{part / whole:.1%}" if whole else "-"  # noqa: E731
        out.append(f"{path.name}: {kept['calls']} calls, {kept['lines']:,} lines ({share(kept['seen'], kept['lines'])} seen before), "
                   f"{kept['bytes']:,} bytes ({share(kept['seen_bytes'], kept['bytes'])} seen before); filters "
                   f"{sum(len(f['bits']) for f in kept['filters']):,} bytes, sized for under {RATE:.1%} false seen")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:2] == ["report"]:
        print("\n".join(report()) or "no session counted yet")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        record(event if isinstance(event, dict) else {})
    except Exception:                                   # a count that fails must never stop a tool call
        pass
    sys.exit(0)
