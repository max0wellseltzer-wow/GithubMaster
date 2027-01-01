"""tri: one effect measured three independent ways, and where they disagree.

A bench gap between two arms can be a real saving or the drift two identical arms show by chance (bench rounds 2 to
4 could not tell which). Fractal-dimension task 3 (project files twelve/t3-fractal-dimension) measured one number
three ways and learned most from where they disagreed. The same here, on one metric of a results.jsonl:

  mean   the treat arm's gain over control, mean against mean, with a bootstrap 95% interval (what deck book judges)
  rank   the Hodges-Lehmann shift (median of every treat-control pair) with a permutation test on the rank sum:
         one wild run cannot move it, so a mean that the rank does not back was carried by a few runs
  null   the A/A floor: runs of arms that are the same thing (control and its null twin, whose true gap is exactly 0)
         are split at random into groups of the treat and control sizes, again and again; the real gap must sit
         outside 95% of those A/A gaps. It uses the null arm's runs, which the other two never see

Each way says BETTER (treat beats control on the metric), WORSE or NOISE. Three alike is a verdict; a split is reported with
the run that moves the mean most and what the split means. `by` (a key every row has exactly, such as the task)
compares runs only within the same value, so the gap between tasks is not counted as noise: the known value corrects
the noisy one, as task 3's known boundary dimension corrected its box count.

`calibrate` measures all of this on real A/A runs: split control and null runs into three pretend arms many times,
shrink the pretend treat by a known amount (0 = no effect), and count how often each way, and three agreeing, calls
BETTER. At 0 that is the false-call rate; above 0 it is the power. Standard library only; fixed seeds, so a report
reproduces.
"""
import json
import random

SEED = 20261207
WAYS = ("mean", "rank", "null")


def _mean(xs: list) -> float:
    return sum(xs) / len(xs)


def _median(xs: list) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _q(sorted_xs: list, p: float) -> float:
    return sorted_xs[min(len(sorted_xs) - 1, max(0, int(p * len(sorted_xs))))]


def _groups(rows: list, by: str) -> dict:
    out: dict = {}
    for r in rows:
        out.setdefault(str(r.get(by)) if by else "", []).append(r)
    return out


def _sign(better: str) -> float:
    if better not in ("lower", "higher"):
        raise ValueError("better: lower or higher")
    return -1.0 if better == "lower" else 1.0


def _pair_gain(t: list, c: list, sign: float) -> float:
    return sign * (_mean(t) - _mean(c))


def _strata_gain(strata: list, sign: float) -> float:
    """Weighted mean of per-stratum gains; weight n_t*n_c/(n_t+n_c), so a cell with one run in an arm counts little."""
    num = den = 0.0
    for t, c in strata:
        w = len(t) * len(c) / (len(t) + len(c))
        num += w * _pair_gain(t, c, sign)
        den += w
    return num / den


def _call(lo: float, hi: float) -> str:
    return "BETTER" if lo > 0 else "WORSE" if hi < 0 else "NOISE"


def mean_way(strata: list, sign: float, resamples: int = 4000, seed: int = SEED) -> dict:
    rnd = random.Random(seed)
    g = _strata_gain(strata, sign)
    boots = sorted(_strata_gain([([rnd.choice(t) for _ in t], [rnd.choice(c) for _ in c]) for t, c in strata], sign)
                   for _ in range(resamples))
    lo, hi = _q(boots, 0.025), _q(boots, 0.975)
    return {"way": "mean", "gain": g, "low": lo, "high": hi, "call": _call(lo, hi)}


def _hl(strata: list, sign: float) -> float:
    return _median([sign * (a - b) for t, c in strata for a in t for b in c])


def _ranksum_z(strata: list) -> float:
    """Sum over strata of (rank sum of treat - its expectation), ties at mid-rank: positive when treat runs high."""
    z = 0.0
    for t, c in strata:
        allv = sorted(t + c)
        rank = {}
        i = 0
        while i < len(allv):
            j = i
            while j < len(allv) and allv[j] == allv[i]:
                j += 1
            rank[allv[i]] = (i + j + 1) / 2
            i = j
        z += sum(rank[v] for v in t) - len(t) * (len(allv) + 1) / 2
    return z


