"""The meta-router: which router acts, per task kind and dial. Pure code; state in DECK_HOME/route_meta.json.

Scoring at zero tokens: every ledger row logs the odds its route had, so any router is scored on old rows by
self-normalised importance weighting (SNIPS): V = sum(w r) / sum(w), w = router's chance of the logged value /
the logged odds (clipped at CLIP). No router is run on Claude; no shadow tournament.

Who acts (Max's R6, "eyeball it unless too close"):
- SETTLED (GithubMaster nextGHM judge): a router with P(best) >= 0.95 by bootstrap, or expected loss under 1% of
  the best value, becomes champion at once.
- TOO CLOSE: P(best) between 0.60 and 0.95. Deck runs a live test: champion and challenger take turns on this
  kind's tasks; a Bernoulli SPRT (autotrade skill-library sprt-sequential) stops it once the evidence is enough;
  inconclusive after TEST_MAX tasks keeps the champion.
- DECLINE: a one-sided Bernoulli CUSUM on the champion's results (autotrade primordial-soup pulse.py, threshold
  set by simulating flat streams) retires a fading champion. Two alarms in a row: the fixed rule acts (safety net)
  until a test clears a challenger.

The population (autotrade primordial-soup ecology): every router holds a share per kind and dial; shares move by
replicator dynamics on V with a floor, so none starves. A router at the floor for RENT refreshes is retired to a
log (never deleted; Max can bring it back). The two best routers are crossed into a hybrid that is kept only if it
beats both parents (signal-fusion vigor). Numeric dials' fixed rule is hill-climbed: a neighbour value is kept
only when it wins on both the dev half and the holdout half of the rows (prompt-colosseum evolve).

Guards against luck: a learned router must beat its shuffled-label twin (apprentice.py exam) before it may act;
CSCV/PBO (autotrade cscv_signature) refuses a "best router" that is the luckiest of many; routers are ranked by the
strongest null they beat (mate-choice null ladder); how far back evidence counts comes from the edge's half-life
(edge_rot).
"""
import itertools
import math
import random
import time

from deck.sessions import dials, learn, ledger
from deck.base import store

FILE = "route_meta.json"
CLIP = 20.0
BOOT = 200
SETTLED_BEST, SETTLED_RISK, CLOSE = 0.95, 0.01, 0.60
TEST_MAX = 60
FLOOR_SHARE, ETA, RENT = 0.02, 5.0, 5
LEARN_AT = 20       # rows of a dial before learning acts on it (R9)
DAMP = 10           # damping: a settled promotion waits until this many rows came in since the cell's last change
MAX_ROWS = 150      # rows scored per refresh (newest), cut further by the half-life window
NULLS = ("uniform", "shuffled", "fixed")


def state() -> dict:
    s = store._read_json(store.path(FILE), {}) or {}
    s.setdefault("cells", {})
    s.setdefault("lineage", [])
    s.setdefault("pins", {})
    s.setdefault("switches", {"model_picks": False, "explore": 0.10, "fixed_only": False, "kill": []})
    return s


def save(s: dict) -> None:
    s["lineage"] = s["lineage"][-500:]
    store._write_json(store.path(FILE), s)


def cell(s: dict, kind: str, dial: str) -> dict:
    c = s["cells"].setdefault(f"{kind}|{dial}", {})
    c.setdefault("champion", "fixed")
    c.setdefault("shares", {})
    c.setdefault("retired", [])
    c.setdefault("hybrids", [])
    c.setdefault("alarms", 0)
    c.setdefault("fallback", False)
    c.setdefault("floor_runs", {})
    return c


def pool(c: dict) -> list:
    names = [n for n in learn.ROUTERS if n not in c["retired"]] + [h for h in c["hybrids"] if h not in c["retired"]]
    if c.get("fixed_at") is not None:
        names.append(f"fixed@{c['fixed_at']}")
    return names


