"""mark_recapture.py - how many findings exist that NO finder caught? Capture-recapture from the ecologist's net.

Ecologists tag n1 fish, later catch n2, of which m carry tags; the lake holds about n1*n2/m fish. Two independent
finders (two reviewers, two miners, two scanners, a mutation audit and a planted-bug run) are the two catches:
  Lincoln-Petersen  N = n1 n2 / m                                  (undefined when m = 0)
  Chapman           N = (n1+1)(n2+1)/(m+1) - 1, with its variance  (less biased, finite at m = 0)
  Chao lower bound  N >= S + f1^2 / (2 f2)  for 2+ finders, f1 = found by exactly one, f2 = by exactly two
  unseen = N - S, S = distinct findings anyone caught.
Assumes the finders are independent and each finding is equally catchable. Correlated finders (same method, same
blind spot) make N an UNDER-estimate; say so beside the number.

    python mark_recapture.py findings_A.txt findings_B.txt [findings_C.txt ...] [--key id] [--json]
    python mark_recapture.py --counts 30 40 12          # n1 n2 m directly
    python mark_recapture.py --selftest

A findings file: one finding id per line (stripped, case-folded; blank and # lines ignored) or JSONL with --key.
Exit 0 on success, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path


def read_ids(path, key=None):
    out = set()
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if key:
            try:
                obj = json.loads(s)
                s = str(obj.get(key, "")) if isinstance(obj, dict) else s
            except ValueError:
                pass
        if s:
            out.add(s.casefold())
    return out


def two_sample(n1, n2, m, z=1.96):
    if min(n1, n2, m) < 0 or m > min(n1, n2):
        raise ValueError("need 0 <= m <= min(n1, n2)")
    lp = n1 * n2 / m if m else math.inf
    ch = (n1 + 1) * (n2 + 1) / (m + 1) - 1
    var = (n1 + 1) * (n2 + 1) * (n1 - m) * (n2 - m) / ((m + 1) ** 2 * (m + 2))
    seen = n1 + n2 - m
    sd = math.sqrt(var)
    return {"n1": n1, "n2": n2, "both": m, "seen": seen, "lincoln_petersen": lp, "chapman": ch,
            "chapman_lo": max(seen, ch - z * sd), "chapman_hi": ch + z * sd, "unseen_chapman": ch - seen}


def chao(sets):
    """Chao (1987) lower bound from capture frequencies over k >= 2 finders."""
    freq = Counter(c for c in Counter(x for s in sets for x in s).values())
    S, f1, f2 = sum(freq.values()), freq.get(1, 0), freq.get(2, 0)
    extra = f1 * f1 / (2 * f2) if f2 else f1 * (f1 - 1) / 2
    return {"seen": S, "f1": f1, "f2": f2, "chao_lower_bound": S + extra, "unseen_chao": extra}


def estimate(sets):
    if len(sets) < 2:
        raise ValueError("need at least two finders")
    out = chao(sets)
    a, b = sets[0], sets[1]
    out["pair"] = two_sample(len(a), len(b), len(a & b))
    return out


def _selftest() -> int:
    import random
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    r = two_sample(30, 40, 12)
    check("Lincoln-Petersen 30*40/12 = 100", r["lincoln_petersen"] == 100)
    check("Chapman (31*41/13)-1", abs(r["chapman"] - (31 * 41 / 13 - 1)) < 1e-12)
    check("seen is the union, unseen is N minus it", r["seen"] == 58 and abs(r["unseen_chapman"]
                                                                              - (31 * 41 / 13 - 1 - 58)) < 1e-12)
    check("Chapman variance formula", abs((r["chapman_hi"] - r["chapman"]) / 1.96
                                          - math.sqrt(31 * 41 * 18 * 28 / (13 ** 2 * 14))) < 1e-9)
    z = two_sample(5, 6, 0)
    check("m = 0: L-P infinite, Chapman finite", math.isinf(z["lincoln_petersen"]) and z["chapman"] == 6 * 7 - 1)
    check("lower bound never below what was seen", two_sample(3, 3, 1)["chapman_lo"] >= 5)
    rng = random.Random(5)
    true_n, hits = 300, []
    for _ in range(40):
        a = {i for i in range(true_n) if rng.random() < 0.35}
        b = {i for i in range(true_n) if rng.random() < 0.45}
        hits.append(two_sample(len(a), len(b), len(a & b))["chapman"])
    check("Chapman unbiased-ish on simulated independent finders (mean within 5%)",
          abs(sum(hits) / len(hits) - true_n) / true_n < 0.05)
    c = chao([{"a", "b", "c"}, {"a", "d"}, {"a", "b", "e"}])
    check("Chao frequencies f1, f2", (c["seen"], c["f1"], c["f2"]) == (5, 3, 1) and c["chao_lower_bound"] == 5 + 4.5)
    check("Chao with f2 = 0 uses f1(f1-1)/2", chao([{"a"}, {"b"}])["chao_lower_bound"] == 2 + 1)
    try:
        two_sample(3, 3, 4)
        check("refuses m > n", False)
    except ValueError:
        check("refuses m > n", True)
    with tempfile.TemporaryDirectory() as td:
        p, q = Path(td) / "a.txt", Path(td) / "b.jsonl"
        p.write_bytes(b"# reviewer A\r\nBUG-1\r\nbug-2\r\n\r\nbug-3\r\n")
        q.write_bytes(b'{"id":"bug-2"}\n{"id":"BUG-4"}\n')
        A, B = read_ids(p), read_ids(q, "id")
        check("reads ids case-folded, skips comments, JSONL key", A == {"bug-1", "bug-2", "bug-3"}
              and B == {"bug-2", "bug-4"})
        check("estimate on files", estimate([A, B])["pair"]["both"] == 1)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--key")
    ap.add_argument("--counts", nargs=3, type=int, metavar=("N1", "N2", "M"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        if a.counts:
            res = {"pair": two_sample(*a.counts)}
        else:
            res = estimate([read_ids(f, a.key) for f in a.files])
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, default=str))
        return 0
    p = res["pair"]
    print(f"finder 1 found {p['n1']}, finder 2 found {p['n2']}, both {p['both']}, seen {p['seen']}")
    print(f"  Lincoln-Petersen N = {p['lincoln_petersen']:.1f}")
    print(f"  Chapman N = {p['chapman']:.1f} [{p['chapman_lo']:.1f}-{p['chapman_hi']:.1f}] -> about "
          f"{p['unseen_chapman']:.1f} unseen")
    if "chao_lower_bound" in res:
        print(f"  Chao (all {len(a.files)} finders): seen {res['seen']}, f1 {res['f1']}, f2 {res['f2']}, "
              f"N >= {res['chao_lower_bound']:.1f}")
    print("  assumes independent finders; correlated finders make every N an under-estimate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
