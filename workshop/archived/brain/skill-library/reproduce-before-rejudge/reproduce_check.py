"""reproduce_check - step 1 of a re-judgment: does today's rerun of the ORIGINAL method reproduce the saved numbers?

Before swapping one component (a null, a data source, a statistic) to re-judge a saved result, rerun the original
method unchanged and compare. Only a match makes the later comparison like-for-like.

Both inputs may be JSON (nested objects are flattened to dotted keys) or text with `key = value` / `key: value`
lines (the shape scripts print). Only numeric values are compared.

    python reproduce_check.py <saved> <rerun> [--tol 1e-9] [--rtol 0] [--tol-key KEY=TOL]... [--keys a,b,c]
    python reproduce_check.py --selftest

Prints `expect: KEY = saved` / `got: ...` per key, MATCH / MISMATCH / MISSING, then
VERDICT: REPRODUCED (exit 0) or VERDICT: NOT_LIKE_FOR_LIKE (exit 1). A key passes when
|saved - rerun| <= max(tol, rtol * |saved|), with --tol-key overriding tol for one key (a p-value from 1000 random
reps deserves a tolerance; a trade count does not). Keys only in the rerun are listed as EXTRA and do not fail.
Stdlib only.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_KV = re.compile(r"^\s*([A-Za-z_][\w.\-\[\] ]*?)\s*[=:]\s*(\S.*?)\s*$")


def _flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(_flatten(v, f"{prefix}{k}."))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(_flatten(v, f"{prefix}{i}."))
    else:
        out[prefix[:-1]] = obj
    return out


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip().rstrip(","))
    except ValueError:
        return None


def load(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        data = _flatten(json.loads(text))
    except ValueError:
        data = {}
        for line in text.splitlines():
            m = _KV.match(line)
            if m:
                data[m[1].strip()] = m[2]
    return {k: n for k, v in data.items() if (n := _num(v)) is not None}


def compare(saved: dict, rerun: dict, tol=1e-9, rtol=0.0, per_key=None, keys=None) -> tuple:
    per_key = per_key or {}
    rows, bad = [], 0
    for k in (keys or sorted(saved)):
        s = saved.get(k)
        if s is None:
            rows.append((k, "MISSING_IN_SAVED", None, rerun.get(k), None))
            bad += 1
            continue
        r = rerun.get(k)
        if r is None:
            rows.append((k, "MISSING", s, None, None))
            bad += 1
            continue
        lim = max(per_key.get(k, tol), rtol * abs(s))
        diff = abs(s - r) if not (math.isnan(s) and math.isnan(r)) else 0.0
        st = "MATCH" if diff <= lim else "MISMATCH"
        bad += st != "MATCH"
        rows.append((k, st, s, r, lim))
    extra = sorted(set(rerun) - set(saved)) if not keys else []
    return rows, extra, bad


def report(rows, extra, bad) -> None:
    for k, st, s, r, lim in rows:
        print(f"expect: {k} = {s}")
        print(f"  got:  {k} = {r}   {st}" + (f" (tol {lim:g})" if lim is not None else ""))
    for k in extra:
        print(f"EXTRA {k} (only in the rerun; not compared)")
    print("VERDICT: " + ("REPRODUCED - step 2 (swap ONE component) may run" if not bad else
                         f"NOT_LIKE_FOR_LIKE - {bad} key(s) differ; do not judge the new method against the saved "
                         "result until step 1 reproduces it"))


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")      # a cp1252 console must not crash on a Greek letter
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if len(argv) < 2:
        print(__doc__)
        return 2
    tol, rtol, per_key, keys, i = 1e-9, 0.0, {}, None, 2
    while i < len(argv):
        a, v = argv[i], argv[i + 1]
        if a == "--tol":
            tol = float(v)
        elif a == "--rtol":
            rtol = float(v)
        elif a == "--tol-key":
            k, _, t = v.partition("=")
            per_key[k] = float(t)
        elif a == "--keys":
            keys = [k.strip() for k in v.split(",") if k.strip()]
        i += 2
    rows, extra, bad = compare(load(Path(argv[0])), load(Path(argv[1])), tol, rtol, per_key, keys)
    report(rows, extra, bad)
    return 1 if bad else 0


def _selftest() -> bool:
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="repro_"))
    saved = tmp / "receipt.json"
    saved.write_text(json.dumps({"scan": {"mean_trade": 0.0024997, "trades": 5321, "p_per_stock": 0.080}}),
                     encoding="utf-8")
    # the 2026-10-15 first re-scan: a different statistic came back (fixed-hold mean), so it is NOT like-for-like
    first = tmp / "rescan1.txt"
    first.write_text("scan.mean_trade = 0.0023855\nscan.trades = 5321\nscan.p_per_stock = 0.081\n", encoding="utf-8")
    good = tmp / "rescan2.txt"
    good.write_text("scan.mean_trade = 0.0024997\r\nscan.trades: 5321\r\nscan.p_per_stock = 0.077\r\n"
                    "scan.p_blocked = 0.31\r\n", encoding="utf-8")
    pk = {"scan.p_per_stock": 0.02}
    rows, extra, bad = compare(load(saved), load(first), per_key=pk)
    ok["a rerun whose statistic moved (0.0024997 -> 0.0023855) is NOT_LIKE_FOR_LIKE"] = (
        bad == 1 and [r[1] for r in rows if r[0] == "scan.mean_trade"] == ["MISMATCH"])
    rows, extra, bad = compare(load(saved), load(good), per_key=pk)
    ok["a matching rerun (CRLF text, ':' and '=' lines, p within its key tolerance) REPRODUCES"] = bad == 0
    ok["keys only in the rerun are EXTRA, not failures"] = extra == ["scan.p_blocked"]
    rows, extra, bad = compare(load(saved), {"scan.trades": 5321.0})
    ok["a key missing from the rerun fails as MISSING"] = bad == 2 and {r[1] for r in rows} == {"MATCH", "MISSING"}
    rows, _, bad = compare({"x": 100.0}, {"x": 100.5}, rtol=0.01)
    ok["relative tolerance works"] = bad == 0
    r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(saved), str(first),
                        "--tol-key", "scan.p_per_stock=0.02"], capture_output=True, text=True, cwd=tmp)
    ok["CLI exits 1 and prints expect:/NOT_LIKE_FOR_LIKE on the bad rerun"] = (
        r.returncode == 1 and "expect: scan.mean_trade = 0.0024997" in r.stdout and "NOT_LIKE_FOR_LIKE" in r.stdout)
    shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
