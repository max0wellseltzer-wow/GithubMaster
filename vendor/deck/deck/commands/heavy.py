"""deck heavy: one heavy job at a time on this PC: who holds it; run -- CMD holding it; check; release; add REGEX

Sessions' heavy Bash calls are refused while another job holds it (deck/run/heavy.py says how).

Tests that run it: COVERED_BY."""

USAGE = "[check | release | list | add REGEX | remove REGEX | run [--name N] [--wait S] [--timeout S] -- CMD...]"
JOB = "sessions"
TOOL = None
EXAMPLES: list = [([], "heavy job")]
COVERED_BY = ('tests/test_heavy.py',)


def run(a, as_json):
    import json

    from deck.base import args as deck_args
    from deck.base import store
    from deck.run import heavy, runner
    sub = a[0] if a else ""
    if sub == "run":
        rest = a[1:]
        cmd = rest[rest.index("--") + 1:] if "--" in rest else []
        opts = rest[:rest.index("--")] if "--" in rest else rest

        def opt(name, default):
            return opts[opts.index(name) + 1] if name in opts and opts.index(name) + 1 < len(opts) else default
        try:
            wait, timeout = float(opt("--wait", 0)), float(opt("--timeout", 3600))
        except ValueError:
            print("deck heavy run: --wait and --timeout take seconds")
            return 2
        return heavy.run(cmd, name=opt("--name", ""), wait=wait, timeout=timeout)
    if sub in ("add", "remove"):
        pat = " ".join(a[1:]).strip()
        if not pat:
            print(f"deck heavy {sub} REGEX")
            return 2
        if sub == "remove":
            from deck.base.extras import _max_only
            if _max_only("heavy remove"):
                return 2
        cfg = store.config()
        mine = [x for x in cfg.get("heavy") or [] if x != pat]
        off = [x for x in cfg.get("heavy_off") or [] if x != pat]
        if sub == "add":
            mine += [] if pat in heavy.DEFAULTS else [pat]
        elif pat in heavy.DEFAULTS:
            off.append(pat)
        cfg["heavy"], cfg["heavy_off"] = mine, off
        store.save_config(cfg)
        sub = "list"
    if sub == "list":
        print("heavy (one at a time on this PC):\n  " + "\n  ".join(heavy.patterns()))
        return 0
    h = heavy.holder()
    if sub == "release":
        sid = deck_args.sid()
        mine = h and (not runner.is_agent() or (sid and h.get("sid") == sid))
        if not h:
            print("the heavy job lock is free")
            return 0
        if not mine:
            print(f"deck heavy release: {heavy.describe(h)}; only the user or that session releases it")
            return 2
        heavy._drop(lambda x: x == h)
        print("released: " + heavy.describe(h))
        return 0
    if as_json:
        print(json.dumps({"free": not h, "holder": h, "guard": heavy.on()}))
    else:
        print(("heavy job: " + heavy.describe(h)) if h else
              "heavy job lock is free" + ("" if heavy.on() else " (the guard is off: config heavy_guard false)"))
    return 1 if (sub == "check" and h) else 0
