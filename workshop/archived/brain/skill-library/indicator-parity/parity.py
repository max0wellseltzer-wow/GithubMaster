"""parity - a bar-by-bar parity certificate between a ported indicator and a TradingView export (backs the
indicator-parity skill).

Aligns OUR values and THEIR values (the TradingView "Export chart data" CSV column) on the bar timestamp, skips the
first `warmup` aligned bars (where a port started from less history than TradingView had), and reports:
  compared bars, bars only one side has, max abs diff, max rel diff, the FIRST divergent bar (time, ours, theirs),
  the count of divergent bars and a PASS/FAIL verdict. A bar diverges when
  |ours - theirs| > abs_tol + rel_tol * |theirs|  (math.isclose style); both-empty / both-NaN bars agree, one-sided
  empties diverge. abs_tol defaults to half a unit in the last decimal TradingView printed for that column.
FAIL is also issued when fewer than --min-bars (default 50) bars are compared - a certificate on 3 bars is not one.

TradingView exports repeat column names ("Plot,Plot"); the loader renames repeats "Plot#2", "Plot#3".
OUR side is a CSV (time + a column) or a built-in port applied to the export's own columns:
  sma:<col>:<n>   ema:<col>:<n> (TradingView ta.ema - alpha 2/(n+1), seeded with the first SMA)   rma:<col>:<n>

    from parity import certify, load_tv
    python parity.py --tv export.csv --col "Volume MA" --port sma:Volume:20 [--warmup 19] [--rel-tol 1e-9]
    python parity.py --tv export.csv --col "Active RSI" --ours ours.csv --ours-col rsi [--abs-tol 0.005]
    python parity.py --selftest
"""
from __future__ import annotations

import csv
import math
import sys
from datetime import datetime, timezone


def _num(s):
    s = (s or "").strip()
    if s == "" or s.lower() in ("nan", "na"):
        return None
    return float(s)


def _ts(s: str) -> int:
    s = s.strip()
    try:
        x = float(s)
        return int(x / 1000) if x > 1e11 else int(x)
    except ValueError:
        return int(datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp())


