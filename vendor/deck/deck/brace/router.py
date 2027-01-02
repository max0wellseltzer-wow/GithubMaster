"""deck router: the semantic router's one command. What every routing build decided, and why, measured.

    deck router                      the report: calls kept on small models, cache hits, misroutes, screens, egress
                                     catches, effort fits, gateway targets, and how long deciding took (p50/p95)
    deck router try "TEXT"           every decision the router would make for one ask, with its reasons
    deck router mode [shadow|act]    subagent routing: log only, or set the model (Max)
    deck router screen [clear [SID]] sessions armed by an injection hit; clear disarms (Max)
    deck router redact "TEXT"        the text as a cloud model would get it (secrets and personal data masked)
    deck router cache [find Q|clear] the meaning cache
    deck router local [ask Q]        the local model
    deck router serve [--port N]     the OpenAI-compatible gateway (deck/brace/gateway.py)
The builds: lace/sense.py (the reader), lace/subroute.py, lace/misroute.py, lace/screen.py, lace/egress.py,
lace/think.py, semcache.py, local.py, gateway.py.
"""
import json

from deck.base import store
from deck.lace import sense


def _pct(a: int, b: int) -> str:
    return f"{a / b:.0%}" if b else "-"


def report(rows: list | None = None) -> dict:
    rs = sense.rows() if rows is None else rows
    by: dict = {}
    for r in rs:
        b = by.setdefault(r.get("build", "?"), {})
        b[r.get("decision", "?")] = b.get(r.get("decision", "?"), 0) + 1
    ms = sorted(float(r.get("ms") or 0) for r in rs)
    q = (lambda p: round(ms[min(len(ms) - 1, int(p * len(ms)))], 3)) if ms else (lambda p: 0.0)
    sub = [r for r in rs if r.get("build") == "subroute" and r.get("decision") != "kept"]
    small = sum(1 for r in sub if r.get("decision") in ("haiku", "sonnet"))
    acted = sum(1 for r in sub if r.get("acted"))
    return {"rows": len(rs), "by": by, "ms_p50": q(0.5), "ms_p95": q(0.95), "subroute_calls": len(sub),
            "subroute_small": small, "subroute_acted": acted}


def report_lines(rows: list | None = None) -> list:
    rp = report(rows)
    by = rp["by"]
    if not rp["rows"]:
        return ["no routing decisions yet. `deck router try \"TEXT\"` shows what the router would do with one ask."]
    from deck.lace import subroute
    out = [f"{rp['rows']} routing decisions; deciding took {rp['ms_p50']} ms (p50), {rp['ms_p95']} ms (p95)"]
    if rp["subroute_calls"]:
        out.append(f"subagents   {rp['subroute_calls']} calls; {rp['subroute_small']} "
                   f"({_pct(rp['subroute_small'], rp['subroute_calls'])}) fit a smaller model; "
                   f"{rp['subroute_acted']} routed (mode {subroute.mode()})")
    m = by.get("misroute", {})
    if m:
        n = m.get("misroute", 0) + m.get("held", 0)
        floors = {t: subroute.floor_for(t) for t in ("routine", "standard")}
        out.append(f"misroutes   {m.get('misroute', 0)} of {n} routed calls came back failed ({_pct(m.get('misroute', 0), n)})"
                   + "".join(f"; {t} floor now {f}" for t, f in floors.items() if f))
    c = by.get("semcache", {})
    if c:
        out.append(f"cache       {c.get('hit', 0)} hits of {c.get('hit', 0) + c.get('miss', 0)} lookups "
                   f"({_pct(c.get('hit', 0), c.get('hit', 0) + c.get('miss', 0))})")
    for name, label in (("screen", "screen     "), ("egress", "egress     "), ("think", "effort     "),
                        ("gateway", "gateway    ")):
        if by.get(name):
            out.append(label + " " + ", ".join(f"{k} {v}" for k, v in sorted(by[name].items(), key=lambda kv: -kv[1])))
    gw = [r for r in (sense.rows() if rows is None else rows) if r.get("build") == "gateway"]
    if gw:
        free = sum(1 for r in gw if r.get("decision") in ("local", "cache", "refuse"))
        out.append(f"            {free} of {len(gw)} gateway requests ({_pct(free, len(gw))}) cost nothing "
                   f"(local, cache or refused); ${sum(float(r.get('cost') or 0) for r in gw):.4f} spent")
    return out


