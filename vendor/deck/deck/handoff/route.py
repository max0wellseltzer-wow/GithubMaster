"""Routing, two ways, both without a model (no tokens).

1. ROUTING TO ALGORITHMS: who gets the slot next is decided by one of several scheduling algorithms, chosen by the
   live state. The state is read on AXES, as autotrade reads a market: on each axis exactly one condition holds.
   Each algorithm says `when` it applies (autotrade's strategy `when`); the book is read top-down and the first
   algorithm whose every axis matches is used. None matches: shortest-job-with-aging, Deck's first rule. Max's
   instructions always go first, whatever the algorithm. `sched_policy` in DECK_HOME/config.json (or DECK_POLICY)
   forces one. Every change of algorithm is a `route` event on the journal; every handoff adds the chosen session's
   wait to that algorithm's tally (`deck route policy`). The graveyard (autotrade's): once two or more algorithms have
   BURY_AFTER handoffs each, one whose mean wait is at least twice the best one's is buried, and the state no longer
   picks it until Max runs `deck route unbury NAME` (it then needs BURY_AFTER fresh handoffs before it can be buried
   again). The fallback, shortest-job-with-aging, is never buried.

2. ALGORITHMIC ROUTING: which model (and effort) a task goes to. A task's text is read into a KIND (bugfix, feature,
   review, research, chore, quick) by its words. For that kind, Thompson sampling: each arm's right
   rate is drawn from its Beta(right+1, wrong+1); the best draw wins, within learn.TIE of it the cheapest. A wrong run
   lowers a rate; it never rules an arm out for good (Max, 2026-12-07: Deck has to keep testing and learning). Outcomes live
   in DECK_HOME/routes.jsonl and are written by Max (`deck route mark`) or by code (`deck route test`: a string's exit
   code), never by a session about its own work (autotrade's gate).
"""
import json
import os
import pathlib
import random
import re
import time

from deck.base import store

# ---------------- 1. scheduling algorithms ----------------

NEAR_DUE = 900       # a deadline within 15 minutes is near
STARVING = 900       # a wait over 15 minutes is starving
HEAVY_CTX = 100_000  # a waiting context this big loses most when its prompt cache runs out
SPREAD = 3           # longest planned job at least 3x the shortest: sizes are mixed

AXES = {
    "load": ["idle", "light", "busy", "jammed"],
    "deadlines": ["deadline near", "none near"],
    "starvation": ["starving", "fresh"],
    "spread": ["mixed", "even"],
    "pressure": ["heavy", "light"],
    "share": ["uneven", "even"],
}


_knob = store.knob


def conditions(ram: dict, waiting: list, t: float) -> dict:
    """The live state on each axis, from the sessions waiting for the slot."""
    ss = {w: ram["sessions"].get(w) or {} for w in waiting}
    since = ram["slot"].get("since") or {}
    n = len(waiting)
    budgets = [max(1, _left(ram, w)) for w in waiting]
    held = [float(s.get("held") or 0) for s in ss.values()]
    return {
        "load": "idle" if n == 0 else "light" if n == 1 else "busy" if n <= 3 else "jammed",
        "deadlines": "deadline near" if any(s.get("due") and s["due"] - t <= NEAR_DUE for s in ss.values())
        else "none near",
        "starvation": "starving" if any(t - since.get(w, t) > _knob("DECK_STARVING", STARVING) for w in waiting)
        else "fresh",
        "spread": "mixed" if budgets and max(budgets) >= SPREAD * min(budgets) else "even",
        "pressure": "heavy" if any(int(s.get("ctx") or 0) >= HEAVY_CTX for s in ss.values()) else "light",
        "share": "uneven" if held and max(held) - min(held) > _knob("DECK_SLICE", 600) else "even",
    }


def _wait(ram, w, t):
    return t - (ram["slot"].get("since") or {}).get(w, t)


def _s(ram, w):
    return ram["sessions"].get(w) or {}


def _left(ram, w):
    """Stages still to go of the stated plan (5 when none); past its plan a job counts as long (deck/sessions/live.py _left)."""
    b, used = int(_s(ram, w).get("budget") or 5), int(_s(ram, w).get("used") or 0)
    return b - used if used <= b else 50


def warm(ram, w) -> int:
    """Affinity (roadmap step 10): 1 when a waiter recently read or edited the file it waits to change. It already
    holds that file in its context, so its edit costs no re-reading: it counts as one stage shorter."""
    se = _s(ram, w)
    return int(bool(set(se.get("wants") or []) & set(se.get("files") or [])))


def _sjf_aged(ram, waiting, t):
    """Shortest job left first (deck plan N: stages stated minus stages used), each DECK_AGE seconds waited counting
    one stage less."""
    return sorted(waiting, key=lambda w: _left(ram, w) - _wait(ram, w, t) / _knob("DECK_AGE", 60) - warm(ram, w))


def _fifo(ram, waiting, t):
    """Longest wait first."""
    return sorted(waiting, key=lambda w: -_wait(ram, w, t))


def _deadline(ram, waiting, t):
    """Earliest deadline first (deck plan N --due MIN); no deadline goes last, oldest wait first among them."""
    return sorted(waiting, key=lambda w: (_s(ram, w).get("due") or float("inf"), -_wait(ram, w, t)))


def _round_robin(ram, waiting, t):
    """The session that held the slot longest ago (or never) first."""
    return sorted(waiting, key=lambda w: (_s(ram, w).get("last_held") or 0, -_wait(ram, w, t)))


def _fair_share(ram, waiting, t):
    """The session that has held the slot for the least time in all goes first."""
    return sorted(waiting, key=lambda w: (_s(ram, w).get("held") or 0, -_wait(ram, w, t)))


