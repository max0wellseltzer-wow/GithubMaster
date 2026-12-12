"""undertaker - is this session finished? Read its tail and say REOPEN, CLOSE or HARVEST.

For one transcript (by id prefix) or every transcript touched in the last --days, reads:
  - the last 3 messages Max typed
  - the last assistant reply (first 300 chars)
  - open promises in that reply ("I'll", "next I", "still to", "not yet", "TODO", "remaining")
  - tool_use calls with no tool_result (the session died mid-call)
  - whether the last word was Max's (he asked and got no answer)
Verdict:
  REOPEN   Max spoke last, a tool call is unanswered, or the last reply promises more work
  HARVEST  finished, but the last reply names outputs (commit sha, file path, PR) worth copying to the mailbox
  CLOSE    finished and nothing left to carry
Never closes or deletes anything; a transcript is deleted only after it is archived (Max's rule).

    python undertaker.py [ID_PREFIX] [--days 2] [--project SUBSTR]
    python undertaker.py --selftest
Stdlib only.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
PROMISE = re.compile(r"\b(I'll|I will|next I|still to|not yet|TODO|remaining|left to do|to be done|will now)\b", re.I)
OUTPUT = re.compile(r"\b([0-9a-f]{7,40})\b|[A-Za-z]:[\\/][^\s`'\"]+|PR #\d+|#\d{2,}")
NOT_TYPED = ("<", "This session is being continued", "Base directory for this skill", "Another Claude session")


def queued(o: dict) -> str:
    """A prompt Max typed while Claude worked: a queued_command attachment from a human, else ""."""
    a = o.get("attachment") if o.get("type") == "attachment" else None
    if not (isinstance(a, dict) and a.get("type") == "queued_command" and a.get("commandMode") == "prompt"
            and (a.get("origin") or {}).get("kind", "human") == "human" and isinstance(a.get("prompt"), str)):
        return ""
    return a["prompt"].strip()


def tail(f: Path, nbytes: int = 400_000) -> dict:
    size = f.stat().st_size
    with f.open("rb") as fh:
        fh.seek(max(0, size - nbytes))
        lines = fh.read().decode("utf-8", "replace").splitlines()[1 if size > nbytes else 0:]
    typed, reply, last_speaker, uses, results, seen_q = [], "", None, {}, set(), set()
    for line in lines:
        try:
            o = json.loads(line)
        except ValueError:
            continue
        t = o.get("type")
        if o.get("isSidechain") or o.get("isMeta"):
            continue
        c = (o.get("message") or {}).get("content")
        q = queued(o)
        if q:                                   # typed while Claude worked (2026-10-27: was skipped)
            if q not in seen_q:
                typed.append(q)
                seen_q.add(q)
            last_speaker = "max"
        elif t == "user":
            if isinstance(c, str) and not c.strip().startswith(NOT_TYPED):
                if c.strip() not in seen_q:     # a queued prompt later replayed as a user row counts once
                    typed.append(c.strip())
                last_speaker = "max"
            elif isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        results.add(b.get("tool_use_id"))
                    elif isinstance(b, dict) and b.get("type") == "text" and not str(b.get("text", "")).strip().startswith(NOT_TYPED):
                        typed.append(str(b["text"]).strip())
                        last_speaker = "max"
        elif t == "assistant" and isinstance(c, list):
            for b in c:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    reply = b["text"].strip()
                    last_speaker = "claude"
                elif b.get("type") == "tool_use":
                    uses[b.get("id")] = b.get("name")
    open_calls = [n for i, n in uses.items() if i not in results]
    return {"typed": typed[-3:], "reply": reply, "last": last_speaker, "open_calls": open_calls,
            "promises": PROMISE.findall(reply), "outputs": sorted(set(m.group(0) for m in OUTPUT.finditer(reply)))[:8]}


def verdict(t: dict) -> str:
    if t["last"] == "max" or t["open_calls"] or t["promises"]:
        return "REOPEN"
    return "HARVEST" if t["outputs"] else "CLOSE"


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        def mk(name, recs):
            p = Path(td) / name
            p.write_text("\n".join(json.dumps(r) for r in recs), encoding="utf-8")
            return tail(p)
        U = lambda s: {"type": "user", "message": {"content": s}}
        A = lambda s: {"type": "assistant", "message": {"content": [{"type": "text", "text": s}]}}
        ok["Max spoke last -> REOPEN"] = verdict(mk("a.jsonl", [A("done"), U("now do the other thing")])) == "REOPEN"
        ok["promise -> REOPEN"] = verdict(mk("b.jsonl", [U("go"), A("Built 3. Next I will build the rest.")])) == "REOPEN"
        dead = [U("go"), {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash"}]}}]
        ok["unanswered tool call -> REOPEN"] = verdict(mk("c.jsonl", dead)) == "REOPEN"
        ok["sha in final reply -> HARVEST"] = verdict(mk("d.jsonl", [U("go"), A("Pushed as d7c408c.")])) == "HARVEST"
        ok["plain finish -> CLOSE"] = verdict(mk("e.jsonl", [U("thanks"), A("You're welcome.")])) == "CLOSE"
        ok["injected text is not Max"] = verdict(mk("f.jsonl", [A("ok"), U("<system-reminder>x</system-reminder>")])) == "CLOSE"
        Q = lambda s, kind="human": {"type": "attachment", "attachment": {"type": "queued_command", "prompt": s,
                                     "commandMode": "prompt", "origin": {"kind": kind}}}
        g = mk("g.jsonl", [U("go"), A("Pushed as d7c408c."), Q("also fix the readers"), U("also fix the readers")])
        ok["queued prompt is Max, counted once -> REOPEN"] = verdict(g) == "REOPEN" and g["typed"].count("also fix the readers") == 1
        ok["queued from a non-human is not Max"] = verdict(mk("h.jsonl", [U("go"), A("Pushed as d7c408c."), Q("x", "task")])) == "HARVEST"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 2
    project = argv[argv.index("--project") + 1] if "--project" in argv else ""
    vals = {i + 1 for i, a in enumerate(argv) if a in ("--days", "--project")}
    ids = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in vals]
    files = sorted(PROJECTS.glob("*/*.jsonl"), key=lambda f: -f.stat().st_mtime)
    if ids:
        files = [f for f in files if any(f.stem.startswith(i) for i in ids)]
    else:
        files = [f for f in files if f.stat().st_mtime >= time.time() - days * 86400
                 and (not project or project.lower() in str(f).lower())]
    for f in files:
        t = tail(f)
        print(f"{verdict(t):<8} {f.stem[:8]}  {f.parent.name[:30]}  last={t['last']}")
        for m in t["typed"]:
            print(f"   max: {m[:140].replace(chr(10), ' ')}")
        if t["reply"]:
            print(f"   end: {t['reply'][:200].replace(chr(10), ' ')}")
        if t["open_calls"]:
            print(f"   unanswered tool calls: {', '.join(t['open_calls'][:5])}")
        if t["promises"]:
            print(f"   promises: {', '.join(sorted(set(p.lower() for p in t['promises'])))}")
        if t["outputs"]:
            print(f"   outputs: {', '.join(t['outputs'])}")
    print(f"({len(files)} transcripts)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
