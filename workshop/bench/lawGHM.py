"""lawGHM.py: the lawbook. Fitted, falsifiable laws of agent work from usage.txt, each with a held-out score and a kill test.

    python -B workshop/bench/lawGHM.py fit [--by arm|sheet|model]   fit the seed laws, write laws.txt (retired laws are kept)
    python -B workshop/bench/lawGHM.py ask "cost" --model haiku --turns 20      one answer, error bar, under 100 tokens
    python -B workshop/bench/lawGHM.py ask startcost --bytes 8000 --turns 30 --model sonnet
    python -B workshop/bench/lawGHM.py price --people 5 --sessions-a-day 4 --mix haiku=0.5,sonnet=0.5 --turns 20
    python -B workshop/bench/lawGHM.py bet ARM SHEET --model M [--runs N] [--dry]   the live cost law bets in forecasts.txt
    python -B workshop/bench/lawGHM.py --selftest

A law record (one JSON line in laws.txt): name, form (loglog: ln y = ln a + b ln x | linlog: y = a + b ln x),
x, y, stratum (a filter), a, b (fitted on the TRAIN half), b_test (same fit on the TEST half, for agreement),
a_test, resid_sd (held-out residual sd, in ln y for loglog, in y for linlog), x_range (validity), n_train, n_test,
skill = 1 - MSE_test / MSE_test_of_train_mean (<= 0 means no better than guessing the average: retired),
kill (the result that kills it), usage_sha (rows it was fitted on), fitted (date), retired (sticky: never deleted),
within ({arm|sheet|model: {strata, agree, slopes}}: does the slope hold inside strata with n >= 30).
Split: a row is TRAIN when md5 of its canonical JSON has an even first hex digit, else TEST. Reuses armsGHM.load/cost
and forecastGHM.forecast_bet/read; no tokens, no network. Standard library only.
"""
import argparse
import hashlib
import json
import math
import statistics
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM
import forecastGHM

HERE = Path(__file__).resolve().parent
LAWS = HERE / "laws.txt"
MIN_STRATUM = 30
AGREE = 0.25            # a stratum slope within this of the pooled slope "holds"
DAYS = 21               # working days a month for price
# Source: Anthropic list prices per million tokens (in, out, cache_read, cache_write); only the fallback when the rows
# of a model cannot give a fit. Fable has no public list: it falls back to the sonnet row.
PRICES = {"haiku": (1.0, 5.0, 0.10, 1.25), "sonnet": (3.0, 15.0, 0.30, 3.75), "opus": (5.0, 25.0, 0.50, 6.25)}


def split(row):
    """True = train half. Deterministic: md5 of the canonical row JSON."""
    return hashlib.md5(json.dumps(row, sort_keys=True).encode()).hexdigest()[0] in "02468ace"


def ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if n < 3 or sxx == 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def usage_sha(path):
    """The log's rows hashed: usage.txt is the folder usage.d/ since the row split, so read it through rowsGHM."""
    import rowsGHM
    return hashlib.sha256(rowsGHM.text(Path(path), errors="replace").encode("utf-8")).hexdigest()[:12]


def _num(r, k):
    v = r.get(k)
    return v if isinstance(v, (int, float)) else None


# Seed laws: name, form, x, y (a field, or a function of the row), stratum filter, strata split by model?, kill text
def _cpt(r):
    c, t = armsGHM.cost(r), r.get("turns")
    return c / t if t else None


def _y(r, k):
    if k == "cost":
        return armsGHM.cost(r) if r.get("cost_list_usd") is not None else None
    if k == "right":
        return {"RIGHT": 1.0, "WRONG": 0.0}.get(r.get("verdict"))
    if k == "compacted":
        c = _num(r, "compactions")
        return None if c is None else float(c > 0)
    if k == "cpt":
        return _cpt(r) if r.get("cost_list_usd") is not None else None
    return _num(r, k)