def _big_ctx_first(ram, waiting, t):
    """The biggest waiting context first: its cache costs the most to rebuild if it waits past the cache's life."""
    return sorted(waiting, key=lambda w: (-int(_s(ram, w).get("ctx") or 0), -_wait(ram, w, t)))


def _level(ram, waiting, t):
    """Heijunka: short and long jobs take turns (by this algorithm's handoff count), so a jam of mixed sizes does not
    starve the long ones the way shortest-first can."""
    n = (((ram.get("route") or {}).get("stats") or {}).get("level") or {}).get("n", 0)
    key = (lambda w: _left(ram, w)) if n % 2 == 0 else (lambda w: -_left(ram, w))
    return sorted(waiting, key=lambda w: (key(w), -_wait(ram, w, t)))


def _lottery(ram, waiting, t):
    """Tickets = 1 / planned stages: short jobs usually win, a long one sometimes does. Seeded by the second."""
    rng, pool, out = random.Random(int(t)), list(waiting), []
    while pool:
        weights = [1 / max(1, _left(ram, w)) for w in pool]
        out.append(pool.pop(rng.choices(range(len(pool)), weights)[0]))
    return out


POINTS = 100  # each session's priority points for the auction; refilled one a minute up to this


def _bid(ram, w):
    """What a waiter offers (deck plan N --bid B), never more than the points it has."""
    return min(float(_s(ram, w).get("bid") or 0), float((ram.get("points") or {}).get(w, POINTS)))


def _auction(ram, waiting, t):
    """Highest bid first (Vickrey: the winner pays the second-highest bid, see charge); a tie goes to the longest wait."""
    return sorted(waiting, key=lambda w: (-_bid(ram, w), -_wait(ram, w, t)))


def charge(ram: dict, ranked: list, t: float) -> float:
    """The auction's winner pays the second price in points; every waiter earns one point a minute back (#41)."""
    pts = ram.setdefault("points", {})
    for w in ranked:
        pts[w] = min(POINTS, float(pts.get(w, POINTS)) + (t - float(pts.get("_at", t))) / 60)
    pts["_at"] = t
    price = _bid(ram, ranked[1]) if len(ranked) > 1 else 0.0
    if ranked:
        pts[ranked[0]] = round(float(pts.get(ranked[0], POINTS)) - price, 2)
    return price


