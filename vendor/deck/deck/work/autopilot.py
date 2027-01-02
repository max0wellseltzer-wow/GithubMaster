"""Autopilot: when/then plans in plain words, a four-line SITREP, and the wire (log lines to a push channel).

    deck when "run tests ok" then "log tests green and tick 3"      an if-then plan (IDEAS #135)
    deck when "in 20 min" then "wake builder"                       timers
    deck when "step T1 2 done" then "start T2"                      do-nothing steps (#154): work that waits
    deck when list | deck when drop W1 | deck when tick             tick: check every plan now
    deck timeout MIN [WHY]    a self-clearing andon (#163): stops the line, clears itself after MIN
    deck sitrep               situation, progress, problems, next: four lines (#99)

Conditions: `run NAME ok|fails`, `step TID N done`, `task TID done`, `ask AID answered`, `andon clear`,
`queue empty`, `in N min`, `at HH:MM`. The THEN part is plain words (deck words), run with the rights of whoever
made the plan: a session's plan can never press Max's buttons. A plan fires once, then is spent (--every: again
each time the condition newly holds, for run conditions). Plans are checked after every action card, at every
phone sync and control-server tick, and by `deck when tick`.
"""
import contextlib
import json
import re
import time

from deck.interfaces import control
from deck.base import args as deck_args
from deck.base import core, store
from deck.work import guard

_BUSY = {"on": False}


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S000")


@core.op
def plan_add(s, when, cond, then, who, surface, every=False, by="", t=""):
    pid = control._id(s, "W")
    s.setdefault("control", {}).setdefault("plans", {})[pid] = {
        "when": when, "cond": cond, "then": then, "who": who, "by": by, "surface": surface, "every": bool(every),
        "t": t, "since": _stamp(), "status": "armed", "fired": []}
    return pid


@core.op
def plan_fired(s, pid, result, since="", t=""):
    p = s["control"]["plans"][pid]
    p["fired"] = (p["fired"] + [{"t": t, "result": str(result)[:300]}])[-5:]
    if p["every"] and since:
        p["since"] = since
    else:
        p["status"] = "spent"
    return f"{pid} fired"


@core.op
def plan_drop(s, pid, t=""):
    p = s.get("control", {}).get("plans", {}).get(pid)
    if not p:
        raise KeyError(f"no plan {pid} (deck when list)")
    p["status"] = "dropped"
    return f"{pid} dropped"


def parse_when(text: str) -> dict:
    w = " ".join(str(text).lower().split())
    m = re.fullmatch(r"(?:run|string) ([\w.-]+) (ok|passes|pass|fails|failed|fail|ends|done)", w)
    if m:
        return {"kind": "run", "name": m.group(1), "want": {"ok": True, "passes": True, "pass": True, "ends": None,
                                                              "done": None}.get(m.group(2), False)}
    m = re.fullmatch(r"step (t\d+) (\d+) (?:is )?done", w)
    if m:
        return {"kind": "step", "task": m.group(1).upper(), "n": int(m.group(2))}
    m = re.fullmatch(r"task (t\d+) (?:is )?done", w)
    if m:
        return {"kind": "task", "task": m.group(1).upper()}
    m = re.fullmatch(r"ask (a\d+) (?:is )?answered", w)
    if m:
        return {"kind": "ask", "id": m.group(1).upper()}
    if re.fullmatch(r"(?:the )?andon (?:is )?clear(?:ed)?", w):
        return {"kind": "andon_clear"}
    if re.fullmatch(r"(?:the )?queue (?:is )?empty", w):
        return {"kind": "queue_empty"}
    m = re.fullmatch(r"in (\d+(?:\.\d+)?) ?(?:min|mins|minutes|m)", w)
    if m:
        return {"kind": "at", "epoch": time.time() + float(m.group(1)) * 60}
    m = re.fullmatch(r"at (\d{1,2}):(\d{2})", w)
    if m:
        lt = time.localtime()
        e = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, int(m.group(1)), int(m.group(2)), 0, 0, 0, -1))
        return {"kind": "at", "epoch": e + (86400 if e < time.time() else 0)}
    raise ValueError("deck when: conditions are run NAME ok|fails, step TID N done, task TID done, ask AID answered, "
                     "andon clear, queue empty, in N min, at HH:MM")


def _since(s: dict, p: dict) -> tuple:
    """From when on a run counts for this plan, as guard.run_order has it: when it was armed, or after the run that it fired
    on last (its id and 999). `since` is in the local time of whichever computer wrote it."""
    if len(p["since"]) == 18 and p.get("t"):
        return core.utc_secs(p["t"]), "000"
    return max((guard.run_order(r) for r in s["runs"] if str(r.get("id", ""))[:18] == p["since"][:18]),
               default=guard.run_order({"id": p["since"]}))


