"""folklore_test - does a trading-folklore claim hit more often at its trigger times than at matched random times?
Paper-only research (backs the folklore-event-test skill).

Inputs: a bar series (times + open/high/low/close), the EVENT bars (explicit unix timestamps or a built-in rule), and
an OUTCOME(bars, i) -> True / False / None (None = not applicable, e.g. no gap). The test:
  1. hit rate at the events;
  2. a control pool = every non-event bar (minus bars within `exclude` bars after an event) whose outcome is defined,
     optionally stratified by a COVARIATE(bars, i) into quantile bins (so a gap-fill test compares gaps of the same
     size, not big event gaps against tiny random ones);
  3. n_perm draws of one matched control per event -> the null distribution of the hit rate;
     p_greater = (1 + #{control rate >= event rate}) / (1 + n_perm), plus a two-sided p.
Built-in rules (UTC, a fixed proxy - CME's own hours shift with US daylight saving, and CME crypto went 24/7 in 2026,
so pass --until for the pre-24/7 era):
  cme-gap       events: the bar opening Sunday 23:00; anchor: the close of the bar opening Friday 20:00 (50 h earlier);
                outcome: price trades back through the anchor within --window bars; gaps < --min-gap are not events.
                covariate: |gap| / anchor. Controls use the same 50 h look-back from a random bar.
  funding-hour  events: bars opening 00:00, 08:00, 16:00; outcome: |bar return| above the series' median |return|.

    from folklore_test import event_test, cme_gap_rule, funding_hour_rule
    python folklore_test.py --binance $AUTOTRADE_ROOT/data/binance/BTCUSDT/1h --rule cme-gap [--window 168]
                            [--min-gap 0.002] [--since 2020-01-01] [--until 2026-01-01] [--perm 2000]
    python folklore_test.py --selftest
"""
from __future__ import annotations

import bisect
import random
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "timeframe-ladder"))
from tf_ladder import load_binance_dir  # noqa: E402

H = 3600


def _quantile_bins(vals: dict, bins: int) -> dict:
    """value per index -> bin id per index (equal-count bins over the pooled values)."""
    s = sorted(vals.values())
    if bins <= 1 or not s:
        return {i: 0 for i in vals}
    cuts = [s[min(len(s) - 1, int(len(s) * q / bins))] for q in range(1, bins)]
    return {i: bisect.bisect_right(cuts, v) for i, v in vals.items()}


def event_test(times, bars, events, outcome, covariate=None, bins: int = 5, exclude: int = 0, n_perm: int = 2000,
               max_controls: int = 20000, seed="folklore-event-test") -> dict:
    n = len(times)
    if n < 20 or any(len(v) != n for v in bars.values()):
        raise ValueError("need >= 20 bars with every OHLC list aligned to times")
    idx = {t: i for i, t in enumerate(times)}
    ev = sorted({idx[t] for t in events if t in idx})
    if not ev:
        raise ValueError("no event timestamp matches a bar")
    rng = random.Random(seed)
    ev_out = {i: outcome(bars, i) for i in ev}
    ev_ok = [i for i in ev if ev_out[i] is not None]
    if len(ev_ok) < 5:
        raise ValueError(f"only {len(ev_ok)} events have a defined outcome (need >= 5)")
    blocked = set()
    for i in ev:
        blocked.update(range(i, i + exclude + 1))
    pool = [i for i in range(n) if i not in blocked]
    if len(pool) > max_controls:
        pool = rng.sample(pool, max_controls)
    ctl_out = {}
    for i in pool:
        o = outcome(bars, i)
        if o is not None:
            ctl_out[i] = o
    cov = {}
    if covariate:
        for i in list(ev_ok) + list(ctl_out):
            cov[i] = covariate(bars, i)
    bin_of = _quantile_bins({i: v for i, v in cov.items() if v is not None}, bins) if covariate else {}
    by_bin = {}
    for i in ctl_out:
        by_bin.setdefault(bin_of.get(i, 0), []).append(i)
    used = [i for i in ev_ok if bin_of.get(i, 0) in by_bin]
    if len(used) < 5:
        raise ValueError("fewer than 5 events have matched controls")
    hit_e = sum(ev_out[i] for i in used) / len(used)
    null = []
    for _ in range(n_perm):
        null.append(sum(ctl_out[rng.choice(by_bin[bin_of.get(i, 0)])] for i in used) / len(used))
    mu = statistics.fmean(null)
    return {"events": len(used), "events_given": len(ev), "controls_pool": len(ctl_out), "event_hit": hit_e,
            "control_hit": mu, "diff": hit_e - mu,
            "p_greater": (1 + sum(1 for x in null if x >= hit_e)) / (1 + n_perm),
            "p_two_sided": (1 + sum(1 for x in null if abs(x - mu) >= abs(hit_e - mu))) / (1 + n_perm),
            "n_perm": n_perm, "bins": bins if covariate else 1, "note": "paper-only research"}