def router_dist(name: str, ctx: dict, H) -> dict:
    o = dials.options(ctx["dial"])
    if name.startswith("fixed@"):
        raw = name[6:]
        v = next((x for x in o if str(x) == raw), None)
        return learn.onehot(o, v) if v is not None else learn.r_fixed(ctx, H)
    if name == "uniform":
        return {v: 1 / len(o) for v in o}
    return learn.dist(name, ctx, H)


# ---------------- scoring old rows ----------------

def ctx_of(r: dict, dial: str) -> dict:
    return {"dial": dial, "kind": r.get("kind", "general"), "risk": r.get("risk", "normal"), "text": r.get("text", ""),
            "cache_warm": bool(r.get("cache_warm")), "ctx_tokens": int(r.get("ctx_tokens") or 0),
            "pressure": float(r.get("pressure") or 0), "current": r.get("current") or {}, "bloated": r.get("bloated")}


def scored_rows(rows: list, kind: str, dial: str) -> list:
    return [(i, r) for i, r in enumerate(rows) if r.get("kind") == kind and isinstance(r.get("route"), dict)
            and dial in r["route"] and (r.get("odds") or {}).get(dial) and learn.credit(r, dial) is not None]


def contributions(rows: list, kind: str, dial: str, names: list, priors: dict | None = None,
                  shuffle_seed: int | None = None) -> dict:
    """{router: [(w, r)]} over this kind's rows for this dial, each router seeing only the rows before."""
    sr = scored_rows(rows, kind, dial)[-MAX_ROWS:]
    st = learn.Hist(rows).stats(dial, kind)
    cmax = max(x["cost"] for x in st.values()) or 1.0
    out = {n: [] for n in names}
    base = rows
    if shuffle_seed is not None:  # the twin: same rows, outcomes dealt at random
        rng = random.Random(shuffle_seed)
        fields = [{k: r.get(k) for k in ("verdict", "thumbs", "blame", "cost_list_usd")} for r in rows]
        rng.shuffle(fields)
        base = [{**r, **f} for r, f in zip(rows, fields)]
    for i, r in sr:
        H = learn.Hist(base[:i])
        H.priors = priors or {}
        ctx = ctx_of(r, dial)
        y = learn.reward(r, dial, cmax)
        p = float(r["odds"][dial])
        for n in names:
            pi = router_dist(n, ctx, H).get(r["route"][dial], 0.0)
            out[n].append((min(pi / max(p, 1e-6), CLIP), y))
    return out


def snips(pairs: list) -> float | None:
    sw = sum(w for w, _ in pairs)
    return sum(w * y for w, y in pairs) / sw if sw > 0 else None


def p_best(con: dict, boot: int = BOOT, seed: int = 7) -> tuple:
    """Bootstrap the rows: ({router: P(best)}, {router: expected loss vs the best})."""
    names = [n for n in con if con[n]]
    if not names:
        return {}, {}
    n = len(con[names[0]])
    rng = random.Random(seed)
    wins = dict.fromkeys(names, 0)
    loss = dict.fromkeys(names, 0.0)
    for _ in range(boot):
        idx = [rng.randrange(n) for _ in range(n)]
        vals = {k: (snips([con[k][i] for i in idx]) or 0.0) for k in names}
        top = max(vals.values())
        best = max(names, key=lambda k: (vals[k], -names.index(k)))
        wins[best] += 1
        for k in names:
            loss[k] += top - vals[k]
    return {k: wins[k] / boot for k in names}, {k: loss[k] / boot for k in names}