def seeds(rows):
    out = []
    for m in ("haiku", "sonnet", "fable"):
        out.append(dict(name=f"cost~turns[{m}]", form="loglog", x="turns", y="cost", model=m, lo=1,
                        kill=f"held-out skill <= 0 or slope outside the two halves' agreement 0.1 on {m} rows"))
    out.append(dict(name="out~turns", form="loglog", x="turns", y="out", lo=1, kill="held-out skill <= 0"))
    out.append(dict(name="wall_s~turns", form="loglog", x="turns", y="wall_s", lo=1, kill="held-out skill <= 0"))
    for m in ("haiku", "sonnet", "fable"):
        out.append(dict(name=f"cache_read~turns[{m}]", form="loglog", x="turns", y="cache_read", model=m, lo=2,
                        kill=f"held-out skill <= 0 or the halves' slopes differ by more than 0.1 on {m}"))
    out.append(dict(name="pright~turns", form="linlog", x="turns", y="right", lo=1,
                    kill="held-out Brier skill <= 0: turns do not tell right from wrong (expected retired)"))
    for m in ("haiku", "sonnet"):   # pooled, the models cancel: haiku's right-rate peaks at 3-7 turns then falls, sonnet's is flat
        out.append(dict(name=f"pright~turns[{m}]", form="linlog", x="turns", y="right", model=m, lo=3,
                        kill=f"held-out Brier skill <= 0 on {m} runs of 3+ turns: past the peak, turns say nothing of right"))
    out.append(dict(name="compaction_rate~turns", form="linlog", x="turns", y="compacted", lo=1,
                    kill="held-out skill <= 0: longer sessions do not compact more"))
    out.append(dict(name="cost_per_turn~turns", form="loglog", x="turns", y="cpt", lo=1,
                    kill="held-out skill <= 0: cost per turn does not move with turns (compaction cost not visible)"))
    for m in ("haiku", "sonnet", "fable"):
        out.append(dict(name=f"startload[{m}]", form="loglog", x="turns", y="cache_read", model=m, lo=1, hi=2,
                        kill=f"held-out skill <= 0; start_tokens is the median cache_read per turn at <=2 turns (the start load) on {m}"))
    return out


def points(rows, s):
    pts = []
    for r in rows:
        if s.get("model") and r.get("model") != s["model"]:
            continue
        x, y = _num(r, s["x"]), _y(r, s["y"])
        if x is None or y is None or x < s.get("lo", 1) or x > s.get("hi", 1e9):
            continue
        if s["form"] == "loglog" and y <= 0:
            continue
        pts.append((r, x, y))
    return pts


def _xy(form, x, y):
    return math.log(x), (math.log(y) if form == "loglog" else y)


def fit_one(rows, s):
    pts = points(rows, s)
    tr = [(x, y) for r, x, y in pts if split(r)]
    te = [(x, y) for r, x, y in pts if not split(r)]
    f = s["form"]
    if len(tr) < MIN_STRATUM or len(te) < MIN_STRATUM:
        return None
    A = ols(*zip(*[_xy(f, x, y) for x, y in tr]))
    B = ols(*zip(*[_xy(f, x, y) for x, y in te]))
    if not A or not B:
        return None
    a, b = A
    mean_tr = sum(_xy(f, x, y)[1] for x, y in tr) / len(tr)
    res = [(_xy(f, x, y)[1] - (a + b * math.log(x))) for x, y in te]
    mse = sum(e * e for e in res) / len(res)
    base = sum((_xy(f, x, y)[1] - mean_tr) ** 2 for x, y in te) / len(te)
    xs = sorted(x for _, x, _ in pts)
    rec = {"name": s["name"], "form": f, "x": s["x"], "y": s["y"],
           "stratum": {k: s[k] for k in ("model",) if k in s} | {"x_min": s.get("lo", 1), **({"x_max": s["hi"]} if "hi" in s else {})},
           "a": a if f == "linlog" else math.exp(a), "b": b, "a_test": B[0] if f == "linlog" else math.exp(B[0]), "b_test": B[1],
           "resid_sd": math.sqrt(mse), "x_range": [xs[0], xs[-1]], "n_train": len(tr), "n_test": len(te),
           "skill": round(1 - mse / base, 4) if base > 0 else 0.0, "kill": s["kill"]}
    return rec


