"""deck trigger: write, switch, test and fire automations (deck trigger help: how they work)."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "new NAME --on EVENT [--when K=V] [--run S] [--do CMD]... | on|off|show|test NAME | fire EVENT [K=V]... | events | log | help"
JOB = "run"
TOOL = None  # deck_trigger_new, _events, _fire, _off are written by hand in deck/interfaces/mcp.py
EXAMPLES = [(["events"], "task_done"), (["help"], "Triggers")]


def run(a: list, as_json: bool) -> int:
    return trigger(a, as_json)


def trigger(a: list, as_json: bool) -> int:
    from deck.run import triggers
    sub, rest = (a[0], a[1:]) if a else ("list", [])
    ts = triggers.all_triggers()
    if sub == "list":
        if as_json:
            _json([{"name": n, "enabled": triggers.enabled(n, sp), **{k: v for k, v in sp.items()}} for n, sp in ts.items()])
        elif not ts:
            p("no triggers yet. Make one: deck trigger new NAME --on task_done --run STRING | --do \"start next\"\n"
                  "  events: deck trigger events.  How they work: deck trigger help")
        else:
            p("TRIGGERS (Deck acts by itself when something happens)")
            for n, sp in ts.items():
                p("  " + triggers.describe(n, sp))
            if store.config().get("triggers", True) is False:
                p("  (all triggers are OFF: deck config triggers on)")
        return 0
    if sub == "help":
        p(triggers.__doc__.strip())
        return 0
    if sub == "events":
        p("events: " + ", ".join(triggers.events()) + "\n  and any name you fire: deck trigger fire NAME [K=V]...")
        return 0
    if sub == "log":
        p("\n".join(triggers.log_lines(int(rest[0]) if rest and rest[0].isdigit() else 20)) or "no firings yet")
        return 0
    if sub == "new":
        name = rest[0] if rest and not rest[0].startswith("-") else ""
        on = sum((x.replace(",", " ").split() for x in _flag(rest, "--on", many=True) or []), [])
        when = {}
        for w in _flag(rest, "--when", many=True) or []:
            k, _, v = w.partition("=")
            k = k.strip()
            if not k or not _:
                p(f"deck trigger new: --when KEY=VALUE, not {w!r}")
                return 2
            when[k] = v
        agent = runner.is_agent()
        f = triggers.write(name, on, run=_flag(rest, "--run", ""), deck=_flag(rest, "--do", many=True) or [],
                           when=when, about=_flag(rest, "--about", ""), on_now=not agent)
        p(f"trigger {name} written to {f}" + (" — OFF until the user turns it on: deck trigger on " + name if agent else
                                                  " and ON"))
        return 0
    if sub in ("on", "off", "show", "test", "act"):
        if not rest or rest[0] not in ts:
            p(f"deck trigger {sub}: no trigger {rest[0] if rest else ''}. Have: {', '.join(ts) or 'none'}")
            return 2
        name, spec = rest[0], ts[rest[0]]
        if sub in ("on", "off"):
            if sub == "on" and runner.is_agent():
                p("deck trigger on: the user turns a trigger on (a session may write one, and turn one off)")
                return 3
            cfg = store.config()
            cfg.setdefault("trigger_state", {})[name] = sub == "on"
            store.save_config(cfg)
            p(triggers.describe(name, spec))
        elif sub == "show":
            p(triggers.describe(name, spec) + f"\n  file: {spec['file']}")
        elif sub == "test":  # what it would do, nothing done
            f = {"event": (spec.get("on") or ["?"])[0], **dict(x.split("=", 1) for x in rest[1:] if "=" in x)}
            p(f"{name} on {f['event']} would:")
            if spec.get("run"):
                p(f"  run {triggers.fill(spec['run'], f)}")
            for c in ([spec["deck"]] if isinstance(spec.get("deck"), str) else spec.get("deck") or []):
                p(f"  deck {triggers.fill(str(c), f)}")
        else:  # act: the background process a firing starts
            f = json.loads(_flag(rest, "--fields", "{}") or "{}")
            triggers.act(name, spec, f, echo=print, counted=True)
        return 0
    if sub == "fire":
        if not rest:
            p("deck trigger fire EVENT [K=V]...")
            return 2
        args = dict(x.split("=", 1) for x in rest[1:] if "=" in x)
        fired = triggers.fire(rest[0], args, "")
        p(f"{rest[0]}: " + (f"fired {', '.join(fired)}" if fired else "no trigger listens for it"))
        return 0
    p("deck trigger list|events|new|on|off|show|test|fire|log|help")
    return 2
