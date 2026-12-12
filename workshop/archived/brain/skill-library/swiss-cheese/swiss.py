"""swiss - Reason's Swiss-cheese model for a set of gates (backs the swiss-cheese skill).

Each gate is a slice with holes (the faults it misses). An accident needs the holes of every slice to line up. Given
a catch matrix of planted faults x gates, this reports:
  ESCAPES        faults no gate catches (all holes aligned)
  redundancy     how many gates catch each fault
  SINGLE-POINT   gates that are the ONLY catcher of some fault (remove one -> a new escape)
  REDUNDANT      gates whose every catch is also made by another gate
  alignment      observed escapes vs the escapes expected if gates missed independently (each gate's miss rate);
                 ratio > 1 means the holes line up more than chance - the slices share a blind spot
  aligned pairs  gate pairs with the highest Jaccard overlap of their MISS sets
  cover          a greedy smallest set of gates that still catches every catchable fault
Verdict: LEAKY (some escape), THIN (some fault caught by only one gate), LAYERED (every fault caught twice or more).

Input CSV: first column = fault id, other columns = gates, cells 1/0 (y/n, true/false, caught/missed; blank = not
run, excluded). Or JSONL rows {"fault":..., "gate":..., "caught": true/false}.

    python swiss.py catch_matrix.csv
    python swiss.py plants.jsonl --pairs 5
    python swiss.py --selftest
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path

YES = {"1", "y", "yes", "true", "caught", "killed", "red"}
NO = {"0", "n", "no", "false", "missed", "survived", "green"}


def load(path: Path) -> dict[str, dict[str, bool]]:
    m: dict[str, dict[str, bool]] = {}
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".jsonl":
        for ln in text.splitlines():
            if ln.strip():
                r = json.loads(ln)
                m.setdefault(str(r["fault"]), {})[str(r["gate"])] = bool(r["caught"])
        return m
    rows = list(csv.reader(text.splitlines()))
    gates = rows[0][1:]
    for r in rows[1:]:
        if not r:
            continue
        for g, v in zip(gates, r[1:]):
            v = v.strip().lower()
            if v in YES or v in NO:
                m.setdefault(r[0], {})[g] = v in YES
            elif v:
                raise ValueError(f"cell {r[0]}/{g} = {v!r} is not a catch value")
    return m


def analyse(m: dict[str, dict[str, bool]], pairs: int = 3) -> dict:
    gates = sorted({g for row in m.values() for g in row})
    catchers = {f: {g for g, c in row.items() if c} for f, row in m.items()}
    escapes = sorted(f for f, c in catchers.items() if not c)
    single = {}
    for f, c in catchers.items():
        if len(c) == 1:
            single.setdefault(next(iter(c)), []).append(f)
    redundant = [g for g in gates if any(g in c for c in catchers.values())
                 and all(len(c) > 1 for c in catchers.values() if g in c)]
    useless = [g for g in gates if not any(g in c for c in catchers.values())]
    miss_rate = {}
    for g in gates:
        runs = [row[g] for row in m.values() if g in row]
        miss_rate[g] = sum(not x for x in runs) / len(runs) if runs else 0.0
    expected = 0.0
    for f, row in m.items():
        p = 1.0
        for g in row:
            p *= miss_rate[g]
        expected += p
    misses = {g: {f for f, row in m.items() if g in row and not row[g]} for g in gates}
    jac = []
    for i, a in enumerate(gates):
        for b in gates[i + 1:]:
            both = {f for f in m if a in m[f] and b in m[f]}
            ma, mb = misses[a] & both, misses[b] & both
            u = ma | mb
            if u:
                jac.append((len(ma & mb) / len(u), a, b))
    jac.sort(key=lambda x: (-x[0], x[1], x[2]))
    left = {f for f, c in catchers.items() if c}
    cover = []
    while left:
        g = max(gates, key=lambda g: (sum(g in catchers[f] for f in left), -gates.index(g)))
        cover.append(g)
        left -= {f for f in left if g in catchers[f]}
    verdict = "LEAKY" if escapes else ("THIN" if single else "LAYERED")
    return {"faults": len(m), "gates": gates, "escapes": escapes,
            "redundancy": {f: len(c) for f, c in catchers.items()}, "single_point": single,
            "redundant": redundant, "useless": useless, "miss_rate": miss_rate,
            "expected_escapes": expected, "observed_escapes": len(escapes),
            "alignment": (len(escapes) / expected) if expected > 0 else (float("inf") if escapes else 1.0),
            "aligned_pairs": jac[:pairs], "cover": cover, "verdict": verdict}


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    csv_text = ("fault,lint,unit,canary,review\n"
                "f1,1,1,0,0\n"   # two catchers
                "f2,0,1,0,0\n"   # only unit -> unit single-point
                "f3,0,0,0,0\n"   # escape
                "f4,1,0,1,0\n"
                "f5,0,,0,0\n"    # unit not run on f5; still an escape
                "f6,1,1,1,0\n")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.csv"
        p.write_text(csv_text, encoding="utf-8")
        a = analyse(load(p))
        t("escapes = faults no gate catches", a["escapes"] == ["f3", "f5"])
        t("unit is the single point for f2", a["single_point"] == {"unit": ["f2"]})
        t("lint and canary are redundant, unit is not", a["redundant"] == ["canary", "lint"])
        t("review catches nothing -> useless", a["useless"] == ["review"])
        t("blank cell excluded from the miss rate", abs(a["miss_rate"]["review"] - 1.0) < 1e-12
          and abs(a["miss_rate"]["unit"] - 0.4) < 1e-12)
        # miss rates lint 1/2, unit 2/5 (5 runs), canary 2/3, review 1: five faults give 2/15 each, f5 (unit not
        # run) gives 1/3, so 1.0 escape expected under independence; 2 observed.
        t("expected escapes under independence = sum of miss-rate products", abs(a["expected_escapes"] - 1.0) < 1e-9)
        t("aligned holes -> alignment ratio 2.0", abs(a["alignment"] - 2.0) < 1e-9)
        t("greedy cover catches all catchable faults with 2 gates", sorted(a["cover"]) == ["lint", "unit"])
        t("verdict LEAKY", a["verdict"] == "LEAKY")
        good = {"a": {"g1": True, "g2": True}, "b": {"g1": True, "g2": True}}
        t("every fault caught twice -> LAYERED", analyse(good)["verdict"] == "LAYERED")
        thin = {"a": {"g1": True, "g2": False}}
        t("one catcher -> THIN", analyse(thin)["verdict"] == "THIN")
        j = Path(td) / "m.jsonl"
        j.write_text('{"fault":"x","gate":"g","caught":false}\n', encoding="utf-8")
        t("JSONL input", analyse(load(j))["escapes"] == ["x"])
        bad = Path(td) / "b.csv"
        bad.write_text("fault,g\nx,maybe\n", encoding="utf-8")
        try:
            load(bad)
            t("non-catch cell refused", False)
        except ValueError:
            t("non-catch cell refused", True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    pairs = int(argv[argv.index("--pairs") + 1]) if "--pairs" in argv else 3
    a = analyse(load(Path(argv[0])), pairs)
    print(f"{a['faults']} faults x {len(a['gates'])} gates")
    print(f"ESCAPES ({len(a['escapes'])}): {', '.join(a['escapes']) or '-'}")
    for g, fs in sorted(a["single_point"].items()):
        print(f"SINGLE-POINT {g}: only catcher of {', '.join(fs)}")
    print(f"REDUNDANT: {', '.join(a['redundant']) or '-'}   CATCHES NOTHING: {', '.join(a['useless']) or '-'}")
    print(f"escapes observed {a['observed_escapes']} vs {a['expected_escapes']:.2f} if gates missed independently "
          f"(alignment {a['alignment']:.2f})")
    for jv, x, y in a["aligned_pairs"]:
        print(f"aligned holes {x} + {y}: miss-set Jaccard {jv:.2f}")
    print(f"greedy cover: {', '.join(a['cover'])}")
    print("VERDICT", a["verdict"])
    return 0 if a["verdict"] == "LAYERED" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