# ---- built-in rules -------------------------------------------------------------------------------------------------
def _dow_hour(t):
    d = datetime.fromtimestamp(t, timezone.utc)
    return d.weekday(), d.hour


def cme_gap_rule(times, bars, window: int = 168, min_gap: float = 0.002, lag_h: int = 50):
    idx = {t: i for i, t in enumerate(times)}
    close, high, low = bars["close"], bars["high"], bars["low"]

    def anchor(i):
        j = idx.get(times[i] - lag_h * H)
        return None if j is None else close[j]

    def gap(bars_, i):
        a = anchor(i)
        return None if a is None else (bars_["open"][i] - a) / a

    def outcome(bars_, i):
        g, a = gap(bars_, i), anchor(i)
        if g is None or abs(g) < min_gap or i + window >= len(times):
            return None
        lo, hi = min(low[i:i + window]), max(high[i:i + window])
        return lo <= a <= hi

    events = [t for t in times if _dow_hour(t) == (6, 23)]
    return events, outcome, (lambda b, i: None if gap(b, i) is None else abs(gap(b, i)))


def funding_hour_rule(times, bars):
    o, c = bars["open"], bars["close"]
    med = statistics.median(abs(c[i] / o[i] - 1) for i in range(len(c)))
    events = [t for t in times if _dow_hour(t)[1] in (0, 8, 16)]
    return events, (lambda b, i: abs(c[i] / o[i] - 1) > med), None


def render(r: dict, label: str = "") -> str:
    return (f"{label}events {r['events']} (of {r['events_given']} triggers; control pool {r['controls_pool']}, "
            f"{r['bins']} covariate bin(s))\n"
            f"  hit rate at events {r['event_hit']:.1%} vs matched random times {r['control_hit']:.1%} "
            f"(diff {r['diff']*100:+.1f} pp)\n"
            f"  permutation p (events > controls) {r['p_greater']:.4f}, two-sided {r['p_two_sided']:.4f} "
            f"over {r['n_perm']} draws  ({r['note']})")


