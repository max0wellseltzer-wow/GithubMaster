"""Routers: each one, given a dial, the task and the ledger rows before it, returns a distribution over the dial's
values. Pure code, stdlib only. A distribution (not a single pick) is what lets the meta-router score every router
on old rows by importance weighting (deck/sessions/meta.py), at zero tokens.

The task score (Max's Q8, temporary): fewer preventable replies always wins; among values whose chance of needing
no reply is within TIE of the best, the lower cost wins. The usage meter is not a factor in any router (Max,
2026-12-07).

Per-dial credit: a WRONG row is charged to a dial by its blame share (deck/sessions/replies.py), so a repeat after a thin
handoff counts against `handoff`, not against `model`. A new task kind borrows evidence from the others until it
has BACKOFF rows of its own (autotrade primordial-soup ecology.py reactor_posteriors).

Sources: GithubMaster model_route (cheapest proven), skill-maestro thompson_pick (Beta(good+1, bad+1)),
lean_p hybrid (cheap first, escalate once), yieldGHM nearest/pick (quality floor 0.10), autotrade ecology
draw_object (novelty), changepoint, minimax-regret decide, factory/risk classify; LinUCB and EXP3 are new.
"""
import math
import random
import re

from deck.sessions import dials, ledger

TIE = 0.05          # chances of no reply within this of the best count as a tie: the cheaper wins
BACKOFF = 20        # rows of its own before a kind stops borrowing
MIN_RUNS = 3        # model_route's proof
FLOOR = 0.10        # yieldGHM's quality floor for nearest-task routing
DRAWS = 64          # Thompson draws to estimate its distribution
WORD = re.compile(r"[a-z0-9]+")
KIND_LIST = ["bugfix", "feature", "review", "research", "chore", "quick", "general"]
RISKS = ["trivial", "normal", "architecture"]


# ---------------- per-row credit ----------------

def credit(r: dict, dial: str) -> float | None:
    """This row's 'no preventable reply' for one dial, 0..1, or None when the row is not graded."""
    ok = ledger.right(r)
    if ok is None:
        return None
    if ok >= 1 or r.get("thumbs") in ("up", "down"):
        return ok
    bl = r.get("blame") or {}
    tot = sum(bl.values())
    if not tot:
        return ok  # no blame known: the whole task failed for every dial
    share = (bl.get(dial, 0) + bl.get("*", 0) * 0.2) / tot
    return 1 - min(share, 1.0)


def weight(r: dict) -> float:
    return float(r.get("w") or 1.0)


