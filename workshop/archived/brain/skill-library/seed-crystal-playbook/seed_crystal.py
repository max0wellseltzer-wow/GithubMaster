"""seed-crystal-playbook: grow one template play into a pre-registered FAMILY whose size is stamped into its bar.

grow   TEMPLATE.json -> FAMILY.json. Template: {"play": name, "base": {...}, "axes": {param: [values...]},
       "alpha": 0.05, "prior_trials": 0}. Every combination of axis values is one variant with a stable id and a
       sha256 of its canonical spec. N = combinations + prior_trials (tries already burnt count too). The family
       carries the Bonferroni alpha/N, the two-sided z bar for it, the expected best |z| of N pure-noise variants
       (Bailey / Lopez de Prado), and a family hash over everything - edit one variant and the hash breaks.
judge  FAMILY.json RESULTS.json -> each variant's z against the STAMPED bar. RESULTS = {variant_id: z} or
       {variant_id: {"z": z}}. Refuses a tampered family or a result for an id that is not in it (a smuggled
       variant); lists variants with no result (UNREPORTED - a silent drop is a hidden trial).
Refuses at grow: an empty axis, a duplicated axis value, an axis that shadows a base key, N above --max-n.
Exit 0 ok, 1 judged with unreported variants, 2 refused.
"""
import argparse
import hashlib
import itertools
import json
import math
import sys
import tempfile
from pathlib import Path
from statistics import NormalDist

EULER = 0.5772156649015329
Z = NormalDist()


class Refused(ValueError):
    pass


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def expected_max_z(n):
    """Expected maximum of n iid standard normals (Bailey & Lopez de Prado 2014 approximation)."""
    if n <= 1:
        return 0.0
    return (1 - EULER) * Z.inv_cdf(1 - 1.0 / n) + EULER * Z.inv_cdf(1 - 1.0 / (n * math.e))


def family_hash(fam):
    body = {k: fam[k] for k in ("play", "alpha", "prior_trials", "n_family", "alpha_each", "z_bar")}
    body["variants"] = [v["hash"] for v in fam["variants"]]
    return sha(canon(body))


def grow(tpl, max_n=10000):
    play, base, axes = tpl.get("play"), dict(tpl.get("base", {})), tpl.get("axes", {})
    alpha, prior = float(tpl.get("alpha", 0.05)), int(tpl.get("prior_trials", 0))
    if not play or not axes:
        raise Refused("template needs a play name and at least one axis")
    if not 0 < alpha < 1 or prior < 0:
        raise Refused("alpha must be in (0,1) and prior_trials >= 0")
    names = sorted(axes)
    for a in names:
        vals = axes[a]
        if not isinstance(vals, list) or not vals:
            raise Refused(f"axis {a} is empty")
        if len({canon(v) for v in vals}) != len(vals):
            raise Refused(f"axis {a} repeats a value - identical variants would inflate N")
        if a in base:
            raise Refused(f"axis {a} shadows a base key")
    combos = list(itertools.product(*(axes[a] for a in names)))
    n = len(combos) + prior
    if n > max_n:
        raise Refused(f"family size {n} > {max_n}")
    variants = []
    for i, c in enumerate(combos, 1):
        params = dict(base, **dict(zip(names, c)))
        spec = {"play": play, "params": params}
        variants.append({"id": f"{play}-v{i:03d}", "params": params, "hash": sha(canon(spec))})
    alpha_each = alpha / n
    fam = {"play": play, "alpha": alpha, "prior_trials": prior, "n_family": n, "alpha_each": alpha_each,
           "z_bar": Z.inv_cdf(1 - alpha_each / 2), "expected_best_noise_z": expected_max_z(n),
           "variants": variants}
    fam["family_hash"] = family_hash(fam)
    return fam


def judge(fam, results):
    for v in fam["variants"]:
        if sha(canon({"play": fam["play"], "params": v["params"]})) != v["hash"]:
            raise Refused(f"variant {v['id']} was edited after the family was grown")
    if family_hash(fam) != fam.get("family_hash"):
        raise Refused("family hash does not match - the family file was edited")
    ids = {v["id"] for v in fam["variants"]}
    smuggled = sorted(set(results) - ids)
    if smuggled:
        raise Refused(f"results for variants not in the family: {smuggled}")
    rows = []
    for v in fam["variants"]:
        if v["id"] not in results:
            rows.append((v["id"], None, "UNREPORTED"))
            continue
        z = results[v["id"]]
        z = float(z["z"] if isinstance(z, dict) else z)
        rows.append((v["id"], z, "PASS" if abs(z) >= fam["z_bar"] else "fail"))
    return rows


