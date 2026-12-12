"""lean_extract.py: one streaming pass over the last 14 days of transcripts, written as a compact jsonl that goals 50-83 (this batch) read.
Skips project folders with 'Temp' in the name (goal 50 counts those separately). Dedupes usage on requestId, rows on uuid.
usage: python lean_extract.py [out.jsonl]   default out: OUT below (session scratchpad)"""
import json, pathlib, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CUT = "2026-10-18"   # 14 days before 2026-11-01
DEFAULT = "C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/da4dfb85-1d26-4ad1-b38c-acb32c75f959/scratchpad/extract14.jsonl"
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
ROOT = pathlib.Path.home() / ".claude/projects"


def tool_in(name, inp):
    inp = inp or {}
    if name == "Write": return {"p": inp.get("file_path"), "clen": len(inp.get("content") or "")}
    if name == "Edit": return {"p": inp.get("file_path"), "clen": len(inp.get("new_string") or "")}
    if name == "Read": return {"p": inp.get("file_path")}
    if name == "Grep": return {"pat": str(inp.get("pattern"))[:200], "p": inp.get("path"), "g": inp.get("glob")}
    if name in ("Bash", "PowerShell"): return {"cmd": str(inp.get("command"))[:1500]}
    return {"j": json.dumps(inp)[:300]}


def files():
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or "Temp" in d.name: continue
        for f in d.glob("*.jsonl"):
            yield d.name, f, True, f.stem
        for f in d.glob("*/subagents/*.jsonl"):
            yield d.name, f, False, f.parent.parent.name


if __name__ == "__main__":
    floor = time.mktime(time.strptime(CUT, "%Y-%m-%d"))
    seen_u, seen_rid, n = set(), set(), 0
    with OUT.open("w", encoding="utf-8") as w:
        for proj, f, main, sid in files():
            if f.stat().st_mtime < floor: continue
            for line in f.open(encoding="utf-8", errors="replace"):
                if len(line) > 3_000_000 or ('"type":"assistant"' not in line and '"type":"user"' not in line): continue
                try: e = json.loads(line)
                except ValueError: continue
                t = e.get("type")
                if t not in ("assistant", "user") or e.get("timestamp", "0") < CUT: continue
                u = e.get("uuid")
                if u in seen_u: continue
                seen_u.add(u)
                m = e.get("message") or {}; c = m.get("content")
                if t == "assistant":
                    rid = e.get("requestId") or m.get("id")
                    us = None
                    if rid not in seen_rid:
                        seen_rid.add(rid); raw = m.get("usage") or {}
                        cc = raw.get("cache_creation") or {}
                        w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
                        us = {"in": raw.get("input_tokens", 0) or 0, "w1": w1, "w5": max((raw.get("cache_creation_input_tokens", 0) or 0) - w1, 0),
                              "r": raw.get("cache_read_input_tokens", 0) or 0, "o": raw.get("output_tokens", 0) or 0}
                    txt, tools = [], []
                    for b in c if isinstance(c, list) else []:
                        if b.get("type") == "text": txt.append(b.get("text", ""))
                        elif b.get("type") == "tool_use": tools.append([b.get("name"), tool_in(b.get("name"), b.get("input"))])
                    rec = {"k": "a", "pj": proj, "main": main, "sid": sid, "rid": rid, "ts": e["timestamp"], "model": m.get("model"), "u": us,
                           "text": "\n".join(txt)[:30000], "tools": tools, "stop": m.get("stop_reason")}
                else:
                    if isinstance(c, list):
                        if any(b.get("type") == "tool_result" for b in c): continue
                        txt = "\n".join(b.get("text", "") for b in c if b.get("type") == "text")
                    else: txt = c if isinstance(c, str) else ""
                    rec = {"k": "u", "pj": proj, "main": main, "sid": sid, "ts": e["timestamp"], "text": txt[:20000], "meta": bool(e.get("isMeta"))}
                w.write(json.dumps(rec) + "\n"); n += 1
    print("rows", n, "requests", len(seen_rid))