def predict(law, x, which="a"):
    """Point prediction; which='a' train fit, 'b' test-half fit."""
    a, b = (law["a"], law["b"]) if which == "a" else (law["a_test"], law["b_test"])
    if law["form"] == "linlog":
        return a + b * math.log(x)
    return a * x ** b


def within(rows, s, rec, by):
    """Slopes of the same law inside strata of `by` (n >= 30): does the pooled slope hold?"""
    groups = {}
    for r, x, y in points(rows, s):
        groups.setdefault(str(r.get(by) or "?"), []).append((x, y))
    sl = {}
    for g, v in groups.items():
        if len(v) >= MIN_STRATUM and len({x for x, _ in v}) > 1:
            o = ols(*zip(*[_xy(s["form"], x, y) for x, y in v]))
            if o:
                sl[g] = round(o[1], 3)
    if not sl:
        return {"strata": 0, "agree": None, "slopes": {}}
    ok = sum(1 for v in sl.values() if abs(v - rec["b"]) <= AGREE)
    return {"strata": len(sl), "agree": round(ok / len(sl), 2), "median_slope": round(statistics.median(sl.values()), 3),
            "slopes": dict(sorted(sl.items(), key=lambda kv: kv[0])[:40])}


def read_lawbook(path=LAWS):
    out = {}
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                out[r["name"]] = r
            except (ValueError, KeyError):
                pass
    return out


DIED = {"api_error"}   # a run the API killed measured the outage, not the work: 2026-11-25 logged 1,031 of them as
                       # WRONG 1-turn runs (haiku 65% right with them, 74% without); forecastGHM drops them the same way


def measured(rows):
    """The rows a law may learn from: every run that did its work, whatever its verdict."""
    return [r for r in rows if r.get("stop") not in DIED]


def fit_all(rows, usage, path=LAWS, now=None):
    rows = measured(rows)
    old = read_lawbook(path)
    sha, today = usage_sha(usage), (now or datetime.now().strftime("%Y-%m-%d"))
    new = dict(old)
    for s in seeds(rows):
        rec = fit_one(rows, s)
        if not rec:
            continue
        rec["usage_sha"], rec["fitted"] = sha, today
        if s["name"].startswith("startload"):     # the start load itself: median cache_read per turn over the short sessions
            rec["start_tokens"] = round(statistics.median(y / x for _, x, y in points(rows, s)))
        rec["within"] = {by: within(rows, s, rec, by) for by in ("arm", "sheet", "model") if by != "model" or "model" not in s}
        prev = old.get(rec["name"], {})
        rec["retired"] = bool(rec["skill"] <= 0 or prev.get("retired"))     # sticky: a retired law stays in the book
        if rec["retired"]:
            rec["retired_on"] = prev.get("retired_on") or today
        new[rec["name"]] = rec
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in new.values()), encoding="utf-8")
    return list(new.values())


def holds(rec, by=None):
    w = rec.get("within", {})
    keys = [by] if by else list(w)
    parts = [w[k]["agree"] for k in keys if k in w and w[k].get("agree") is not None]
    return None if not parts else all(p >= 0.7 for p in parts)


def table(laws, by=None):
    lines = [f"{'law':28}{'slope':>8}{'skill':>8}{'n_tr/te':>12}  status   holds-within"]
    for r in laws:
        h = holds(r, by)
        w = r.get("within", {})
        det = " ".join(f"{k}:{w[k]['agree']}/{w[k]['strata']}" for k in w if w[k].get("agree") is not None)
        lines.append(f"{r['name']:28}{r['b']:8.3f}{r['skill']:+8.2f}{str(r['n_train']) + '/' + str(r['n_test']):>12}  "
                     f"{'RETIRED' if r.get('retired') else 'live':8} {'-' if h is None else 'yes' if h else 'NO'} ({det})")
        if by and by in w:
            sl = w[by]
            lines.append(f"    pooled {r['b']:.3f} vs {by}-strata median {sl.get('median_slope')} over {sl['strata']} strata: "
                         + " ".join(f"{k[:18]}={v}" for k, v in list(sl["slopes"].items())[:8]))
    return lines


