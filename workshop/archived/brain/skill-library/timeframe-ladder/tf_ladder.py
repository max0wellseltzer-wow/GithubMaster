"""tf_ladder - does one signal keep its edge across bar sizes? Paper-only research (backs the timeframe-ladder skill).

Takes the FINEST close series (timestamps + closes), resamples it to every rung of the ladder (default 1h, 4h, 1d,
1w; buckets aligned to UTC epoch, weeks to Monday 00:00; the last close in each bucket; partial edge buckets
dropped), runs the SAME signal function on each rung's closes, and per rung reports:
  * rank IC  = Spearman(signal[t], forward return t -> t+h) over bars where the signal is defined (rank-stats)
  * edge     = mean of sign(signal[t]) * forward return (the long/short-by-sign paper return per bar, no costs)
  * z        = IC * sqrt(n - 1) (a rough iid yardstick; overlapping bars make it optimistic)
Scale-invariance score = share of rungs whose IC sign matches the majority sign, and the edge sign agreement the
same way. A signal whose edge flips sign between 4h and 1d is not "regime-invariant"; one that keeps its sign with
|z| > 2 on every rung at least passes this one test. No costs, no selection-adjustment - read it as a filter.

Signals: a callable closes -> list (None where undefined), "module:function" / "path/file.py:function", or a
built-in: "mom:N" (close/close[N bars ago] - 1), "smacross:F,S" (SMA_F / SMA_S - 1), "rev:N" (minus mom:N).

    from tf_ladder import ladder, resample, load_binance_dir
    python tf_ladder.py --binance $AUTOTRADE_ROOT/data/binance/BTCUSDT/1h --signal mom:20 [--rungs 1h,4h,1d,1w] [--h 1]
    python tf_ladder.py --csv closes.csv --signal mypkg.sig:fn       # csv columns time (unix s), close
    python tf_ladder.py --selftest
"""
from __future__ import annotations

import csv
import importlib
import importlib.util
import io
import math
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "rank-stats"))
from rank_stats import spearman  # noqa: E402

RUNG_S = {"1h": 3600, "4h": 14400, "1d": 86400, "1w": 604800}
WEEK_OFFSET = 4 * 86400            # 1970-01-01 was a Thursday; week buckets start 4 days later, on Monday 1970-01-05


def _ts_seconds(x: float) -> int:
    x = float(x)
    return int(x / 1e6) if x > 1e14 else int(x / 1e3) if x > 1e11 else int(x)


