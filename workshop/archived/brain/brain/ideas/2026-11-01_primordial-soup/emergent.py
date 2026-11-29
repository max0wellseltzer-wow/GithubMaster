"""emergent.py: every number in EMERGENT_2026-11-05.md, recomputed from the records. Reads only; prints labelled lines.

  python emergent.py            all sections
  python emergent.py selftest   the three statistics on planted data

Sources: ledger.jsonl, shuffle_log.jsonl, spotcheck.jsonl, living_verdicts.jsonl, facts.json, pilot/RESULT.md,
exapt_results.jsonl (if present), skill-library/*/SKILL.md, skill-library/lineage-ledger/LINEAGE.jsonl.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"


def load_mod(name):
    s = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def two_prop_z(k1, n1, k2, n2):
    p = (k1 + k2) / (n1 + n2)
    return (k1 / n1 - k2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))


def spearman(xs, ys):
    def rank(a):
        s = sorted(range(len(a)), key=lambda i: a[i])
        r = [0.0] * len(a)
        i = 0
        while i < len(s):
            j = i
            while j + 1 < len(s) and a[s[j + 1]] == a[s[i]]:
                j += 1
            for k in range(i, j + 1):
                r[s[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    den = math.sqrt(sum((rx[i] - mx) ** 2 for i in range(n)) * sum((ry[i] - my) ** 2 for i in range(n)))
    return num / den if den else 0.0


def rerolled(ideas):
    """Tries that re-rolled an (object, reactor) pair whose every earlier try had died, and how many of those were kept."""
    hist = collections.defaultdict(list)
    again = kept = 0
    for r in ideas:
        key = (r.get("object"), r.get("reactor"))
        if hist[key] and not any(hist[key]):
            again += 1
            kept += r["fate"] == "kept"
        hist[key].append(r["fate"] == "kept")
    return again, kept, len(hist)


def crowding(ideas, window=100, least=5):
    """(share of window, keep rate) per reactor per window, for reactors with at least `least` cells in the window."""
    pts = []
    for i in range(0, len(ideas) - window + 1, window):
        w = ideas[i:i + window]
        by = collections.defaultdict(list)
        for r in w:
            by[r.get("reactor")].append(r["fate"] == "kept")
        pts += [(len(v) / len(w), sum(v) / len(v)) for v in by.values() if len(v) >= least]
    return pts


def main():
    P, E, X = load_mod("pulse"), load_mod("ecology"), load_mod("exapt")
    rows = jl(HERE / "ledger.jsonl")
    ideas = [r for r in rows if r.get("fate")]
    kept = [r for r in ideas if r["fate"] == "kept"]
    cost = sum(r.get("cost", 0) for r in rows if r.get("kind") == "cost")
    print("## 1 counts")
    print(f"decided {len(ideas)}: kept {len(kept)}, dead {sum(r['fate'] == 'dead' for r in ideas)}, piled {sum(r['fate'] == 'piled' for r in ideas)}; "
          f"cost rows {sum(r.get('kind') == 'cost' for r in rows)} = ${cost:.2f}, ${cost / len(kept):.3f} per kept, ${cost / len(ideas):.3f} per decided")
    auto = [r for r in ideas if r.get("judge") != "living"]
    liv = [r for r in ideas if r.get("judge") == "living"]
    ka, kl = sum(r["fate"] == "kept" for r in auto), sum(r["fate"] == "kept" for r in liv)
    print("## 2 judges")
    print(f"automated (two blind Sonnet judges): kept {ka}/{len(auto)} = {ka / len(auto):.3f}; living Claude: kept {kl}/{len(liv)} = {kl / len(liv):.3f}; two-proportion z = {two_prop_z(ka, len(auto), kl, len(liv)):.1f}")
    print(f"living judge scores: useful {sorted(collections.Counter(r.get('use') for r in liv).items(), key=str)}, fascinating {sorted(collections.Counter(r.get('fas') for r in liv).items(), key=str)}")
    spot = jl(HERE / "spotcheck.jsonl")
    lv = jl(HERE / "living_verdicts.jsonl")
    print(f"spot-checks shown to Max: {len(spot)}, answered: {sum(s.get('max') is not None for s in spot)}; re-judge verdicts by a living session: {len(lv)} "
          f"({collections.Counter(v['verdict'] for v in lv).most_common()}), overrules {sum(1 for v in lv if v.get('overrule'))}")
    print(f"pilot: {open(HERE / 'pilot/RESULT.md', encoding='utf8').read().splitlines()[2][:60]} ... Fisher p 0.00078; judge agreement 190/201 (pilot/RESULT.md)")
    print("## 3 deaths")
    print(f"automated-judge deaths by reason: {collections.Counter(r.get('why') for r in auto if r['fate'] == 'dead').most_common(4)}")
    print("## 4 windows (pulse.vitals)")
    for v in P.vitals(ideas):
        print(f"  {v['start']:4d} n={v['n']:3d} {v['judge']:6s} keep {v['keep']:.2f} dup_share {v['dup_share']:.2f} fresh {v['fresh_share']:.2f} objects {v['objects']} H_words {v['H_words']:.2f}")
    print("## 5 objects (ecology)")
    print("\n".join("  " + x for x in E.report(rows).splitlines()[:4]))
    print("## 6 reactors, automated judges, n >= 40")
    by = collections.defaultdict(list)
    for r in auto:
        by[r.get("reactor")].append(r["fate"] == "kept")
    print("  " + ", ".join(f"{k} {sum(v) / len(v):.2f} (n={len(v)})" for k, v in sorted(by.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])) if len(v) >= 40))
    again, kept_again, pairs = rerolled(ideas)
    print("## 7 re-rolled pairs")
    print(f"  distinct (object, reactor) pairs {pairs}; tries that re-rolled an all-dead pair {again}; of those kept {kept_again} ({kept_again / max(1, again):.0%})")
    pts = crowding(ideas)
    print("## 8 crowding")
    print(f"  Spearman(reactor share of window, reactor keep rate in window) = {spearman([p[0] for p in pts], [p[1] for p in pts]):+.2f} over {len(pts)} reactor-window cells")
    print("## 9 writer segments (shuffles that stood)")
    cuts = [(0, "start", "claude-sonnet-5-5", "default MIX")] + [(s["at"], f"shuffle {s['n']}", s.get("writer"), "+".join(s.get("recipe", []))) for s in P.standing(jl(HERE / "shuffle_log.jsonl"))]
    cuts.sort()
    for k, (at, label, writer, recipe) in enumerate(cuts):
        end = cuts[k + 1][0] if k + 1 < len(cuts) else len(ideas)
        w = ideas[at:end]
        if w:
            print(f"  [{at},{end}) {label} writer {writer} recipe {recipe}: keep {sum(r['fate'] == 'kept' for r in w) / len(w):.2f} n={len(w)} judge {collections.Counter(r.get('judge', 'auto') for r in w).most_common(1)[0][0]}")
    print("## 10 tracks")
    tr = collections.defaultdict(list)
    for r in ideas:
        tr[r.get("track")].append(r["fate"] == "kept")
    print("  " + ", ".join(f"{k} {sum(v) / len(v):.2f} (n={len(v)})" for k, v in tr.items()))
    print("## 11 lens")
    lenses = collections.Counter()
    born = notyet = helped = 0
    for d in LIB.iterdir():
        p = d / "SKILL.md"
        if p.is_file():
            t = p.read_text(encoding="utf8", errors="replace")
            if "Born from:" in t:
                born += 1
                notyet += "Not yet shown to help on a real task" in t
                helped += bool(re.search(r"shown to help|helped on", t)) and "Not yet shown" not in t
                m = re.search(r"^Born from: [^.]*\. Lens: ([^.]*)\.", t, re.M)
                if m:
                    lenses[m.group(1).strip()] += 1
    print(f"  ledger rows carrying a lens field: {sum('lens' in r for r in ideas)} of {len(ideas)} (the field is new on 2026-11-05); lens lines in kept skills: {sum(lenses.values())} over {len(lenses)} distinct lenses")
    print("## 12 parents")
    L = jl(LIB / "lineage-ledger/LINEAGE.jsonl")
    soup = [r for r in L if str(r.get("operator", "")).startswith(("soup:", "rescue:"))]
    print(f"  LINEAGE.jsonl rows {len(L)}, soup rows {len(soup)}; their parents are the finder's two nearest skills after writing (forge2.create, living.rule), except reactor breed/invert/split")
    print("## 13 library")
    print(f"  skills with 'Born from:' {born}; saying 'Not yet shown to help on a real task' {notyet}; recording help on a real task {helped}")
    out = HERE / "exapt_results.jsonl"
    if out.exists():
        print("## 14 exaptation (exapt.report)")
        print("\n".join("  " + x for x in X.report(out).splitlines()))
    print("## 15 the autopilot")
    seg = P.judge_segment(ideas[:P.resets(ideas)[1]] if len(P.resets(ideas)) > 1 else ideas)
    print(f"  forge2.quality needed 800 decided rows after a reset (state 'at' starts at 50); pulse on the first segment: p0 {seg['p0']}, alarm at row {seg['alarm']}, verdict {seg['verdict']}")
    print(f"  shuffle log: {len([s for s in jl(HERE / 'shuffle_log.jsonl') if 'n' in s])} shuffles logged, {len([s for s in jl(HERE / 'shuffle_log.jsonl') if 'undone' in s])} undone, "
          f"{sum(1 for s in jl(HERE / 'shuffle_log.jsonl') if str(s.get('why', '')).startswith('Max'))} asked by Max")


def selftest():
    ok = {}
    ok["two-proportion z of equal rates is 0"] = abs(two_prop_z(50, 100, 25, 50)) < 1e-9
    ok["Spearman of a perfect monotone relation is +1, of its reverse -1"] = abs(spearman([1, 2, 3, 4], [2, 4, 6, 8]) - 1) < 1e-9 and abs(spearman([1, 2, 3, 4], [8, 6, 4, 2]) + 1) < 1e-9
    ideas = [dict(object="o", reactor="r", fate="dead"), dict(object="o", reactor="r", fate="kept"), dict(object="o", reactor="r", fate="dead"), dict(object="p", reactor="r", fate="dead")]
    ok["re-rolled pairs: one re-roll of an all-dead pair, and it was kept"] = rerolled(ideas) == (1, 1, 2)
    pts = crowding([dict(reactor="a" if i % 4 else "b", fate="kept" if i % 2 else "dead") for i in range(200)], window=100, least=5)
    ok["crowding gives one point per reactor per window with enough cells"] = len(pts) == 4 and all(0 < s < 1 for s, _ in pts)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("PASS" if all(ok.values()) else f"FAIL ({sum(not v for v in ok.values())})"))
    return all(ok.values())


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "selftest":
        sys.exit(0 if selftest() else 1)
    main()
