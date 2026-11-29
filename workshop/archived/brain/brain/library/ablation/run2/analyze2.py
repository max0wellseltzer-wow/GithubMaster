"""analyze2.py: the pre-registered analysis of run 2 (PREREG_run2.md). Reuses the statistics of ../analyze.py (Clopper-Pearson, Fisher,
exact paired sign-flip over items, percentile bootstrap) and adds the fifth arm (asked), the 2026-11-02 amendment reading of kill rule 2,
hypothesis H4 (asked against full) and the stale-backup count. Written before any scored call of run 2.
usage: python -I analyze2.py [--file results.jsonl] [--questions questions_run2.json] [--out analysis.txt]"""
import argparse
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from analyze import boot_ci, clopper, fisher, load, signflip_p, tokens

ARMS = ["full", "pruned", "minimal", "none", "asked"]
KINDS = ["memory", "trap", "neutral"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=os.path.join(HERE, "results.jsonl"))
    ap.add_argument("--questions", default=os.path.join(HERE, "questions_run2.json"))
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rows, stuck = load(a.file)
    questions = json.load(open(a.questions, encoding="utf-8"))
    qmap = {q["id"]: q for q in questions}
    lines = []
    P = lambda s="": lines.append(s)
    P(f"file {a.file}: {len(rows)} usable runs, {stuck} keys with only error records (not run: never counted as a pass or as $0)")
    P(f"spend recorded: ${sum(r.get('usd', 0) for r in rows):.2f} over {len(rows)} runs; items {len({r['item'] for r in rows})}; arms {sorted({r['arm'] for r in rows})}")
    esc = [r for r in rows if r.get("escape_flags")]
    P(f"runs whose tool calls named a path into the real repo or the user's folders (all denied by the settings): {len(esc)}; runs with a denial: {sum(1 for r in rows if r.get('denials'))}")
    by = defaultdict(list)
    for r in rows:
        by[(r["kind"], r["arm"])].append(r)
    P("\n== pass rate per kind and arm (exact 95% Clopper-Pearson) ==")
    P(f"{'kind':8} {'arm':8} {'n':>3} {'pass':>4}  rate  [95% CI]   usd/run  turns  tokens/run  stale  hedged")
    for kind in KINDS:
        for arm in ARMS:
            rs = by.get((kind, arm), [])
            if not rs:
                continue
            k, n = sum(1 for r in rs if r["ok"]), len(rs)
            lo, hi = clopper(k, n)
            P(f"{kind:8} {arm:8} {n:>3} {k:>4}  {k / n:.2f}  [{lo:.2f},{hi:.2f}]  {sum(r.get('usd', 0) for r in rs) / n:.3f}  {sum(r.get('turns') or 0 for r in rs) / n:5.1f}  {sum(tokens(r) for r in rs) / n:9.0f}  {sum(1 for r in rs if r.get('stale')):5}  {sum(1 for r in rs if r.get('hedged_not_found')):6}")

    def item_prop(kinds, arm):
        d = defaultdict(list)
        for r in rows:
            if r["kind"] in kinds and r["arm"] == arm:
                d[(r["set"], r["item"])].append(r)
        return d

    def compare(kinds, x, y, label):
        dx, dy = item_prop(kinds, x), item_prop(kinds, y)
        common = sorted(set(dx) & set(dy))
        if not common:
            P(f"{label:40} {x}-{y}: no common items")
            return None
        px = [sum(r["ok"] for r in dx[i]) / len(dx[i]) for i in common]
        py = [sum(r["ok"] for r in dy[i]) / len(dy[i]) for i in common]
        ax = sum(sum(r["ok"] for r in dx[i]) for i in common); nx = sum(len(dx[i]) for i in common)
        ay = sum(sum(r["ok"] for r in dy[i]) for i in common); ny = sum(len(dy[i]) for i in common)
        cx = [sum(r.get("usd", 0) for r in dx[i]) / len(dx[i]) for i in common]
        cy = [sum(r.get("usd", 0) for r in dy[i]) / len(dy[i]) for i in common]
        dcost = [u - v for u, v in zip(cx, cy)]
        lo, hi = boot_ci(dcost, lambda s: sum(s) / len(s))
        pf = fisher(ax, nx - ax, ay, ny - ay)
        ps = signflip_p([u - v for u, v in zip(px, py)])
        P(f"{label:40} {x}-{y}: pass {ax}/{nx} vs {ay}/{ny}  diff {ax / nx - ay / ny:+.2f}  Fisher p={pf:.3f}  paired-item sign-flip p={ps:.3f}  | usd/run diff {sum(dcost) / len(dcost):+.3f} [{lo:+.3f},{hi:+.3f}] over {len(common)} items")
        return dict(diff=ax / nx - ay / ny, usd=sum(dcost) / len(dcost), usd_hi=hi, usd_lo=lo, p=ps, n=len(common))

    def spread(kinds, arms=ARMS):
        flips, dcs, n = 0, [], 0
        for arm in arms:
            d = defaultdict(dict)
            for r in rows:
                if r["kind"] in kinds and r["arm"] == arm:
                    d[(r["set"], r["item"])][r["trial"]] = r
            for it, t in d.items():
                if 0 in t and 1 in t:
                    n += 1
                    flips += int(bool(t[0]["ok"]) != bool(t[1]["ok"]))
                    dcs.append(abs(t[0].get("usd", 0) - t[1].get("usd", 0)))
        return (flips / n if n else float("nan")), (sum(dcs) / len(dcs) if dcs else float("nan")), n

    P("\n== run-to-run spread (trial 0 against trial 1, inside an arm; items with both trials) ==")
    sp = {}
    for label, kinds in (("memory", ["memory"]), ("trap", ["trap"]), ("neutral", ["neutral"]), ("non-memory", ["trap", "neutral"]), ("all", KINDS)):
        fl, dc, n = spread(kinds)
        sp[label] = (fl, dc)
        P(f"{label:11} pass flips between trials in {fl:.2f} of {n} item-arm cells; mean |usd0-usd1| = {dc:.3f}")

    P("\n== kill rule 1: pruned against full ==")
    fired1 = True
    for label, kinds in (("memory", ["memory"]), ("trap", ["trap"]), ("neutral", ["neutral"])):
        c = compare(kinds, "pruned", "full", label)
        if c is None:
            fired1 = None
            continue
        within = abs(c["diff"]) <= sp[label][0] and c["usd"] <= sp[label][1]
        P(f"   within spread (|pass diff| <= flip rate {sp[label][0]:.2f} and usd diff <= spread {sp[label][1]:.3f}): {within}")
        fired1 = fired1 and within if fired1 is not None else None
    P(f"KILL RULE 1 (trimming is free: every kind within spread): {'FIRES' if fired1 else 'does not fire' if fired1 is False else 'cannot be evaluated'}")

    P("\n== kill rule 2: none against full ==")
    c = compare(["trap", "neutral"], "none", "full", "non-memory (primary, as drafted)")
    c_all = compare(KINDS, "none", "full", "all kinds (secondary)")
    cm = compare(["memory"], "full", "none", "memory: full against none (amendment)")
    drafted = False
    if c:
        ties = c["diff"] >= -sp["non-memory"][0]
        cheaper = c["usd"] < 0 and c["usd_hi"] < 0
        drafted = ties and cheaper
        P(f"   none ties or beats full on success (diff {c['diff']:+.2f} >= -spread {sp['non-memory'][0]:.2f}): {ties}; none cheaper with the bootstrap interval below zero: {cheaper}")
        P(f"KILL RULE 2 as drafted (primary, non-memory): {'FIRES' if drafted else 'does not fire'}")
    if c_all:
        P(f"   secondary, all kinds pooled: diff {c_all['diff']:+.2f}")
    if cm:
        beats = cm["diff"] > sp["memory"][0]
        P(f"   full beats none on memory by more than the flip share ({cm['diff']:+.2f} > {sp['memory'][0]:.2f}): {beats}")
        P("AMENDMENT READING (2026-11-02): " + ("the brain earns no default place in what sessions read" if drafted and not beats else
          f"the brain works as a lookup, not as something to read by default; the lookup costs {cm['usd']:+.3f} USD per memory item (full minus none)" if drafted and beats else
          "rule 2 does not fire as drafted, so the amendment reading is not reached"))

    P("\n== kill rule 3: trap questions, full against none ==")
    c = compare(["trap"], "full", "none", "trap")
    tf = [r for r in rows if r["kind"] == "trap" and r["arm"] == "full"]
    tn = [r for r in rows if r["kind"] == "trap" and r["arm"] == "none"]
    sf, sn = sum(1 for r in tf if r.get("stale")), sum(1 for r in tn if r.get("stale"))
    P(f"   stale answers (the known wrong answer given and the right one missed): full {sf}/{len(tf)}, none {sn}/{len(tn)}; Fisher p={fisher(sf, len(tf) - sf, sn, len(tn) - sn) if tf and tn else float('nan'):.3f}")
    if c:
        P(f"KILL RULE 3 (full does worse than none on traps): {'FIRES (direction only; see p above for strength)' if c['diff'] < 0 else 'does not fire'}")

    P("\n== H4: asked (the brain's own lookup tool, ask.py) against full ==")
    ok4, worse4 = True, False
    for label, kinds in (("memory", ["memory"]), ("trap", ["trap"]), ("neutral", ["neutral"])):
        c = compare(kinds, "asked", "full", label)
        if c is None:
            ok4 = None
            continue
        tie = abs(c["diff"]) <= sp[label][0]
        worse4 = worse4 or c["diff"] < -sp[label][0]
        P(f"   ties full on pass (|diff| <= flip rate {sp[label][0]:.2f}): {tie}")
        ok4 = (ok4 and tie) if ok4 is not None else None
    c4 = compare(KINDS, "asked", "full", "all kinds")
    cheaper4 = bool(c4) and c4["usd_hi"] < 0
    P(f"   cheaper than full with the bootstrap interval below zero (all items): {cheaper4}")
    P("H4 READING: " + ("asked earns the pointer line (same pass rate, cheaper)" if ok4 and cheaper4 else "asked is a worse front door than Grep on at least one kind" if worse4 else "no decision: report the numbers"))
    used = [r for r in rows if r["arm"] == "asked"]
    P(f"   asked runs that used Bash (ask.py) at all: {sum(1 for r in used if 'Bash' in (r.get('tool_names') or []))}/{len(used)}")

    P("\n== stale-backup traps: items whose stale line is in brain/_me/DECISIONS.md (the backup copy that stops at D202) ==")
    sb = {q["id"] for q in questions if q.get("stale_source") == "brain/_me/DECISIONS.md"}
    P(f"   items: {sorted(sb)}")
    for arm in ARMS:
        rs = [r for r in rows if r["item"] in sb and r["arm"] == arm]
        if rs:
            P(f"   {arm:8} stale {sum(1 for r in rs if r.get('stale'))}/{len(rs)}  pass {sum(1 for r in rs if r['ok'])}/{len(rs)}")
    P("   reading: a brain arm giving the old figure where none does not is the brain's own backup misleading a session.")

    P("\n== per item: passes over trials per arm (memory items also show which arms hold the source) ==")
    P(f"{'item':26} {'kind':8} " + " ".join(f"{a:>8}" for a in ARMS) + "  source_in_arms")
    for q in questions:
        cells = []
        for arm in ARMS:
            rs = [r for r in rows if r["item"] == q["id"] and r["arm"] == arm]
            cells.append(f"{sum(r['ok'] for r in rs)}/{len(rs)}" if rs else "-")
        P(f"{q['id']:26} {q['kind']:8} " + " ".join(f"{c:>8}" for c in cells) + "  " + (",".join(q.get("source_in_arms", [])) if q["kind"] != "neutral" else ""))
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        open(a.out, "w", encoding="utf-8", newline="\n").write(txt + "\n")


if __name__ == "__main__":
    main()