def holds(s: dict, p: dict) -> tuple[bool, str]:
    """(condition holds now, the new 'since' mark for repeating plans)."""
    c = p["cond"]
    k = c["kind"]
    if k == "run":
        runs = [r for r in s["runs"] if r["string"] == c["name"] and guard.run_order(r) > _since(s, p)]
        hit = [r for r in runs if c["want"] is None or r["ok"] == c["want"]]
        return (bool(hit), str(hit[-1].get("id", ""))[:18] + "999" if hit else "")
    if k == "step":
        t = next((x for x in s["tasks"] if x["id"] == c["task"]), None)
        return bool(t and len(t["steps"]) >= c["n"] and t["steps"][c["n"] - 1]["done"]), ""
    if k == "task":
        return any(x["id"] == c["task"] and x["status"] == "done" for x in s["tasks"]), ""
    if k == "ask":
        a = s.get("control", {}).get("asks", {}).get(c["id"])
        return bool(a and a["status"] in ("answered", "defaulted")), ""
    if k == "andon_clear":
        return not s.get("andon"), ""
    if k == "queue_empty":
        return not any(q["status"] in ("waiting", "approved", "running") for q in s["queue"]), ""
    if k == "at":
        return time.time() >= c["epoch"], ""
    return False, ""


def tick() -> list:
    """Fire every armed plan whose condition holds. Never re-entrant (a plan's action is itself a card)."""
    if _BUSY["on"]:
        return []
    _BUSY["on"] = True
    fired = []
    from deck.run import runner
    agent = runner.is_agent()
    try:
        s = core.state()
        for pid, p in list(s.get("control", {}).get("plans", {}).items()):
            if p["status"] != "armed" or (agent and p["surface"] != "agent"):
                continue  # Max's plans run only in Max's processes, with Max's rights
            ok, since = holds(s, p)
            if not ok:
                continue
            deck_args.FOR.plan = p
            try:
                out = control.run_words(p["then"], surface=p["surface"], go=True)
            except ValueError as e:  # its words no longer fit what is there: the plan is spent, the others still run
                out = f"NO  {e}"
            finally:
                deck_args.FOR.plan = None
            core.change("plan_fired", pid=pid, result=out, since=since)
            fired.append((pid, out))
        _jidoka(s)
        _wire(s)
    finally:
        _BUSY["on"] = False
    return fired


def _jidoka(s: dict) -> None:
    """A newly failed string interrupts Max once (inside the attention budget)."""
    cur = control._local("jidoka.json", {})
    last = cur.get("last", "")
    seen = guard.run_order(next((r for r in s["runs"] if r.get("id") == last), {"id": last}))
    new = sorted((r for r in s["runs"] if not r["ok"] and guard.run_order(r) > seen), key=guard.run_order)
    if new:
        cur["last"] = str(new[-1].get("id", ""))
        control._put("jidoka.json", cur)
        if last:  # the first look only sets the mark
            for r in new[-3:]:
                control.notify(f"string {r['string']} FAILED ({r.get('by', '')}); deck inbox", urgent=False)


def _wire(s: dict) -> None:
    """New log lines to wire_url as they happen (IDEAS #186). Off unless Max sets wire_url."""
    url = store.config().get("wire_url", "")
    if not url:
        return
    cur = control._local("wire.json", {})
    lines = [x for x in s["log"] if x["t"] > cur.get("t", "")]
    if not cur.get("t"):
        lines = lines[-1:]
    if not lines:
        return
    cur["t"] = lines[-1]["t"]
    control._put("wire.json", cur)
    import urllib.request  # only the wire needs it, and every first change in a hook loads this file (core.OP_MODULES)
    body = "\n".join(f"{x['t'][11:16]} {x['who']}: {x['text']}" for x in lines[-20:])
    with contextlib.suppress(Exception):
        urllib.request.urlopen(urllib.request.Request(url, data=body.encode()[:4000], method="POST",
                                                      headers={"Title": "Deck log"}), timeout=4)


def plans_text(s: dict, everything: bool = False) -> str:
    ps = s.get("control", {}).get("plans", {})
    rows = [(k, p) for k, p in ps.items() if everything or p["status"] == "armed"]
    return "\n".join(f"{k:<4} {p['status']:<7} when {p['when']} then {p['then']}  ({p['who']}"
                     + (", every time" if p["every"] else "") + ")" + (f"  last: {p['fired'][-1]['result'][:60]}"
                                                                       if p["fired"] else "")
                     for k, p in rows) or "no plans (deck when \"run tests ok\" then \"log green\")"


