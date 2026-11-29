"""tries_counter - how many configurations a finder REALLY tried, and what the best looks like once all of them
count (backs the finder-tries-counter skill). Paper-only research: it reads result files, it never trades.

Every result file matched by the globs is read (.json: the longest list of dicts holding the metric, searched
recursively, or a top-level list; .jsonl: one row per line). A row is one evaluation. Its CONFIG IDENTITY is the
tuple of --key values (dotted paths; a key missing from the row is looked up in the file's top-level document,
so `plan.tf` works). Counted:
  evaluations       every row in every file (re-runs included)
  distinct configs  unique identity tuples - the honest number of tries
  unscored          configs with no finite metric (still tries: they were looked at)
  claimed           the trial count the best row (or its file) recorded: the first of --claim-keys found
                    (default trials,n_trials,k,tries); "none recorded" when absent
The best = the config with the highest metric (the last evaluation per config wins). The haircut comes from the
deflated-sharpe skill: SR0 = expected max Sharpe of N skill-less trials given the observed cross-config Sharpe
variance, computed for N = claimed and N = distinct configs. With --n-obs (and --ppy when Sharpes are
annualised) it also gives the DSR at both counts and break_even_trials: the most tries the best survives.

    python tries_counter.py GLOB [GLOB...] --key strategy,asset[,plan.tf] [--metric sharpe]
                            [--claim-keys trials,k] [--n-obs N | --n-obs-key bars] [--ppy 1] [--json]
    python tries_counter.py --selftest
Read-only. Exit 0; 2 bad args, no rows, or an identity key absent everywhere.
"""
from __future__ import annotations

import glob
import json
import math
import random
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "deflated-sharpe"))
from deflated_sharpe import _sr0_for, break_even_trials, psr  # noqa: E402


