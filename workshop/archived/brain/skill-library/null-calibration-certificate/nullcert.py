"""nullcert - a false-positive-rate certificate for a null/test method, stale when its code changes; a p-value gate.

A method is a Python function  pvalue(series: list[float]) -> float  (H0: the series has mean 0, i.e. no edge).
`issue` runs it on a FIXED, seeded set of no-edge markets (iid gaussian, fat-tailed t(3), AR(1) phi 0.5,
GARCH(1,1)-style volatility clustering, switching volatility regimes), measures the false-positive rate at
alpha in each, and writes a certificate: method file + function, sha256 of the code (CRLF-normalised; extra
files with --also), alpha, per-world FPR with a Wilson 95% interval, and PASS/FAIL (FAIL when any world's Wilson
lower bound lies above alpha: the method calls luck an edge there).
`check` re-hashes the code: VALID / STALE (code changed or missing) / FAILING (certificate says FAIL).
`gate` accepts a p-value only under a VALID certificate.

    python nullcert.py issue  method.py:pvalue cert.json [--trials 300] [--n 250] [--alpha 0.05] [--also helper.py]
    python nullcert.py check  cert.json            exit 0 VALID, 4 STALE, 5 FAILING
    python nullcert.py gate   cert.json --p 0.012  exit 0 ACCEPT, else REFUSE (exit 4/5)
    python nullcert.py --selftest
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import importlib.util
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WORLDS = ("iid", "t3", "ar1", "garch", "regime")


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 3e-14:
            break
    return h


def t_pvalue(t: float, df: float) -> float:
    """Two-sided Student-t p-value (regularised incomplete beta). Exported for method files."""
    if math.isinf(t):
        return 0.0
    x = df / (df + t * t)
    a, b = df / 2.0, 0.5
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def wilson(k: int, n: int, z: float = 1.959964) -> tuple:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def world(name: str, n: int, rng: random.Random) -> list:
    """A no-edge market (true mean 0) of length n."""
    if name == "iid":
        return [rng.gauss(0, 0.01) for _ in range(n)]
    if name == "t3":
        out = []
        for _ in range(n):
            chi = sum(rng.gauss(0, 1) ** 2 for _ in range(3))
            out.append(0.01 * rng.gauss(0, 1) / math.sqrt(chi / 3) / math.sqrt(3))
        return out
    if name == "ar1":
        x, out = rng.gauss(0, 0.01), []
        for _ in range(n):
            x = 0.5 * x + rng.gauss(0, 0.01)
            out.append(x)
        return out
    if name == "garch":
        w, a, b = 1e-6, 0.1, 0.85
        var, out = w / (1 - a - b), []
        for _ in range(n):
            r = math.sqrt(var) * rng.gauss(0, 1)
            out.append(r)
            var = w + a * r * r + b * var
        return out
    if name == "regime":
        sd, out = 0.005, []
        for i in range(n):
            if i % 50 == 0:
                sd = rng.choice((0.005, 0.03))
            out.append(rng.gauss(0, sd))
        return out
    raise ValueError(f"unknown world {name}")


def code_hash(paths: list) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).name.encode("utf-8") + b"\0")
        h.update(Path(p).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def load_method(spec: str):
    path, _, func = spec.rpartition(":")
    if not path or not func:
        raise ValueError(f"method must be file.py:function, got {spec!r}")
    s = importlib.util.spec_from_file_location(f"_nullcert_method_{abs(hash(path))}", path)
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return path, func, getattr(mod, func)


def issue(spec: str, trials: int = 300, n: int = 250, alpha: float = 0.05, seed: int = 20261016,
          also=(), worlds=WORLDS) -> dict:
    path, func, fn = load_method(spec)
    res = {}
    for wi, w in enumerate(worlds):
        rng = random.Random(seed * 31 + wi)
        k = sum(fn(world(w, n, rng)) < alpha for _ in range(trials))
        lo, hi = wilson(k, trials)
        res[w] = {"fpr": k / trials, "lo": lo, "hi": hi, "verdict": "FAIL" if lo > alpha else "PASS"}
    return {"method": str(path), "func": func, "also": [str(a) for a in also],
            "code_sha256": code_hash([path, *also]), "alpha": alpha, "trials": trials, "n": n, "seed": seed,
            "worlds": res, "verdict": "FAIL" if any(v["verdict"] == "FAIL" for v in res.values()) else "PASS",
            "issued": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}


def check(cert: dict) -> tuple:
    files = [cert["method"], *cert.get("also", [])]
    missing = [f for f in files if not Path(f).exists()]
    if missing:
        return "STALE", f"code file missing: {missing}"
    if code_hash(files) != cert["code_sha256"]:
        return "STALE", "code changed since the certificate was issued - re-issue it"
    if cert["verdict"] != "PASS":
        bad = [f"{w} {v['fpr']:.3f}" for w, v in cert["worlds"].items() if v["verdict"] == "FAIL"]
        return "FAILING", f"false-positive rate above alpha {cert['alpha']} in: {', '.join(bad)}"
    return "VALID", f"FPR within alpha {cert['alpha']} on {len(cert['worlds'])} no-edge worlds"


def gate(cert: dict, p: float) -> tuple:
    st, why = check(cert)
    if st != "VALID":
        return False, f"REFUSE p={p:g}: certificate {st} ({why})"
    return True, f"ACCEPT p={p:g} (certificate VALID: {why})"


def render(cert: dict) -> str:
    out = [f"certificate for {cert['method']}:{cert['func']}  sha256 {cert['code_sha256'][:12]}  alpha {cert['alpha']}"
           f"  trials {cert['trials']}  n {cert['n']}"]
    for w, v in cert["worlds"].items():
        out.append(f"  {w:<8} FPR {v['fpr']:.3f}  Wilson95 [{v['lo']:.3f}, {v['hi']:.3f}]  {v['verdict']}")
    out.append(f"VERDICT: {cert['verdict']}")
    return "\n".join(out)


_NAIVE = '''import math
def pvalue(x):
    n = len(x); m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    z = m / (sd / math.sqrt(n))
    return math.erfc(abs(z) / math.sqrt(2))
'''
_BATCH = '''import math, sys
sys.path.insert(0, {tooldir!r})
from nullcert import t_pvalue
def pvalue(x, k=10):
    b = len(x) // k
    means = [sum(x[i * b:(i + 1) * b]) / b for i in range(k)]
    m = sum(means) / k
    sd = math.sqrt(sum((v - m) ** 2 for v in means) / (k - 1))
    return t_pvalue(m / (sd / math.sqrt(k)), k - 1)
'''


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    import tempfile
    ck(abs(t_pvalue(2.262157, 9) - 0.05) < 1e-4, "t(9) two-sided p at 2.262 is 0.05")
    lo, hi = wilson(15, 300)
    ck(abs(lo - 0.0306) < 0.002 and abs(hi - 0.0809) < 0.002, f"Wilson 15/300 = [{lo:.4f}, {hi:.4f}]")
    rng = random.Random(1)
    xs = [x for _ in range(40) for x in world("ar1", 250, rng)]
    ck(abs(sum(xs) / len(xs)) < 0.002, "worlds are no-edge (AR(1) pooled mean ~ 0)")
    with tempfile.TemporaryDirectory() as td:
        naive = Path(td) / "naive.py"
        naive.write_text(_NAIVE, encoding="utf-8")
        batch = Path(td) / "batch.py"
        src = _BATCH.format(tooldir=str(Path(__file__).resolve().parent))
        batch.write_bytes(src.encode("utf-8"))                     # LF bytes on every OS
        cn = issue(f"{naive}:pvalue", trials=300)
        ck(cn["worlds"]["ar1"]["verdict"] == "FAIL" and cn["worlds"]["ar1"]["fpr"] > 0.15,
           f"naive t on AR(1) no-edge: FPR {cn['worlds']['ar1']['fpr']:.3f} -> FAIL")
        ck(cn["worlds"]["iid"]["verdict"] == "PASS", f"naive t on iid: FPR {cn['worlds']['iid']['fpr']:.3f} -> PASS")
        cb = issue(f"{batch}:pvalue", trials=300)
        ck(cb["verdict"] == "PASS", "batch-means t passes every world: "
           + ", ".join(f"{w} {v['fpr']:.3f}" for w, v in cb["worlds"].items()))
        ck(check(cb)[0] == "VALID" and gate(cb, 0.01)[0], "VALID certificate -> gate ACCEPTs a p-value")
        ck(check(cn)[0] == "FAILING" and not gate(cn, 0.001)[0], "failing certificate -> gate REFUSEs")
        batch.write_bytes((src + "# tweak\n").encode("utf-8"))
        ck(check(cb)[0] == "STALE" and not gate(cb, 0.01)[0], "code edited after issue -> STALE, gate REFUSEs")
        batch.write_bytes(src.replace("\n", "\r\n").encode("utf-8"))
        ck(b"\r\n" in batch.read_bytes() and check(cb)[0] == "VALID", "CRLF-only change keeps the certificate VALID")
        cpath = Path(td) / "cert.json"
        rc = main(["issue", f"{batch}:pvalue", str(cpath), "--trials", "60", "--worlds", "iid"])
        rc2 = main(["gate", str(cpath), "--p", "0.02"])
        ck(rc == 0 and rc2 == 0 and json.loads(cpath.read_text(encoding="utf-8"))["trials"] == 60, "CLI issue + gate")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", choices=["issue", "check", "gate"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--n", type=int, default=250)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=20261016)
    ap.add_argument("--also", action="append", default=[])
    ap.add_argument("--worlds", default=",".join(WORLDS))
    ap.add_argument("--p", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if a.cmd == "issue":
        if len(a.args) != 2:
            ap.error("issue METHOD.py:func CERT.json")
        cert = issue(a.args[0], a.trials, a.n, a.alpha, a.seed, a.also, tuple(a.worlds.split(",")))
        Path(a.args[1]).write_text(json.dumps(cert, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(render(cert))
        return 0
    if a.cmd in ("check", "gate"):
        if len(a.args) != 1:
            ap.error(f"{a.cmd} CERT.json")
        cert = json.loads(Path(a.args[0]).read_text(encoding="utf-8"))
        st, why = check(cert)
        code = {"VALID": 0, "STALE": 4, "FAILING": 5}[st]
        if a.cmd == "check":
            print(f"{st}: {why}")
            return code
        if a.p is None:
            ap.error("gate needs --p")
        print(gate(cert, a.p)[1])
        return code
    ap.error("give issue/check/gate or --selftest")
    return 2


if __name__ == "__main__":
    sys.exit(main())