def load_tv(path) -> tuple:
    """TradingView CSV -> (times, {column: [values]}, {column: max decimals seen}). Repeated names get #2, #3."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        head = next(rd)
        names, seen = [], {}
        for h in head:
            seen[h] = seen.get(h, 0) + 1
            names.append(h if seen[h] == 1 else f"{h}#{seen[h]}")
        cols = {n: [] for n in names[1:]}
        dec = {n: 0 for n in names[1:]}
        times = []
        for row in rd:
            if not row:
                continue
            times.append(_ts(row[0]))
            for n, v in zip(names[1:], row[1:]):
                cols[n].append(_num(v))
                if "." in v and "e" not in v.lower():
                    dec[n] = max(dec[n], len(v.strip().split(".")[1]))
    return times, cols, dec


def port(spec: str, cols: dict) -> list:
    kind, col, n = spec.split(":")
    n = int(n)
    if col not in cols:
        raise ValueError(f"port column {col!r} not in the export (have {list(cols)[:8]}...)")
    x = cols[col]
    out = [None] * len(x)
    if kind == "sma":
        for i in range(n - 1, len(x)):
            w = x[i - n + 1:i + 1]
            out[i] = None if None in w else sum(w) / n
        return out
    if kind in ("ema", "rma"):
        a = 2 / (n + 1) if kind == "ema" else 1 / n
        prev = None
        for i in range(len(x)):
            if x[i] is None:
                continue
            if prev is None:
                if i >= n - 1 and None not in x[i - n + 1:i + 1]:
                    prev = sum(x[i - n + 1:i + 1]) / n
                    out[i] = prev
                continue
            prev = a * x[i] + (1 - a) * prev
            out[i] = prev
        return out
    raise ValueError(f"unknown port {kind!r} (sma | ema | rma)")


def certify(ours: dict, theirs: dict, warmup: int = 0, abs_tol: float = 0.0, rel_tol: float = 1e-9,
            min_bars: int = 50, label: str = "") -> dict:
    """ours / theirs: {unix time: value or None}."""
    if abs_tol < 0 or rel_tol < 0 or warmup < 0:
        raise ValueError("tolerances and warmup must be >= 0")
    common = sorted(set(ours) & set(theirs))
    if not common:
        raise ValueError("no bar time is shared by ours and theirs - check the time column / timezone")
    checked = common[warmup:]
    max_abs = max_rel = 0.0
    first, n_div, worst = None, 0, None
    for t in checked:
        a, b = ours[t], theirs[t]
        a = None if a is None or (isinstance(a, float) and math.isnan(a)) else a
        b = None if b is None or (isinstance(b, float) and math.isnan(b)) else b
        if a is None and b is None:
            continue
        if a is None or b is None:
            div = True
        else:
            d = abs(a - b)
            r = d / abs(b) if b else (0.0 if d == 0 else math.inf)
            if d > max_abs:
                max_abs, worst = d, t
            max_rel = max(max_rel, r)
            div = d > abs_tol + rel_tol * abs(b)
        if div:
            n_div += 1
            if first is None:
                first = {"time": t, "utc": datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="minutes"),
                         "ours": a, "theirs": b}
    verdict = "PASS" if n_div == 0 and len(checked) >= min_bars else "FAIL"
    return {"label": label, "verdict": verdict, "compared": len(checked), "warmup_skipped": len(common) - len(checked),
            "only_ours": len(set(ours) - set(theirs)), "only_theirs": len(set(theirs) - set(ours)),
            "max_abs_diff": max_abs, "max_rel_diff": max_rel, "worst_bar": worst, "divergent_bars": n_div,
            "first_divergent": first, "abs_tol": abs_tol, "rel_tol": rel_tol, "min_bars": min_bars,
            "why": ("" if verdict == "PASS" else f"only {len(checked)} bars compared (< {min_bars})"
                    if n_div == 0 else f"{n_div} divergent bar(s)")}


def render(c: dict) -> str:
    f = c["first_divergent"]
    return "\n".join([
        f"PARITY CERTIFICATE {c['label']}: {c['verdict']}" + (f"  ({c['why']})" if c["why"] else ""),
        f"  compared {c['compared']} bars after skipping {c['warmup_skipped']} warmup; only-ours {c['only_ours']}, "
        f"only-theirs {c['only_theirs']}",
        f"  max abs diff {c['max_abs_diff']:.3e}, max rel diff {c['max_rel_diff']:.3e}; tolerance abs {c['abs_tol']:.1e}"
        f" + rel {c['rel_tol']:.1e}",
        f"  first divergent bar: {f['utc']} ours {f['ours']} theirs {f['theirs']}" if f else "  no divergent bar"])


def _selftest() -> bool:
    import random
    import shutil
    import tempfile
    from pathlib import Path
    rng = random.Random("indicator-parity/selftest")
    ok = {}
    t0 = 1790442000
    vol = [rng.uniform(1e5, 2e6) for _ in range(300)]
    tmp = Path(tempfile.mkdtemp(prefix="parity_"))
    try:
        sma_tv = [sum(vol[max(0, i - 19):i + 1]) / min(20, i + 1) for i in range(300)]   # TV had prior history
        lines = ["time,open,close,Volume,Volume MA,Plot,Plot"] + [
            f"{t0 + 3600*i},1.0,1.0,{vol[i]:.4f},{sma_tv[i]!r},{i},{-i}" for i in range(300)]
        (tmp / "tv.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        times, cols, dec = load_tv(tmp / "tv.csv")
        ok["loader renames the repeated 'Plot' column to 'Plot#2' and reads 300 bars"] = (
            "Plot#2" in cols and cols["Plot#2"][5] == -5.0 and len(times) == 300)
        mine = dict(zip(times, port("sma:Volume:20", cols)))
        theirs = dict(zip(times, cols["Volume MA"]))
        c = certify(mine, theirs, warmup=19, rel_tol=1e-9)
        ok[f"planted exact port: SMA20 of the export's own Volume PASSes after 19 warmup bars "
           f"(max rel {c['max_rel_diff']:.1e})"] = c["verdict"] == "PASS" and c["compared"] == 281
        nowarm = certify(mine, theirs, warmup=0)
        ok["without the warmup skip the first 19 bars are flagged (they are None on our side)"] = (
            nowarm["verdict"] == "FAIL" and nowarm["first_divergent"]["time"] == t0)
        bent = dict(mine)
        bent[t0 + 3600 * 150] *= 1.001
        b = certify(bent, theirs, warmup=19)
        ok["planted 0.1% error at bar 150 -> FAIL, first divergent bar is exactly bar 150, max rel 1e-3"] = (
            b["verdict"] == "FAIL" and b["first_divergent"]["time"] == t0 + 3600 * 150
            and abs(b["max_rel_diff"] - 1e-3) < 1e-6 and b["divergent_bars"] == 1)
        ema = port("ema:Volume:10", cols)
        a = 2 / 11
        vv = cols["Volume"]
        ref = sum(vv[:10]) / 10
        for v in vv[10:12]:
            ref = a * v + (1 - a) * ref
        ok["ema port: SMA seed at bar 9 then alpha 2/(n+1)"] = abs(ema[11] / ref - 1) < 1e-12 and ema[8] is None
        short = certify({t: 1.0 for t in times[:10]}, {t: 1.0 for t in times[:10]})
        ok["10 identical bars still FAIL (fewer than min_bars 50 compared)"] = short["verdict"] == "FAIL"
        try:
            certify({1: 1.0}, {2: 1.0})
            ok["planted bad input (no shared bar time) refused"] = False
        except ValueError:
            ok["planted bad input (no shared bar time) refused"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        times, cols, dec = load_tv(_arg(argv, "--tv"))
        col = _arg(argv, "--col")
        if col not in cols:
            raise ValueError(f"column {col!r} not in the export; columns: {list(cols)}")
        theirs = dict(zip(times, cols[col]))
        if "--port" in argv:
            ours = dict(zip(times, port(_arg(argv, "--port"), cols)))
            label = f"{_arg(argv, '--port')} vs '{col}'"
        else:
            ot, oc, _ = load_tv(_arg(argv, "--ours"))
            ours = dict(zip(ot, oc[_arg(argv, "--ours-col")]))
            label = f"{_arg(argv, '--ours')}:{_arg(argv, '--ours-col')} vs '{col}'"
        abs_tol = float(_arg(argv, "--abs-tol", 0.5 * 10 ** -dec[col] if dec[col] else 0.0))
        c = certify(ours, theirs, int(_arg(argv, "--warmup", 0)), abs_tol, float(_arg(argv, "--rel-tol", 1e-9)),
                    int(_arg(argv, "--min-bars", 50)), label)
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(f"refused: {e}")
        return 2
    print(render(c))
    return 0 if c["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