def rank_way(strata: list, sign: float, perms: int = 4000, seed: int = SEED) -> dict:
    """Hodges-Lehmann shift, and a two-sided permutation p on the rank sum (labels shuffled within each stratum)."""
    rnd = random.Random(seed)
    z = _ranksum_z(strata)
    obs = abs(z)
    hit = 0
    for _ in range(perms):
        sh = []
        for t, c in strata:
            pool = t + c
            rnd.shuffle(pool)
            sh.append((pool[:len(t)], pool[len(t):]))
        if abs(_ranksum_z(sh)) >= obs - 1e-12:
            hit += 1
    p = (hit + 1) / (perms + 1)
    shift = _hl(strata, sign)  # the size; the direction comes from the rank sum (a 0/1 metric has a shift of 0)
    call = "NOISE" if p >= 0.05 or z == 0 else ("BETTER" if sign * z > 0 else "WORSE")
    import math
    ways = 1
    for t, c in strata:
        ways *= math.comb(len(t) + len(c), len(t))
    return {"way": "rank", "gain": shift, "p": p, "call": call, "min_p": min(1.0, 2 / ways)}


def null_way(strata: list, nulls: list, sign: float, draws: int = 4000, seed: int = SEED) -> dict:
    """The A/A floor from control runs plus null-twin runs (both have a true gap of exactly 0 to control)."""
    rnd = random.Random(seed)
    g = _strata_gain(strata, sign)
    pools = [c + n for (t, c), n in zip(strata, nulls)]
    have_null = any(nulls)
    gaps = []
    for _ in range(draws):
        sh = []
        for (t, c), pool in zip(strata, pools):
            if len(pool) >= len(t) + len(c):
                p = pool[:]
                rnd.shuffle(p)
                sh.append((p[:len(t)], p[len(t):len(t) + len(c)]))
            else:  # too few same-arm runs to split without putting one run on both sides: draw with replacement
                sh.append(([rnd.choice(pool) for _ in t], [rnd.choice(pool) for _ in c]))
        gaps.append(_strata_gain(sh, sign))
    gaps.sort()
    lo, hi = _q(gaps, 0.025), _q(gaps, 0.975)
    call = "BETTER" if g > hi else "WORSE" if g < lo else "NOISE"
    out = {"way": "null", "gain": g, "floor_low": lo, "floor_high": hi, "call": call,
           "source": "control + null twin" if have_null else "control only (no null arm: weaker)"}
    if have_null:
        nn = [(n, c) for (t, c), n in zip(strata, nulls) if n]
        out["aa_gap"] = _strata_gain(nn, sign)  # the null twin against control: should be ~0; its size is the drift
    return out


def _influence(strata: list, sign: float) -> dict:
    """The one run whose removal moves the mean gain most."""
    base = _strata_gain(strata, sign)
    best = {"move": 0.0}
    for si, (t, c) in enumerate(strata):
        for side, xs in (("treat", t), ("control", c)):
            if len(xs) < 2:
                continue
            for i, v in enumerate(xs):
                rest = xs[:i] + xs[i + 1:]
                s2 = [(rest, c) if (k == si and side == "treat") else (t, rest) if k == si else st
                      for k, st in enumerate(strata)]
                mv = _strata_gain(s2, sign) - base
                if abs(mv) > abs(best["move"]):
                    best = {"move": mv, "arm": side, "value": v, "stratum": si}
    return best


def why(ways: dict, infl: dict, by: str = "") -> str:
    calls = {w: ways[w]["call"] for w in WAYS}
    vals = set(calls.values())
    if len(vals) == 1:
        v = vals.pop()
        return {"BETTER": "three ways agree: treat is really better", "WORSE": "three ways agree: treat is really worse",
                "NOISE": "three ways agree: no gap beyond chance"}[v]
    out = []
    if {calls["mean"], calls["rank"]} == {"BETTER", "WORSE"}:
        good = "mean" if calls["mean"] == "BETTER" else "rank"
        out.append(f"mean and rank point opposite ways: the typical run got {'worse' if good == 'mean' else 'better'}"
                   f" while some runs{' or groups' if by else ''} moved a lot the other way"
                   " (look at the groups or the biggest runs before calling it better)")
    elif calls["mean"] != calls["rank"]:
        if calls["rank"] == "NOISE" and ways["rank"].get("min_p", 0) >= 0.05:
            out.append(f"too few runs for the rank test to call anything: its smallest possible p is "
                       f"{ways['rank']['min_p']:.2f} (4 runs an arm reach 0.03)")
        elif calls["rank"] == "NOISE":
            out.append(f"the mean moves but the rank does not: a few runs carry it (dropping one {infl.get('arm')} run "
                       f"of {infl.get('value')} moves the mean gain by {infl.get('move', 0):+.4g})")
        else:
            out.append("the rank moves but the mean does not: most runs shifted, a few wild runs hide it in the mean")
    if calls["null"] == "NOISE" and "BETTER" in vals | {calls["mean"], calls["rank"]}:
        out.append("the gap is no bigger than two identical arms drift apart (the A/A floor)")
    if calls["null"] != "NOISE" and calls["mean"] == "NOISE":
        out.append("the gap clears the A/A floor, but the treat arm's own spread is too wide for the mean")
    return "; ".join(out) or "the ways split: " + ", ".join(f"{w} {c}" for w, c in calls.items())


