"""deck route: which scheduling algorithm the live state picks, why, and its waits

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_route.py', 'tests/test_route_controls.py')


def route_admin(sub: str, a: list) -> str:
    """Max's routing controls (also the Deck window's buttons): pin/unpin KIND DIAL [VALUE], switch NAME VALUE,
    revive KIND DIAL ROUTER, thumbs TS up|down, label KEY KIND yes|no, import PATH (GithubMaster bench usage.txt)."""
    from deck.sessions import dials, ledger, meta, replies
    s = meta.state()
    if sub in ("pin", "unpin"):
        kind, dial = a[0], a[1]
        if dial not in dials.D:
            return f"no dial {dial}; dials: {', '.join(dials.ORDER)}"
        if sub == "unpin":
            s["pins"].pop(f"{kind}|{dial}", None)
            meta.save(s)
            return f"{kind} {dial}: learning again"
        opts = dials.options(dial)
        v = next((o for o in opts if str(o) == a[2]), None)
        if v is None:
            return f"{dial} takes: {', '.join(map(str, opts))}"
        s["pins"][f"{kind}|{dial}"] = v
        meta.save(s)
        return f"{kind} {dial}: pinned to {v} (no learning, no exploring)"
    if sub == "veto":
        vs = s.setdefault("vetoes", {})
        now = time.time()
        if not a:
            rows = [f"{k} {v}: until {time.strftime('%Y-%m-%d %H:%M', time.localtime(u))}"
                    for k, m in vs.items() for v, u in m.items() if u > now]
            return "\n".join(rows) or "no vetoes (deck route veto KIND DIAL VALUE DAYS; KIND * for every kind)"
        off = a[0] == "off"
        kind, dial, val = (a[1:4] if off else a[:3]) + [""] * (3 - len(a[1:4] if off else a[:3]))
        if dial not in dials.D:
            return f"no dial {dial}; dials: {', '.join(dials.ORDER)}"
        if not any(str(o) == val for o in dials.options(dial)):
            return f"{dial} takes: {', '.join(map(str, dials.options(dial)))}"
        cell_ = vs.setdefault(f"{kind}|{dial}", {})
        if off:
            cell_.pop(val, None)
            meta.save(s)
            return f"{kind} {dial} {val}: veto lifted"
        days = float(a[3]) if len(a) > 3 else 7.0
        cell_[val] = now + days * 86400
        meta.save(s)
        return f"{kind} {dial} {val}: vetoed for {days:g} days (the router picks the nearest allowed value)"
    if sub == "switch":
        name, val = a[0], a[1] if len(a) > 1 else ""
        sw = s["switches"]
        if name == "kill":
            sw["kill"] = sorted(set(sw.get("kill", [])) ^ {val})
        elif name == "explore":
            sw["explore"] = max(0.0, min(float(val), 0.10))
        elif name in ("model_picks", "fixed_only"):
            sw[name] = val in ("on", "1", "true", "yes")
        else:
            return "switches: model_picks on|off, fixed_only on|off, explore 0..0.10, kill DIAL (toggles)"
        meta.save(s)
        return f"{name}: {sw.get(name)}"
    if sub == "revive":
        c = meta.cell(s, a[0], a[1])
        c["retired"] = [x for x in c["retired"] if x != a[2]]
        c.get("floor_runs", {}).pop(a[2], None)
        meta.save(s)
        return f"{a[2]} is back in the {a[0]} {a[1]} population"
    if sub == "thumbs":
        return "marked" if ledger.thumbs(float(a[0]), a[1] in ("up", "+", "1", "yes")) else "no row with that ts"
    if sub == "label":
        replies.label(a[0], a[1], a[2] in ("yes", "true", "1"))
        return "labelled"
    if sub == "import":
        got = ledger.import_bench(a[0])
        return "priors from the bench: " + ", ".join(f"{m} {v['right']}/{v['n']}" for m, v in got.items())
    return ""


def _route(a: list, as_json: bool) -> int:
    """Routing: to a scheduling algorithm by the live state, and a task to a model by its kind (deck/handoff/route.py)."""
    from deck.handoff import route
    sub = a[0] if a else "policy"
    if sub == "pick":
        got = route.pick(" ".join(a[1:]))
        print(json.dumps(got) if as_json else f"{got['kind']} -> {got['arm']} ({got['how']}: {got['why']})")
    elif sub == "table":
        print("\n".join(route.lines() + route.table_lines()))
    elif sub == "decide":  # every dial for one task, with the router that acted and why (nothing is saved)
        got = route.decide(" ".join(x for x in a[1:] if not x.startswith("--")))
        if as_json:
            _json(got)
        else:
            print(f"{got['kind']} / {got['risk']}  forecast ${got['forecast']['cost']:.4f}, reply risk "
                  f"{got['forecast']['reply_risk']:.0%}; model asked: {got['teacher']['why']}")
            for d, v in got["route"].items():
                print(f"  {d:15} {str(v):13} {got['why'][d]}")
    elif sub in ("pin", "unpin", "veto", "switch", "revive", "thumbs", "label", "import"):
        if runner.is_agent():
            print(f"deck route {sub}: the user's only (the Deck window has a button for it)")
            return 3
        print(route_admin(sub, a[1:]))
    elif sub == "refresh":
        for k in ([a[1]] if len(a) > 1 else sorted({r.get("kind") for r in route.ledger_rows() if r.get("route")})):
            route.refresh_kind(k)
        print("\n".join(route.lines()) or "no routed tasks yet")
    elif sub == "kinds":
        for k, v in route.kinds().items():
            print(f"{k:10} {v}")
        print("arms, cheapest first: " + ", ".join(route.arms()))
    elif sub == "mark":
        if runner.is_agent():
            print("deck route mark: the user's only; a session never grades its own run. Use deck route test KIND ARM STRING")
            return 3
        cost = float(_flag(a, "--cost", 0))
        r = route.mark(a[1], a[2], a[3], cost)
        print(f"marked {r['kind']} {r['arm']} {r['verdict']}")
    elif sub == "test":
        cost = float(_flag(a, "--cost", 0))
        code = runner.run(a[3], {}, wait=float(_flag(a, "--wait", 0)))
        r = route.mark(a[1], a[2], "right" if code == 0 else "wrong", cost, by="code:" + a[3])
        print(f"string {a[3]} exit {code}: marked {r['kind']} {r['arm']} {r['verdict']}")
        return code
    elif sub == "unbury":
        if runner.is_agent():
            print("deck route unbury: the user's only")
            return 3
        if len(a) < 2:
            print("deck route unbury NAME (deck route shows what is buried)")
            return 2
        print(route.unbury(a[1]))
    elif sub == "force":
        if runner.is_agent():
            print("deck route force: the user's only")
            return 3
        cfg = store.config()
        name = a[1] if len(a) > 1 else "off"
        if name == "off":
            cfg.pop("sched_policy", None)
        elif name not in route.BY_NAME:
            print("algorithms: " + ", ".join(route.BY_NAME))
            return 2
        else:
            cfg["sched_policy"] = name
        store.save_config(cfg)
        print(f"scheduling algorithm: {name if name != 'off' else 'chosen by the live state'}")
    else:
        out = live.call("route_policy", wait_ms=3000)
        print(json.dumps(out, indent=1) if as_json else out.get("text", ""))
    return 0


def run(a: list, as_json: bool) -> int:
    return _route(a, as_json)