class Hist:
    """The ledger rows a decision may see (only rows before it), with cached per-dial stats."""

    def __init__(self, rows: list):
        self.rows = [r for r in rows if isinstance(r.get("route"), dict)]
        self._st = {}
        self.priors = {}

    def of(self, dial: str, kind: str = "") -> list:
        return [r for r in self.rows if dial in r["route"] and (not kind or r.get("kind") == kind)]

    def stats(self, dial: str, kind: str) -> dict:
        """{value: {a, b, n, cost}}: a = weighted no-reply credit, b = the rest, pooled per BACKOFF."""
        k = (dial, kind)
        if k in self._st:
            return self._st[k]
        own = self.of(dial, kind)
        lend = max(0.0, (BACKOFF - len(own)) / BACKOFF) * 0.5
        out = {v: {"a": 0.0, "b": 0.0, "n": 0, "costs": []} for v in dials.options(dial)}
        for r in self.rows:
            v = r["route"].get(dial)
            if v not in out:
                continue
            c = credit(r, dial)
            if c is None:
                continue
            w = weight(r) * (1.0 if r.get("kind") == kind else lend)
            if w <= 0:
                continue
            out[v]["a"] += c * w
            out[v]["b"] += (1 - c) * w
            if r.get("kind") == kind:
                out[v]["n"] += 1
            if r.get("cost_list_usd") is not None:
                out[v]["costs"].append(float(r["cost_list_usd"]))
        for v, (pa, pb, pc) in (self.priors.get(dial) or {}).items():
            if v in out:
                out[v]["a"] += pa
                out[v]["b"] += pb
                out[v].setdefault("prior_cost", pc)
        allc = sorted(c for s in out.values() for c in s["costs"])
        base = allc[len(allc) // 2] if allc else 0.05
        for i, (v, s) in enumerate(out.items()):
            if s["costs"]:
                s["cost"] = sum(s["costs"]) / len(s["costs"])
            elif s.get("prior_cost"):
                s["cost"] = s["prior_cost"]
            else:
                s["cost"] = base * (1.6 ** (i - len(out) // 2))  # unknown: dearer the further down the list
        self._st[k] = out
        return out


# ---------------- choosing by Max's score ----------------

def choose(p: dict, cost: dict, order: list) -> object:
    """Fewest replies wins; within TIE of the best chance, the lowest cost; then list order."""
    best = max(p.values())
    cands = [v for v in order if v in p and p[v] >= best - TIE]
    return min(cands, key=lambda v: (cost.get(v, 0), order.index(v)))


def onehot(options: list, v) -> dict:
    return {o: (1.0 if o == v else 0.0) for o in options}


def norm(d: dict) -> dict:
    tot = sum(d.values())
    if tot <= 0:
        return {k: 1 / len(d) for k in d}
    return {k: v / tot for k, v in d.items()}


def beta_q(a: float, b: float, z: float) -> float:
    """A normal approximation of a Beta(a+1, b+1) quantile."""
    a, b = a + 1, b + 1
    m = a / (a + b)
    sd = math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))
    return min(max(m + z * sd, 0.0), 1.0)


# ---------------- the routers ----------------

def r_fixed(ctx, H):
    return onehot(dials.options(ctx["dial"]), dials.fixed(ctx["dial"], ctx.get("kind", ""), ctx.get("risk", "")))


def r_cheapest_passed(ctx, H):
    """GithubMaster model_route: the cheapest value with MIN_RUNS+ runs of this kind and none needing a reply."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    st = H.stats(d, ctx["kind"])
    proven = [v for v in o if st[v]["n"] >= MIN_RUNS and st[v]["b"] < 0.5]
    if not proven:
        return r_fixed(ctx, H)
    return onehot(o, min(proven, key=lambda v: (st[v]["cost"], o.index(v))))


def r_thompson(ctx, H):
    """Beta(good+1, bad+1) per value, Max's score on each draw; the distribution of picks over DRAWS draws."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    st = H.stats(d, ctx["kind"])
    rng = random.Random(f"{d}|{ctx['kind']}|{len(H.rows)}")
    cost = {v: st[v]["cost"] for v in o}
    out = dict.fromkeys(o, 0.0)
    for _ in range(DRAWS):
        p = {v: rng.betavariate(st[v]["a"] + 1, st[v]["b"] + 1) for v in o}
        out[choose(p, cost, o)] += 1
    return norm(out)


def r_escalate_once(ctx, H):
    """Cheap first, escalate once (GithubMaster lean_p hybrid): the cheapest value, one step up when it failed
    at least half of its last 3 tasks of this kind."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    v = o[0]
    last = [credit(r, d) for r in H.of(d, ctx["kind"]) if r["route"].get(d) == v][-3:]
    last = [x for x in last if x is not None]
    if last and sum(1 for x in last if x < 0.5) * 2 >= len(last):
        v = dials.step(d, v, +1)
    return onehot(o, v)


def words(text: str) -> set:
    return set(WORD.findall((text or "").lower())) - COMMON


COMMON = set("the a an and or to of in on for with is it this that be do i you we my me please can".split())


def r_nearest(ctx, H):
    """yieldGHM nearest + pick: the past tasks sharing most words with this one; among those that needed no
    reply, the cheapest value. Below the quality floor, the fixed rule."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    me = words(ctx.get("text", ""))
    if not me:
        return r_fixed(ctx, H)
    scored = []
    for r in H.of(d):
        sh = len(me & words(r.get("text", ""))) / len(me)
        c = credit(r, d)
        if sh >= 0.2 and c is not None:
            scored.append((sh, c, r["route"][d]))
    good = [x for x in sorted(scored, reverse=True)[:5] if x[1] >= 0.5]
    if not good or good[0][0] < FLOOR:
        return r_fixed(ctx, H)
    st = H.stats(d, ctx["kind"])
    return onehot(o, min({g[2] for g in good}, key=lambda v: (st[v]["cost"], o.index(v))))


def features(ctx: dict) -> list:
    k = ctx.get("kind", "general")
    x = [1.0] + [1.0 if k == kk else 0.0 for kk in KIND_LIST] + [1.0 if ctx.get("risk") == rr else 0.0 for rr in RISKS]
    x += [math.log1p(len(ctx.get("text", ""))) / 6, 1.0 if ctx.get("cache_warm") else 0.0,
          min(ctx.get("ctx_tokens", 0) / 200000, 1.0)]
    return x


def solve(A: list, b: list) -> list:
    """Gaussian elimination with partial pivoting: x with A x = b (A is small and positive definite)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                if f:
                    M[r] = [a - f * bb for a, bb in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


def r_linucb(ctx, H, alpha: float = 0.6):
    """Contextual bandit (LinUCB, ridge per value): reward = credit minus a tie-sized cost term. Abstains (fixed
    rule) until the dial has 10 graded rows."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    rows = [r for r in H.of(d) if credit(r, d) is not None]
    if len(rows) < 10:
        return r_fixed(ctx, H)
    x = features(ctx)
    n = len(x)
    st = H.stats(d, ctx["kind"])
    cmax = max(s["cost"] for s in st.values()) or 1.0
    best, score = None, -1e9
    for v in o:
        A = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        b = [0.0] * n
        for r in rows:
            if r["route"][d] != v:
                continue
            f = features({**r, "text": r.get("text", ""), "kind": r.get("kind"), "risk": r.get("risk")})
            y = credit(r, d) - TIE * float(r.get("cost_list_usd") or 0) / cmax
            for i in range(n):
                b[i] += f[i] * y
                for j in range(n):
                    A[i][j] += f[i] * f[j]
        th = solve(A, b)
        z = solve(A, x)
        s = sum(t * xi for t, xi in zip(th, x)) + alpha * math.sqrt(max(sum(zi * xi for zi, xi in zip(z, x)), 0))
        if s > score:
            best, score = v, s
    return onehot(o, best)


def reward(r: dict, dial: str, cmax: float) -> float | None:
    c = credit(r, dial)
    if c is None:
        return None
    return max(0.0, c - TIE * float(r.get("cost_list_usd") or 0) / (cmax or 1) / 9)


def r_exp3(ctx, H, gamma: float = 0.1):
    """EXP3 over this kind's rows in time order (for drift: no stationarity assumed). Importance-weighted by the
    logged odds of each row's own choice."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    K = len(o)
    lw = dict.fromkeys(o, 0.0)
    st = H.stats(d, ctx["kind"])
    cmax = max(s["cost"] for s in st.values()) or 1.0
    for r in H.of(d, ctx["kind"]):
        v = r["route"][d]
        y = reward(r, d, cmax)
        if v not in lw or y is None:
            continue
        mx = max(lw.values())
        w = {k: math.exp(lw[k] - mx) for k in o}
        tot = sum(w.values())
        p = (1 - gamma) * w[v] / tot + gamma / K
        lw[v] += gamma * (y / p) / K
    mx = max(lw.values())
    w = {k: math.exp(lw[k] - mx) for k in o}
    tot = sum(w.values())
    return {k: (1 - gamma) * w[k] / tot + gamma / K for k in o}


def changepoint(xs: list, min_side: int = 5) -> int:
    """autotrade skill-library changepoint: the single best split by squared error; 0 when the split explains
    less than a quarter of the variance."""
    n = len(xs)
    if n < 2 * min_side:
        return 0
    mean = sum(xs) / n
    sst = sum((x - mean) ** 2 for x in xs)
    if sst <= 0:
        return 0
    best, at = sst, 0
    for k in range(min_side, n - min_side + 1):
        a, b = xs[:k], xs[k:]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sse = sum((x - ma) ** 2 for x in a) + sum((x - mb) ** 2 for x in b)
        if sse < best:
            best, at = sse, k
    return at if (sst - best) / sst >= 0.25 else 0


def r_regime(ctx, H):
    """Regime switch: find a change in this kind's outcome stream; learn only from rows after it (Thompson)."""
    d = ctx["dial"]
    own = [r for r in H.of(d, ctx["kind"]) if credit(r, d) is not None]
    at = changepoint([credit(r, d) for r in own])
    if not at:
        return r_thompson(ctx, H)
    cut = own[at]["ts"] if own[at].get("ts") is not None else None
    sub = Hist([r for r in H.rows if r.get("kind") != ctx["kind"] or (cut is not None and r.get("ts", 0) >= cut)])
    sub.priors = H.priors
    return r_thompson(ctx, sub)


def r_cache_warm(ctx, H):
    """Keep a warm cache: go on in the session on its own model and effort while its cache is warm and the
    context is not bloated. Otherwise it has no view (the fixed rule)."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    if not ctx.get("cache_warm"):
        return r_fixed(ctx, H)
    if d == "start":
        return onehot(o, "fresh" if ctx.get("bloated") else "continue")
    cur = (ctx.get("current") or {}).get(d)
    if d in ("model", "effort", "rebirth_model") and cur in o:
        return onehot(o, cur)
    if d == "schedule":
        return onehot(o, "while_warm")
    return r_fixed(ctx, H)


def r_minimax(ctx, H):
    """Minimax regret when evidence is thin (autotrade minimax-regret decide): states pessimistic / likely /
    optimistic from each value's Beta; the value whose worst regret is smallest."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    st = H.stats(d, ctx["kind"])
    cmax = max(s["cost"] for s in st.values()) or 1.0
    states = (-1.28, 0.0, 1.28)
    pay = {v: [beta_q(st[v]["a"], st[v]["b"], z) - TIE * st[v]["cost"] / cmax / 9
               for z in states] for v in o}
    best = [max(pay[v][j] for v in o) for j in range(len(states))]
    regret = {v: max(best[j] - pay[v][j] for j in range(len(states))) for v in o}
    return onehot(o, min(o, key=lambda v: (regret[v], o.index(v))))


def r_risk(ctx, H):
    """Risk class (autotrade factory/risk.py classify): an architecture change one step dearer on the dials that
    buy care (model, effort, check, handoff), a trivial one a step cheaper, a normal one the fixed rule."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    v = dials.fixed(d)
    if d in ("model", "effort", "check", "handoff", "card_cap"):
        if ctx.get("risk") == "architecture":
            v = dials.step(d, v, +1)
        elif ctx.get("risk") == "trivial":
            v = dials.step(d, v, -1)
    return onehot(o, v)


def r_novelty(ctx, H, alpha: float = 1.0):
    """Novelty sowing (autotrade ecology draw_object): weight 1/(1+uses)^alpha over values within one step of the
    fixed rule, so a value never tried is tried first."""
    d, o = ctx["dial"], dials.options(ctx["dial"])
    base = dials.fixed(d, ctx.get("kind", ""), ctx.get("risk", ""))
    uses = {v: 0 for v in o}
    for r in H.of(d, ctx["kind"]):
        if r["route"][d] in uses:
            uses[r["route"][d]] += 1
    return norm({v: (1 / (1 + uses[v]) ** alpha if dials.near(d, base, v) else 0.0) for v in o})


def r_apprentice(ctx, H):
    """The audited cheap router (autotrade experiments/apprentice.py Router): copies the model teacher's picks
    (deck/sessions/teacher.py) by nearest task; acts only above its confidence bar and while not demoted."""
    from deck.sessions import teacher
    got = teacher.apprentice_pick(ctx)
    if got is None:
        return r_fixed(ctx, H)
    return onehot(dials.options(ctx["dial"]), got)


ROUTERS = {
    "fixed": r_fixed, "cheapest_passed": r_cheapest_passed, "thompson": r_thompson,
    "escalate_once": r_escalate_once, "nearest": r_nearest, "linucb": r_linucb, "exp3": r_exp3,
    "regime": r_regime, "cache_warm": r_cache_warm, "minimax": r_minimax, "risk": r_risk, "novelty": r_novelty,
    "apprentice": r_apprentice,
}
LEARNED = {"thompson", "nearest", "linucb", "exp3", "regime", "apprentice", "cheapest_passed"}


def dist(name: str, ctx: dict, H: Hist) -> dict:
    """A router's distribution; a hybrid 'a+b' averages its parents (autotrade signal-fusion fuse)."""
    if "+" in name:
        a, b = name.split("+", 1)
        da, db = dist(a, ctx, H), dist(b, ctx, H)
        return norm({k: da.get(k, 0) + db.get(k, 0) for k in set(da) | set(db)})
    fn = ROUTERS.get(name)
    if fn is None:
        return r_fixed(ctx, H)
    try:
        return fn(ctx, H)
    except (ValueError, ZeroDivisionError, KeyError, OverflowError):
        return r_fixed(ctx, H)