def load_binance_dir(folder, ohlc: bool = False) -> tuple:
    """Binance public-data kline zips (one CSV each, ms or us open times, optional header) -> (times, closes),
    sorted and de-duplicated; with ohlc=True -> (times, {"open","high","low","close": lists}). Read-only."""
    rows = {}
    for z in sorted(Path(folder).glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                for line in io.TextIOWrapper(zf.open(name), encoding="utf-8"):
                    parts = line.split(",")
                    if len(parts) < 5 or not parts[0].strip().isdigit():
                        continue
                    rows[_ts_seconds(parts[0])] = tuple(float(x) for x in parts[1:5])
    if not rows:
        raise ValueError(f"no kline rows found under {folder}")
    ts = sorted(rows)
    if ohlc:
        return ts, {k: [rows[t][j] for t in ts] for j, k in enumerate(("open", "high", "low", "close"))}
    return ts, [rows[t][3] for t in ts]


def load_csv(path) -> tuple:
    with open(path, newline="", encoding="utf-8") as f:
        rows = {_ts_seconds(r["time"]): float(r["close"]) for r in csv.DictReader(f)}
    ts = sorted(rows)
    return ts, [rows[t] for t in ts]


def resample(times, closes, step: int, base: int) -> tuple:
    """Last close per bucket of `step` seconds; only full buckets (count == step / base) are kept."""
    if step % base:
        raise ValueError(f"rung {step}s is not a multiple of the base bar {base}s")
    need, off = step // base, (WEEK_OFFSET if step == RUNG_S["1w"] else 0)
    buckets = {}
    for t, c in zip(times, closes):
        k = (t - off) // step
        b = buckets.setdefault(k, [0, None])
        b[0] += 1
        b[1] = c
    keys = [k for k in sorted(buckets) if buckets[k][0] == need]
    return [k * step + off for k in keys], [buckets[k][1] for k in keys]


def builtin(spec: str):
    kind, _, arg = spec.partition(":")
    if kind in ("mom", "rev"):
        n, s = int(arg), (1 if kind == "mom" else -1)
        return lambda c: [None if i < n else s * (c[i] / c[i - n] - 1) for i in range(len(c))]
    if kind == "smacross":
        f, sl = (int(x) for x in arg.split(","))

        def fn(c):
            out, run = [], [0.0]
            for x in c:
                run.append(run[-1] + x)
            for i in range(len(c)):
                if i + 1 < sl:
                    out.append(None)
                else:
                    out.append(((run[i + 1] - run[i + 1 - f]) / f) / ((run[i + 1] - run[i + 1 - sl]) / sl) - 1)
            return out
        return fn
    return None


def resolve_signal(spec):
    if callable(spec):
        return spec
    fn = builtin(spec)
    if fn:
        return fn
    mod, _, name = spec.rpartition(":")
    if not mod or not name:
        raise ValueError(f"signal must be a callable, a built-in (mom:N, rev:N, smacross:F,S) or module:function: {spec!r}")
    if mod.endswith(".py"):
        sp = importlib.util.spec_from_file_location(Path(mod).stem, mod)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
    else:
        m = importlib.import_module(mod)
    return getattr(m, name)


def rung_stats(closes, signal, h: int = 1) -> dict:
    sig = signal(closes)
    if len(sig) != len(closes):
        raise ValueError(f"signal returned {len(sig)} values for {len(closes)} closes")
    xs, ys = [], []
    for i in range(len(closes) - h):
        s = sig[i]
        if s is None or (isinstance(s, float) and math.isnan(s)):
            continue
        xs.append(s)
        ys.append(closes[i + h] / closes[i] - 1)
    n = len(xs)
    if n < 10:
        return {"n": n, "ic": None, "edge": None, "z": None}
    ic = spearman(xs, ys)
    edge = sum((1 if x > 0 else -1 if x < 0 else 0) * y for x, y in zip(xs, ys)) / n
    return {"n": n, "ic": ic, "edge": edge, "z": ic * math.sqrt(n - 1)}


def _agreement(vals) -> float | None:
    signs = [1 if v > 0 else -1 for v in vals if v is not None and v != 0]
    if not signs:
        return None
    pos = sum(1 for s in signs if s > 0)
    return max(pos, len(signs) - pos) / len(signs)


def ladder(times, closes, signal, rungs=("1h", "4h", "1d", "1w"), h: int = 1) -> dict:
    if len(times) != len(closes) or len(times) < 50:
        raise ValueError("need aligned times and closes, at least 50 bars")
    if any(r not in RUNG_S for r in rungs):
        raise ValueError(f"rungs must be drawn from {list(RUNG_S)}")
    fn = resolve_signal(signal)
    gaps = sorted(b - a for a, b in zip(times, times[1:]))
    base = gaps[len(gaps) // 2]
    out = {"base_s": base, "h": h, "rungs": {}}
    for r in rungs:
        if RUNG_S[r] < base:
            raise ValueError(f"rung {r} is finer than the base series ({base}s)")
        t, c = (times, closes) if RUNG_S[r] == base else resample(times, closes, RUNG_S[r], base)
        out["rungs"][r] = {"bars": len(c), **rung_stats(c, fn, h)}
    rs = out["rungs"].values()
    out["ic_sign_agreement"] = _agreement([x["ic"] for x in rs])
    out["edge_sign_agreement"] = _agreement([x["edge"] for x in rs])
    out["all_abs_z_gt_2"] = all(x["z"] is not None and abs(x["z"]) > 2 for x in rs)
    out["note"] = "paper-only research; no costs; z assumes iid bars"
    return out


def render(r: dict) -> str:
    lines = [f"{'rung':<4} {'bars':>7} {'n':>7} {'rankIC':>8} {'z':>7} {'edge/bar':>10}"]
    for k, x in r["rungs"].items():
        if x["ic"] is None:
            lines.append(f"{k:<4} {x['bars']:7d} {x['n']:7d}   too few bars")
        else:
            lines.append(f"{k:<4} {x['bars']:7d} {x['n']:7d} {x['ic']:+8.4f} {x['z']:+7.2f} {x['edge']*1e4:+8.2f}bp")
    fmt = lambda v: "n/a" if v is None else f"{v:.0%}"  # noqa: E731
    lines.append(f"scale invariance: IC sign agreement {fmt(r['ic_sign_agreement'])}, edge sign agreement "
                 f"{fmt(r['edge_sign_agreement'])}, |z|>2 on every rung: {r['all_abs_z_gt_2']}  ({r['note']})")
    return "\n".join(lines)


def _selftest() -> bool:
    import random
    import shutil
    import tempfile
    rng = random.Random("timeframe-ladder/selftest")
    ok = {}
    t0 = 1704067200                         # 2024-01-01 00:00 UTC, a Monday
    ts = [t0 + 3600 * i for i in range(24 * 7 * 3)]
    rt, rc = resample(ts, list(range(len(ts))), 86400, 3600)
    ok["planted resample: 21 days of 1h -> 21 daily bars, each the bucket's last close (23, 47, ...)"] = (
        len(rt) == 21 and rc[:2] == [23, 47] and rt[1] == t0 + 86400)
    wt, _ = resample(ts, list(range(len(ts))), RUNG_S["1w"], 3600)
    ok["weekly buckets start on Monday 00:00 UTC (3 full weeks)"] = len(wt) == 3 and wt[0] == t0
    ok["a partial bucket is dropped, not half-counted"] = len(resample(ts[:-5], ts[:-5], 86400, 3600)[0]) == 20
    # planted scale-invariant momentum: an AR(1) drift so returns persist at every rung
    n, closes, mu, x = 24 * 7 * 60, [], 0.0, 100.0
    for _ in range(n):
        mu = 0.999 * mu + rng.gauss(0, 0.00004)
        x *= math.exp(mu + rng.gauss(0, 0.002))
        closes.append(x)
    tsn = [t0 + 3600 * i for i in range(n)]
    good = ladder(tsn, closes, "mom:12", rungs=("1h", "4h", "1d"))
    ok[f"planted persistent drift: momentum IC > 0 on 1h/4h/1d, sign agreement 100% "
       f"(ICs {[round(v['ic'], 3) for v in good['rungs'].values()]})"] = (
        good["ic_sign_agreement"] == 1.0 and all(v["ic"] > 0 for v in good["rungs"].values()))
    noise = [100.0]
    for _ in range(n - 1):
        noise.append(noise[-1] * math.exp(rng.gauss(0, 0.002)))
    null = ladder(tsn, noise, "mom:12", rungs=("1h", "4h", "1d"))
    ok["pure random walk: no rung has |z| > 3"] = all(abs(v["z"]) < 3 for v in null["rungs"].values())
    rev = ladder(tsn, closes, "rev:12", rungs=("1h", "4h"))
    ok["rev:N is the exact mirror of mom:N (IC flips sign)"] = all(
        abs(rev["rungs"][k]["ic"] + good["rungs"][k]["ic"]) < 1e-12 for k in ("1h", "4h"))
    tmp = Path(tempfile.mkdtemp(prefix="tfl_"))
    try:
        (tmp / "mysig.py").write_text("def s(c):\n    return [None] + [c[i] / c[i-1] - 1 for i in range(1, len(c))]\n",
                                      encoding="utf-8")
        ext = ladder(tsn[:2000], closes[:2000], f"{tmp / 'mysig.py'}:s", rungs=("1h",))
        ok["a path/file.py:function signal loads and runs"] = ext["rungs"]["1h"]["n"] > 1900
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = 0
    for args in ((tsn, closes, "nonsense"), (tsn, closes, "mom:5", ("3m",)), (tsn[:10], closes[:10], "mom:2"),
                 (tsn, closes, lambda c: c[:-1])):
        try:
            ladder(*args)
        except ValueError:
            bad += 1
    ok["planted bad inputs refused (unknown signal, unknown rung, 10 bars, wrong-length signal)"] = bad == 4
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        if "--binance" in argv:
            ts, cl = load_binance_dir(_arg(argv, "--binance"))
        else:
            ts, cl = load_csv(_arg(argv, "--csv"))
        since = _arg(argv, "--since")
        if since:
            from datetime import datetime, timezone
            s0 = datetime.fromisoformat(since).replace(tzinfo=timezone.utc).timestamp()
            keep = [i for i, t in enumerate(ts) if t >= s0]
            ts, cl = [ts[i] for i in keep], [cl[i] for i in keep]
        r = ladder(ts, cl, _arg(argv, "--signal", "mom:20"), tuple(_arg(argv, "--rungs", "1h,4h,1d,1w").split(",")),
                   int(_arg(argv, "--h", 1)))
    except (ValueError, OSError, TypeError) as e:
        print(f"refused: {e}")
        return 2
    print(f"{len(ts)} base bars ({r['base_s']}s), signal {_arg(argv, '--signal', 'mom:20')}, forward h={r['h']} bar(s)")
    print(render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
