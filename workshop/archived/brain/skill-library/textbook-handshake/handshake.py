"""handshake - a tool is trusted only after it reproduces published results (backs the textbook-handshake skill).

A registry (handshake_registry.json beside this file) holds known values, each
{id, what, inputs, value, tolerance, source}. `handshake(fn, case_ids)` calls fn(**inputs) for each case and
reports PASS / FAIL with the deviation. A case whose source is missing, or names no locator (page, table,
eq., appendix, section, chapter), is REFUSED - an unsourced "known value" is just another guess.

    from handshake import handshake, trusted
    res = handshake(price, ["bs_call_atm", "bs_put_atm"])
    python handshake.py --list
    python handshake.py --selftest
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SK = HERE.parent
REGISTRY = HERE / "handshake_registry.json"
LOCATOR = re.compile(r"\b(p\.|pp\.|page|table|tab\.|eq\.|equation|appendix|section|sec\.|ch\.|chapter|fig\.)|§",
                     re.I)


def load_registry(path=None) -> dict:
    data = json.loads(Path(path or REGISTRY).read_text(encoding="utf-8"))
    return {c["id"]: c for c in data["cases"]}


def source_problem(case: dict):
    """None if the case is citeable, else why it is refused."""
    src = str(case.get("source") or "").strip()
    if not src:
        return "no source"
    if not LOCATOR.search(src):
        return "source has no page/table/eq. locator"
    return None


def handshake(fn, case_ids, registry=None) -> list:
    reg = registry if registry is not None else load_registry()
    out = []
    for cid in case_ids:
        case = reg.get(cid)
        row = {"id": cid, "status": None, "got": None, "want": None, "deviation": None, "tolerance": None}
        if case is None:
            row.update(status="REFUSED", why="unknown case id")
            out.append(row)
            continue
        row.update(want=case["value"], tolerance=case["tolerance"], source=case.get("source"))
        why = source_problem(case)
        if why:
            row.update(status="REFUSED", why=why)
            out.append(row)
            continue
        try:
            got = float(fn(**case.get("inputs", {})))
        except Exception as e:                      # a tool that crashes on a textbook case is not trusted
            row.update(status="ERROR", why=f"{type(e).__name__}: {e}")
            out.append(row)
            continue
        dev = abs(got - case["value"])
        row.update(got=got, deviation=dev,
                   status="PASS" if math.isfinite(got) and dev <= case["tolerance"] else "FAIL")
        out.append(row)
    return out


def trusted(results) -> bool:
    return bool(results) and all(r["status"] == "PASS" for r in results)


def report(results) -> str:
    lines = []
    for r in results:
        if r["status"] in ("PASS", "FAIL"):
            lines.append(f"{r['status']:7s} {r['id']:20s} got {r['got']:.6g} want {r['want']:.6g} "
                         f"dev {r['deviation']:.3g} (tol {r['tolerance']:.3g})")
        else:
            lines.append(f"{r['status']:7s} {r['id']:20s} {r.get('why', '')}")
    lines.append("TRUSTED" if trusted(results) else "NOT TRUSTED")
    return "\n".join(lines)


# ---------------------------------------------------------------- selftest
def _N(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _bs(kind, S, K, T, r, sigma, sign_bug=False):
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    d2 = d1 + sigma * math.sqrt(T) if sign_bug else d1 - sigma * math.sqrt(T)   # planted bug: + instead of -
    if kind == "call":
        return S * _N(d1) - K * math.exp(-r * T) * _N(d2)
    return K * math.exp(-r * T) * _N(-d2) - S * _N(-d1)


def _selftest() -> bool:
    import importlib.util
    from statistics import NormalDist
    ok = {}
    reg = load_registry()
    ok["every seeded case carries a source with a page/table/eq. locator"] = (
        len(reg) >= 6 and all(source_problem(c) is None for c in reg.values()))
    good = handshake(lambda **k: _bs(**k), ["bs_call_atm", "bs_put_atm"])
    ok["a correct Black-Scholes passes both textbook cases"] = trusted(good)
    bad = handshake(lambda **k: _bs(sign_bug=True, **k), ["bs_call_atm", "bs_put_atm"])
    ok["a planted sign error in d2 FAILS with its deviation reported"] = (
        not trusted(bad) and all(r["status"] == "FAIL" and r["deviation"] > 1 for r in bad))
    ok["NormalDist.inv_cdf reproduces the 97.5% normal quantile to 1e-6"] = trusted(
        handshake(lambda p: NormalDist().inv_cdf(p), ["norm_q975"]))
    crit = {("engle-granger", "5%"): -3.34, ("dickey-fuller", "5%"): -2.86}
    ok["critical-value lookups pass EG and DF cases"] = trusted(
        handshake(lambda test, level, **_: crit[(test, level)], ["eg_crit_5pct_2var", "df_crit_5pct_c"]))
    fake = {"x": {"id": "x", "value": 1.0, "tolerance": 0.1, "inputs": {}, "source": ""},
            "y": {"id": "y", "value": 1.0, "tolerance": 0.1, "inputs": {}, "source": "my notebook"}}
    rf = handshake(lambda: 1.0, ["x", "y", "nope"], registry=fake)
    ok["no source / no locator / unknown id are all REFUSED, never PASS"] = (
        [r["status"] for r in rf] == ["REFUSED"] * 3 and not trusted(rf))
    ok["a function that raises is ERROR, not a crash"] = (
        handshake(lambda **k: 1 / 0, ["bs_call_atm"])[0]["status"] == "ERROR")
    lib = SK / "options-iv" / "options_bs.py"
    if lib.exists():
        spec = importlib.util.spec_from_file_location("_options_bs_hs", lib)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ok["the library's options-iv price() shakes hands on both BS cases"] = trusted(
            handshake(mod.price, ["bs_call_atm", "bs_put_atm"]))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--list":
        for c in load_registry().values():
            flag = source_problem(c) or "ok"
            print(f"{c['id']:20s} {c['value']:<10g} +-{c['tolerance']:<8g} [{flag}] {c['what']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
