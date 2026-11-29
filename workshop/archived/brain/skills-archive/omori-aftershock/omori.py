"""omori - after an incident, fit the Omori-Utsu aftershock law to the error stream and say when it will be quiet.

Seismology: after a mainshock the aftershock rate decays as n(t) = K / (t + c)^p (Omori 1894, Utsu 1961). An
incident in a pipeline or a session (a broken commit, a dead feed, a full disk) behaves the same way: a burst of
errors, then a decaying tail of follow-on errors. This tool fits

    lambda(t) = mu + K / (t + c)^p        t = hours since the mainshock, mu = background rate before it

by maximum likelihood (point process on (0, T]; mu fixed from the pre-incident window; K, c, p by Nelder-Mead),
tests it against a flat Poisson rate (likelihood ratio), and forecasts the hour when the aftershock part falls
to the background (or to --quiet-rate when there is no background), plus the expected errors in the next hours.

    python omori.py TIMES_FILE [--field ts] [--mainshock ISO] [--pre-hours 24] [--window 24] [--horizon 6]
                    [--quiet-rate R]
    python omori.py --transcript SESSION.jsonl [...]        # times of error tool results, streamed
    python omori.py --selftest

TIMES_FILE: one ISO time per line, or JSONL with --field. Mainshock default: the start of the busiest hour.
Verdicts: SEQUENCE (LR >= 6 against flat Poisson and p not stuck at a search bound) or NO-SEQUENCE.
--window (default 24 h) ends the fit that long after the mainshock: a session that sat idle for days is not a
decaying sequence (live run 2026-10-16: 214 h of 085faced fitted p at the bound and lost to a flat rate). Exit 0, 2 bad args / too few events.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def parse_t(s: str) -> datetime:
    t = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def load_times(path: Path, field: str | None) -> list:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        out.append(parse_t(json.loads(ln)[field] if field else ln))
    return sorted(out)


def transcript_errors(path: Path) -> list:
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            if '"is_error":true' not in raw.replace(" ", ""):
                continue
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError:
                continue
            c = (rec.get("message") or {}).get("content")
            if isinstance(c, list) and rec.get("timestamp") and any(
                    isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error") for b in c):
                out.append(parse_t(rec["timestamp"]))
    return sorted(out)


def integral(T: float, K: float, c: float, p: float) -> float:
    if abs(p - 1) < 1e-9:
        return K * math.log((T + c) / c)
    return K * ((T + c) ** (1 - p) - c ** (1 - p)) / (1 - p)


def loglik(ts: list, T: float, mu: float, K: float, c: float, p: float) -> float:
    s = 0.0
    for t in ts:
        lam = mu + K / (t + c) ** p
        if lam <= 0:
            return -math.inf
        s += math.log(lam)
    return s - mu * T - integral(T, K, c, p)


def nelder_mead(f, x0: list, step: float = 0.5, iters: int = 600) -> list:
    n = len(x0)
    pts = [list(x0)] + [[x0[j] + (step if j == i else 0) for j in range(n)] for i in range(n)]
    vals = [f(x) for x in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        pts, vals = [pts[i] for i in order], [vals[i] for i in order]
        cen = [sum(pts[i][j] for i in range(n)) / n for j in range(n)]
        refl = [cen[j] + (cen[j] - pts[-1][j]) for j in range(n)]
        fr = f(refl)
        if fr < vals[0]:
            exp = [cen[j] + 2 * (cen[j] - pts[-1][j]) for j in range(n)]
            fe = f(exp)
            pts[-1], vals[-1] = (exp, fe) if fe < fr else (refl, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = refl, fr
        else:
            con = [cen[j] + 0.5 * (pts[-1][j] - cen[j]) for j in range(n)]
            fc = f(con)
            if fc < vals[-1]:
                pts[-1], vals[-1] = con, fc
            else:
                pts = [pts[0]] + [[pts[0][j] + 0.5 * (p[j] - pts[0][j]) for j in range(n)] for p in pts[1:]]
                vals = [vals[0]] + [f(x) for x in pts[1:]]
        if max(vals) - min(vals) < 1e-9:
            break
    return pts[min(range(n + 1), key=lambda i: vals[i])]


def fit(ts: list, T: float, mu: float) -> dict:
    def nll(x):
        K, c, p = math.exp(x[0]), math.exp(x[1]), x[2]
        if not 0.05 < p < 5 or c > 1e3:
            return 1e18
        v = -loglik(ts, T, mu, K, c, p)
        return v if math.isfinite(v) else 1e18
    best = None
    for p0 in (0.8, 1.1, 1.5):
        x = nelder_mead(nll, [math.log(max(len(ts), 1) / 5), math.log(0.1), p0])
        if best is None or nll(x) < nll(best):
            best = x
    K, c, p = math.exp(best[0]), math.exp(best[1]), best[2]
    ll = loglik(ts, T, mu, K, c, p)
    lam0 = len(ts) / T if T > 0 else 0
    ll_flat = len(ts) * math.log(lam0) - lam0 * T if lam0 > 0 else 0.0
    return {"K": K, "c": c, "p": p, "loglik": ll, "LR": 2 * (ll - ll_flat)}


def quiet_after(K: float, c: float, p: float, rate: float) -> float:
    """Hours after the mainshock when K/(t+c)^p falls to `rate`."""
    return max(0.0, (K / rate) ** (1 / p) - c) if rate > 0 else math.inf


def analyse(times: list, mainshock: datetime | None, pre_hours: float, horizon: float,
            quiet_rate: float | None, now: datetime | None = None, window: float | None = None) -> dict:
    if mainshock is None:
        bins: dict = {}
        for t in times:
            b = t.replace(minute=0, second=0, microsecond=0)
            bins[b] = bins.get(b, 0) + 1
        mainshock = max(bins, key=lambda b: (bins[b], -b.timestamp()))
    end = now or times[-1]
    if window:                        # an idle session's days-long gaps are not part of the aftershock sequence
        end = min(end, mainshock + timedelta(hours=window))
    pre = [t for t in times if mainshock - timedelta(hours=pre_hours) <= t < mainshock]
    mu = len(pre) / pre_hours
    ts = [(t - mainshock).total_seconds() / 3600 for t in times if mainshock <= t <= end]
    ts = [max(t, 1e-6) for t in ts]
    T = max((end - mainshock).total_seconds() / 3600, 1e-6)
    if len(ts) < 8:
        raise ValueError(f"only {len(ts)} events after the mainshock; need at least 8")
    f = fit(ts, T, mu)
    rate = mu if mu > 0 else (quiet_rate or 1.0)
    tq = quiet_after(f["K"], f["c"], f["p"], rate)
    expect = integral(T + horizon, f["K"], f["c"], f["p"]) - integral(T, f["K"], f["c"], f["p"]) + mu * horizon
    at_bound = not 0.06 < f["p"] < 4.99
    verdict = "SEQUENCE" if f["LR"] >= 6 and not at_bound else "NO-SEQUENCE"
    return {"mainshock": mainshock, "n_after": len(ts), "n_pre": len(pre), "mu": mu, "T": T, **f,
            "quiet_rate": rate, "quiet_h": tq, "quiet_at": mainshock + timedelta(hours=tq) if math.isfinite(tq) else None,
            "expect_next": expect, "horizon": horizon, "verdict": verdict}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="Omori-Utsu aftershock fit for an error stream")
    ap.add_argument("times", nargs="?")
    ap.add_argument("--field")
    ap.add_argument("--transcript")
    ap.add_argument("--mainshock")
    ap.add_argument("--pre-hours", type=float, default=24.0)
    ap.add_argument("--horizon", type=float, default=6.0)
    ap.add_argument("--window", type=float, default=24.0, help="hours after the mainshock to fit (0 = all)")
    ap.add_argument("--quiet-rate", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        times = transcript_errors(Path(a.transcript)) if a.transcript else load_times(Path(a.times), a.field)
        r = analyse(times, parse_t(a.mainshock) if a.mainshock else None, a.pre_hours, a.horizon, a.quiet_rate,
                     window=a.window or None)
    except (OSError, ValueError, KeyError, TypeError) as ex:
        print(f"bad input: {ex}", file=sys.stderr)
        return 2
    print(f"omori-aftershock: {r['verdict']}  mainshock {r['mainshock']:%Y-%m-%d %H:%M}Z  "
          f"{r['n_after']} events in {r['T']:.1f} h after it, {r['n_pre']} in the {a.pre_hours:g} h before")
    print(f"  K {r['K']:.3g}  c {r['c']:.3g} h  p {r['p']:.2f}   background mu {r['mu']:.3g}/h   "
          f"LR vs flat Poisson {r['LR']:.1f}")
    qa = f"{r['quiet_at']:%Y-%m-%d %H:%M}Z" if r["quiet_at"] else "never (p too small)"
    print(f"  aftershock rate reaches {r['quiet_rate']:.3g}/h at +{r['quiet_h']:.1f} h = {qa}"
          + ("  (already past)" if r["quiet_h"] <= r["T"] else f"  ({r['quiet_h'] - r['T']:.1f} h from the last event)"))
    print(f"  expected events in the next {r['horizon']:g} h: {r['expect_next']:.1f}")
    return 0


def _simulate(K: float, c: float, p: float, mu: float, T: float, rng: random.Random) -> list:
    lam_max = mu + K / c ** p
    t, out = 0.0, []
    while True:
        t += rng.expovariate(lam_max)
        if t > T:
            return out
        if rng.random() * lam_max <= mu + K / (t + c) ** p:
            out.append(t)


def _selftest() -> int:
    ok = {}
    rng = random.Random(7)
    K, c, p, mu, T = 30.0, 0.2, 1.3, 0.5, 72.0
    base = datetime(2026, 10, 16, tzinfo=timezone.utc)
    pre = [base - timedelta(hours=24 * rng.random()) for _ in range(12)]          # 0.5/h background before
    after = [base + timedelta(hours=x) for x in _simulate(K, c, p, mu, T, rng)]
    r = analyse(sorted(pre + after), base, 24.0, 6.0, None, now=base + timedelta(hours=T))
    ok["a simulated Omori stream is a SEQUENCE"] = r["verdict"] == "SEQUENCE"
    ok["p is recovered within 0.3"] = abs(r["p"] - p) < 0.3
    true_q = quiet_after(K, c, p, mu)
    ok["the quiet time is within a factor 2 of the truth"] = true_q / 2 < r["quiet_h"] < true_q * 2
    ok["background mu comes from the pre window"] = abs(r["mu"] - 0.5) < 1e-9
    flat = [base + timedelta(hours=x) for x in sorted(rng.uniform(0, T) for _ in range(60))]
    rf = analyse(flat, base, 24.0, 6.0, 0.8, now=base + timedelta(hours=T))
    ok["a flat stream is NO-SEQUENCE"] = rf["verdict"] == "NO-SEQUENCE"
    late = sorted(pre + after + [base + timedelta(hours=500 + i) for i in range(3)])
    rw = analyse(late, base, 24.0, 6.0, None, window=72.0)
    ok["--window ends the fit (late events beyond it are ignored)"] = rw["n_after"] == r["n_after"]
    ok["log-likelihood includes the background term"] = abs(loglik([1.0], 2.0, 0.5, 1.0, 1.0, 1.0) - (-1 - math.log(3))) < 1e-12
    ok["integral at p=1 is the log form"] = abs(integral(10, 2, 1, 1) - 2 * math.log(11)) < 1e-12
    ok["integral is continuous across p=1"] = abs(integral(10, 2, 1, 1.000001) - integral(10, 2, 1, 1)) < 1e-4
    ok["quiet_after solves K/(t+c)^p = rate"] = abs(30 / (quiet_after(30, 0.2, 1.3, 0.5) + 0.2) ** 1.3 - 0.5) < 1e-9
    ok["auto mainshock picks the busiest hour"] = analyse(sorted(pre + after), None, 24, 6, None,
                                                          now=base + timedelta(hours=T))["mainshock"] == base
    with tempfile.TemporaryDirectory() as td:
        tf = Path(td) / "s.jsonl"
        recs = [{"type": "user", "timestamp": "2026-10-16T01:00:00Z",
                 "message": {"content": [{"type": "tool_result", "is_error": True, "content": "x"}]}},
                {"type": "user", "timestamp": "2026-10-16T01:05:00Z",
                 "message": {"content": [{"type": "tool_result", "is_error": False, "content": "y"}]}}]
        tf.write_text("\n".join(json.dumps(x) for x in recs) + "\n", encoding="utf-8")
        ok["transcript errors are read, successes are not"] = len(transcript_errors(tf)) == 1
        ok["too few events is exit 2"] = main(["--transcript", str(tf)]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