def render_family(fam):
    return (f"seed-crystal: {fam['play']} family of {fam['n_family']} "
            f"({len(fam['variants'])} variants + {fam['prior_trials']} prior trials)\n"
            f"  alpha {fam['alpha']} -> each variant must clear p < {fam['alpha_each']:.3g}, |z| >= {fam['z_bar']:.3f}\n"
            f"  best |z| expected from {fam['n_family']} pure-noise variants: {fam['expected_best_noise_z']:.3f}\n"
            f"  family hash {fam['family_hash'][:16]}...")


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def refused(fn):
        try:
            fn()
            return False
        except Refused:
            return True

    tpl = {"play": "trend", "base": {"asset": "BTC"}, "axes": {"lookback": [20, 50, 100], "exit": ["20d", "atr"]},
           "alpha": 0.05}
    fam = grow(tpl)
    check("3 x 2 axes -> family of 6", fam["n_family"] == 6 and len(fam["variants"]) == 6)
    check("prior trials join the family size", grow(dict(tpl, prior_trials=4))["n_family"] == 10)
    check("N=1 bar is 1.96", abs(grow({"play": "p", "axes": {"a": [1]}})["z_bar"] - 1.959964) < 1e-5)
    check("N=20 bar is 3.023 (alpha 0.0025)",
          abs(grow({"play": "p", "axes": {"a": list(range(20))}})["z_bar"] - 3.0233) < 1e-3)
    check("expected best noise z grows with N", 0 < expected_max_z(6) < expected_max_z(100) < expected_max_z(10000))
    tpl2 = {"play": "trend", "base": {"asset": "BTC"}, "axes": {"exit": ["20d", "atr"], "lookback": [20, 50, 100]}}
    check("ids and hashes independent of axis order",
          [(v["id"], v["hash"]) for v in grow(tpl2)["variants"]] == [(v["id"], v["hash"]) for v in fam["variants"]])
    check("duplicate axis value refused", refused(lambda: grow({"play": "p", "axes": {"a": [1, 1]}})))
    check("axis shadowing a base key refused", refused(lambda: grow({"play": "p", "base": {"a": 0}, "axes": {"a": [1]}})))
    check("empty axis refused", refused(lambda: grow({"play": "p", "axes": {"a": []}})))
    check("family above max_n refused", refused(lambda: grow({"play": "p", "axes": {"a": list(range(50))}}, max_n=10)))
    res = {v["id"]: 1.0 for v in fam["variants"]}
    res["trend-v001"] = 3.0
    rows = judge(fam, res)
    check("judged on the stamped bar (z 3.0 passes N=6 bar 2.638, 1.0 fails)",
          [r[2] for r in rows].count("PASS") == 1 and abs(fam["z_bar"] - 2.638) < 1e-3)
    check("z just under the bar fails", judge(fam, {"trend-v001": fam["z_bar"] - 1e-9})[0][2] == "fail")
    del res["trend-v002"]
    check("missing result -> UNREPORTED", [r[2] for r in judge(fam, res)].count("UNREPORTED") == 1)
    check("smuggled variant refused", refused(lambda: judge(fam, {"trend-v999": 5.0})))
    bad = json.loads(json.dumps(fam))
    bad["variants"][0]["params"]["lookback"] = 10
    check("edited variant refused", refused(lambda: judge(bad, {})))
    bad = json.loads(json.dumps(fam))
    bad["z_bar"] = 1.96
    check("loosened bar breaks the family hash", refused(lambda: judge(bad, {})))
    d = Path(tempfile.mkdtemp())
    (d / "t.json").write_text(json.dumps(tpl), encoding="utf-8")
    rc = main(["grow", str(d / "t.json"), "--out", str(d / "f.json")])
    check("CLI grow writes a family that judges", rc == 0 and judge(json.loads((d / "f.json").read_text(
        encoding="utf-8")), {"trend-v001": 0.5})[0][2] == "fail")
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    g = sub.add_parser("grow")
    g.add_argument("template")
    g.add_argument("--out", required=True)
    g.add_argument("--max-n", type=int, default=10000)
    j = sub.add_parser("judge")
    j.add_argument("family")
    j.add_argument("results")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    try:
        if a.cmd == "grow":
            fam = grow(json.loads(Path(a.template).read_text(encoding="utf-8")), a.max_n)
            if Path(a.out).exists():
                raise Refused(f"{a.out} exists - a family is grown once; grow a new one under a new name")
            Path(a.out).write_text(json.dumps(fam, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(render_family(fam))
            print(f"  wrote {a.out}")
            return 0
        if a.cmd == "judge":
            fam = json.loads(Path(a.family).read_text(encoding="utf-8"))
            rows = judge(fam, json.loads(Path(a.results).read_text(encoding="utf-8")))
            print(render_family(fam))
            for vid, z, st in rows:
                print(f"  {st:<10} {vid}" + ("" if z is None else f"  z {z:+.3f}"))
            unrep = sum(1 for r in rows if r[2] == "UNREPORTED")
            print(f"  {sum(1 for r in rows if r[2] == 'PASS')} pass of {len(rows)}; {unrep} unreported")
            return 1 if unrep else 0
    except (Refused, OSError, ValueError) as e:
        print(f"REFUSED: {e}")
        return 2
    ap.error("grow, judge or --selftest")


if __name__ == "__main__":
    sys.exit(main())