def _num(r: dict, metric: str):
    v = r.get(metric)
    if isinstance(v, bool):
        v = float(v)
    if isinstance(v, list):
        v = float(len(v))
    return float(v) if isinstance(v, (int, float)) else None


def _split(rows: list, arms: dict, metric: str, by: str) -> tuple:
    """(strata of (treat, control), nulls per stratum, keys) from rows; a stratum without both arms is left out."""
    strata, nulls, keys = [], [], []
    for k, rs in sorted(_groups(rows, by).items()):
        sides = {"treat": [], "control": [], "null": []}
        for r in rs:
            role = arms.get(str(r.get("arm")))
            v = _num(r, metric)
            if role and v is not None:
                sides[role].append(v)
        if sides["treat"] and sides["control"]:
            strata.append((sides["treat"], sides["control"]))
            nulls.append(sides["null"])
            keys.append(k)
    return strata, nulls, keys


def three(rows: list, treat: str, control: str, metric: str, better: str, null: str = "", by: str = "",
          n: int = 4000) -> dict:
    """The three ways on one metric. rows: results.jsonl rows with an 'arm' key."""
    sign = _sign(better)
    arms = {treat: "treat", control: "control"}
    if null:
        arms[null] = "null"
    strata, nulls, keys = _split(rows, arms, metric, by)
    nt, nc = sum(len(t) for t, _ in strata), sum(len(c) for _, c in strata)
    out = {"metric": metric, "better": better, "treat": treat, "control": control, "null": null or None,
           "by": by or None, "strata": len(strata), "n_treat": nt, "n_control": nc,
           "n_null": sum(len(x) for x in nulls)}
    if nt < 2 or nc < 2:
        out.update(verdict="TOO FEW", why=f"{nt} treat and {nc} control runs with {metric}: need 2 of each")
        return out
    out["treat_mean"] = _mean([v for t, _ in strata for v in t])
    out["control_mean"] = _mean([v for _, c in strata for v in c])
    ways = {"mean": mean_way(strata, sign, n), "rank": rank_way(strata, sign, n), "null": null_way(strata, nulls, sign, n)}
    calls = {ways[w]["call"] for w in WAYS}
    infl = _influence(strata, sign)
    if by:
        out["groups"] = [{"key": k, "n_treat": len(t), "n_control": len(c), "gain": _pair_gain(t, c, sign),
                          "shift": _hl([(t, c)], sign)} for k, (t, c) in zip(keys, strata)]
    out.update(ways=ways, influence=infl, verdict=calls.pop() if len(calls) == 1 else "SPLIT", why=why(ways, infl, by))
    ex = exact(rows, treat, control, metric, sign, ways["mean"]["gain"])
    if ex:
        out["exact"] = ex
    return out


TOKEN_METRICS = ("tokens", "tokens_in")


def exact(rows: list, treat: str, control: str, metric: str, sign: float, gain: float) -> dict:
    """Task 3's exact way: the part of a token gap that Deck's own text accounts for, read off deck_net (tokens Deck
    added minus cut, times the turns that re-read them: bench/tri/attach_direct.py). Shown, not voted: what is left
    is the change in how the session behaved. Needs deck_net on every treat and control row."""
    if metric not in TOKEN_METRICS:
        return {}
    t = [r.get("deck_net") for r in rows if str(r.get("arm")) == treat]
    c = [r.get("deck_net") for r in rows if str(r.get("arm")) == control]
    if not t or not c or not all(isinstance(x, (int, float)) for x in t + c):
        missing = sum(1 for r in rows if str(r.get("arm")) in (treat, control) and r.get("deck_direct_missing"))
        return {"missing": missing} if missing else {}
    direct = sign * (_mean(t) - _mean(c))
    return {"direct_gain": direct, "behavior_gain": gain - direct, "treat_net": _mean(t), "control_net": _mean(c)}


# ---------------- calibration on real A/A runs ----------------

