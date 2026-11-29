"""hook_ledger - what every hook costs in context, from the transcripts.

Reads transcript attachments hook_success, hook_additional_context, hook_system_message, hook_non_blocking_error and
hook_cancelled (each carries hookName/hookEvent), plus tool results saying "hook error ... blocked". Groups them by
event + the first words of the text (WHISPER, COMPACTION WARNING, [INFO] Routing task, ...), and prints fires,
tokens (chars/4) and blocks per group with a verdict: DROP (costs tokens, never blocks, text looks injected/boilerplate),
TRIM (over 200 tokens a fire), KEEP.

    python hook_ledger.py [--days 7] [--project SUBSTR] [--top 20]
    python hook_ledger.py --selftest
Stdlib only. Streams each transcript line by line with a substring prefilter.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
KINDS = ("hook_success", "hook_additional_context", "hook_system_message", "hook_non_blocking_error", "hook_cancelled")
BOILER = re.compile(r"^(\[INFO\] Routing|WHISPER|TOPIC SWITCH|Auto-Compact|GOLDEN RULE|\[ruflo)", re.I)


def label(text: str) -> str:
    t = re.sub(r"\s+", " ", text.strip())
    if t.startswith("{"):
        t = re.sub(r'[{}"\[\]]', "", t)[:40]
    m =re.match(r"(\[[A-Z]+\][^.:\n]{0,30}|[A-Z][A-Z _-]{3,40}(?=[:(\s])|\S+(?:\s+\S+){0,2})", t)
    return (m.group(0) if m else t[:30]).strip() or "(empty)"


def text_of(content) -> str:
    if isinstance(content, list):
        return "\n".join(str(c) for c in content)
    return "" if content is None else str(content)


def scan(files) -> dict:
    g = defaultdict(lambda: {"fires": 0, "chars": 0, "blocks": 0, "errors": 0, "kinds": set()})
    for f in files:
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"hook_' not in line and "hook error" not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                a = o.get("attachment") or {}
                if a.get("type") in KINDS:
                    txt = text_of(a.get("content") or a.get("stderr") or a.get("stdout"))
                    key = (a.get("hookEvent") or a.get("hookName") or "?") + " | " + label(txt)
                    r = g[key]
                    r["fires"] += 1
                    r["chars"] += len(txt)
                    r["kinds"].add(a["type"])
                    if a["type"] in ("hook_non_blocking_error", "hook_cancelled"):
                        r["errors"] += 1
                    continue
                c = (o.get("message") or {}).get("content")
                if isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            t = text_of(b.get("content"))
                            if b.get("is_error") and "hook error" in t and "block" in t.lower():
                                r = g["PreToolUse | (blocked a tool call)"]
                                r["fires"] += 1
                                r["blocks"] += 1
                                r["chars"] += len(t)
    return g


def verdict(key: str, r: dict) -> str:
    per = r["chars"] / 4 / max(1, r["fires"])
    if r["blocks"]:
        return "KEEP"
    if BOILER.search(key.split(" | ", 1)[-1]) and r["chars"] > 0:
        return "DROP?"
    if per > 200:
        return "TRIM"
    return "KEEP"


def files_for(days: float, project: str):
    cut = time.time() - days * 86400
    for f in PROJECTS.glob("*/*.jsonl"):
        if project and project.lower() not in str(f).lower():
            continue
        try:
            if f.stat().st_mtime >= cut:
                yield f
        except OSError:
            pass


def report(g: dict, top: int) -> list:
    rows = sorted(g.items(), key=lambda kv: -kv[1]["chars"])[:top]
    out = [f"{'tokens':>9} {'fires':>6} {'tok/fire':>8} {'blocks':>6} {'errors':>6}  verdict  hook"]
    for k, r in rows:
        out.append(f"{r['chars'] // 4:>9} {r['fires']:>6} {r['chars'] // 4 // max(1, r['fires']):>8} {r['blocks']:>6} "
                   f"{r['errors']:>6}  {verdict(k, r):<7}  {k}")
    out.append(f"total tokens from hooks: {sum(r['chars'] for r in g.values()) // 4}")
    return out


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "t.jsonl"
        recs = [{"attachment": {"type": "hook_success", "hookEvent": "UserPromptSubmit",
                                "content": "WHISPER (2.1s): candidates /a, /b " + "x" * 2000}}] * 3 + [
            {"attachment": {"type": "hook_additional_context", "hookEvent": "UserPromptSubmit",
                            "content": ["COMPACTION WARNING: context is 63,210 of 135,000"]}},
            {"attachment": {"type": "hook_cancelled", "hookEvent": "PreToolUse", "content": ""}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True,
                                                      "content": "PreToolUse:Bash hook error: blocked as destructive"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result",     # a file READ that quotes the text
                                                      "content": 'tool results saying "hook error ... blocked"'}]}},
            {"type": "user", "message": {"content": "plain"}}]
        f.write_text("\n".join(json.dumps(r) for r in recs), encoding="utf-8")
        g = scan([f])
        w = [k for k in g if "WHISPER" in k]
        ok["groups WHISPER fires together"] = len(w) == 1 and g[w[0]]["fires"] == 3
        ok["list content (additional_context) counted"] = any("COMPACTION WARNING" in k for k in g)
        ok["cancelled counts as error"] = sum(r["errors"] for r in g.values()) == 1
        ok["blocked tool call counted as a block, a read quoting it is not"] = g["PreToolUse | (blocked a tool call)"]["blocks"] == 1
        ok["boilerplate injector gets DROP?"] = verdict(w[0], g[w[0]]) == "DROP?"
        ok["a blocking guard is KEEP"] = verdict("PreToolUse | (blocked a tool call)", g["PreToolUse | (blocked a tool call)"]) == "KEEP"
        ok["report prints a total"] = report(g, 10)[-1].startswith("total tokens")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 7
    project = argv[argv.index("--project") + 1] if "--project" in argv else ""
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 20
    print("\n".join(report(scan(files_for(days, project)), top)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