def pbo(con: dict, blocks: int = 8) -> float | None:
    """CSCV probability of backtest overfitting: share of half-splits where the in-sample winner ranks below the
    median out of sample. None with too few rows."""
    names = [n for n in con if con[n]]
    if len(names) < 2:
        return None
    n = len(con[names[0]])
    if n < blocks * 3:
        return None
    size = n // blocks
    vals = {k: [snips(con[k][b * size:(b + 1) * size]) or 0.0 for b in range(blocks)] for k in names}
    bad = tot = 0
    for ins in itertools.combinations(range(blocks), blocks // 2):
        outs = [b for b in range(blocks) if b not in ins]
        is_v = {k: sum(vals[k][b] for b in ins) for k in names}
        oos = {k: sum(vals[k][b] for b in outs) for k in names}
        win = max(names, key=lambda k: is_v[k])
        rank = sorted(names, key=lambda k: oos[k]).index(win) / (len(names) - 1)
        bad += rank < 0.5
        tot += 1
    return round(bad / tot, 3)


def half_life(pairs_ch: list, pairs_fixed: list, block: int = 10) -> float | None:
    """Edge rot: block means of the champion's edge over the fixed rule; a falling edge (slope beyond what 95% of
    shuffled orders give) has a half-life in rows. None: persistent or too short."""
    n = min(len(pairs_ch), len(pairs_fixed))
    if n < block * 4:
        return None
    adv = []
    for b in range(n // block):
        a = snips(pairs_ch[b * block:(b + 1) * block]) or 0.0
        f = snips(pairs_fixed[b * block:(b + 1) * block]) or 0.0
        adv.append(max(a - f, 1e-3))
    ys = [math.log(a) for a in adv]

    def slope(v):
        m = len(v)
        mx, my = (m - 1) / 2, sum(v) / m
        den = sum((i - mx) ** 2 for i in range(m))
        return sum((i - mx) * (y - my) for i, y in enumerate(v)) / den if den else 0.0

    s = slope(ys)
    rng = random.Random(3)
    null = sorted(slope(rng.sample(ys, len(ys))) for _ in range(200))
    if s < 0 and s < null[10]:
        return round(math.log(2) / -s * block, 1)
    return None


def cusum_h(p0: float, delta: float = 0.15, alpha: float = 0.05, steps: int = 200, sims: int = 300) -> float:
    """Threshold so a flat stream at p0 alarms within `steps` with chance <= alpha (pulse.py threshold)."""
    k = delta / 2
    rng = random.Random(int(p0 * 1000))
    tops = []
    for _ in range(sims):
        s = top = 0.0
        for _ in range(steps):
            x = 1.0 if rng.random() < p0 else 0.0
            s = max(0.0, s + (p0 - x) - k)
            top = max(top, s)
        tops.append(top)
    tops.sort()
    return tops[int((1 - alpha) * sims) - 1] + 1e-9


def sprt(xs: list, p0: float, p1: float, a: float = 0.1, b: float = 0.1) -> str:
    """Bernoulli SPRT on a stream of 0..1 credits: 'H1', 'H0' or 'go'."""
    p0, p1 = min(max(p0, 0.01), 0.98), min(max(p1, 0.02), 0.99)
    llr = 0.0
    up, lo = math.log((1 - b) / a), math.log(b / (1 - a))
    for x in xs:
        llr += x * math.log(p1 / p0) + (1 - x) * math.log((1 - p1) / (1 - p0))
        if llr >= up:
            return "H1"
        if llr <= lo:
            return "H0"
    return "go"


# ---------------- one refresh of one cell ----------------

def refresh(kind: str, dial: str, rows: list | None = None, s: dict | None = None) -> dict:
    """Re-score every router on this kind's rows for this dial; move shares; promote, test, retire, cross,
    hill-climb. Returns the cell. Called after a task of this kind closes (off every hook's path)."""
    rows = ledger.rows() if rows is None else rows
    own_s = s is None
    s = state() if own_s else s
    c = cell(s, kind, dial)
    srows = scored_rows(rows, kind, dial)
    c["rows"] = len(srows)
    if len(srows) < 5:
        if own_s:
            save(s)
        return c
    names = pool(c)
    con = contributions(rows, kind, dial, names + ["uniform"], ledger.priors())
    twin = contributions(rows, kind, dial, [n for n in names if n in learn.LEARNED], ledger.priors(),
                         shuffle_seed=len(rows)) if len(srows) >= LEARN_AT else {}
    V = {n: snips(con[n]) for n in con}
    c["value"] = {n: round(v, 4) for n, v in V.items() if v is not None}
    # luck guards
    c["exam"] = {n: (V.get(n) or 0) > (snips(twin[n]) or 0) + 0.01 for n in twin}
    pb = pbo({n: con[n] for n in names})
    c["pbo"] = pb
    hl = half_life(con.get(c["champion"], []), con.get("fixed", []))
    c["half_life"] = hl
    if hl:  # evidence older than two half-lives no longer counts
        keep = max(int(hl * 2), 20)
        con = {n: v[-keep:] for n, v in con.items()}
        V = {n: snips(con[n]) for n in con}
    # null ladder
    ladder = {}
    for n in names:
        beat = 0
        for null in NULLS:
            ref = V.get("uniform") if null == "uniform" else (snips(twin[n]) if null == "shuffled" and n in twin else V.get("fixed"))
            if ref is not None and (V.get(n) or 0) > ref + 0.01:
                beat += 1
        ladder[n] = beat
    c["ladder"] = ladder
    # population: replicator dynamics with a floor
    sh = {n: c["shares"].get(n, 1 / len(names)) for n in names}
    vbar = sum(sh[n] * (V.get(n) or 0) for n in names) / (sum(sh.values()) or 1)
    sh = {n: sh[n] * math.exp(ETA * ((V.get(n) or 0) - vbar)) for n in names}
    tot = sum(sh.values()) or 1
    sh = {n: max(v / tot, FLOOR_SHARE) for n, v in sh.items()}
    tot = sum(sh.values())
    c["shares"] = {n: round(v / tot, 4) for n, v in sh.items()}
    # who may act
    eligible = [n for n in names if c["exam"].get(n, True) and n != "uniform"]
    if len(srows) < LEARN_AT:
        eligible = [n for n in eligible if n not in learn.LEARNED]
    pbest, loss = p_best({n: con[n] for n in eligible})
    c["p_best"] = {n: round(v, 3) for n, v in pbest.items()}
    now = time.time()
    if pbest:
        top = max(pbest, key=pbest.get)
        vtop = max((V.get(n) or 0) for n in eligible) or 1e-9
        settled = pbest[top] >= SETTLED_BEST or (pbest[top] >= CLOSE and loss.get(top, 1) / abs(vtop) < SETTLED_RISK)
        lucky = pb is not None and pb > 0.5 and top in learn.LEARNED
        damped = len(srows) - c.get("changed_at_rows", -DAMP) < DAMP
        hold = False
        if top != c["champion"] and not c["fallback"]:
            if settled and not lucky and damped:  # damping: the champion changed too lately to change again
                hold = True
            elif settled and not lucky:
                s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "promote": top, "was": c["champion"],
                                     "p_best": pbest[top], "why": "settled"})
                c["champion"] = top
                c["changed_at_rows"] = len(srows)
                c.pop("test", None)
                c["alarms"] = 0
                c.pop("cusum", None)
            elif pbest[top] >= CLOSE and "test" not in c:
                c["test"] = {"challenger": top, "champion": c["champion"], "started": now, "xs": []}
        c["status"] = "damped" if hold else "settled" if settled else ("too close" if "test" in c else "learning")
    # rent and retire
    for n in names:
        if n == "fixed" or n == c["champion"]:
            continue
        if c["shares"].get(n, 0) <= FLOOR_SHARE * 1.01 and pbest.get(n, 0) == 0:
            c["floor_runs"][n] = c["floor_runs"].get(n, 0) + 1
            if c["floor_runs"][n] >= RENT:
                c["retired"].append(n)
                s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "retire": n, "why": f"at the floor {RENT} times"})
        else:
            c["floor_runs"][n] = 0
    # hybrid vigor: cross the two best non-hybrids once
    best2 = sorted([n for n in names if "+" not in n and not n.startswith("fixed@") and V.get(n) is not None],
                   key=lambda n: -V[n])[:2]
    if len(best2) == 2 and len(srows) >= LEARN_AT:
        h = "+".join(sorted(best2))
        tried = c.setdefault("crossed", [])
        if h not in c["hybrids"] and h not in tried:
            tried.append(h)
            vh = snips(contributions(rows, kind, dial, [h], ledger.priors())[h])
            if vh is not None and vh > max(V[best2[0]], V[best2[1]]):
                c["hybrids"].append(h)
                s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "hybrid": h, "value": round(vh, 4)})
    # hill-climb the fixed rule of a numeric dial: dev = even rows, holdout = odd rows
    if dials.D[dial]["numeric"] and len(srows) >= LEARN_AT:
        cur = c.get("fixed_at", dials.fixed(dial))
        for nb in (dials.step(dial, cur, -1), dials.step(dial, cur, +1)):
            if nb == cur:
                continue
            got = contributions(rows, kind, dial, [f"fixed@{cur}", f"fixed@{nb}"], ledger.priors())
            dev = [snips(got[n][0::2]) or 0 for n in (f"fixed@{cur}", f"fixed@{nb}")]
            hold = [snips(got[n][1::2]) or 0 for n in (f"fixed@{cur}", f"fixed@{nb}")]
            if dev[1] > dev[0] and hold[1] > hold[0]:
                c["fixed_at"] = nb
                s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "fixed_at": nb, "was": cur})
                break
    c["refreshed"] = now
    if own_s:
        save(s)
    return c


