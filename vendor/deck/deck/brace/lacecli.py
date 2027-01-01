"""deck lace: the braces that take work off the model (deck/lace/), what each did, and each one's own commands.

    deck lace                      every brace: on or off, what it did in the last 7 days, what it takes off the model
    deck lace on NAME... | all     switch braces on (Max)        deck lace off NAME... | all   switch off (Max)
    deck lace fired [--hours H]    every verdict, by brace and kind; turns saved where a call or turn never ran
    deck lace alarms [--hours H]   how much Deck interrupts the model (ISA-18.2 style): context lines per 10 min,
                                   floods, chattering braces, and how often a brace's words were followed by a change
    deck lace errors               braces that raised (they were skipped; work went on)
    deck lace NAME ARGS...         a brace's own commands (deck lace census, deck lace laws, deck lace cells show ...)
"""
import json
import time
from collections import Counter, defaultdict

from deck import lace
from deck.run import runner
from deck.base import store

SAVES = {("pre-tool", "deny"): 1, ("prompt", "block"): 1}  # a call or a whole turn that never ran


def _rows(hours: float) -> list:
    since = time.time() - hours * 3600
    out = []
    try:
        with open(lace.path("fired.jsonl"), encoding="utf-8") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get("t", 0) >= since:
                    out.append(r)
    except OSError:
        pass
    return out


def _switch(names: list, on: bool) -> int:
    if runner.is_agent():
        print("deck lace on/off: the user's switch; a session asks the user instead")
        return 2
    every = lace.BRACES
    want = every if names == ["all"] else names
    bad = [n for n in want if n not in every]
    if bad or not want:
        print(f"deck lace: unknown brace {' '.join(bad) or '(none given)'}; braces: {' '.join(every)}")
        return 2
    cfg = store.config()
    cur = dict(cfg.get("lace") or {})
    if names == ["all"]:
        cur = {"all": on}
    else:
        for n in want:
            cur[n] = on
    cfg["lace"] = cur
    store.save_config(cfg)
    print(f"lace: {'on' if on else 'off'}: {' '.join(want)}")
    return 0


def listing(as_json: bool) -> int:
    rows = _rows(24 * 7)
    by = Counter(r.get("brace") for r in rows)
    saved = Counter(r.get("brace") for r in rows if SAVES.get((r.get("event"), r.get("kind"))))
    out = []
    for n in lace.BRACES + lace.TOOLS_ONLY:
        try:
            about = getattr(lace.module(n), "ABOUT", "")
        except Exception as e:  # noqa: BLE001
            about = f"(does not load: {e})"
        out.append({"name": n, "on": lace.enabled(n) if n in lace.BRACES else None, "acted_7d": by[n],
                    "saved_7d": saved[n], "about": about, "off_why": lace.DEFAULT_OFF.get(n, "")})
    if as_json:
        print(json.dumps(out, indent=1))
        return 0
    for r in out:
        st = "tool" if r["on"] is None else ("ON " if r["on"] else "off")
        why = f"  [off by default: {r['off_why']}]" if r["off_why"] and not r["on"] else ""
        print(f"{st:<4} {r['name']:<13} {r['acted_7d']:>4} acts {r['saved_7d']:>4} saved  {r['about']}{why}")
    print("The user: deck lace on|off NAME (or all); DECK_LACE=0 stops every brace. Commands: deck lace NAME ...")
    return 0


def fired(hours: float, as_json: bool) -> int:
    rows = _rows(hours)
    c = Counter((r.get("brace"), r.get("event"), r.get("kind")) for r in rows)
    if as_json:
        print(json.dumps([{"brace": b, "event": e, "kind": k, "n": n} for (b, e, k), n in c.most_common()], indent=1))
        return 0
    if not c:
        print(f"no brace acted in the last {hours:g} h")
        return 0
    total = 0
    for (b, e, k), n in c.most_common():
        s = n * SAVES.get((e, k), 0)
        total += s
        print(f"{n:>5}  {b:<13} {e:<13} {k:<8}" + (f"  {s} model calls/turns that never ran" if s else ""))
    print(f"calls or turns that never ran: {total} (a refused re-run or a blocked prompt; context lines count 0)")
    denied = sum(n for (b, e, k), n in c.items() if (e, k) == ("pre-tool", "deny"))
    if denied:
        back = sum(n for (b, e, k), n in c.items() if k == "overridden")
        print(f"quality: {back} of {denied} refused calls were run anyway within the hour (the refusal was in the way)")
    return 0


def alarms(hours: float, as_json: bool) -> int:
    """Alarm management for injections (ISA-18.2 / EEMUA-191 targets: about 1-2 alarms per 10 min, a flood is
    10+ in 10 min, chattering is 3+ from one source in 1 min)."""
    rows = [r for r in _rows(hours) if r.get("kind") in ("context", "deny", "block", "ask")]
    win = defaultdict(list)
    for r in rows:
        win[(r.get("sid"), int(r.get("t", 0) // 600))].append(r)
    floods = sum(1 for v in win.values() if len(v) >= 10)
    chat = Counter()
    by_src = defaultdict(list)
    for r in rows:
        by_src[(r.get("sid"), r.get("brace"))].append(r.get("t", 0))
    for (sid, b), ts in by_src.items():
        ts.sort()
        if any(ts[i + 2] - ts[i] <= 60 for i in range(len(ts) - 2)):
            chat[b] += 1
    per10 = (len(rows) / max(len(win), 1)) if win else 0
    res = {"interruptions": len(rows), "windows": len(win), "per_10min": round(per10, 2), "flood_windows": floods,
           "chattering": dict(chat)}
    if as_json:
        print(json.dumps(res, indent=1))
        return 0
    print(f"{len(rows)} interruptions in {len(win)} active 10-min windows: {per10:.1f} per window (target 1-2); "
          f"{floods} floods (10+)")
    if chat:
        print("chattering (3+ in a minute, same session): " + ", ".join(f"{b} {n}x" for b, n in chat.most_common()))
    return 0


def errors() -> int:
    try:
        with open(lace.path("errors.log"), encoding="utf-8") as f:
            lines = f.read().splitlines()[-20:]
    except OSError:
        lines = []
    print("\n".join(lines) or "no brace has raised")
    return 0


def main(a: list, as_json: bool = False) -> int:
    a = [x for x in a if x != "--json"]
    hours = 24.0
    if "--hours" in a:
        i = a.index("--hours")
        hours = float(a[i + 1])
        del a[i:i + 2]
    if not a:
        return listing(as_json)
    cmd, rest = a[0], a[1:]
    if cmd in ("on", "off"):
        return _switch(rest, cmd == "on")
    if cmd == "fired":
        return fired(hours, as_json)
    if cmd == "alarms":
        return alarms(hours, as_json)
    if cmd == "errors":
        return errors()
    if cmd in lace.BRACES + lace.TOOLS_ONLY:
        m = lace.module(cmd)
        if not hasattr(m, "cli"):
            print(f"{cmd}: {getattr(m, 'ABOUT', '')} (no commands)")
            return 0
        return int(m.cli(rest + (["--json"] if as_json else [])) or 0)
    print(f"deck lace: no brace or command {cmd}; deck lace lists them")
    return 2


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
