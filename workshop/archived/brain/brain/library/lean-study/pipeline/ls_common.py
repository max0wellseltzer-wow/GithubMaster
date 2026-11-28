"""Shared streaming scan for goals 25,26,68,75,80. Dedupes on requestId. Caches a compact pickle."""
import json, os, pickle, time
from pathlib import Path
from datetime import datetime

ROOT = Path.home() / ".claude" / "projects"
PRICE = {"claude-opus-5-5": (4, 5, 8, .2, 20), "claude-fable-5-1": (10, 12.5, 20, .25, 50),
         "claude-sonnet-5-5": (2, 2.5, 4, .1, 10), "claude-haiku-5-5": (1, 1.25, 2, .1, 5)}
NOW = datetime.fromisoformat("2026-11-01T12:00:00+00:00").timestamp()
SINCE = NOW - 14 * 86400
CACHE = Path(os.environ.get("LS_CACHE", "C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/da4dfb85-1d26-4ad1-b38c-acb32c75f959/scratchpad/ls_cache.pkl"))
TS = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def cost(model, i, w5, w1, r, o):
    p = PRICE.get(model, PRICE["claude-opus-5-5"])
    return (i * p[0] + w5 * p[1] + w1 * p[2] + r * p[3] + o * p[4]) / 1e6


def files():
    out = []
    for d in ROOT.iterdir():
        if "Temp" in d.name or not d.is_dir():
            continue
        for f in list(d.glob("*.jsonl")) + list(d.glob("*/subagents/*.jsonl")):
            if f.stat().st_mtime >= SINCE:
                out.append((d.name, f))
    return out


def scan(proj, f):
    sub = f.parent.name == "subagents"
    meta = {}
    if sub:
        try:
            meta = json.loads(f.with_suffix(".meta.json").read_text(encoding="utf-8"))
        except Exception:
            pass
    ev, seen = [], {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            kind, msg = row.get("type"), row.get("message") or {}
            ts = row.get("timestamp")
            if not ts:
                continue
            c = msg.get("content")
            if kind == "assistant":
                u = msg.get("usage")
                if not isinstance(u, dict):
                    continue
                rid = row.get("requestId") or msg.get("id")
                if rid in seen:
                    q = seen[rid]
                else:
                    cc = u.get("cache_creation") or {}
                    w = u.get("cache_creation_input_tokens", 0) or 0
                    w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
                    q = dict(k="req", ts=TS(ts), model=msg.get("model", "?"), i=u.get("input_tokens", 0) or 0,
                             w5=max(w - w1, 0), w1=w1, r=u.get("cache_read_input_tokens", 0) or 0,
                             o=0, stop=None, tools=[], text="")
                    q["cost"] = None
                    seen[rid] = q
                    ev.append(q)
                q["o"] = max(q["o"], u.get("output_tokens", 0) or 0)
                q["stop"] = q["stop"] or msg.get("stop_reason")
                for b in c if isinstance(c, list) else []:
                    if b.get("type") == "text" and len(q["text"]) < 6000:
                        q["text"] += b.get("text") or ""
                    elif b.get("type") == "tool_use":
                        inp = b.get("input") or {}
                        nm = b.get("name", "?")
                        brief = (inp.get("command") or "")[:3000] if nm == "Bash" else str(inp.get("file_path") or inp.get("pattern") or inp.get("description") or "")[:200]
                        q["tools"].append((b.get("id"), nm, brief))
            elif kind == "user":
                if isinstance(c, str):
                    c = [{"type": "text", "text": c}]
                origin = row.get("origin") or {}
                for b in c if isinstance(c, list) else []:
                    if b.get("type") == "tool_result":
                        body = b.get("content")
                        if not isinstance(body, str):
                            body = " ".join(x.get("text", "") for x in body if isinstance(x, dict)) if isinstance(body, list) else str(body)
                        ev.append(dict(k="res", ts=TS(ts), id=b.get("tool_use_id"), err=bool(b.get("is_error")), text=body[:600]))
                    elif b.get("type") == "text":
                        t = b.get("text") or ""
                        typed = (not sub) and (not row.get("isMeta")) and origin.get("kind", "human") == "human" and not t.lstrip().startswith("<")
                        ev.append(dict(k="user", ts=TS(ts), typed=typed, text=t[:600]))
    return dict(proj=proj, path=str(f), sub=sub, meta=meta, ev=ev)


def load():
    if CACHE.exists():
        return pickle.load(CACHE.open("rb"))
    out = []
    for proj, f in files():
        s = scan(proj, f)
        for e in s["ev"]:
            if e["k"] == "req":
                e["cost"] = cost(e["model"], e["i"], e["w5"], e["w1"], e["r"], e["o"])
        s["ev"] = [e for e in s["ev"] if e["k"] != "req" or e["ts"] >= SINCE] if False else s["ev"]
        out.append(s)
    pickle.dump(out, CACHE.open("wb"))
    return out


def reqs(s):
    return [e for e in s["ev"] if e["k"] == "req" and e["ts"] >= SINCE]