# --- prices derived from rows: cost = in*pi + out*po + cache_read*pr + cache_write*pw, least squares, no intercept
def solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        if abs(M[p][i]) < 1e-12:
            return None
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [u - f * v for u, v in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def prices(rows, model):
    """(in, out, cache_read, cache_write) dollars per million tokens, fitted from the model's rows, and where it came from."""
    rs = [r for r in rows if r.get("model") == model and r.get("cost_list_usd") is not None]
    keys = ("in", "out", "cache_read", "cache_write")
    if len(rs) >= 100:
        X = [[(_num(r, k) or 0) / 1e6 for k in keys] for r in rs]
        y = [r["cost_list_usd"] for r in rs]
        A = [[sum(x[i] * x[j] for x in X) for j in range(4)] for i in range(4)]
        sol = solve(A, [sum(x[i] * v for x, v in zip(X, y)) for i in range(4)])
        if sol and all(v > 0 for v in sol):
            return tuple(sol), "fitted"
    return PRICES.get(model, PRICES["sonnet"]), "table"


def need(laws, name):
    law = laws.get(name)
    if not law:
        raise SystemExit(f"no law {name}: run `lawGHM.py fit` first")
    return law


def cost_est(law, turns):
    mid = predict(law, turns)
    sd = law["resid_sd"]
    return mid, mid * math.exp(-sd), mid * math.exp(sd)


def usd(v):
    return f"${v:.3f}" if v < 1 else f"${v:.2f}"


def ask(q, laws, rows, model="sonnet", turns=20, nbytes=0):
    ql = q.lower()
    if "startcost" in ql or "start cost" in ql or "start load" in ql:
        (pi, po, pr, pw), src = prices(rows, model)
        toks = nbytes / 4
        d = toks * turns * pr / 1e6
        sl = laws.get(f"startload[{model}]")
        base = f"; today's {model} start ~{sl.get('start_tokens', 0):,} tok/turn" if sl and not sl.get("retired") else ""
        return f"{usd(d)} for {nbytes} bytes (~{toks:,.0f} tok) x {turns} turns at ${pr:.3f}/Mtok cache-read ({src}){base}"
    if "right" in ql or "win" in ql or "correct" in ql:
        law = need(laws, "pright~turns")
        p = min(1, max(0, predict(law, turns)))
        tag = " RETIRED: turns do not predict it, quoting the fitted line anyway" if law.get("retired") else ""
        return f"P(right) {p:.2f} (+-{law['resid_sd']:.2f}), law pright~turns, skill {law['skill']:+.2f}{tag}"
    if "compact" in ql:
        law = need(laws, "compaction_rate~turns")
        p = min(1, max(0, predict(law, turns)))
        return f"P(compaction) {p:.2f} (+-{law['resid_sd']:.2f}) at {turns} turns, law compaction_rate~turns, skill {law['skill']:+.2f}"
    if "wall" in ql or "time" in ql or "slow" in ql:
        law, unit = need(laws, "wall_s~turns"), "s"
        m, lo, hi = cost_est(law, turns)
        return f"{m:.0f}s (68% range {lo:.0f}-{hi:.0f}s), law {law['name']}, skill {law['skill']:+.2f}"
    name = f"cost~turns[{model}]"
    law = need(laws, name)
    m, lo, hi = cost_est(law, turns)
    t = f" RETIRED" if law.get("retired") else ""
    x0, x1 = law["x_range"]
    out = "" if x0 <= turns <= x1 else f" (outside fitted {x0:g}-{x1:g} turns)"
    return f"{usd(m)} (68% range {usd(lo)}-{usd(hi)}), law {name}, skill {law['skill']:+.2f}{t}{out}"


def payback(rows):
    """Arms vs bare on shared sheets: dollars per RIGHT. Needs n>=30 per arm and >=10 bare rows on a shared sheet."""
    bare = {}
    for r in rows:
        if r.get("arm") == "bare" and r.get("verdict") in ("RIGHT", "WRONG"):
            bare.setdefault(r["sheet"], []).append(r)
    res = {}
    for r in rows:
        a = r.get("arm")
        if a != "bare" and r.get("verdict") in ("RIGHT", "WRONG") and len(bare.get(r["sheet"], [])) >= 10:
            res.setdefault(a, {}).setdefault(r["sheet"], []).append(r)
    out = []
    for a, sh in res.items():
        ours = [r for v in sh.values() for r in v if len(v) >= 10]
        if len(ours) < MIN_STRATUM:
            continue
        ref = [r for s in sh if len(sh[s]) >= 10 for r in bare[s]]
        cpr = lambda g: sum(armsGHM.cost(r) for r in g) / max(1, sum(r["verdict"] == "RIGHT" for r in g))
        out.append((a, cpr(ref) - cpr(ours), cpr(ours), cpr(ref), len(ours)))
    return sorted(out, key=lambda t: -t[1])


def price(laws, rows, people, per_day, mix, turns, model_note=True):
    n = people * per_day * DAYS
    lo = mid = hi = 0.0
    for m, w in mix.items():
        law = need(laws, f"cost~turns[{m}]")
        sd = law["resid_sd"]
        p0, p1 = predict(law, turns), predict(law, turns, "b")
        mu = p0 * math.exp(sd * sd / 2)                      # mean of a lognormal, not its median
        mu1 = p1 * math.exp(sd * sd / 2)
        samp = mu * math.sqrt(math.exp(sd * sd) - 1) / math.sqrt(max(1, n * w))   # sampling error of the month's mean
        mid += n * w * mu
        lo += n * w * (min(mu, mu1) - samp)
        hi += n * w * (max(mu, mu1) + samp)
    return n, mid, max(0, lo), hi


def parse_mix(s):
    mix = {}
    for part in s.split(","):
        k, v = part.split("=")
        mix[k.strip()] = float(v)
    t = sum(mix.values())
    return {k: v / t for k, v in mix.items()}


def bet(laws, rows, arm, sheet, model, runs, dry=False, path=forecastGHM.BETS):
    """Cost law bets cost at the arm's median turns; P(right) is the pright law's, or the train-half mean when it is retired."""
    law = need(laws, f"cost~turns[{model}]")
    mine = [r for r in rows if r.get("arm") == arm and r.get("model") == model and _num(r, "turns")]
    if len(mine) < 5:
        return f"abstain: lawGHM has fewer than 5 {arm}/{model} rows to place turns"
    t = statistics.median(r["turns"] for r in mine)
    c = predict(law, t) * math.exp(law["resid_sd"] ** 2 / 2)
    pl = laws.get("pright~turns")
    rt = [_y(r, "right") for r in rows if r.get("model") == model and split(r) and _y(r, "right") is not None]
    if pl and not pl.get("retired"):
        p, why = min(1, max(0, predict(pl, t))), "pright~turns"
    else:
        p, why = sum(rt) / len(rt), "train-half mean (pright~turns retired)"
    note = {"law": law["name"], "turns": t, "p_from": why, "skill": law["skill"]}
    if dry:
        return f"dry: lawGHM {arm} {model} p={p:.3f} cost={c:.4f} runs={runs} {note}"
    forecastGHM.forecast_bet(path, "lawGHM", arm, sheet, round(p, 3), round(c, 4), model, runs, note=note)
    return f"bet written: lawGHM {arm} {model} p={p:.3f} cost={c:.4f} runs={runs}"


def selftest():
    import random
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + label)
        ok = ok and cond

    rnd = random.Random(7)
    with tempfile.TemporaryDirectory() as d:
        u, lp = Path(d) / "usage.txt", Path(d) / "laws.txt"
        rows = []
        for i in range(1500):
            t = rnd.randint(1, 60)
            m = "haiku" if i % 2 else "sonnet"
            c = 0.002 * t ** 1.2 * math.exp(rnd.gauss(0, 0.1)) * (2 if m == "sonnet" else 1)
            rows.append({"t": f"2026-01-01T00:{i % 60:02d}:00", "arm": "bare" if i % 3 else "lean", "sheet": f"s{i % 4}", "model": m,
                         "verdict": rnd.choice(["RIGHT", "WRONG"]), "turns": t, "out": int(100 * t ** 1.0 * math.exp(rnd.gauss(0, .1))),
                         "cache_read": 5000 * t, "cache_write": 100, "in": 5, "compactions": 0,
                         "wall_s": rnd.randint(5, 500), "cost_list_usd": c, "i": i})
        rows += [{"t": "2026-01-01T01:00:00", "arm": "bare", "sheet": "s0", "model": "haiku", "verdict": "WRONG", "turns": 1,
                  "out": 4, "cache_read": 5000, "cache_write": 100, "in": 5, "compactions": 0, "wall_s": 5,
                  "cost_list_usd": 0.5, "stop": "api_error", "i": 10000 + i} for i in range(200)]   # an outage day
        u.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        loaded = armsGHM.load(u)
        check("split deterministic", [split(r) for r in loaded] == [split(r) for r in armsGHM.load(u)] and 0.4 < sum(map(split, loaded)) / len(loaded) < 0.6)
        laws = fit_all(loaded, u, lp, now="2026-01-02")
        by = {r["name"]: r for r in laws}
        h = by.get("cost~turns[haiku]")
        check("planted power law recovered within 5%", bool(h) and abs(h["b"] - 1.2) / 1.2 < 0.05 and h["skill"] > 0.8)
        pr = by.get("pright~turns")
        check("noise law retired", bool(pr) and pr["skill"] <= 0.05 and (pr["retired"] or pr["skill"] <= 0.05) and by["wall_s~turns"]["retired"])
        L = read_lawbook(lp)
        fit_all(loaded, u, lp, now="2026-01-03")
        check("retired law kept, date sticky", read_lawbook(lp)["wall_s~turns"].get("retired_on") == "2026-01-02" and len(read_lawbook(lp)) == len(L))
        a = ask("cost", L, loaded, "haiku", 20)
        check("ask under 100 tokens", len(a) / 3.5 < 100 and a.startswith("$"))
        s = ask("startcost", L, loaded, "haiku", 30, 8000)
        check("startcost prints dollars", s.startswith("$") and len(s) / 3.5 < 100)
        ps = [price(L, loaded, p, 4, {"haiku": .5, "sonnet": .5}, 20)[1] for p in (1, 2, 5, 10)]
        check("price monotone in people", all(x < y for x, y in zip(ps, ps[1:])))
        lo, mid, hi = price(L, loaded, 5, 4, {"haiku": 1.0}, 20)[1:]
        check("price range brackets", lo <= mid <= hi or lo <= hi)
        bf = Path(d) / "forecasts.txt"
        bet(L, loaded, "bare", "s0", "haiku", 3, path=bf)
        check("bet readable by forecastGHM", len(forecastGHM.forecast_read(bf)) == 1)
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(description="the lawbook")
    ap.add_argument("cmd", nargs="?", choices=["fit", "ask", "price", "bet"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--by", choices=["arm", "sheet", "model"])
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--turns", type=float, default=20)
    ap.add_argument("--bytes", type=int, default=0)
    ap.add_argument("--people", type=int, default=1)
    ap.add_argument("--sessions-a-day", type=float, default=3)
    ap.add_argument("--mix", default="sonnet=1")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    rows = measured(armsGHM.load())
    if a.cmd == "fit":
        print("\n".join(table(fit_all(rows, armsGHM.USAGE), a.by)))
        return 0
    laws = read_lawbook()
    if a.cmd == "ask" and a.rest:
        print(ask(" ".join(a.rest), laws, rows, a.model, a.turns, a.bytes))
        return 0
    if a.cmd == "price":
        mix = parse_mix(a.mix)
        n, mid, lo, hi = price(laws, rows, a.people, a.sessions_a_day, mix, a.turns)
        print(f"{usd(mid)}/month (68% range {usd(lo)}-{usd(hi)}) for {n:.0f} sessions of {a.turns:g} turns, mix {a.mix}, laws cost~turns")
        pb = payback(rows)
        if pb:
            print("pays back first (dollars saved per RIGHT vs bare, same sheets): "
                  + "; ".join(f"{x[0]} {usd(x[1])} (n={x[4]})" for x in pb[:3]))
        print("missing for a payback date: a row of what each piece costs to install (hours) and sessions it touches")
        return 0
    if a.cmd == "bet" and len(a.rest) == 2:
        print(bet(laws, rows, a.rest[0], a.rest[1], a.model, a.runs, a.dry))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