def explain(text: str) -> dict:
    """Every decision for one ask, without acting or logging."""
    from deck.brace import local, semcache
    from deck.lace import egress, screen, subroute, think
    d = sense.difficulty(text)
    sc, share = sense.script(text)
    s = screen.score(text)
    near = [(sc_, r) for scope in sorted({r.get("scope", "") for r in semcache.rows()}) for sc_, r in semcache.near(text, scope, 1)]
    best = max(near, key=lambda x: x[0]) if near else None
    return {"difficulty": d, "script": [sc, share], "subagent": subroute.decide(text),
            "effort": think.effort_for(text), "screen": s, "secrets": egress.secrets(text, refs=False),
            "pii": egress.pii(text), "cache": {"score": best[0], "q": best[1]["q"][:80]} if best else None,
            "local": not local.usable()}


def explain_lines(text: str) -> list:
    from deck.lace import screen
    e = explain(text)
    d, sub = e["difficulty"], e["subagent"]
    out = [f"difficulty  {d['tier']} ({', '.join(d['why'])})",
           f"language    {e['script'][0]}" + (f" ({e['script'][1]:.0%} of letters)" if e["script"][0] != "latin" else ""),
           f"subagent    {sub['model'] if sub['model'] != 'opus' else 'the session model'} ({sub['why']})",
           f"effort      {e['effort']}",
           f"screen      score {e['screen']['score']:g}" + (
               " -> refused/armed" if e["screen"]["score"] >= screen.ARM else " -> warned" if e["screen"]["score"] >= screen.WARN
               else "") + "".join(f"; {k} line {ln} {t!r}" for k, ln, t in e["screen"]["hits"][:3]),
           "egress      " + (", ".join(f"{k} {v}" for k, v in e["secrets"] + e["pii"]) or "nothing private"),
           "cache       " + (f"nearest {e['cache']['score']:.2f}: {e['cache']['q']!r}" if e["cache"] else "nothing near"),
           "local model " + ("configured" if e["local"] else "none (deck router local)")]
    return out


def _max_only() -> str:
    from deck.run import runner
    return "The user's switch only" if runner.is_agent() else ""


def mcp_args(text: str) -> list:
    """The words of an MCP call; serve runs until stopped, so a tool call never starts it."""
    w = text.split()
    return w + ["--mcp"] if w[:1] == ["serve"] else w


def main(a: list, as_json: bool = False) -> int:
    from deck.base.args import flag
    sub = a[0] if a else ""
    rest = a[1:]
    if sub == "try":
        text = " ".join(rest)
        if not text:
            print('deck router try "TEXT"')
            return 2
        if as_json:
            print(json.dumps(explain(text), ensure_ascii=False))
        else:
            print("\n".join(explain_lines(text)))
        return 0
    if sub == "mode":
        from deck.lace import subroute
        if rest:
            if rest[0] not in ("shadow", "act"):
                print("deck router mode shadow|act")
                return 2
            why = _max_only()
            if why:
                print("deck router mode: " + why)
                return 2
            cfg = store.config()
            cfg["lace_subroute"] = {**(cfg.get("lace_subroute") or {}), "mode": rest[0]}
            store.save_config(cfg)
        print(f"subagent routing: {subroute.mode()}" + (" (logs what it would route; `deck router mode act` sets "
                                                        "the model)" if subroute.mode() == "shadow" else ""))
        return 0
    if sub == "screen":
        from deck.lace import screen
        if rest and rest[0] == "clear":
            why = _max_only()
            if why:
                print("deck router screen clear: " + why)
                return 2
            print(f"disarmed {screen.clear(rest[1] if len(rest) > 1 else '')} session(s)")
            return 0
        arm = screen.armed()
        for sid, v in arm.items():
            print(f"{sid} armed by {v['where']}: " + "; ".join(f"{k} {t!r}" for k, _, t in v.get("hits", [])))
        if not arm:
            print("no session is armed")
        return 0
    if sub == "redact":
        from deck.lace import egress
        text, keys = egress.redact(" ".join(rest))
        print(text)
        if keys and not as_json:
            print(f"({len(keys)} masked: {', '.join(keys)})")
        return 0
    if sub == "cache":
        from deck.brace import semcache
        return semcache.main(rest)
    if sub == "local":
        from deck.brace import local
        return local.main(rest)
    if sub == "serve":
        from deck.brace import gateway
        if "--mcp" in rest:
            print("run `deck router serve` in a terminal: it runs until stopped")
            return 2
        return gateway.serve(int(flag(rest, "--port", gateway.PORT)))
    if sub:
        print(f"deck router: no {sub!r}. try | mode | screen | redact | cache | local | serve")
        return 2
    if as_json:
        print(json.dumps(report()))
        return 0
    print("\n".join(report_lines()))
    return 0
