"""deny_advisor - which junk folders do Read/Grep/Glob keep reading, and which deny lines would stop it.

Scans Read/Grep/Glob tool calls in the transcripts, takes the path each one touched and the size of its result, and
groups by folder. Folders matching a junk pattern (.venv, venv, node_modules, __pycache__, site-packages, dist,
build, .cache, cache, .git/objects) that no settings file already denies are listed with hits and tokens, plus the
deny line to add and the settings-probe command that proves it works.

    python deny_advisor.py [--days 14] [--project SUBSTR] [--settings FILE ...]
    python deny_advisor.py --selftest
Stdlib only. Reports; never edits settings.
"""
from __future__ import annotations

import fnmatch
import json
import re
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

HOME = Path.home()
PROJECTS = HOME / ".claude" / "projects"
JUNK = re.compile(r"(^|/)(\.venv|venv|node_modules|__pycache__|site-packages|dist|build|\.cache|cache|\.git/objects)(/|$)", re.I)
DEFAULT_SETTINGS = [HOME / ".claude" / "settings.json", HOME / ".claude" / "settings.local.json",
                    Path("C:/Autotrade/.claude/settings.json"), Path("C:/Autotrade/.claude/settings.local.json")]


def norm(p: str) -> str:
    p = p.replace("\\", "/")
    m = re.match(r"^([A-Za-z]):/", p)
    if m:
        p = "/" + m.group(1).lower() + p[2:]
    return p


def junk_root(p: str) -> str:
    """The path up to and including the junk folder, or ''."""
    m = JUNK.search(p)
    return p[:m.end(2)] if m else ""


def denies(files) -> list:
    out = []
    for f in files:
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in (d.get("permissions") or {}).get("deny") or []:
            m = re.match(r"(Read|Grep|Glob|Edit)\((.*)\)$", r)
            if m:
                g = m.group(2)
                out.append(norm(g[1:] if g.startswith("//") else g))
    return out


def covered(root: str, deny: list) -> bool:
    return any(fnmatch.fnmatch(root + "/x", g) or fnmatch.fnmatch(root, g.rstrip("/*")) for g in deny)


def scan(files) -> dict:
    hits = defaultdict(lambda: {"calls": 0, "chars": 0})
    for f in files:
        pending = {}
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"tool_use"' not in line and '"tool_result"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                c = (o.get("message") or {}).get("content")
                if not isinstance(c, list):
                    continue
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "tool_use" and b.get("name") in ("Read", "Grep", "Glob"):
                        i = b.get("input") or {}
                        p = norm(str(i.get("file_path") or i.get("path") or ""))
                        if i.get("pattern") and b.get("name") == "Glob":
                            p = p.rstrip("/") + "/" + norm(str(i["pattern"]))
                        root = junk_root(p)
                        if root:
                            pending[b.get("id")] = root
                    elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                        root = pending.pop(b["tool_use_id"])
                        r = b.get("content")
                        hits[root]["calls"] += 1
                        hits[root]["chars"] += len(json.dumps(r)) if not isinstance(r, str) else len(r)
    return hits


def advise(hits: dict, deny: list) -> list:
    out = []
    for root, r in sorted(hits.items(), key=lambda kv: -kv[1]["chars"]):
        state = "DENIED" if covered(root, deny) else "OPEN"
        line = f"{state:<7} {r['calls']:>5} calls {r['chars'] // 4:>9} tok  {root}"
        if state == "OPEN":
            line += f"\n        add:   \"Read(/{root}/**)\"   then prove: settings-probe ... --target {root}/x"
        out.append(line)
    return out


def _selftest() -> bool:
    ok = {}
    ok["norm drive path"] = norm("C:\\Autotrade\\x") == "/c/Autotrade/x"
    ok["junk root stops at the junk folder"] = junk_root("/c/a/.venv/Lib/site-packages/x.py") == "/c/a/.venv"
    ok["clean path has no root"] = junk_root("/c/a/src/x.py") == ""
    with tempfile.TemporaryDirectory() as td:
        s = Path(td) / "settings.json"
        s.write_text(json.dumps({"permissions": {"deny": ["Read(//c/Autotrade/quality-kit/.venv/**)"]}}), encoding="utf-8")
        dn = denies([s])
        ok["reads existing deny (// form)"] = dn == ["/c/Autotrade/quality-kit/.venv/**"]
        ok["denied folder is covered"] = covered("/c/Autotrade/quality-kit/.venv", dn)
        ok["other folder is open"] = not covered("/c/Autotrade/node_modules", dn)
        t = Path(td) / "t.jsonl"
        recs = [{"message": {"content": [{"type": "tool_use", "id": "1", "name": "Read",
                                          "input": {"file_path": "C:\\Autotrade\\node_modules\\a\\b.js"}}]}},
                {"message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "x" * 400}]}},
                {"message": {"content": [{"type": "tool_use", "id": "2", "name": "Read", "input": {"file_path": "C:/a/ok.py"}}]}},
                {"message": {"content": [{"type": "tool_result", "tool_use_id": "2", "content": "y" * 4000}]}}]
        t.write_text("\n".join(json.dumps(r) for r in recs), encoding="utf-8")
        h = scan([t])
        ok["counts junk read with its result size"] = dict(h) == {"/c/Autotrade/node_modules": {"calls": 1, "chars": 400}}
        a = advise(h, dn)
        ok["advice gives a deny line"] = a and a[0].startswith("OPEN") and "Read(//c/Autotrade/node_modules/**)" in a[0]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 14
    project = argv[argv.index("--project") + 1] if "--project" in argv else ""
    sets = argv[argv.index("--settings") + 1:] if "--settings" in argv else DEFAULT_SETTINGS
    cut = time.time() - days * 86400
    files = [f for f in PROJECTS.glob("*/*.jsonl") if (not project or project.lower() in str(f).lower())
             and f.stat().st_mtime >= cut]
    out = advise(scan(files), denies(sets))
    print("\n".join(out) if out else "no Read/Grep/Glob into junk folders")
    print(f"({len(files)} transcripts, {days:g} days)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