def calibrate(rows: list, control: str, null: str, metric: str, better: str, by: str = "",
              effects: tuple = (0.0, 0.1, 0.2, 0.3), trials: int = 200, n: int = 400, seed: int = SEED) -> dict:
    """Split the runs of control and null (true gap 0) into pretend treat / control / null, shrink pretend treat by a
    known share (better=lower: x*(1-s); higher: x*(1+s)), and count each way's BETTER calls and the three agreeing."""
    sign = _sign(better)
    rnd = random.Random(seed)
    strata, _, _ = _split(rows, {control: "treat", null: "control"}, metric, by)  # roles are pooled right below
    pools = [t + c for t, c in strata]
    out = {"metric": metric, "pool": sum(len(p) for p in pools), "trials": trials, "effects": {}}
    for s in effects:
        cnt = {w: 0 for w in WAYS}
        cnt["all3"] = 0
        cnt["mean_alone"] = 0
        for _ in range(trials):
            st, nl = [], []
            for p in pools:
                q = p[:]
                rnd.shuffle(q)
                k = len(q) // 3
                t = [x * (1 - s) if sign < 0 else x * (1 + s) for x in q[:k]]
                st.append((t, q[k:2 * k]))
                nl.append(q[2 * k:])
            ways = {"mean": mean_way(st, sign, n, rnd.randrange(1 << 30)),
                    "rank": rank_way(st, sign, n, rnd.randrange(1 << 30)),
                    "null": null_way(st, nl, sign, n, rnd.randrange(1 << 30))}
            for w in WAYS:
                cnt[w] += ways[w]["call"] == "BETTER"
            cnt["all3"] += all(ways[w]["call"] == "BETTER" for w in WAYS)
            cnt["mean_alone"] += ways["mean"]["call"] == "BETTER" and not all(ways[w]["call"] == "BETTER" for w in WAYS)
        out["effects"][f"{s:g}"] = {k: round(v / trials, 3) for k, v in cnt.items()}
    return out


# ---------------- how many runs a bench needs ----------------

def plan(rows: list, control: str, null: str, metric: str, better: str, effect: float = 0.2, by: str = "",
         sizes: tuple = (5, 10, 15, 20, 30, 40, 60), trials: int = 100, n: int = 300, power: float = 0.8,
         seed: int = SEED) -> dict:
    """Runs per arm needed to see a known effect. Real control and null runs (true gap 0) are drawn with replacement
    into pretend treat, control and null arms of each size; the treat arm is shrunk by `effect` (or grown when higher
    is better). At each size: how often all three ways call BETTER (power), and at effect 0 how often they do anyway
    (false calls). The smallest size whose power reaches `power` is the answer for that rule; drawing with replacement
    from a small pool makes large sizes optimistic about variety the pool never showed."""
    sign = _sign(better)
    rnd = random.Random(seed)
    strata, _, _ = _split(rows, {control: "treat", null: "control"} if null else {control: "treat"}, metric, by)
    if not null:  # control alone: _split needs both arms in a stratum, so build the pool directly
        pools = [[v for r in rs if str(r.get("arm")) == control for v in [_num(r, metric)] if v is not None]
                 for _, rs in sorted(_groups(rows, by).items())]
        pools = [p for p in pools if len(p) >= 2]
    else:
        pools = [t + c for t, c in strata]
    out = {"metric": metric, "effect": effect, "pool": sum(len(p) for p in pools), "trials": trials, "sizes": [],
           "power": power}
    if not pools:
        return dict(out, need_all3=None, need_mean=None)
    for size in sizes:
        rate = {"all3": 0, "mean": 0, "false_all3": 0, "false_mean": 0}
        for s_ in (effect, 0.0):
            for _ in range(trials):
                st, nl = [], []
                for p in pools:
                    t = [rnd.choice(p) for _ in range(size)]
                    t = [x * (1 - s_) if sign < 0 else x * (1 + s_) for x in t]
                    st.append((t, [rnd.choice(p) for _ in range(size)]))
                    nl.append([rnd.choice(p) for _ in range(size)])
                ways = {"mean": mean_way(st, sign, n, rnd.randrange(1 << 30)),
                        "rank": rank_way(st, sign, n, rnd.randrange(1 << 30)),
                        "null": null_way(st, nl, sign, n, rnd.randrange(1 << 30))}
                all3 = all(ways[w]["call"] == "BETTER" for w in WAYS)
                one = ways["mean"]["call"] == "BETTER"
                pre = "" if s_ else "false_"
                rate[pre + "all3"] += all3
                rate[pre + "mean"] += one
        out["sizes"].append({"runs_per_arm": size, **{k: round(v / trials, 3) for k, v in rate.items()}})
    out["need_all3"] = next((x["runs_per_arm"] for x in out["sizes"] if x["all3"] >= power), None)
    out["need_mean"] = next((x["runs_per_arm"] for x in out["sizes"] if x["mean"] >= power), None)
    return out