def acting(c: dict, task_no: int) -> str:
    """The router that acts on this task: the fixed rule under the safety net; champion and challenger by turns
    while a test runs; else the champion."""
    if c.get("fallback"):
        t = c.get("test")
        return t["challenger"] if t and task_no % 2 else "fixed"
    t = c.get("test")
    if t:
        return t["challenger"] if task_no % 2 else t["champion"]
    return c.get("champion", "fixed")


def after(kind: str, dial: str, row: dict, s: dict) -> None:
    """A task closed: feed the live test and the decline alarm of this cell."""
    if not dials.D.get(dial, {}).get("live"):
        return  # a dial not wired into Deck yet: logged, never learned
    c = cell(s, kind, dial)
    x = learn.credit(row, dial)
    if x is None:
        return
    who = (row.get("router") or {}).get(dial)
    now = time.time()
    t = c.get("test")
    if t and who in (t["challenger"], t["champion"]):
        t.setdefault("by", {}).setdefault(who, []).append(x)
        ch, cp = t["by"].get(t["challenger"], []), t["by"].get(t["champion"], [])
        p0 = (sum(cp) + 1) / (len(cp) + 2)
        verdict = sprt(ch, p0, min(p0 + 0.1, 0.99))
        if verdict == "H1":
            s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "promote": t["challenger"], "was": c["champion"],
                                 "why": f"live test SPRT: {len(ch)} tasks"})
            c["champion"], c["fallback"], c["alarms"] = t["challenger"], False, 0
            c["changed_at_rows"] = c.get("rows", 0)
            c.pop("test")
            c.pop("cusum", None)
        elif verdict == "H0" or len(ch) + len(cp) >= TEST_MAX:
            s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "kept": c["champion"], "over": t["challenger"],
                                 "why": "live test: " + ("challenger no better" if verdict == "H0" else "inconclusive")})
            c.pop("test")
    if who != c["champion"]:
        return
    cu = c.setdefault("cusum", {"xs": [], "s": 0.0})
    cu["xs"].append(x)
    if len(cu["xs"]) < 10:
        return
    base = cu["xs"][:min(100, len(cu["xs"]))]
    p0 = sum(base) / len(base)
    h = cu.get("h") if cu.get("p0") == round(p0, 2) else None
    if h is None:
        h = cusum_h(round(p0, 2))
        cu["p0"], cu["h"] = round(p0, 2), h
    cu["s"] = max(0.0, cu["s"] + (p0 - x) - 0.075)
    if cu["s"] > h:
        c["alarms"] += 1
        s["lineage"].append({"t": now, "cell": f"{kind}|{dial}", "alarm": c["champion"], "alarms": c["alarms"]})
        if c["champion"] != "fixed":
            c.setdefault("retired", []).append(c["champion"])
        c["champion"] = "fixed"
        c.pop("cusum", None)
        if c["alarms"] >= 2:
            c["fallback"] = True
    else:
        cu["xs"] = cu["xs"][-300:]