def taxed(ram: dict, ranked: list) -> list:
    """Pigouvian tax (#45, config pigou_ctx, 0 = off): a waiter whose context is over the line pays in slot order,
    one place back per line it is over. A stable sort: the algorithm's order holds within each tax band."""
    line = int(store.config().get("pigou_ctx") or 0)
    if line <= 0:
        return ranked
    return sorted(ranked, key=lambda w: int(_s(ram, w).get("ctx") or 0) // line)


# The book, read top-down: the first algorithm whose `when` holds on every axis it names is used. `when` None:
# never chosen by the state, only forced (sched_policy).
BOOK = [
    {"name": "deadline", "order": _deadline, "when": {"deadlines": ["deadline near"]},
     "why": "a session's deadline is near: earliest deadline first"},
    {"name": "fifo", "order": _fifo, "when": {"starvation": ["starving"]},
     "why": "someone has waited too long: longest wait first"},
    {"name": "level", "order": _level, "when": {"spread": ["mixed"], "load": ["jammed"]},
     "why": "a jam of mixed sizes: short and long take turns (heijunka)"},
    {"name": "sjf_aged", "order": _sjf_aged, "when": {"spread": ["mixed"]},
     "why": "job sizes are mixed: shortest job first, aged by the wait"},
    {"name": "big_ctx_first", "order": _big_ctx_first, "when": {"pressure": ["heavy"], "spread": ["even"]},
     "why": "a big context waits: serve it before its cache runs out"},
    {"name": "fair_share", "order": _fair_share, "when": {"load": ["busy", "jammed"], "share": ["uneven"]},
     "why": "some sessions have had the slot far longer: least slot time first"},
    {"name": "round_robin", "order": _round_robin, "when": {"load": ["jammed"], "spread": ["even"]},
     "why": "many even jobs: each in turn"},
    {"name": "lottery", "order": _lottery, "when": None, "why": "forced: weighted draw"},
    {"name": "auction", "order": _auction, "when": None, "why": "forced: highest bid in priority points"},
]
DEFAULT = "sjf_aged"
BY_NAME = {p["name"]: p for p in BOOK}


BURY_AFTER = 20  # handoffs an algorithm needs before its waits can bury it
BURY_RATIO = 2.0  # buried when its mean wait is at least this many times the best algorithm's
# Never buried. sjf_aged is the fallback. fifo runs only when a waiter is starving (waited over DECK_STARVING) and
# hands the slot to the longest waiter, so every wait it tallies is over DECK_STARVING by construction: against any
# algorithm whose mean is under half that, it was buried after BURY_AFTER handoffs, and starvation lost its guard.
NEVER_BURY = (DEFAULT, "fifo")
_grave = {"key": None, "data": {}}


def _grave_path() -> str:
    return store.path("route_graveyard.json")


def graveyard() -> dict:
    """{"buried": {name: {...}}, "revived": {name: handoffs at revival}}, cached by the file's mtime."""
    p = _grave_path()
    try:
        m = os.path.getmtime(p)
    except OSError:
        return {"buried": {}, "revived": {}}
    if _grave["key"] != (p, m):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        _grave.update(key=(p, m), data={"buried": dict(d.get("buried") or {}), "revived": dict(d.get("revived") or {})})
    return _grave["data"]


def _save_grave(g: dict) -> None:
    store._write_json(_grave_path(), g)
    _grave.update(key=None)


def bury_check(stats: dict, t: float) -> str:
    """Bury the worst algorithm when the evidence is in; returns its name or ''."""
    g = graveyard()
    fresh = {k: v for k, v in stats.items() if k in BY_NAME and k not in NEVER_BURY
             and v.get("n", 0) - int(g["revived"].get(k, 0)) >= BURY_AFTER}
    rated = {k: v["wait"] / v["n"] for k, v in stats.items() if k in BY_NAME and v.get("n", 0) >= BURY_AFTER}
    if len(rated) < 2 or not fresh:
        return ""
    best = min(rated.values())
    worst = max((k for k in fresh if k not in g["buried"]), key=lambda k: rated[k], default="")
    if not worst or rated[worst] < BURY_RATIO * max(best, 1.0):
        return ""
    g = {"buried": dict(g["buried"]), "revived": dict(g["revived"])}
    g["buried"][worst] = {"at": round(t), "n": stats[worst]["n"], "mean": round(rated[worst], 1),
                          "best": round(best, 1)}
    _save_grave(g)
    return worst


def unbury(name: str, stats: dict = None) -> str:
    g = graveyard()
    if name not in g["buried"]:
        return f"{name} is not buried" + (f" (buried: {', '.join(g['buried'])})" if g["buried"] else "")
    g = {"buried": dict(g["buried"]), "revived": dict(g["revived"])}
    n = g["buried"].pop(name).get("n", 0)
    g["revived"][name] = int(((stats or {}).get(name) or {}).get("n", n))
    _save_grave(g)
    return f"{name} is back in the book; it needs {BURY_AFTER} new handoffs before it can be buried again"


def forced() -> str:
    name = os.environ.get("DECK_POLICY") or str(store.config().get("sched_policy") or "")
    return name if name in BY_NAME else ""


def choose(state: dict, force: str = "") -> tuple:
    """(algorithm name, why) for a state."""
    if force:
        return force, "forced by sched_policy"
    buried = graveyard()["buried"]
    for p in BOOK:
        if p["name"] in buried:
            continue
        if p["when"] and all(state.get(axis) in names for axis, names in p["when"].items()):
            return p["name"], p["why"]
    return DEFAULT, "no rule matched: Deck's first rule, shortest job first aged by the wait"


def order(ram: dict, waiting: list, t: float) -> tuple:
    """(ordered waiting list, algorithm name, why). Max's instructions go first under every algorithm."""
    name, why = choose(conditions(ram, waiting, t), forced())
    ranked = taxed(ram, BY_NAME[name]["order"](ram, list(waiting), t))
    return sorted(ranked, key=lambda w: not ram["inbox"].get(w)), name, why


def tally(ram: dict, name: str, waited: float) -> None:
    st = ram.setdefault("route", {}).setdefault("stats", {}).setdefault(name, {"n": 0, "wait": 0.0, "max": 0.0})
    st["n"] += 1
    st["wait"] = round(st["wait"] + waited, 1)
    st["max"] = round(max(st["max"], waited), 1)
    if st["n"] % 5 == 0:  # the graveyard is weighed every 5th handoff of an algorithm, not on every switch
        gone = bury_check(ram["route"]["stats"], time.time())
        if gone:
            ram["route"].setdefault("buried_log", []).append(gone)


def policy_lines(ram: dict, t: float) -> list:
    waiting = [w for w in ram.get("slot", {}).get("waiting", [])]
    state = conditions(ram, waiting, t)
    name, why = choose(state, forced())
    out = [f"algorithm now: {name} ({why})",
           "state: " + ", ".join(f"{k} {v}" for k, v in state.items())]
    stats = (ram.get("route") or {}).get("stats") or {}
    for p in BOOK:
        st = stats.get(p["name"])
        when = " and ".join(f"{k} {'/'.join(v)}" for k, v in p["when"].items()) if p["when"] else "only when forced"
        out.append(f"  {p['name']:13} when {when}" + (f"  | {st['n']} handoffs, mean wait {st['wait'] / st['n']:.0f}s,"
                                                       f" max {st['max']:.0f}s" if st else ""))
    for name, b in graveyard()["buried"].items():
        out.append(f"  buried: {name} (mean wait {b['mean']:.0f}s over {b['n']} handoffs, best was {b['best']:.0f}s);"
                   f" deck route unbury {name}")
    return out


# ---------------- 2. model routing ----------------

LEDGER = "routes.jsonl"
MIN_RUNS = 3
ARMS = ["haiku", "sonnet", "opus"]   # cheapest first; an arm is MODEL or MODEL:EFFORT
KINDS = {
    "bugfix": "fix bug broken error crash fails failing regression wrong traceback exception",
    "feature": "add build implement feature new command support create make",
    "review": "review audit check pr diff inspect critique",
    "research": "research find compare investigate explore why how options survey",
    "chore": "rename format lint bump update upgrade move tidy clean docs typo",
    "quick": "what where which show list status quick one-line",
}
WORD = re.compile(r"[a-z0-9]+")


def kinds() -> dict:
    extra = store.config().get("route_kinds") or {}
    return {**KINDS, **{k: str(v) for k, v in extra.items() if isinstance(k, str)}}


def arms() -> list:
    got = store.config().get("route_arms")
    return [str(x) for x in got] if isinstance(got, list) and got else list(ARMS)


def stem(w: str) -> str:
    """fixes, fixed, fixing -> fix; renamed, rename -> renam: one form per word, so a kind's vocabulary matches how
    tasks are written. A stem keeps at least 3 letters."""
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[:-len(suf)]
            break
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


def kind_of(text: str) -> str:
    """The kind whose words (stemmed, the kind's own name included) the text uses most; ties go to the kind listed
    first; no word at all: general."""
    words = {stem(w) for w in WORD.findall(text.lower())}
    best, hits = "general", 0
    for k, vocab in kinds().items():
        n = len(words & {stem(w) for w in vocab.split() + [k]})
        if n > hits:
            best, hits = k, n
    return best


def split(arm: str) -> tuple:
    model, _, effort = arm.partition(":")
    return model, effort


def ledger() -> list:
    p = store.path(LEDGER)
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def mark(kind: str, arm: str, verdict: str, cost: float = 0.0, by: str = "max") -> dict:
    verdict = verdict.upper()
    if verdict not in ("RIGHT", "WRONG"):
        raise ValueError("verdict is right or wrong")
    row = {"t": round(time.time(), 1), "kind": kind, "arm": arm, "verdict": verdict, "cost": float(cost), "by": by}
    with open(store.path(LEDGER), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return row


def table(rows: list, kind: str) -> dict:
    """{arm: {runs, right, wrong, mean}} for one kind."""
    out = {}
    for r in rows:
        if r.get("kind") != kind:
            continue
        a = out.setdefault(r.get("arm", "?"), {"runs": 0, "right": 0, "wrong": 0, "cost": 0.0})
        a["runs"] += 1
        a["right" if r.get("verdict") == "RIGHT" else "wrong"] += 1
        a["cost"] += float(r.get("cost") or 0)
    for a in out.values():
        a["mean"] = a["cost"] / a["runs"]
    return out


def rate(v: dict) -> float:
    """An arm's right rate as the Beta(right+1, wrong+1) mean, the prior deck/learn.py's routers use: one wrong run
    lowers it, it never rules an arm out for good."""
    return (v["right"] + 1) / (v["runs"] + 2)


def pick(text_or_kind: str, rows: list | None = None) -> dict:
    """{kind, arm, model, effort, how, why}. Thompson sampling, as deck/learn.py's r_thompson: each arm's right rate
    is drawn from Beta(right+1, wrong+1); the best draw wins, and within learn.TIE of it the cheapest (ladder order).
    Seeded by the kind and the ledger's length, so one history gives one answer. how: route when the draw agrees with
    the best mean rate, explore when it does not. Every arm keeps a chance while its evidence is thin."""
    import random
    from deck.sessions.learn import TIE
    kind = text_or_kind if text_or_kind in kinds() or text_or_kind == "general" else kind_of(text_or_kind)
    tab = table(ledger() if rows is None else rows, kind)
    ladder = arms() + sorted(a for a in tab if a not in arms())
    zero = {"runs": 0, "right": 0, "wrong": 0}
    st = {a: tab.get(a) or zero for a in ladder}

    def best_of(p: dict) -> str:
        top = max(p.values())
        return next(a for a in ladder if p[a] >= top - TIE)
    rng = random.Random(f"{kind}|{sum(v['runs'] for v in tab.values())}")
    arm = best_of({a: rng.betavariate(v["right"] + 1, v["wrong"] + 1) for a, v in st.items()})
    greedy = best_of({a: rate(v) for a, v in st.items()})
    v = st[arm]
    how = "route" if arm == greedy else "explore"
    why = (f"right rate {rate(v):.0%} over {v['runs']} runs" if v["runs"] else "no runs yet") + (
        "" if how == "route" else f"; best by rate so far: {greedy} ({rate(st[greedy]):.0%})")
    model, effort = split(arm)
    return {"kind": kind, "arm": arm, "model": model, "effort": effort, "how": how, "why": why}


def table_lines(rows: list | None = None) -> list:
    rows = ledger() if rows is None else rows
    out = []
    for kind in sorted({r.get("kind", "?") for r in rows}):
        out.append(kind)
        for arm, v in sorted(table(rows, kind).items()):
            out.append(f"    {arm:14} runs {v['runs']:<3} right {v['right']:<3} wrong {v['wrong']:<3} mean ${v['mean']:.4f}")
        got = pick(kind, rows)
        out.append(f"    ROUTE: {got['arm']} ({got['how']}: {got['why']})")
    return out or [f"no outcomes yet. deck route mark KIND ARM right|wrong [--cost USD]  (arms: {', '.join(arms())})"]


# ---------------- 3. every dial, every task: routers, a meta-router, the ledger ----------------
# deck/sessions/dials.py lists the dials, deck/sessions/learn.py the routers, deck/sessions/meta.py who acts, deck/sessions/ledger.py the outcomes,
# deck/sessions/replies.py the preventable replies, deck/sessions/meter.py the real meter, deck/sessions/teacher.py the model's picks.

OPEN = "route_open.json"     # decisions of tasks still running: {key: decision}
NOW_DIR = "route_now"        # per session, the live dials' values: tiny files the hot paths read without imports
SAID = "route_said.jsonl"    # Max's last messages (repeat detection across sessions and rebirths)
RISKY = re.compile(r"\b(refactor|migrat\w*|schema|architect\w*|redesign|rewrite|database|security|auth\w*|delete|"
                   r"release|deploy\w*|concurren\w*|protocol|api)\b", re.I)
TRIVIAL = re.compile(r"\b(typo|rename|format|comment|readme|docs?|bump|one[- ]line|spelling|whitespace)\b", re.I)


def risk_of(text: str) -> str:
    """autotrade factory/risk.py classify, by the task's words (files are not known yet): architecture, trivial,
    or normal."""
    if RISKY.search(text or ""):
        return "architecture"
    if TRIVIAL.search(text or ""):
        return "trivial"
    return "normal"


def _open() -> dict:
    return store._read_json(store.path(OPEN), {}) or {}


def _cell_key(kind: str, dial: str) -> str:
    return f"{kind}|{dial}"


def pinned(s: dict, kind: str, dial: str):
    p = s.get("pins") or {}
    for k in (_cell_key(kind, dial), _cell_key("*", dial)):
        if k in p:
            return p[k]
    return None


def explored_share(rows: list, last: int = 50) -> float:
    tail = [r for r in rows if r.get("route")][-last:]
    return sum(1 for r in tail if r.get("explored")) / len(tail) if tail else 0.0


def _focus(eligible: list, kind: str, H) -> str:
    """The one dial a task may explore: the first (learning order: dials.FIRST, then the rest) with a value next to
    its fixed rule tried fewer than 3 times in this kind; else the one whose least-tried neighbour has the fewest
    rows. Deterministic, so the logged odds are exact; the whole budget goes where learning is youngest."""
    from deck.sessions import dials
    order = [d for d in dials.FIRST if d in eligible] + [d for d in eligible if d not in dials.FIRST]
    best, low = "", None
    for d in order:
        st = H.stats(d, kind)
        base = dials.fixed(d, kind)
        n = min((st[v]["n"] for v in dials.options(d) if dials.near(d, base, v)), default=0)
        if n < 3:
            return d
        if low is None or n < low:
            best, low = d, n
    return best


SWITCH_COST = 0.15   # inertia: a learner must favour a new model/effort by this much probability to leave the current
STEADY = ("model", "effort")


def vetoed(s: dict, kind: str, dial: str, now: float | None = None) -> set:
    """Values Max vetoed for this kind (or every kind, '*') whose time is not up (deck route veto)."""
    now = time.time() if now is None else now
    v = s.get("vetoes") or {}
    return {x for k in (_cell_key(kind, dial), _cell_key("*", dial)) for x, until in (v.get(k) or {}).items()
            if until > now}


def _unveto(d: str, v, banned: set):
    """The nearest allowed value to v (cheaper first on a tie); v itself when every value is banned."""
    from deck.sessions import dials
    o = dials.options(d)
    if str(v) not in banned:
        return v
    i = o.index(v) if v in o else 0
    for k in range(1, len(o)):
        for j in (i - k, i + k):
            if 0 <= j < len(o) and str(o[j]) not in banned:
                return o[j]
    return v


COOL_HALF, COOL_FLOOR = 200, 0.25   # annealing: exploration halves every 200 tasks of a kind, never below a quarter


def cooling(task_no: int) -> float:
    return max(COOL_FLOOR, 0.5 ** (task_no / COOL_HALF))


def difficulty(rows: list, kind: str) -> int:
    """The difficulty dial: +1 when 2 of this kind's last 3 graded tasks were wrong, -1 after 5 right in a row, else 0.
    It moves only the fixed rule; learners already read the same evidence."""
    from deck.sessions import ledger
    g = [ledger.right(r) for r in rows if r.get("kind") == kind]
    g = [x for x in g if x is not None]
    if len(g) >= 3 and sum(1 for x in g[-3:] if x == 0.0) >= 2:
        return 1
    if len(g) >= 5 and all(x == 1.0 for x in g[-5:]):
        return -1
    return 0


def decide(text: str, key: str = "", ctx: dict | None = None, rows: list | None = None, rng=None,
           only: list | None = None) -> dict:
    """A route for one task: every dial's value, the odds it had, the router that acted and why. Pure code.
    ctx: cache_warm, ctx_tokens, current {model, effort}, bloated. Saved as an open decision under key."""
    from deck.sessions import dials, learn, meta, teacher
    ctx = dict(ctx or {})
    rows = ledger_rows() if rows is None else rows
    rng = rng or random.Random()
    s = meta.state()
    kind, risk = kind_of(text), risk_of(text)
    H = learn.Hist(rows)
    from deck.sessions import ledger
    H.priors = ledger.priors()
    sw = s["switches"]
    task_no = sum(1 for r in rows if r.get("kind") == kind)
    q = float(os.environ.get("DECK_ROUTE_EXPLORE") or sw.get("explore", 0.10))
    q *= cooling(task_no)  # simulated annealing: a kind explores less as its evidence grows
    budget_ok = explored_share(rows) < q
    names = only or dials.ORDER
    eligible = [d for d in names if dials.D[d]["live"] and pinned(s, kind, d) is None and d not in sw.get("kill", [])
                and not sw.get("fixed_only") and risk != "architecture" and budget_ok and q > 0]
    focus = _focus(eligible, kind, H)
    lift = difficulty(rows, kind)
    current = ctx.get("current") or {}
    boss = bool(ctx.get("boss"))
    out = {"key": key, "ts": round(time.time(), 1), "text": (text or "")[:300], "kind": kind, "risk": risk,
           "route": {}, "odds": {}, "router": {}, "why": {}, "explored": [], "ctx": ctx}
    for d in names:
        dctx = {**ctx, "dial": d, "kind": kind, "risk": risk, "text": text or "", "model_picks": sw.get("model_picks")}
        pin = pinned(s, kind, d)
        if pin is not None and pin in dials.options(d):
            out["route"][d], out["odds"][d], out["router"][d], out["why"][d] = pin, 1.0, "pin", "pinned by the user"
            continue
        banned = {str(x) for x in vetoed(s, kind, d)}
        if sw.get("fixed_only") or d in sw.get("kill", []) or not dials.D[d]["live"]:
            v = dials.fixed(d, kind, risk)
            u = _unveto(d, v, banned)
            out["route"][d], out["odds"][d], out["router"][d] = u, 1.0, "fixed" if u == v else "veto"
            out["why"][d] = "fixed rule" + ("" if dials.D[d]["live"] else " (logged, not wired yet)") \
                + (f"; {v} vetoed by the user" if u != v else "")
            continue
        c = meta.cell(s, kind, d)
        name = meta.acting(c, task_no)
        if c.get("fixed_at") is not None and name == "fixed":
            name = f"fixed@{c['fixed_at']}"
        dist = meta.router_dist(name, dctx, H)
        notes = []
        if boss and d in STEADY:  # boss fight: the strongest allowed value, whatever the router says
            dist = learn.onehot(dials.options(d), _unveto(d, dials.options(d)[-1], banned))
            notes.append("boss fight: the strongest")
        if name == "fixed" and lift and d in STEADY:  # difficulty dial: the fixed rule a step up or down
            base = max(dist, key=dist.get)
            dist = learn.onehot(dials.options(d), dials.step(d, base, lift))
            notes.append(f"difficulty {'+1 after wrong answers' if lift > 0 else '-1 after clean passes'}")
        if banned:  # veto: Max's banned values get no chance; their share goes to the rest
            kept = {v: (0.0 if str(v) in banned else p) for v, p in dist.items()}
            if sum(kept.values()) > 0:
                dist = learn.norm(kept)
            else:
                dist = learn.onehot(dials.options(d), _unveto(d, max(dist, key=dist.get), banned))
            notes.append("vetoed: " + ", ".join(sorted(banned)))
        if d == focus:  # exploration: one step from the champion's pick, untried values first (novelty)
            mode = max(dist, key=dist.get)
            nov = learn.r_novelty({**dctx}, H)
            near = {v: (p if dials.near(d, mode, v) and v != mode else 0.0) for v, p in nov.items()}
            near = learn.norm(near) if sum(near.values()) else learn.onehot(dials.options(d), mode)
            dist = {v: dist.get(v, 0) * (1 - q) + q * near.get(v, 0) for v in dials.options(d)}
        cur = current.get(d)
        if d in STEADY and not boss and d != focus and cur in dist and str(cur) not in banned:  # inertia: stay unless it pays
            mode = max(dist, key=dist.get)
            if mode != cur and dist[mode] - dist[cur] < SWITCH_COST:
                dist = learn.onehot(dials.options(d), cur)
                notes.append(f"inertia: stays {cur}")
        vals = list(dist)
        x, acc, v = rng.random(), 0.0, vals[-1]
        for k in vals:
            acc += dist[k]
            if x <= acc:
                v = k
                break
        pb = (c.get("p_best") or {}).get(name)
        out["route"][d], out["odds"][d], out["router"][d] = v, round(max(dist.get(v, 0), 1e-6), 6), name
        mode = max(dist, key=dist.get)
        if v != mode:
            out["explored"].append(d)
        out["why"][d] = (f"{name}" + (f" (P(best) {pb:.0%}" if pb is not None else " (no evidence yet")
                         + f", {c.get('rows', 0)} rows, {c.get('status', 'learning')})"
                         + (" exploring" if v != mode else "") + "".join(f"; {n}" for n in notes))
    # forecast: cost of the chosen model on this kind; reply risk from the learned dials' chances
    st = H.stats("model", kind)
    mv = out["route"].get("model", "opus")
    chance = []
    for d in dials.FIRST:
        if d in out["route"]:
            sd = H.stats(d, kind).get(out["route"][d]) or {"a": 0, "b": 0}
            chance.append((sd["a"] + 1) / (sd["a"] + sd["b"] + 2))
    out["forecast"] = {"cost": round(st.get(mv, {}).get("cost", 0.0), 4),
                       "reply_risk": round(1 - min(chance) if chance else 0.5, 3)}
    # the model teacher: only when code is unsure and it pays
    c = meta.cell(s, kind, "model")
    pbm = (c.get("p_best") or {}).get(out["router"].get("model"), 0.0)
    saving = out["forecast"]["reply_risk"] * reply_usd(rows) * (1 - pbm)
    ok, why = teacher.allowed(pbm, bool(sw.get("model_picks")), saving)
    out["teacher"] = {"ask": ok, "why": why}
    if key:
        with store.lock("route.lock"):
            op = _open()
            op[key] = out
            store._write_json(store.path(OPEN), op)
        write_now(key, out["route"])
    return out


def ledger_rows() -> list:
    from deck.sessions import ledger
    return ledger.rows()


def write_now(key: str, route: dict) -> None:
    from deck.sessions import dials
    d = store.path(NOW_DIR)
    os.makedirs(d, exist_ok=True)
    live = {k: v for k, v in route.items() if dials.D.get(k, {}).get("live")}
    store._write_json(os.path.join(d, re.sub(r"[^A-Za-z0-9_-]", "_", key)[:80] + ".json"), live)


def value(key: str, dial: str, default=None):
    """The value a running task's route gave this dial (default when it has none)."""
    got = store._read_json(os.path.join(store.path(NOW_DIR), re.sub(r"[^A-Za-z0-9_-]", "_", key)[:80] + ".json"), {})
    return got.get(dial, default) if isinstance(got, dict) else default


def ruled(key: str, dial: str, setting: str, default, most=None):
    """value(), for a dial that the user has a setting for too: their word counts, pinned for this kind of task or set in
    the config, before what a router picks. most: a pick may be stricter than this, not looser."""
    got, own = value(key, dial, default), store.config().get(setting)
    if ((opened(key) or {}).get("router") or {}).get(dial) == "pin":
        return got
    return own if own is not None else got if most is None else min(got, most)


def safe(key: str, dial: str, default):
    """value(), but never raises and never returns None: the hot paths (live link, pool) read dials through this."""
    try:
        v = value(key, dial, default)
        return default if v is None else v
    except (OSError, ValueError, TypeError):
        return default


def opened(key: str) -> dict | None:
    return _open().get(key)


def immune(found: list, kind: str) -> list:
    """Immune memory (#32): a correction Max typed a second time becomes a note pinned to every card of this kind of
    task (deck/handoff/card.py). Returns the keys pinned."""
    keys = []
    for f in found:
        if f["kind"] in ("correct", "claim") and "said before" in f.get("signs", []):
            k = f"immune-{f['key']}"
            try:
                from deck.base import core
                core.change("note_set", key=k, text=f["text"], tags=["immune", f"kind:{kind}"], who="deck")
                keys.append(k)
            except Exception as e:  # noqa: BLE001 a ledger row is never lost for a pin
                from deck.base import errlog
                errlog.note("immune pin", e, quiet=True)
    return keys


def remember_said(texts: list) -> None:
    from deck.sessions import replies
    mine = [t for t in texts if replies.typed(t)]
    if not mine:
        return
    p = store.path(SAID)
    old = []
    if os.path.isfile(p):
        old = pathlib.Path(p).read_text(encoding="utf-8").splitlines()[-200:]
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(old + [json.dumps(t[:400]) for t in mine][-200:]) + "\n")


def said_before() -> list:
    p = store.path(SAID)
    if not os.path.isfile(p):
        return []
    out = []
    for ln in pathlib.Path(p).read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def reply_usd(rows: list) -> float:
    """The measured exchange rate: what one preventable reply costs in meter, from the ledger (the extra cost of
    tasks that needed replies over those that did not, per reply). 0.5 until there are 5 of each."""
    from deck.sessions import ledger
    ok = [float(r.get("cost_list_usd") or 0) for r in rows if ledger.right(r) == 1.0 and r.get("cost_list_usd") is not None]
    bad = [(float(r.get("cost_list_usd") or 0), float(r.get("preventable") or 1)) for r in rows
           if ledger.right(r) == 0.0 and r.get("cost_list_usd") is not None]
    if len(ok) < 5 or len(bad) < 5:
        return 0.5
    extra = sum(c for c, _ in bad) / len(bad) - sum(ok) / len(ok)
    per = sum(n for _, n in bad) / len(bad) or 1
    return round(max(extra / per, 0.01), 4)


def close(key: str, transcript: str = "", start: int = 0, result: dict | None = None, ram: dict | None = None,
          refresh: bool = True) -> dict | None:
    """A task ended: measure it, find Max's preventable replies, write the ledger row (GithubMaster's bench shape),
    feed the live tests and decline alarms, then re-score the routers of its kind."""
    from deck.sessions import ledger, meta, meter, replies
    home = store.home()  # runs on a thread: a test can end (and restore the real DECK_HOME) before it is done
    with store.lock("route.lock"):
        op = _open()
        dec = op.pop(key, None)
        if dec is not None:
            store._write_json(store.path(OPEN), op)
    if dec is None:
        return None
    m = ledger.measure(transcript, start) if transcript else {}
    turns = m.get("turns_list") or []
    found = replies.classify(turns, said_before())
    immune(found, dec["kind"])
    remember_said([t["text"] for t in turns if t.get("who") == "max"])
    prev = replies.calibrate(found)
    result = result or {}
    cost = result.get("cost") if result.get("cost") is not None else m.get("cost_list_usd", 0.0)
    if result.get("failed"):
        verdict = "WRONG"
    elif not turns and result:
        verdict = "RIGHT"  # a warm worker's task: no reply from Max possible; graded provisionally
    else:
        verdict = "RIGHT" if prev < 0.5 else "WRONG"
    route = dec["route"]
    ctx = dec.get("ctx") or {}
    row = {"repo": ctx.get("cwd", ""), "arm": f"{route.get('model', '')}:{route.get('effort', '')}",
           "model": route.get("model", ""), "sheet": "deck:" + dec["kind"], "q": ledger.sha(dec.get("text", "")),
           "verdict": verdict, "in": m.get("in", 0), "out": m.get("out", 0), "cache_read": m.get("cache_read", 0),
           "cache_write": m.get("cache_write", 0), "cache_write_1h": m.get("cache_write_1h", 0),
           "turns": m.get("turns", 0), "tool_calls": m.get("tool_calls", 0), "tools": m.get("tools", {}),
           "subagents": m.get("subagents", 0), "compactions": m.get("compactions", 0),
           "cost_list_usd": round(float(cost or 0), 6), "models": m.get("models", {}),
           "plan_used": meter.now(ram) if ram else ctx.get("plan_used", {}), "pieces_sha": ledger.sha(route),
           "stop": result.get("stop", "completed"), "kind": dec["kind"], "risk": dec["risk"], "route": route,
           "odds": dec["odds"], "router": dec["router"], "explored": dec.get("explored", []),
           "forecast": dec.get("forecast", {}), "text": dec.get("text", ""),
           "replies": {k: sum(1 for f in found if f["kind"] == k) for k in {f["kind"] for f in found}},
           "found": found[:10], "preventable": prev, "blame": replies.blame(found),
           "meter_before": ctx.get("plan_used", {}), "pressure": ctx.get("pressure", 0),
           "cache_warm": ctx.get("cache_warm", False), "ctx_tokens": ctx.get("ctx_tokens", 0),
           "current": ctx.get("current", {}), "by": "code"}
    if not turns and result and not result.get("failed"):
        row["w"] = 0.5
        row["provisional"] = True
    f = row["forecast"]
    if f:
        row["forecast_err"] = {"brier": round((f.get("reply_risk", 0.5) - (0.0 if verdict == "RIGHT" else 1.0)) ** 2, 4),
                               "cost_ratio": round((row["cost_list_usd"] + 1e-4) / (f.get("cost", 0) + 1e-4), 3)}
    if store.home() != home:  # DECK_HOME changed while this ran: writing now put a test's rows in the real ~/.deck
        return row
    ledger.write(row)
    s = meta.state()
    for d in route:
        meta.after(dec["kind"], d, row, s)
    if store.home() != home:
        return row
    meta.save(s)
    if refresh:
        refresh_kind(dec["kind"])
    try:
        os.remove(os.path.join(store.path(NOW_DIR), re.sub(r"[^A-Za-z0-9_-]", "_", key)[:80] + ".json"))
    except OSError:
        pass
    return row


def refresh_kind(kind: str, only: list | None = None) -> None:
    """Re-score the routers of one kind on the dials that are learning (live, 5+ scored rows)."""
    from deck.sessions import dials, meta
    rows = ledger_rows()
    s = meta.state()
    for d in only or [d for d in dials.ORDER if dials.D[d]["live"]]:
        meta.refresh(kind, d, rows, s)
    meta.save(s)


def lines(rows: list | None = None) -> list:
    """deck route table: per kind, each learning dial's champion, status and value."""
    from deck.sessions import dials, meta
    rows = ledger_rows() if rows is None else rows
    s = meta.state()
    out = []
    for kind in sorted({r.get("kind", "general") for r in rows if r.get("route")} | set(KINDS)):
        cells = [(d, s["cells"].get(f"{kind}|{d}")) for d in dials.ORDER if dials.D[d]["live"]]
        shown = [(d, c) for d, c in cells if c]
        if not shown:
            continue
        out.append(kind)
        for d, c in shown:
            out.append(f"    {d:14} {c.get('champion', 'fixed'):16} {c.get('status', 'learning'):10} rows {c.get('rows', 0)}")
    return out


def view(rows: list | None = None, ram: dict | None = None) -> dict:
    """Everything the Deck window's Routes tab shows, as plain data (no window needed to test it)."""
    from deck.sessions import dials, meta, meter, replies, teacher
    rows = ledger_rows() if rows is None else rows
    s = meta.state()
    kinds_seen = sorted({r.get("kind", "general") for r in rows if r.get("route")} | set(KINDS) | {"general"})
    table = []
    for k in kinds_seen:
        cells = {}
        for d in dials.ORDER:
            c = s["cells"].get(f"{k}|{d}") or {}
            pin = pinned(s, k, d)
            champ = c.get("champion", "fixed")
            val = pin if pin is not None else (c.get("fixed_at") if champ == "fixed" and c.get("fixed_at") is not None
                                               else None)
            last = next((r["route"][d] for r in reversed(rows) if r.get("kind") == k and d in (r.get("route") or {})), None)
            cells[d] = {"value": val if val is not None else (last if last is not None else dials.fixed(d, k)),
                        "pinned": pin is not None, "rows": c.get("rows", 0), "router": champ,
                        "status": "pinned" if pin is not None else c.get("status", "learning" if dials.D[d]["live"] else "not wired"),
                        "p_best": (c.get("p_best") or {}).get(champ)}
        table.append({"kind": k, "cells": cells})
    eco = []
    for key, c in sorted(s["cells"].items()):
        k, d = key.split("|", 1)
        if not c.get("rows") and not c.get("test"):
            continue
        sh = sorted((c.get("shares") or {}).items(), key=lambda kv: -kv[1])[:3]
        eco.append({"kind": k, "dial": d, "champion": c.get("champion"), "status": c.get("status", "learning"),
                    "rows": c.get("rows", 0), "shares": sh, "p_best": c.get("p_best", {}), "retired": c.get("retired", []),
                    "hybrids": c.get("hybrids", []), "pbo": c.get("pbo"), "half_life": c.get("half_life"),
                    "ladder": c.get("ladder", {}), "test": c.get("test"), "fallback": c.get("fallback"),
                    "fixed_at": c.get("fixed_at"), "value": c.get("value", {})})
    trs = teacher.rows()
    calls = [r for r in trs if r.get("type") == "call"]
    by_day = {}
    for r in calls:
        day = time.strftime("%Y-%m-%d", time.localtime(r.get("ts", 0)))
        by_day[day] = by_day.get(day, 0) + 1
    met = {"five_hour": meter.forecast(ram or {}, "five_hour"), "seven_day": meter.forecast(ram or {}, "seven_day")} if ram else {}
    graded = [r for r in rows if r.get("forecast_err")]
    return {"dials": [{"name": d, **{k: v for k, v in dials.D[d].items() if k != "name"}} for d in dials.ORDER],
            "table": table, "ecology": eco, "lineage": s["lineage"][-40:], "switches": s["switches"],
            "ledger": [r for r in rows if r.get("route")][-60:], "meter": met,
            "teacher": {"today": teacher.spent_today(trs), "calls": len(calls), "by_day": sorted(by_day.items())[-14:],
                        "apprentice": {d: teacher.status(d, trs) for d in teacher.ASKS}},
            "reply_usd": reply_usd(rows), "precision": replies.precision(),
            "explored": explored_share(rows),
            "forecast": {"n": len(graded), "brier": round(sum(r["forecast_err"]["brier"] for r in graded) / len(graded), 4)
                         if graded else None}}


def whatif(kind: str, dial: str, router: str, rows: list | None = None) -> dict:
    """Replay the ledger under one router: its scored value next to the champion's and the fixed rule's (zero
    tokens; importance-weighted, so only rows whose odds were logged count)."""
    from deck.sessions import ledger, meta
    rows = ledger_rows() if rows is None else rows
    s = meta.state()
    champ = meta.cell(s, kind, dial).get("champion", "fixed")
    names = list(dict.fromkeys([router, champ, "fixed"]))
    con = meta.contributions(rows, kind, dial, names, ledger.priors())
    return {"rows": len(con[router]), **{n: meta.snips(con[n]) for n in names}}