def plan_text(p: dict) -> str:
    lines = [f"runs per arm to see a {p['effect'] * 100:g}% change in {p['metric']} (pool of {p['pool']} real same-arm "
             f"runs, {p['trials']} draws a size; power = share of draws called BETTER):",
             f"  {'runs/arm':>8} {'all 3':>7} {'mean':>7} {'false all 3':>12} {'false mean':>11}"]
    for x in p["sizes"]:
        lines.append(f"  {x['runs_per_arm']:>8} {x['all3']:>7} {x['mean']:>7} {x['false_all3']:>12} {x['false_mean']:>11}")
    need = lambda k: f"{p[k]} runs per arm" if p.get(k) else f"more than {p['sizes'][-1]['runs_per_arm'] if p['sizes'] else 0}"  # noqa: E731
    lines.append(f"  {p['power'] * 100:g}% power: all three agreeing needs {need('need_all3')}; the mean alone "
                 f"{need('need_mean')} (at the false-call rate in its column)")
    return "\n".join(lines)


# ---------------- text ----------------

def _f(x) -> str:
    x = x + 0.0 if isinstance(x, float) else x  # no "-0"
    return f"{x:,.4g}" if isinstance(x, float) and abs(x) < 1e4 else f"{x:,.0f}" if isinstance(x, float) else str(x)


def text(r: dict) -> str:
    head = (f"{r['metric']} ({r['better']} is better): {r['treat']} vs {r['control']}"
            + (f", null twin {r['null']}" if r.get("null") else "") + (f", within {r['by']}" if r.get("by") else "")
            + f" | n {r['n_treat']}/{r['n_control']}" + (f"/{r['n_null']}" if r.get("null") else ""))
    if r["verdict"] == "TOO FEW":
        return head + f"\n  TOO FEW: {r['why']}"
    w = r["ways"]
    m, k, u = w["mean"], w["rank"], w["null"]
    lines = [head,
             f"  mean  {m['call']:<6} gain {_f(m['gain'])} [{_f(m['low'])}, {_f(m['high'])}]  "
             f"(treat {_f(r['treat_mean'])}, control {_f(r['control_mean'])})",
             f"  rank  {k['call']:<6} shift {_f(k['gain'])}, p {k['p']:.4f}",
             f"  null  {u['call']:<6} gain {_f(u['gain'])} vs A/A floor [{_f(u['floor_low'])}, {_f(u['floor_high'])}]"
             f" from {u['source']}" + (f"; null twin's own gap {_f(u['aa_gap'])}" if "aa_gap" in u else ""),
             f"  {r['verdict']}: {r['why']}"]
    ex = r.get("exact") or {}
    if "direct_gain" in ex:
        lines.append(f"  exact  Deck's own text: {_f(ex['direct_gain'])} of the mean gain (net {_f(ex['treat_net'])} tokens "
                     f"re-read a treat run); the rest, {_f(ex['behavior_gain'])}, is how the sessions behaved")
    elif ex.get("missing"):
        lines.append(f"  exact  not shown: {ex['missing']} runs have no Deck ledger (deck_direct_missing)")
    if r.get("groups"):
        lines.append("  by " + r["by"] + ": " + ", ".join(f"{g['key']} {_f(g['gain'])} (shift {_f(g['shift'])})"
                                                        for g in r["groups"]))
    return "\n".join(lines)


def calib_text(c: dict) -> str:
    lines = [f"calibration on {c['pool']} real A/A runs of {c['metric']}, {c['trials']} splits per effect "
             "(share of splits called BETTER; effect 0 = false calls):",
             f"  {'effect':>7} {'mean':>6} {'rank':>6} {'null':>6} {'all 3':>6} {'mean, not all 3':>16}"]
    for s, e in c["effects"].items():
        lines.append(f"  {s:>7} {e['mean']:>6} {e['rank']:>6} {e['null']:>6} {e['all3']:>6} {e['mean_alone']:>16}")
    return "\n".join(lines)


def load(path: str) -> list:
    rows = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    rows.append(r)
    return rows
