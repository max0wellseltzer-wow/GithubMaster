"""Skill usage from Claude Code transcripts: which skills were called, how often, when last, in how many sessions.

Walks ~/.claude/projects/**/*.jsonl (subagent files count as their parent session) and keeps a per-file cache in
<state>/cache/usage_cache.json: {size, off, counts, last, set}. A file that shrank is rescanned from 0; otherwise only
the bytes after `off` up to the last newline are read. Records for deleted files are kept.
Counts assistant tool_use items named Skill (input.skill, last segment after ':') and user <command-name>/x</command-name>.
Only skill names and times are stored, never any transcript text. build.py whitelists real skill names.

python -B usage.py            update the cache, print one summary line
$env:ATLAS_PROJECTS overrides the transcripts folder (tests).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

CMD = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
STATE = Path(os.environ.get("ATLAS_STATE") or Path.home() / ".claude" / "skill-atlas-state")


def projects_root() -> Path:
    return Path(os.environ.get("ATLAS_PROJECTS") or Path.home() / ".claude" / "projects")


def cache_path() -> Path:
    return Path(os.environ.get("ATLAS_STATE") or STATE) / "cache" / "usage_cache.json"


def session_of(p: Path, root: Path) -> str:
    """<project>/<session>.jsonl and <project>/<session>/subagents/x.jsonl both give <session>."""
    rel = p.relative_to(root).parts
    return rel[1] if len(rel) > 2 else p.stem


def _short(name: str) -> str:
    return name.rsplit(":", 1)[-1].strip().lstrip("/")


def hits_in_line(raw: bytes) -> list:
    """[(skill, timestamp)] in one transcript line."""
    if b'"Skill"' not in raw and b"<command-name>" not in raw:
        return []
    try:
        rec = json.loads(raw)
    except ValueError:
        return []
    if not isinstance(rec, dict):
        return []
    ts = str(rec.get("timestamp") or "")[:19]
    msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
    out = []
    content = msg.get("content")
    if rec.get("type") == "assistant" and isinstance(content, list):
        for it in content:
            if isinstance(it, dict) and it.get("type") == "tool_use" and it.get("name") == "Skill":
                s = (it.get("input") or {}).get("skill")
                if isinstance(s, str) and s:
                    out.append((_short(s), ts))
    elif rec.get("type") == "user":
        texts = [content] if isinstance(content, str) else [
            it.get("text", "") for it in (content or []) if isinstance(it, dict) and it.get("type") == "text"]
        for t in texts:
            if isinstance(t, str) and "<command-name>" in t:
                out += [(_short(m), ts) for m in CMD.findall(t)]
    return out


def scan_file(p: Path, rec: dict) -> dict:
    size = p.stat().st_size
    if rec.get("size", 0) > size:
        rec = {}
    off = rec.get("off", 0)
    counts, last = dict(rec.get("counts", {})), dict(rec.get("last", {}))
    if size > off:
        with open(p, "rb") as f:            # line by line: one transcript can be bigger than the free RAM
            f.seek(off)
            for raw in f:
                if not raw.endswith(b"\n"):
                    break                   # a line still being written; read it next time
                off += len(raw)
                for s, ts in hits_in_line(raw):
                    counts[s] = counts.get(s, 0) + 1
                    if ts > last.get(s, ""):
                        last[s] = ts
    return {"size": size, "off": off, "counts": counts, "last": last, "set": sorted(counts)}


def update() -> dict:
    root = projects_root()
    cp = cache_path()
    try:
        cache = json.loads(cp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {"files": {}}
    files = cache.setdefault("files", {})
    oldest = cache.get("oldest", "")
    for p in root.rglob("*.jsonl"):
        key = p.relative_to(root).as_posix()
        try:
            r = scan_file(p, files.get(key, {}))
        except OSError:
            continue
        r["session"] = session_of(p, root)
        files[key] = r
        m = time.strftime("%Y-%m-%d", time.localtime(p.stat().st_mtime))
        if not oldest or m < oldest:
            oldest = m
    cache["oldest"] = oldest
    cache["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache, sort_keys=True), encoding="utf-8")
    tmp.replace(cp)
    return cache


def summarize(cache: dict) -> dict:
    """{skill: [count, last date, sessions]} plus co-use: {skill: {other: sessions together}}."""
    per, sess = {}, {}
    for r in cache.get("files", {}).values():
        sid = r.get("session", "")
        for s, n in r.get("counts", {}).items():
            row = per.setdefault(s, [0, "", set()])
            row[0] += n
            row[1] = max(row[1], r.get("last", {}).get(s, "")[:10])
            row[2].add(sid)
            sess.setdefault(sid, set()).add(s)
    co = {}
    for names in sess.values():
        for a in names:
            for b in names:
                if a != b:
                    co.setdefault(a, {})[b] = co.get(a, {}).get(b, 0) + 1
    return {"use": {s: [v[0], v[1], len(v[2])] for s, v in per.items()}, "co": co,
            "oldest": cache.get("oldest", ""), "at": cache.get("at", "")}


def load_summary() -> dict | None:
    try:
        return summarize(json.loads(cache_path().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    t0 = time.time()
    c = update()
    s = summarize(c)
    total = sum(v[0] for v in s["use"].values())
    print(f"usage: {len(c['files'])} transcripts since {c['oldest']}, {len(s['use'])} names, {total} calls, "
          f"{time.time() - t0:.0f} s")