def dotted(doc, path: str):
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _row_lists(obj, metric: str, out: list):
    if isinstance(obj, list):
        if obj and all(isinstance(x, dict) for x in obj) and any(metric in x for x in obj):
            out.append(obj)
        for x in obj:
            _row_lists(x, metric, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            _row_lists(v, metric, out)


def read_rows(path: Path, metric: str) -> tuple:
    """(rows, file_doc) - raises ValueError on a file that is not JSON / JSONL."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".jsonl":
        rows = []
        for i, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    r = json.loads(line)
                except ValueError as e:
                    raise ValueError(f"line {i}: {e}") from e
                if isinstance(r, dict):
                    rows.append(r)
        return rows, {}
    doc = json.loads(text)
    lists = []
    _row_lists(doc, metric, lists)
    return (max(lists, key=len) if lists else []), (doc if isinstance(doc, dict) else {})


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def count(globs, keys, metric="sharpe", claim_keys=("trials", "n_trials", "k", "tries")) -> dict:
    files = sorted({Path(f) for g in globs for f in glob.glob(g, recursive=True) if Path(f).is_file()})
    configs, refused, evals, key_seen = {}, [], 0, {k: 0 for k in keys}
    for f in files:
        try:
            rows, doc = read_rows(f, metric)
        except (ValueError, OSError) as e:
            refused.append((str(f), str(e)[:80]))
            continue
        for r in rows:
            evals += 1
            ident = []
            for k in keys:
                v = dotted(r, k)
                v = dotted(doc, k) if v is None else v
                key_seen[k] += v is not None
                ident.append(json.dumps(v, sort_keys=True))
            claim = next((c for c in (_num(dotted(r, ck)) or _num(dotted(doc, ck)) for ck in claim_keys)
                          if c is not None), None)
            configs[tuple(ident)] = {"id": [json.loads(x) for x in ident], "metric": _num(r.get(metric)),
                                     "claimed": claim, "file": f.name, "row": r}
    scored = [c for c in configs.values() if c["metric"] is not None]
    best = max(scored, key=lambda c: c["metric"]) if scored else None
    return {"files": len(files), "refused": refused, "evaluations": evals, "distinct": len(configs),
            "unscored": len(configs) - len(scored), "scored": [c["metric"] for c in scored], "best": best,
            "missing_keys": [k for k, n in key_seen.items() if n == 0]}


def haircut(rep: dict, n_obs=None, ppy: float = 1.0) -> dict:
    s = rep["scored"]
    best = rep["best"]
    if best is None or len(s) < 2:
        return {}
    mu = sum(s) / len(s)
    var = sum((x - mu) ** 2 for x in s) / (len(s) - 1)
    claimed = int(best["claimed"]) if best["claimed"] else 1
    actual = rep["distinct"]
    out = {"best": best["metric"], "var_trials": var, "claimed": best["claimed"], "actual": actual,
           "sr0_claimed": _sr0_for(claimed, var), "sr0_actual": _sr0_for(actual, var)}
    if n_obs and n_obs >= 2:
        k = math.sqrt(ppy)                               # de-annualise to per-period, as deflated-sharpe expects
        sr, v = best["metric"] / k, var / ppy
        out.update(n_obs=n_obs, dsr_claimed=psr(sr, _sr0_for(claimed, v), n_obs),
                   dsr_actual=psr(sr, _sr0_for(actual, v), n_obs),
                   break_even=break_even_trials(sr, n_obs, var_trials=v) if sr > 0 else 0)
    return out


def render(rep: dict, hc: dict, keys) -> str:
    b = rep["best"]
    out = [f"# {rep['files']} result file(s), {rep['evaluations']} evaluations, {rep['distinct']} distinct configs "
           f"by ({', '.join(keys)}), {rep['unscored']} unscored" + (f", {len(rep['refused'])} refused" if rep["refused"] else "")]
    for f, why in rep["refused"]:
        out.append(f"  refused {f}: {why}")
    if not b:
        return "\n".join(out + ["no scored config"])
    out.append(f"best: {b['id']} = {b['metric']:.4f} (in {b['file']})")
    out.append(f"tries the best claims: {int(b['claimed']) if b['claimed'] is not None else 'none recorded'}   "
               f"tries actually run: {rep['distinct']} distinct ({rep['evaluations']} evaluations)")
    if hc:
        out.append(f"SR0 (expected best of N noise configs, same units): claimed N -> {hc['sr0_claimed']:.4f}   "
                   f"actual N -> {hc['sr0_actual']:.4f}   best minus SR0(actual) = {hc['best'] - hc['sr0_actual']:+.4f}")
        if "dsr_actual" in hc:
            out.append(f"DSR (n_obs {hc['n_obs']}): at claimed N {hc['dsr_claimed']:.3f}   at actual N "
                       f"{hc['dsr_actual']:.3f}   break-even tries {hc['break_even']}  (0.95 is the usual bar)")
        else:
            out.append("DSR needs --n-obs (and --ppy when the Sharpes are annualised); only the SR0 haircut is shown")
    out.append("paper-only research: a count of looks, not a trading signal")
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    rng = random.Random("finder-tries-counter/selftest")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        T = 250
        names = [f"s{i}" for i in range(20)]

        def sr():
            xs = [rng.gauss(0, 0.01) for _ in range(T)]
            m = sum(xs) / T
            return m / math.sqrt(sum((x - m) ** 2 for x in xs) / T)
        for run, assets in enumerate((["BTC", "ETH"], ["BTC", "ETH"], ["SOL"])):   # 3 sessions, overlapping
            rows = [{"strategy": n, "asset": a, "sharpe": sr(), "trials": 8} for n in names[:10 + 5 * run]
                    for a in assets]
            (d / f"run{run}.json").write_text(json.dumps({"plan": {"tf": "1d"}, "rows": rows}), encoding="utf-8")
        tf = {"plan": {"tf": "1d"}}
        (d / "run3.jsonl").write_text(json.dumps({"strategy": "s0", "asset": "BTC", "sharpe": None, **tf}) + "\n"
                                      + json.dumps({"strategy": "s99", "asset": "BTC", "sharpe": "nan", **tf}) + "\n",
                                      encoding="utf-8")
        (d / "broken.json").write_text("{not json", encoding="utf-8")
        rep = count([str(d / "*.json"), str(d / "*.jsonl")], ["strategy", "asset", "plan.tf"])
        # run0: 10x2, run1: 15x2 (10x2 repeat), run2: 20x1 SOL, run3: s0/BTC repeat + s99/BTC new
        ok["planted known answer: 20+30+20+2 = 72 evaluations, 30+20+1 = 51 distinct configs"] = (
            rep["evaluations"] == 72 and rep["distinct"] == 51)
        ok["a config whose last evaluation has no finite metric is still a try (2 unscored)"] = rep["unscored"] == 2
        ok["the best claims 8 tries (its row's 'trials')"] = rep["best"]["claimed"] == 8
        ok["planted bad input: a non-JSON result file is refused and named"] = (
            [Path(f).name for f, _ in rep["refused"]] == ["broken.json"])
        hc = haircut(rep, n_obs=T)
        ok["the haircut grows with the true count (SR0 at 51 > SR0 at 8)"] = hc["sr0_actual"] > hc["sr0_claimed"] > 0
        ok["the luckiest of 49 noise configs fails DSR at the actual count"] = hc["dsr_actual"] < 0.95
        ok["a file-level key (plan.tf) is part of the identity"] = rep["best"]["id"][2] == "1d"
        miss = count([str(d / "*.json")], ["strategy", "venue"])
        ok["an identity key absent from every row is reported missing"] = miss["missing_keys"] == ["venue"]
        ok["main refuses a missing key with exit 2"] = main([str(d / "run0.json"), "--key", "strategy,venue"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _opt(argv, name, default, cast=str):
    if name in argv:
        i = argv.index(name)
        v = cast(argv[i + 1])
        del argv[i:i + 2]
        return v
    return default


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    argv = list(argv)
    keys = [k for k in _opt(argv, "--key", "").split(",") if k]
    metric = _opt(argv, "--metric", "sharpe")
    claim_keys = tuple(_opt(argv, "--claim-keys", "trials,n_trials,k,tries").split(","))
    n_obs = _opt(argv, "--n-obs", None, int)
    n_obs_key = _opt(argv, "--n-obs-key", None)
    ppy = _opt(argv, "--ppy", 1.0, float)
    as_json = "--json" in argv
    globs = [a for a in argv if not a.startswith("--")]
    if not globs or not keys:
        print("bad args: need GLOB(s) and --key k1,k2", file=sys.stderr)
        return 2
    rep = count(globs, keys, metric, claim_keys)
    if not rep["evaluations"]:
        print("no result rows matched", file=sys.stderr)
        return 2
    if rep["missing_keys"]:
        print(f"identity key(s) {rep['missing_keys']} appear in no row or file: refusing to count", file=sys.stderr)
        return 2
    if n_obs_key and rep["best"]:
        n_obs = int(_num(dotted(rep["best"]["row"], n_obs_key)) or 0) or None
    hc = haircut(rep, n_obs, ppy)
    if as_json:
        b = rep["best"]
        print(json.dumps({**{k: v for k, v in rep.items() if k not in ("scored", "best")},
                          "best": b and {k: b[k] for k in ("id", "metric", "claimed", "file")}, "haircut": hc},
                         indent=1))
    else:
        print(render(rep, hc, keys))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
