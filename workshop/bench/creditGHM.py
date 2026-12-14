"""creditGHM.py: which PIECE inside a preset saves, costs, helps or hurts, from the runs usage.txt already holds.
Reads only. No session, no tokens.

    python -B workshop/bench/creditGHM.py              every piece the runs can tell apart: cost and RIGHT-rate effect
    python -B workshop/bench/creditGHM.py --exact      only runs whose pieces_sha is the preset as it is now (fewer, surer)
    python -B workshop/bench/creditGHM.py --md         the same as a markdown table
    python -B workshop/bench/creditGHM.py --pairs      the always-together groups ("a + b") as fusion candidates (idea 15)
    python -B workshop/bench/creditGHM.py --parasites  pieces that cost more while a piece beside them in a preset is
                                                       called SAVES or HELPS RIGHT: they may ride on its credit (idea 16)
    python -B workshop/bench/creditGHM.py --selftest   fake runs with known piece effects: must find them, and must
                                                       refuse to split two pieces that are always on together

Why (2026-12-12): odds and rent ask "does this PRESET beat bare?". Max asked "what works and what does not". A
preset is a bundle, and bundles overlap: lean-long and x-apex share most pieces. That overlap is a set of equations,
and this solves it, so each piece gets its own share.

How:
- One row per run: its question (sheet, q, phase, model, implements, as rent_sides keys it) and the pieces its arm
  had on. `bare` has none; `<preset>~<piece>` is the preset without that piece; `@KEY=value` is one more lever.
- Within one question: log(cost) = the question's own level + the sum of its pieces' effects + noise. The same for
  RIGHT (1) or WRONG (0). Fitted together over every question (fixed effects, a light ridge).
- Honest about what it cannot know:
  * pieces whose on/off is the same in every run of every question are ONE group ("a + b"): no verdict for either
    alone; the NEXT runs line names the run that would split them;
  * a piece tangled with others in a less plain way (VIF over 30) is TANGLED, not judged;
  * a piece varied in fewer than 3 questions is FEW QUESTIONS, not judged;
  * each interval is the wider of two: by question (cluster-robust: two runs of one question are not two proofs) and
    by run (so a question whose runs all said the same cannot shrink it to nothing); it uses Student's t on the
    number of questions the piece was varied in, so a piece seen in 4 questions gets a wide one;
  * a call needs the 95% interval to leave zero. Per measure, about 1 in 20 with no effect is called anyway (about
    1 in 10 pieces, with two measures); the report prints that count for the measures it judged.
  * cost and RIGHT are judged apart: a piece can be SAVES on cost and TANGLED on RIGHT, and says both.
- The arm's piece list is today's preset file. A preset changed since a run is counted as it is now; --exact keeps
  only runs whose pieces_sha matches today's (benchGHM's own hash) when that matters.
"""
from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
USAGE = HERE / "usage.txt"
LAM, Z, VIF_MAX, MIN_Q, SEE = 1e-6, 1.96, 30.0, 3, math.log(1.15)
# LAM: a ridge only to keep the solve defined, scaled by the mean diagonal, so it neither shrinks effects nor hides a
# tangle (VIF reads the same inverse: an exact tangle shows as about 1/LAM). Z: the 95% bar at many questions.
T975 = {2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 12: 2.179,
        15: 2.131, 20: 2.086, 30: 2.042, 60: 2.000}


def t975(questions: int) -> float:
    """Student's t, 95% two-sided, at questions - 1 degrees of freedom (the next smaller table row: never too narrow)."""
    df = questions - 1
    return Z if df > 60 else T975[max([k for k in T975 if k <= max(df, 2)])]


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def arm_pieces(arm, presets: dict):
    """The set of pieces an arm had on, or None when its preset is unknown here."""
    if not arm or arm == "bare":
        return frozenset()
    name, _, knob = arm.partition("@")
    base, *drop = name.split("~")
    if base not in presets:
        return None
    on = {p.split()[0] for p in presets[base].get("pieces", []) if p.split()} - set(drop)
    return frozenset(on | ({"@" + knob} if knob else set()))