def sitrep(s: dict) -> list:
    from deck.see import insight
    a = core.active(s)
    nxt = core.next_step(a)
    g = control.glance(s)
    day = store.now()[:10]
    ticks = sum(1 for t in s["tasks"] for x in t["steps"] if x["done"] and str(x.get("at", ""))[:10] == day)
    done = [t["id"] for t in s["tasks"] if str(t.get("finished", ""))[:10] == day]
    runs = [r for r in s["runs"] if insight._run_stamp(r)[:10] == day]
    fails = sorted({r["string"] for r in runs if not r["ok"]})
    held = [v.get("label") or k[:8] for k, v in s["sessions"].items() if v.get("status") == "held"]
    probs = (["ANDON: " + s["andon"]["text"]] if s.get("andon") else []) + \
            ([f"failed: {', '.join(fails)}"] if fails else []) + ([f"held: {', '.join(held[:4])}"] if held else [])
    now = control.now_for(s, "", "max")
    nxt_line = now[0]["why"] if now and not now[0]["why"].startswith("nothing") else \
        (f"{a['id']} step {nxt[0]}: {nxt[1]['text']}" if a and nxt else "pick work: deck ready")
    return [f"SITUATION {s['focus'] or '-'} · {a['id'] + ' ' + a['title'][:40] if a else 'no active task'} · step "
            f"{g['step'] or '-'} · slot {g['slot']}",
            f"PROGRESS today: {ticks} step(s), {len(done)} task(s) done{' (' + ', '.join(done) + ')' if done else ''}, "
            f"runs {sum(r['ok'] for r in runs)} ok / {len(runs) - sum(r['ok'] for r in runs)} failed",
            "PROBLEMS " + ("; ".join(probs) if probs else "none"),
            f"NEXT {nxt_line} ({g['needs_you']} wait on you)"]


# ---------------- CLI ----------------

def when_cmd(a, as_json):
    from deck.run import runner
    every = "--every" in a
    a = [x for x in a if x != "--every"]
    if not a or a[0] == "list":
        s = core.state()
        if as_json:
            print(json.dumps(s.get("control", {}).get("plans", {}), indent=1))
        else:
            print(plans_text(s, everything="--all" in a))
        return 0
    if a[0] == "drop":
        print(core.change("plan_drop", pid=a[1]))
        return 0
    if a[0] == "tick":
        got = tick()
        print("\n".join(f"{p}: {o}" for p, o in got) or "no plan fired")
        return 0
    text = " ".join(a)
    m = re.match(r"\s*(?:when\s+)?(.+?)\s+then\s+(.+)", text, re.I)
    if not m:
        print('deck when CONDITION then WORDS   e.g. deck when "run tests ok" then "log green and tick 3"')
        return 2
    when, then = m.group(1).strip(" \"'"), m.group(2).strip(" \"'")
    surface = "agent" if runner.is_agent() else "cli"
    got, _, say = control._read(then, core.state())
    if not got:
        print(f"deck when: the THEN part says nothing Deck understands: {then!r} (try it with deck words)")
        return 2
    no = control.not_yours("andon_clear") if any(c[0] == "andon_clear" for c in got) else ""
    if no:
        print(f"deck when: {no}")
        return 2
    pid = core.change("plan_add", when=when, cond=parse_when(when), then=then, who=control._who_now(surface), surface=surface, every=every, by=deck_args.actor())
    print("\n".join([f"{pid} armed: when {when} then {then}", *say]))
    return 0


def timeout_cmd(a, as_json):
    from deck.run import runner
    if not a or not re.fullmatch(r"\d+(\.\d+)?", a[0]):
        print("deck timeout MIN [WHY]: stop the line for MIN minutes; it clears itself")
        return 2
    if runner.is_agent():
        print("deck timeout: the self-clearing stop is the user's; a session pulls the cord with deck andon TEXT")
        return 2
    why = " ".join(a[1:]) or f"timeout {a[0]} min"
    print(core.change("andon_pull", who="max", text=f"timeout: {why}"))
    pid = core.change("plan_add", when=f"in {a[0]} min", cond=parse_when(f"in {a[0]} min"), then="clear the andon", who="max", surface="cli")
    print(f"{pid}: clears itself in {a[0]} min (deck when tick, the phone sync or deck control serve checks)")
    return 0


def sitrep_cmd(a, as_json):
    lines = sitrep(core.state())
    print(json.dumps(lines, indent=1) if as_json else "\n".join(lines))
    return 0


COMMANDS = {"when": when_cmd, "timeout": timeout_cmd, "sitrep": sitrep_cmd}

S, B = "string", "boolean"
MCP_TOOLS = {
    "deck_when": ("An if-then plan: when CONDITION (run NAME ok|fails, step TID N done, task TID done, ask AID "
                  "answered, in N min, at HH:MM) then plain words (deck_words). Fires once, with your rights.",
                  {"when": (S, "the condition", True), "then": (S, "what to do, in plain words", True),
                   "every": (B, "fire each time (run conditions)", False)},
                  lambda d: ["when", d["when"], "then", d["then"]] + (["--every"] if d.get("every") else [])),
    "deck_sitrep": ("Four lines: situation, progress, problems, next.", {}, lambda d: ["sitrep"]),
}
