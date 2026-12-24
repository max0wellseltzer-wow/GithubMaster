"""creditGHM.py: which PIECE inside a preset saves, costs, helps or hurts, from the runs usage.txt already holds.
Reads only. No session, no tokens.

    python -B workshop/bench/creditGHM.py              every piece the runs can tell apart: cost and RIGHT-rate effect
    python -B workshop/bench/creditGHM.py --exact      only runs whose pieces_sha is the preset as it is now (fewer, surer)
    python -B workshop/bench/creditGHM.py --md         the same as a markdown table
    python -B workshop/bench/creditGHM.py --pairs      the always-together groups ("a + b") as fusion candidates (idea 15)
    python -B workshop/bench/creditGHM.py --parasites  pieces that cost more while a piece beside them in a preset is
                                                       called SAVES or HELPS RIGHT: they may ride on its credit (idea 16)
    python -B workshop/bench/creditGHM.py --shapley [PRESET ...]
                                                       each piece's Shapley share of $ per RIGHT from the subsets of
                                                       the preset that ran (PRESET~a~b arms), per sheet and model, beside
                                                       the ridge's verdict in the same unit; DISAGREE where they point
                                                       opposite ways; coverage and missing coalitions said plainly.
                                                       No PRESET: every preset with two coalitions in one cell.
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row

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


# ---- --shapley: each piece's Shapley share of $ per RIGHT, from the coalitions that ran --------------------------
# The ridge above splits a preset by assuming effects add. Shapley (L. S. Shapley 1953, "A value for n-person games",
# Contributions to the Theory of Games II, Annals of Math. Studies 28, 307-317, unchecked) asks instead: averaged over
# every order in which the pieces could be added, what does adding piece i change? phi_i = mean over orders of
# v(before + i) - v(before). It needs v on every subset ("coalition") of the preset's pieces; the bench runs a
# coalition when it runs `PRESET~a~b` (the pieces minus a and b). Permutation sampling (Castro, Gomez & Tejada 2009,
# "Polynomial calculation of the Shapley value based on sampling", Computers & OR 36(5):1726-1730, unchecked) draws
# random orders and averages the marginals; here a marginal counts only when BOTH coalitions ran, so each piece's
# coverage (the share of its sampled marginals that were observable) is printed, and an estimate under 100% coverage
# is the average over the orders the rows can see, not the Shapley value. With only PRESET and PRESET~x runs, the only
# observable marginal of x is the last one, v(all) - v(all - x): leave-one-out, at 1/k coverage, said plainly.
# v(C) is $ per RIGHT session (list price / RIGHT count) of coalition C's runs in one sheet and model; a marginal is
# taken over the questions both coalitions ran (two arms run on different questions would compare the questions).
# Positive phi: adding the piece makes a RIGHT answer dearer. `bare` (no pieces and no workflow lines) is not the
# empty coalition of a preset (which keeps the workflow) and is never used as one.


def credit_coalitions(rows: list, presets: dict, preset: str) -> dict:
    """{(sheet, model): {coalition (frozenset of pieces on): {question: [cost, RIGHT count, sessions]}}} for PRESET's
    own arms (PRESET, PRESET~a, PRESET~a~b, ...; no @knob arms), whole sessions, errored ones left out."""
    sys.path.insert(0, str(HERE))
    import armsGHM
    mine = [r for r in rows if (r.get("arm") or "").split("~")[0] == preset and "@" not in (r.get("arm") or "")
            and r.get("stop") != "api_error"]
    cells: dict = {}
    for s in armsGHM.whole_sessions(mine):
        on = arm_pieces(s.get("arm"), presets)
        if on is None:
            continue
        got = cells.setdefault((s.get("sheet"), s.get("model")), {}).setdefault(on, {}).setdefault(
            (s.get("q"), s.get("phase"), bool(s.get("implements"))), [0.0, 0, 0])
        got[0] += armsGHM.cost(s)
        got[1] += s.get("verdict") == "RIGHT"
        got[2] += 1
    return cells


def credit_shapley(coal: dict, pieces: list, samples: int = 2000, seed: int = 7) -> dict:
    """{piece: (phi or None, coverage, marginals seen)} by permutation sampling over the observed coalitions of one
    cell (credit_coalitions). All k! orders when that is fewer than `samples`."""
    import itertools
    rng = random.Random(seed)
    k = len(pieces)
    orders = (list(itertools.permutations(pieces)) if math.factorial(k) <= samples
              else [rng.sample(pieces, k) for _ in range(samples)])
    memo: dict = {}

    def marginal(before: frozenset, after: frozenset):
        if (before, after) not in memo:
            a, b = coal.get(before), coal.get(after)
            shared = set(a or {}) & set(b or {})
            ca, ra = sum(a[q][0] for q in shared) if shared else 0, sum(a[q][1] for q in shared) if shared else 0
            cb, rb = sum(b[q][0] for q in shared) if shared else 0, sum(b[q][1] for q in shared) if shared else 0
            memo[(before, after)] = cb / rb - ca / ra if ra and rb else None
        return memo[(before, after)]
    sums = {p: [0.0, 0] for p in pieces}
    for order in orders:
        before = frozenset()
        for p in order:
            after = before | {p}
            m = marginal(before, after)
            if m is not None:
                sums[p][0] += m
                sums[p][1] += 1
            before = after
    return {p: (s / n if n else None, n / len(orders), n) for p, (s, n) in sums.items()}


def credit_vs_ridge(rows: list, presets: dict, preset: str, out: list | None = None, samples: int = 2000) -> list:
    """Shapley shares of PRESET's pieces per (sheet, model) cell with two coalitions or more, beside the ridge's
    verdict for the same piece (`out`: report()'s table) turned into the same unit: a ridge cost effect b and RIGHT
    effect d (points) at the full preset's RIGHT rate r imply $ per RIGHT x exp(b) * (r - d) / r when the piece is on
    against off (cost x exp(b), RIGHT rate r - d off against r on), so the ridge share is that ratio - 1 (the ridge's numbers are pooled over every preset and question).
    DISAGREE: the two point opposite ways and each is 5% or more of the full preset's $ per RIGHT; "one says under 5%"
    when only one of them is that large."""
    pieces = [p.split()[0] for p in presets[preset].get("pieces", []) if p.split()]
    full = frozenset(pieces)
    ridge = {}
    for d in out or []:
        for member in d["piece"].split(" + "):
            ridge[member] = d
    lines = []
    cells = credit_coalitions(rows, presets, preset)
    for (sheet, model), coal in sorted(cells.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
        if len(coal) < 2:
            continue
        top = coal.get(full)
        base_cost = sum(v[0] for v in top.values()) if top else 0
        base_right = sum(v[1] for v in top.values()) if top else 0
        ref = base_cost / base_right if base_right else None
        rate = base_right / sum(v[2] for v in top.values()) if top else None
        phi = credit_shapley(coal, pieces, samples)
        seen = [p for p in pieces if phi[p][0] is not None]
        lines += ["", f"{preset} | {sheet} | {model}: {len(coal)} of {2 ** len(pieces)} coalitions ran "
                  f"({', '.join(sorted('all' if c == full else 'all - ' + '/'.join(sorted(full - c)) for c in coal))}); "
                  f"full preset ${ref:.4f} per RIGHT" if ref else f"{preset} | {sheet} | {model}: {len(coal)} coalitions; the full preset has no RIGHT run here"]
        if not seen:
            lines.append("  no piece has a marginal both of whose coalitions ran with a RIGHT answer: no Shapley share")
            continue
        lines.append(f"  {'piece':22} {'Shapley $/RIGHT':>16} {'coverage':>9}  {'ridge cost':>10} {'ridge RIGHT':>11} {'ridge $/RIGHT':>13}  agree?")
        for p in sorted(seen, key=lambda p: phi[p][0]):
            v, cov, _ = phi[p]
            rel = v / ref if ref else None
            d = ridge.get(p)
            c, r = (d or {}).get("cost"), (d or {}).get("right")
            implied = None
            if c and rate is not None:
                drop = r[0] if r else 0.0
                implied = math.exp(c[0]) * (rate - drop) / rate - 1 if rate > 0 else None
            big = (rel is not None and abs(rel) >= 0.05, implied is not None and abs(implied) >= 0.05)
            word = ("no ridge column" if d is None else "ridge cannot say" if implied is None or rel is None else
                    ("DISAGREE" if rel * implied < 0 else "agree") if all(big) else "agree (both small)" if not any(big)
                    else "one says under 5%")
            pairs = [c for c in coal if p not in c and (c | {p}) in coal]
            leave = " (leave-one-out only)" if pairs == [full - {p}] else ""
            lines.append(f"  {p[:22]:22} {v:>+9.4f} {'' if rel is None else f'{rel:+.0%}':>6} {cov:>8.0%}  "
                         f"{'-' if not c else f'{math.exp(c[0]) - 1:+.0%}':>10} {'-' if not r else f'{r[0] * 100:+.0f}p':>11} "
                         f"{'-' if implied is None else f'{implied:+.0%}':>13}  {word}{leave}")
        unseen = [p for p in pieces if phi[p][0] is None]
        if unseen:
            lines.append(f"  no observable marginal (never knocked out here, or no RIGHT on a side): {', '.join(unseen)}")
        missing = 2 ** len(pieces) - len(coal)
        lines.append(f"  missing coalitions: {missing}; coverage under 100% means the share is averaged over the orders "
                     f"the rows can see, not the Shapley value. A screen (variantsGHM.py screen {preset}) fills them.")
    if not lines:
        return [f"{preset}: no sheet and model holds two of its coalitions (PRESET and PRESET~piece runs): nothing to share"]
    return lines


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
    # Shapley on planted coalitions: per-session cost 1 + 0.5 a - 0.3 b + 0.4 (a and b), all RIGHT, every subset of
    # {a, b, c} run on 4 questions. Shapley splits the a-b interaction evenly: a +0.7, b -0.1, c 0; they sum to
    # v(all) - v(none) = 0.6. The leave-one-out marginals would say a +0.9, b +0.1.
    sp = {"S": {"pieces": ["a", "b", "c"]}}
    every = [{"arm": "S" + "".join(f"~{x}" for x in "abc" if x not in on), "sheet": "s", "model": "m", "q": f"q{q}",
              "verdict": "RIGHT", "cost_list_usd": 1 + 0.5 * ("a" in on) - 0.3 * ("b" in on) + 0.4 * ("a" in on and "b" in on),
              "t": f"2026-12-14T00:00:0{q}"}
             for on in ("", "a", "b", "c", "ab", "ac", "bc", "abc") for q in range(4)]
    every.append({"arm": "bare", "sheet": "s", "model": "m", "q": "q0", "verdict": "RIGHT", "cost_list_usd": 0.01})
    cells = credit_coalitions(every, sp, "S")
    phi = credit_shapley(cells[("s", "m")], ["a", "b", "c"])
    want = {"a": 0.7, "b": -0.1, "c": 0.0}
    if len(cells[("s", "m")]) != 8 or any(abs(phi[x][0] - want[x]) > 1e-9 or phi[x][1] != 1.0 for x in want):
        problems.append(f"Shapley on a full game must give a +0.7, b -0.1, c 0 at 100% coverage: {phi}")
    if abs(sum(phi[x][0] for x in want) - 0.6) > 1e-9:
        problems.append("Shapley shares must sum to v(all) - v(none)")
    loo = [r for r in every if r["arm"].count("~") <= 1]
    lphi = credit_shapley(credit_coalitions(loo, sp, "S")[("s", "m")], ["a", "b", "c"])
    if abs(lphi["a"][0] - 0.9) > 1e-9 or abs(lphi["a"][1] - 1 / 3) > 1e-9:
        problems.append(f"with leave-one-out runs only, a's share is v(all) - v(all - a) = 0.9 at 1/3 coverage: {lphi['a']}")
    fake = [{"piece": "a", "cost": (math.log(0.8), 0.01, 1.0, 9), "right": (0.0, 0.01, 1.0, 9)},
            {"piece": "b + c", "cost": (math.log(0.9), 0.01, 1.0, 9), "right": (0.0, 0.01, 1.0, 9)}]
    vs = "\n".join(credit_vs_ridge(loo, sp, "S", fake))
    if "leave-one-out only" not in vs or "missing coalitions: 4" not in vs:
        problems.append(f"the comparison must say the coverage is leave-one-out and name the missing coalitions: {vs}")
    if not any(x.strip().startswith("a ") and "DISAGREE" in x for x in vs.splitlines()):
        problems.append(f"a costs per Shapley (+0.9) and saves per ridge (-20%): must DISAGREE: {vs}")
    whole = "\n".join(credit_vs_ridge(every, sp, "S", fake))
    if not any(x.strip().startswith("b ") and "agree" in x and "DIS" not in x and "100%" in x for x in whole.splitlines()):
        problems.append(f"b (in ridge's 'b + c') saves both ways on the full game and must agree: {whole}")
    if credit_vs_ridge(every[:1], sp, "S")[0].find("nothing to share") < 0:
        problems.append("one coalition alone must say there is nothing to share")
    print("\n".join("  " + p for p in problems) + ("\n" if problems else "") + "CREDIT " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if not rowsGHM.exists(USAGE):
        print("no usage.txt: nothing to credit")
        return 0
    rows = [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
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
    if "--shapley" in argv:
        named = [a for a in argv[argv.index("--shapley") + 1:] if not a.startswith("--")]
        named = named or sorted({(r.get("arm") or "").split("~")[0] for r in rows if "~" in (r.get("arm") or "")} & set(presets))
        lines = []
        for name in named:
            if name not in presets:
                lines += [f"{name}: no such preset"]
                continue
            lines += credit_vs_ridge(rows, presets, name, out)
        print("\n".join(lines + ["", "Shapley: one sheet and model, the questions both coalitions ran; ridge: every run "
                                 "pooled. A DISAGREE is where to buy the next knockout or screen, not a verdict."]))
        return 0
    if "--pairs" in argv or "--parasites" in argv:
        lines = (credit_fusions(out, presets) if "--pairs" in argv else []) + (credit_parasites(out, presets) if "--parasites" in argv else [])
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