def question(row: dict) -> tuple:
    return (row.get("sheet"), row.get("q"), row.get("phase"), row.get("model"), bool(row.get("implements")))


def rows_of(rows: list, presets: dict, exact=None) -> tuple:
    """(cost data, right data, counts). Data rows: (question, pieces, y). `exact`: {preset: today's sha}."""
    cost, right, skipped = [], [], {"arm with no preset file today": 0, "old sha": 0, "no cost": 0}
    for row in rows:
        on = arm_pieces(row.get("arm"), presets)
        if on is None:
            skipped["arm with no preset file today"] += 1
            continue
        base = (row.get("arm") or "bare").partition("@")[0].split("~")[0]
        if exact is not None and base != "bare" and row.get("pieces_sha") != exact.get(base):
            skipped["old sha"] += 1
            continue
        usd = row.get("cost_list_usd") or 0
        if usd > 0:
            cost.append((question(row), on, math.log(usd)))
        else:
            skipped["no cost"] += 1
        if row.get("verdict") in ("RIGHT", "WRONG"):
            right.append((question(row), on, 1.0 if row["verdict"] == "RIGHT" else 0.0))
    return cost, right, skipped


def invert(a: list) -> list:
    """Gauss-Jordan with partial pivoting; `a` is square and (with the ridge) never singular."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        m[c] = [v / piv for v in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [row[n:] for row in m]


def columns(data: list) -> tuple:
    """The questions that tell pieces apart, and the columns: pieces whose demeaned on/off is identical everywhere
    merge into one ("a + b"). Returns (usable groups, column names, piece -> column, support per column)."""
    groups: dict = {}
    for q, on, y in data:
        groups.setdefault(q, []).append((on, y))
    usable, sig = [], {}
    for q, rs in sorted(groups.items(), key=str):
        sets = {on for on, _ in rs}
        if len(rs) < 2 or len(sets) < 2:
            continue
        varying = frozenset().union(*sets) - frozenset.intersection(*sets)
        usable.append((q, rs, varying))
        for p in varying:
            sig.setdefault(p, []).append((len(usable) - 1, tuple(p in on for on, _ in rs)))
    merged: dict = {}
    for p, s in sig.items():
        merged.setdefault(tuple(s), []).append(p)
    names, where, support = [], {}, []
    for members in sorted(merged.values(), key=lambda m: sorted(m)):
        names.append(" + ".join(sorted(members)))
        support.append(len(sig[members[0]]))
        for p in members:
            where[p] = len(names) - 1
    return usable, names, where, support


def fit(data: list) -> dict:
    """Fixed-effect ridge with cluster-robust intervals. Returns {column: (effect, se, vif)} plus the bookkeeping."""
    usable, names, where, support = columns(data)
    k = len(names)
    if not k:
        return {"names": [], "est": [], "se": [], "vif": [], "support": [], "groups": 0, "sd": 0.0, "where": {}}
    xtx = [[0.0] * k for _ in range(k)]
    xty = [0.0] * k
    demeaned = []
    for q, rs, varying in usable:
        cols = sorted({where[p] for p in varying})
        n = len(rs)
        xs = [[sum(1.0 for p in on if p in varying and where[p] == c) for c in cols] for on, _ in rs]
        for c in range(len(cols)):          # a merged column counts once per row, not once per member
            for x in xs:
                x[c] = 1.0 if x[c] else 0.0
        mean_x = [sum(x[c] for x in xs) / n for c in range(len(cols))]
        mean_y = sum(y for _, y in rs) / n
        dx = [[x[c] - mean_x[c] for c in range(len(cols))] for x in xs]
        dy = [y - mean_y for _, y in rs]
        demeaned.append((cols, dx, dy))
        for x, y in zip(dx, dy):
            for i, ci in enumerate(cols):
                if x[i]:
                    xty[ci] += x[i] * y
                    for j, cj in enumerate(cols):
                        xtx[ci][cj] += x[i] * x[j]
    lam = LAM * (sum(xtx[i][i] for i in range(k)) / k or 1.0)
    a = [[xtx[i][j] + (lam if i == j else 0.0) for j in range(k)] for i in range(k)]
    ainv = invert(a)
    est = [sum(ainv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    meat = [[0.0] * k for _ in range(k)]
    sse, rows = 0.0, 0
    for cols, dx, dy in demeaned:
        score = {}
        for x, y in zip(dx, dy):
            e = y - sum(x[i] * est[c] for i, c in enumerate(cols))
            sse, rows = sse + e * e, rows + 1
            for i, c in enumerate(cols):
                score[c] = score.get(c, 0.0) + x[i] * e
        for ci, si in score.items():
            for cj, sj in score.items():
                meat[ci][cj] += si * sj
    g = len(demeaned)
    small = g / (g - 1) if g > 1 else 1.0
    # var = ainv meat ainv (by question), floored by sigma^2 ainv xtx ainv (by run): a question whose runs all said the
    # same thing has a score of 0, and the by-question interval alone would shrink to nothing (dupes.graph +0 [+0, +0])
    sigma2 = sse / max(1, rows - g - k)
    se = []
    for i in range(k):
        robust = [sum(ainv[i][a_] * meat[a_][b] for a_ in range(k)) for b in range(k)]
        plain = [sum(ainv[i][a_] * xtx[a_][b] for a_ in range(k)) for b in range(k)]
        se.append(math.sqrt(max(0.0, small * sum(robust[b] * ainv[b][i] for b in range(k)),
                                sigma2 * sum(plain[b] * ainv[b][i] for b in range(k)))))
    vif = [xtx[i][i] * ainv[i][i] for i in range(k)]
    return {"names": names, "est": est, "se": se, "vif": vif, "support": support, "groups": g,
            "sd": math.sqrt(sse / max(1, rows - g)), "where": where}


def judge(got, up: str, down: str) -> str:
    """One measure: (effect, se, vif, questions) -> up / down / "" (no clear effect) / FEW QUESTIONS / TANGLED."""
    if not got:
        return ""
    b, s, v, n = got
    if n < MIN_Q:
        return "FEW QUESTIONS"
    if v > VIF_MAX:
        return "TANGLED"
    t = t975(n)
    return up if b - t * s > 0 else down if b + t * s < 0 else ""


def verdict(cost_i, right_i) -> str:
    """Both measures, judged apart: a call on one is never hidden by a tangle on the other."""
    said = [(judge(cost_i, "COSTS", "SAVES"), "cost", cost_i), (judge(right_i, "HELPS RIGHT", "HURTS RIGHT"), "right", right_i)]
    calls = [w for w, _, got in said if got and w not in ("", "FEW QUESTIONS", "TANGLED")]
    stuck = [f"{what} {w.lower()}" for w, what, got in said if got and w in ("FEW QUESTIONS", "TANGLED")]
    if calls:
        return ", ".join(calls) + (f" ({'; '.join(stuck)})" if stuck else "")
    whole = {w for w, _, got in said if got}
    if whole and whole <= {"FEW QUESTIONS", "TANGLED"}:
        return "FEW QUESTIONS" if "FEW QUESTIONS" in whole else "TANGLED"
    return "NO CLEAR EFFECT" + (f" ({'; '.join(stuck)})" if stuck else "")


def report(rows: list, presets: dict, exact=None, md=False) -> tuple:
    """(lines, table rows as dicts)."""
    cost, right, skipped = rows_of(rows, presets, exact)
    fc, fr = fit(cost), fit(right)
    look = lambda f, name: (lambda i: (f["est"][i], f["se"][i], f["vif"][i], f["support"][i]))(f["names"].index(name)) \
        if name in f["names"] else None
    out = []
    for name in sorted(set(fc["names"]) | set(fr["names"])):
        c, r = look(fc, name), look(fr, name)
        out.append({"piece": name, "cost": c, "right": r, "verdict": verdict(c, r),
                    "questions": max((c or (0, 0, 0, 0))[3], (r or (0, 0, 0, 0))[3])})
    order = {"SAVES": 0, "HELPS RIGHT": 0, "COSTS": 1, "HURTS RIGHT": 1, "NO CLEAR EFFECT": 2, "TANGLED": 3, "FEW QUESTIONS": 4}
    out.sort(key=lambda d: (min(order.get(w, 2) for w in d["verdict"].split(" (")[0].split(", ")), d["piece"]))
    def shown(got, scale):
        if not got:
            return "-"
        b, s, v, n = got
        if v > VIF_MAX:
            return "tangled"
        t, ex = t975(n), (lambda x: math.exp(max(-50.0, min(50.0, x))) - 1)
        return (f"{ex(b):+.0%} [{ex(b - t * s):+.0%}, {ex(b + t * s):+.0%}]" if scale == "pct"
                else f"{b * 100:+.0f} [{(b - t * s) * 100:+.0f}, {(b + t * s) * 100:+.0f}]")
    pct, pts = (lambda c: shown(c, "pct")), (lambda r: shown(r, "pts"))
    marks = [(judge(d["cost"], "COSTS", "SAVES"), judge(d["right"], "HELPS RIGHT", "HURTS RIGHT"), d) for d in out]
    measures = sum(1 for c, r, d in marks for w, got in ((c, d["cost"]), (r, d["right"])) if got and w not in ("FEW QUESTIONS", "TANGLED"))
    called = [d for d in out if d["verdict"].split(" (")[0] not in ("NO CLEAR EFFECT", "TANGLED", "FEW QUESTIONS")]
    judged = [d for d in out if d["verdict"] not in ("TANGLED", "FEW QUESTIONS")]
    lines = [f"{len(cost)} runs with a cost and {len(right)} with RIGHT/WRONG; {fc['groups']} questions tell pieces apart. "
             f"Left out: {', '.join(f'{v} {k}' for k, v in skipped.items() if v) or 'none'}.",
             f"{len(out)} columns ({sum(' + ' in d['piece'] for d in out)} are pieces always on together). "
             f"{len(judged)} judged, {len(called)} called. {measures} measures were judged; if no piece did anything, about "
             f"{0.05 * measures:.0f} of them would still be called (1 in 20 each).",
             "cost: change in list price when the piece is on (95% interval). right: change in RIGHT answers, in points.", ""]
    head = ("piece", "verdict", "cost", "right", "questions")
    if md:
        lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        lines += [f"| {d['piece']} | {d['verdict']} | {pct(d['cost'])} | {pts(d['right'])} | {d['questions']} |" for d in out]
    else:
        width = min(48, max([len(d["piece"]) for d in out] + [5]))
        lines += [f"{'piece':<{width}}  {'verdict':<34} {'cost':<24} {'right (points)':<18} questions"]
        lines += [f"{d['piece'][:width]:<{width}}  {d['verdict']:<34} {pct(d['cost']):<24} {pts(d['right']):<18} {d['questions']}" for d in out]
    lines += ["", "NEXT runs that would settle the most (an arm = a preset without one piece; runs per side to see 15%):"]
    lines += next_runs(out, rows, presets, fc["sd"])
    return lines, out


def next_runs(out: list, rows: list, presets: dict, sd: float, top: int = 10) -> list:
    runs: dict = {}
    for row in rows:
        base = (row.get("arm") or "bare").partition("@")[0].split("~")[0]
        runs[base] = runs.get(base, 0) + 1
    need = max(3, math.ceil(2 * ((Z + 0.84) * sd / SEE) ** 2)) if sd else 3
    said = []
    for d in out:
        if d["verdict"] not in ("TANGLED", "FEW QUESTIONS") and " + " not in d["piece"]:
            continue
        piece = d["piece"].split(" + ")[0]
        holders = sorted((p for p, v in presets.items() if piece in {x.split()[0] for x in v.get("pieces", []) if x.split()}),
                         key=lambda p: -runs.get(p, 0))
        if holders:
            why = "split " + d["piece"] if " + " in d["piece"] else d["verdict"].lower()
            said.append((runs.get(holders[0], 0), f"  {holders[0]}~{piece}   ({why}; ~{need} runs each side)"))
    return [s for _, s in sorted(said, key=lambda t: -t[0])[:top]] or ["  none: every column is judged"]


def credit_fusions(out: list, presets: dict) -> list:
    """Lines for every always-on-together group: one fusion candidate each, with the presets that hold it and its verdict."""
    lines = []
    for d in out:
        if " + " not in d["piece"]:
            continue
        names = d["piece"].split(" + ")
        held = sorted(p for p, v in presets.items() if set(names) <= {x.split()[0] for x in v.get("pieces", []) if x.split()})
        lines.append(f"  FUSE {d['piece']}   ({len(names)} pieces, one verdict: {d['verdict']}; in {len(held)} presets: {', '.join(held[:4])})")
    return lines or ["  none: no two pieces are always on together"]


def credit_parasites(out: list, presets: dict, bar: float = math.log(1.05)) -> list:
    """Lines for pieces whose cost effect is up (point estimate over `bar`, not tangled) and that sit in a preset beside
    a piece called SAVES or HELPS RIGHT. A reading of rows, not a proof: the benefit may be theirs and the cost real."""
    def members(col: str) -> set:
        return set(col.split(" + "))
    good = {d["piece"] for d in out if d["verdict"].split(" (")[0].split(", ")[0] in ("SAVES", "HELPS RIGHT")}
    lines = []
    for d in out:
        c = d["cost"]
        if not c or c[2] > VIF_MAX or c[0] <= bar or d["piece"] in good:
            continue
        mine = members(d["piece"])
        near = sorted({g for g in good for v in presets.values()
                       for held in [{x.split()[0] for x in v.get("pieces", []) if x.split()}]
                       if mine & held and members(g) & held})
        if near:
            lines.append(f"  PARASITE? {d['piece']}: cost {math.exp(c[0]) - 1:+.0%} ({d['verdict']}), beside {', '.join(near[:4])}")
    return lines or ["  none: no costing piece sits beside a saving or helping one"]


def selftest() -> int:
    rng = random.Random(7)
    presets = {"P1": {"pieces": ["a", "b"]}, "P2": {"pieces": ["a", "c"]}, "P3": {"pieces": ["b", "c", "d"]},
               "P4": {"pieces": ["d", "f", "g"]}, "P5": {"pieces": ["a", "f", "g"]}, "P6": {"pieces": ["c"]},
               "P7": {"pieces": ["h --flag x"]}, "R1": {"pieces": ["m", "o"]}, "R2": {"pieces": ["n", "o"]}}
    cost_of = {"a": -0.35, "b": 0.0, "c": 0.25, "d": 0.0, "f": -0.2, "g": 0.0, "h": 0.5, "m": 0.1, "n": 0.1, "o": 0.1}
    right_of = {"b": 0.3}
    rows = []
    for n in range(50):
        level = rng.uniform(-6, -3)
        arms = (["bare", "P1", "P2", "P3", "P4", "P5", "P6", "P1~b"] + (["P7"] if n == 0 else []) if n < 40
                else ["bare", "R1", "R2"])     # o is on exactly when m or n is: o = m + n, a tangle no pair shows
        for arm in arms:
            on = arm_pieces(arm, presets)
            for _ in range(3):
                y = level + sum(cost_of[p] for p in on) + rng.gauss(0, 0.15)
                hit = rng.random() < 0.55 + sum(right_of.get(p, 0) for p in on)
                rows.append({"arm": arm, "sheet": "s", "q": f"q{n}", "model": "haiku", "cost_list_usd": math.exp(y),
                             "verdict": "RIGHT" if hit else "WRONG"})
    rows.append({"arm": "NOPE", "sheet": "s", "q": "q0", "cost_list_usd": 1.0})
    _, out = report(rows, presets)
    got = {d["piece"]: d["verdict"] for d in out}
    est = {d["piece"]: d["cost"][0] for d in out if d["cost"]}
    problems = []
    if got.get("a") != "SAVES" or abs(est.get("a", 0) + 0.35) > 0.08:
        problems.append(f"a should SAVE about 30%: {got.get('a')} {est.get('a')}")
    if got.get("c") != "COSTS" or abs(est.get("c", 0) - 0.25) > 0.08:
        problems.append(f"c should COST about 28%: {got.get('c')} {est.get('c')}")
    if "HELPS RIGHT" not in got.get("b", ""):
        problems.append(f"b should HELP RIGHT: {got.get('b')}")
    if abs(est.get("d", 1)) > 0.05:      # a 95% bar calls a no-effect piece 1 time in 20, so judge the size, not the call
        problems.append(f"d has no effect, yet its estimate is {est.get('d')}")
    if "f" in got or "g" in got or "f + g" not in got:
        problems.append(f"f and g are always on together and must be one column: {sorted(got)}")
    if got.get("h") != "FEW QUESTIONS":
        problems.append(f"h was varied in one question only: {got.get('h')}")
    if any(got.get(p) != "TANGLED" for p in "mno"):
        problems.append(f"o = m + n is a tangle, all three must be TANGLED: {[got.get(p) for p in 'mno']}")
    if t975(4) != 3.182 or t975(500) != Z or t975(2) != 4.303:
        problems.append("t975 is wrong")
    if verdict((-0.3, 0.05, 1.0, 40), (0.0, 0.1, 99.0, 40)) != "SAVES (right tangled)":
        problems.append("a tangle on RIGHT hid a clear SAVES on cost")
    lines, _ = report(rows, presets)
    if not any("1 arm with no preset file today" in line for line in lines):
        problems.append("the run with an unknown preset was not counted as left out")
    if not any("~f" in line and "split f + g" in line for line in lines):
        problems.append("NEXT does not name the run that splits f + g")
    fz = credit_fusions(out, presets)
    if not any("FUSE f + g" in x and "P4" in x for x in fz) or len(fz) != 1:
        problems.append(f"fusions must list f + g only: {fz}")
    pz = credit_parasites(out, presets)
    if not any("PARASITE? c:" in x and "beside" in x and "a" in x for x in pz) or any("PARASITE? a" in x for x in pz):
        problems.append(f"c costs +28% beside a (SAVES) and must be a parasite, a not: {pz}")
    if credit_parasites([{"piece": "x", "verdict": "NO CLEAR EFFECT", "cost": (0.3, 0.1, 1.0, 9)}], {"P": {"pieces": ["x"]}})[0].strip()[:4] != "none":
        problems.append("a costing piece with no saving beside it is no parasite")
    if invert([[2.0, 1.0], [1.0, 3.0]])[0][0] - 0.6 > 1e-9:
        problems.append("invert is wrong")
    print("\n".join("  " + p for p in problems) + ("\n" if problems else "") + "CREDIT " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if not USAGE.is_file():
        print("no usage.txt: nothing to credit")
        return 0
    rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()]
    tool = load(GM / "loadout" / "presets" / "presetGHM.py", "preset_for_credit")
    presets = tool.presets()
    exact = None
    if "--exact" in argv:
        bench = load(HERE / "benchGHM.py", "bench_for_credit")
        exact = {}
        for name in presets:
            try:
                exact[name] = bench.pieces_sha(name)
            except Exception:           # a preset naming a piece that is gone: none of its runs can match
                exact[name] = None
    lines, out = report(rows, presets, exact, md="--md" in argv)
    if "--pairs" in argv or "--parasites" in argv:
        lines = (credit_fusions(out, presets) if "--pairs" in argv else []) + (credit_parasites(out, presets) if "--parasites" in argv else [])
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