def _selftest() -> bool:
    rng = random.Random("folklore-event-test/selftest")
    ok = {}
    n = 3000
    times = [1704067200 + H * i for i in range(n)]
    flat = {k: [100.0] * n for k in ("open", "high", "low", "close")}
    planted = set(range(7, n, 24))
    coin = {i: rng.random() < 0.3 for i in range(n)}
    out = lambda b, i: True if i in planted else coin[i]  # noqa: E731
    r = event_test(times, flat, [times[i] for i in planted], out, n_perm=500)
    ok[f"planted: events always hit, controls 30% -> event 100%, control ~30%, p tiny ({r['p_greater']:.4f})"] = (
        r["event_hit"] == 1.0 and 0.25 < r["control_hit"] < 0.35 and r["p_greater"] < 0.01)
    flip = {i: rng.random() < 0.4 for i in range(n)}
    nul = [event_test(times, flat, [times[i] for i in range(s, n, 24)], lambda b, i: flip[i], n_perm=300,
                      seed=s)["p_greater"] for s in range(12)]
    ok[f"no-effect world: p_greater < 0.05 in at most 2 of 12 event hours ({sum(p < 0.05 for p in nul)})"] = (
        sum(p < 0.05 for p in nul) <= 2)
    # covariate matching: hit depends ONLY on size; events are all big -> unmatched looks like an effect, matched not
    size = {i: (2.0 if i in planted else rng.random() * 2.0) for i in range(n)}
    hit = {i: rng.random() < min(0.9, size[i] / 1.6) for i in range(n)}     # saturates at size 1.44
    o2 = lambda b, i: hit[i]  # noqa: E731
    raw = event_test(times, flat, [times[i] for i in planted], o2, n_perm=400)
    mat = event_test(times, flat, [times[i] for i in planted], o2, covariate=lambda b, i: size[i], bins=10, n_perm=400)
    ok[f"size confound: unmatched p {raw['p_greater']:.3f} looks real, size-matched p {mat['p_greater']:.3f} does not"] = (
        raw["p_greater"] < 0.01 and mat["p_greater"] > 0.05)
    # cme-gap rule on a planted series: weekend jumps that always revert inside the window
    wk = 24 * 7 * 30
    t0 = 1704067200                                       # Monday
    ts = [t0 + H * i for i in range(wk)]
    px, c = [], 100.0
    for t in ts:
        dow, hr = _dow_hour(t)
        c = c * (1 + rng.gauss(0, 0.0002))
        px.append(c * (1.03 if (dow == 6 and hr >= 23) else 1.0))
    bars = {"open": px, "close": px, "high": [p * 1.005 for p in px], "low": [p * 0.995 for p in px]}
    evs, outcome, cov = cme_gap_rule(ts, bars, window=24)
    ok["cme-gap rule: one event per Sunday 23:00 bar (30 in 30 weeks)"] = len(evs) == 30
    g = event_test(ts, bars, evs, outcome, covariate=cov, n_perm=300)
    ok[f"cme-gap planted 3% weekend jumps that revert next bar -> every gap fills ({g['event_hit']:.0%})"] = (
        g["event_hit"] == 1.0)
    bad = 0
    for args in ((ts, bars, [123], outcome), (ts[:10], bars, evs, outcome),
                 (ts, bars, evs, lambda b, i: None)):
        try:
            event_test(*args, n_perm=10)
        except ValueError:
            bad += 1
    ok["planted bad inputs refused (no matching event time, 10 bars, no defined outcome)"] = bad == 3
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        ts, bars = load_binance_dir(_arg(argv, "--binance"), ohlc=True)
        lo = _arg(argv, "--since")
        hi = _arg(argv, "--until")
        lo = datetime.fromisoformat(lo).replace(tzinfo=timezone.utc).timestamp() if lo else -1
        hi = datetime.fromisoformat(hi).replace(tzinfo=timezone.utc).timestamp() if hi else float("inf")
        keep = [i for i, t in enumerate(ts) if lo <= t < hi]
        ts, bars = [ts[i] for i in keep], {k: [v[i] for i in keep] for k, v in bars.items()}
        rule = _arg(argv, "--rule", "cme-gap")
        window = int(_arg(argv, "--window", 168))
        if rule == "cme-gap":
            evs, outcome, cov = cme_gap_rule(ts, bars, window, float(_arg(argv, "--min-gap", 0.002)))
            exclude = int(_arg(argv, "--exclude", 0))   # weekly events: excluding a full window would empty the pool
        elif rule == "funding-hour":
            (evs, outcome, cov), exclude = funding_hour_rule(ts, bars), 0
        else:
            raise ValueError(f"unknown rule {rule!r} (cme-gap | funding-hour)")
        r = event_test(ts, bars, evs, outcome, covariate=cov, exclude=exclude, n_perm=int(_arg(argv, "--perm", 2000)))
    except (ValueError, OSError) as e:
        print(f"refused: {e}")
        return 2
    print(render(r, f"{rule} on {len(ts)} bars: "))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
