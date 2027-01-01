"""itemsGHM.py: which exam questions part good arms from bad ones, and which only cost runs. Item response theory on
the bench's own rows. Reads only. No session, no tokens.

    python -B workshop/bench/itemsGHM.py                 every question with enough runs, worst first
    python -B workshop/bench/itemsGHM.py wide-exam       only exams whose file name holds this
    python -B workshop/bench/itemsGHM.py --dead [WORDS]  only the dead questions, `dead <exam>:<q>`, one a line (for
                                                         seriesGHM and nextGHM, which warn before buying runs of them)
    python -B workshop/bench/itemsGHM.py --arms [WORDS]  each exam's arms by ability (a Rasch fit), strongest first
    python -B workshop/bench/itemsGHM.py --next MODEL/ARM [WORDS] [--theta X]
                                                         which question to ask this arm next on each exam it ran (or,
                                                         for a new arm, on the exams WORDS names, from ability X, else 0):
                                                         computerized adaptive testing, the most Fisher information at its
                                                         Rasch ability per dollar of a run (next_items)
    python -B workshop/bench/itemsGHM.py --selftest

A question every arm passes, or none does, or that arms pass by luck, buys no proof: each run of it is money that
moves no verdict. This reads usage.txt (armsGHM.load), makes each session one row (armsGHM.whole_sessions), keeps
rows graded RIGHT or WRONG, and treats each (model, arm) as a RESPONDENT and each (exam file, q) as an ITEM. Exam
versions (the sheet's sha) are pooled: a question whose text changed between versions is read as one.

For each item with MIN_RUNS or more runs from MIN_RESPONDENTS or more respondents:
  rate    its share of RIGHT runs
  spread  p of a chi-square test that every respondent has the same RIGHT rate on it (small: it parts arms); where
          a respondent ran too few times for that test, the same statistic's own tail, counted or drawn (sparse_p)
  rest    the correlation, over its runs, of RIGHT with the respondent's shrunk RIGHT rate on the exam's OTHER
          items (classical corrected item-total discrimination; `-` when the exam has one item, or no respondent ran
          another): does passing it go with being a stronger arm?
  cost p  p of a Kruskal-Wallis test that every respondent's runs of it cost alike (small: it parts arms on cost)
  b       its Rasch difficulty (higher is harder), fitted with every respondent's ability on the exam

Verdicts (each line reads `<verdict>  <exam>:<q>  <figures>  needle: <what to do>`):
  ceiling   rate >= CEILING: every arm passes. needle: harden it or retire it
  floor     rate <= FLOOR: no arm passes. needle: read its grader before buying another run
  backward  spread p < ALPHA and rest <= -REST: stronger arms fail it more. needle: read its grader
  blind     spread p >= BLIND_P (and rest, where there is one, under REST): arms score alike. needle: retire it
            from proofs that compare arms
  sharp     spread p < ALPHA and rest, where there is one, >= REST: it parts arms. keep
  thin      none of these yet: more runs decide
A ceiling, floor or blind question whose cost p is under ALPHA still parts arms on COST, so it is kept for cost
proofs (needle says so). It is DEAD only when it parts arms on neither RIGHT nor cost: a run of it buys no proof.
The figures are fitted and judged on the same rows; with few runs a verdict is a lead, not a ruling.
`--arms` gives each exam's respondents by Rasch ability, which, unlike a plain RIGHT share, allows for which
questions each arm happened to be asked. It always exits 0: a reading, not a gate.
"""

from __future__ import annotations

import functools
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM  # noqa: E402

MIN_RUNS = 10
MIN_RESPONDENTS = 3
CEILING, FLOOR = 0.95, 0.05
ALPHA, BLIND_P = 0.05, 0.5
REST = 0.2
RIDGE = 0.5               # pull of every ability and difficulty toward 0, so an arm with all RIGHT stays finite
ORDER = ("backward", "floor", "ceiling", "blind", "thin", "sharp")
EXACT_WAYS = 50_000       # sparse_p counts every way the rarer verdict's runs could fall when there are at most this many
EXACT_ARMS = 200          # and at most this many respondents: the count goes one call deep for each (900: RecursionError)
SHUFFLES, SHUFFLE_SEED = 2000, 1763   # else it draws this many, seeded: the same rows always give the same p


def item_rows(rows: list[dict]) -> list[tuple[str, str, str, int]]:
    """(exam, item, respondent, 1 RIGHT / 0 WRONG) for every whole session graded RIGHT or WRONG."""
    out = []
    for row in armsGHM.whole_sessions(rows):
        if row.get("verdict") not in ("RIGHT", "WRONG") or not row.get("q"):
            continue
        exam = str(row["sheet"]).split()[0].removesuffix(".toml")
        out.append((exam, str(row["q"]), f"{row.get('model')}/{row['arm']}", int(row["verdict"] == "RIGHT")))
    return out


def item_costs(rows: list[dict]) -> dict:
    """{(exam, item): {respondent: [cost of each whole session graded RIGHT or WRONG]}} (armsGHM.cost: lead and helpers)."""
    out: dict = defaultdict(lambda: defaultdict(list))
    for row in armsGHM.whole_sessions(rows):
        if row.get("verdict") not in ("RIGHT", "WRONG") or not row.get("q"):
            continue
        exam = str(row["sheet"]).split()[0].removesuffix(".toml")
        out[(exam, str(row["q"]))][f"{row.get('model')}/{row['arm']}"].append(armsGHM.cost(row))
    return out


def cost_spread_p(cells: dict[str, list[float]]) -> float:
    """p that every respondent's runs of this item cost alike (Kruskal-Wallis H on ranks, ties averaged, against
    chi-square with respondents - 1 degrees). Ranks, so one runaway session does not decide it."""
    groups = [v for v in cells.values() if v]
    values = sorted(x for v in groups for x in v)
    n = len(values)
    if len(groups) < 2 or n < 3 or values[0] == values[-1]:
        return 1.0
    rank: dict[float, float] = {}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[j + 1] == values[i]:
            j += 1
        rank[values[i]] = (i + j) / 2 + 1
        i = j + 1
    h = 12 / (n * (n + 1)) * sum(sum(rank[x] for x in v) ** 2 / len(v) for v in groups) - 3 * (n + 1)
    return chi2_sf(h, len(groups) - 1)


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, x))))


def rasch_fit(data: list[tuple[str, str, int]], rounds: int = 60) -> tuple[dict, dict]:
    """(ability by respondent, difficulty by item) for P(RIGHT) = sigmoid(ability - difficulty), by alternating
    one-parameter Newton steps on the ridge-penalized likelihood."""
    theta = {r: 0.0 for _, r, _ in data}
    diff = {i: 0.0 for i, _, _ in data}
    by_r, by_i = defaultdict(list), defaultdict(list)
    for i, r, y in data:
        by_r[r].append((i, y))
        by_i[i].append((r, y))
    for _ in range(rounds):
        for r, seen in by_r.items():
            ps = [sigmoid(theta[r] - diff[i]) for i, _ in seen]
            grad = sum(y - p for (_, y), p in zip(seen, ps)) - RIDGE * theta[r]
            theta[r] += grad / (sum(p * (1 - p) for p in ps) + RIDGE)
        for i, seen in by_i.items():
            ps = [sigmoid(theta[r] - diff[i]) for r, _ in seen]
            grad = -sum(y - p for (_, y), p in zip(seen, ps)) - RIDGE * diff[i]
            diff[i] += grad / (sum(p * (1 - p) for p in ps) + RIDGE)
    return theta, diff


def chi2_sf(x: float, df: int) -> float:
    """P(chi-square with df degrees > x), by the Wilson-Hilferty normal approximation (good to a few % for df >= 2)."""
    if df <= 0:
        return 1.0
    if x <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 0.5 * math.erfc(z / math.sqrt(2))


@functools.lru_cache(maxsize=None)
def sparse_p(table: tuple, exact: int = EXACT_WAYS) -> float:
    """spread_p where the chi-square tail cannot be trusted: of all the ways the rarer verdict's runs could fall on the
    respondents, each keeping its run count, the share whose statistic is at least the one seen. `table`: (runs, runs
    with the rarer verdict) per respondent, sorted. At most `exact` ways, of at most EXACT_ARMS respondents: each is
    counted, and the p is exact. More: SHUFFLES seeded draws, good to about half a point at p = 5%. The chi-square
    statistic rises with the sum of hits squared over runs and with nothing else the shuffle changes, so that sum is
    what is compared."""
    sizes, hits = [n for n, _ in table], sum(k for _, k in table)
    seen = sum(k * k / n for n, k in table) - 1e-9          # the 1e-9: two ways as far out as each other must tie

    def ways(i: int, left: int, total: float) -> int:
        if i == len(sizes):
            return int(not left and total >= seen)
        return sum(math.comb(sizes[i], k) * ways(i + 1, left - k, total + k * k / sizes[i])
                   for k in range(min(left, sizes[i]) + 1))
    if len(sizes) <= EXACT_ARMS and math.comb(hits + len(sizes) - 1, hits) <= exact:
        return ways(0, hits, 0.0) / math.comb(sum(sizes), hits)
    rng, where, far = random.Random(SHUFFLE_SEED), [i for i, n in enumerate(sizes) for _ in range(n)], 0
    for _ in range(SHUFFLES):
        got, total = [0] * len(sizes), 0.0
        for i in rng.sample(where, hits):
            total += (2 * got[i] + 1) / sizes[i]
            got[i] += 1
        far += total >= seen
    return (far + 1) / (SHUFFLES + 1)


def spread_p(cells: dict[str, list[int]]) -> float:
    """p that every respondent has one RIGHT rate on this item (Pearson chi-square on the respondent x verdict table).
    Where some respondent's expected count of a verdict is under 1 the chi-square tail is far off, so the statistic's
    own tail is used (sparse_p). 2026-12-26: one WRONG run by an arm that ran once, beside 16 RIGHT runs of three
    other arms, read p 0.001 and `sharp ... keep`; the WRONG run falls on that arm by chance 1 time in 17."""
    n = sum(len(v) for v in cells.values())
    right = sum(sum(v) for v in cells.values())
    if not n or right in (0, n):
        return 1.0
    rare = min(right, n - right)
    if min(len(v) for v in cells.values()) * rare < n:
        return sparse_p(tuple(sorted((len(v), sum(v) if rare == right else len(v) - sum(v)) for v in cells.values())))
    stat = 0.0
    for v in cells.values():
        for observed, share in ((sum(v), right / n), (len(v) - sum(v), 1 - right / n)):
            expected = len(v) * share
            stat += (observed - expected) ** 2 / expected
    return chi2_sf(stat, len(cells) - 1)


def rest_corr(item: str, data: list[tuple[str, str, int]]) -> float | None:
    """Correlation over the item's runs of RIGHT with the respondent's shrunk RIGHT rate on the exam's other items."""
    other = defaultdict(lambda: [0, 0])
    for i, r, y in data:
        if i != item:
            other[r][0] += y
            other[r][1] += 1
    pairs = [(y, (other[r][0] + 1) / (other[r][1] + 2)) for i, r, y in data if i == item and other[r][1]]
    if len(pairs) < 3:
        return None
    ys, xs = [p[0] for p in pairs], [p[1] for p in pairs]
    my, mx = sum(ys) / len(ys), sum(xs) / len(xs)
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    if not sy or not sx:
        return None
    return sum((y - my) * (x - mx) for y, x in pairs) / (sy * sx)


def item_verdict(rate: float, p: float, rest: float | None) -> str:
    if rate >= CEILING:
        return "ceiling"
    if rate <= FLOOR:
        return "floor"
    if p < ALPHA and rest is not None and rest <= -REST:
        return "backward"
    if p < ALPHA and (rest is None or rest >= REST):
        return "sharp"
    if p >= BLIND_P and (rest is None or rest < REST):
        return "blind"
    return "thin"


NEEDLE = {"ceiling": "harden it or retire it", "floor": "read its grader before buying another run",
          "backward": "read its grader", "blind": "retire it from proofs that compare arms", "sharp": "keep",
          "thin": "more runs decide"}
COST_NEEDLE = "it parts arms on cost only: keep it for cost proofs, harden it for quality proofs"
DEAD = ("ceiling", "floor", "blind")


def items_report(rows: list[tuple[str, str, str, int]], words: str = "", costs: dict | None = None) -> list[dict]:
    """One record per judged item: exam, item, runs, respondents, rate, p, rest, b, cost_p, verdict. `dead`: it
    parts arms neither on RIGHT nor (where costs are given) on cost, so a run of it buys no proof of either."""
    by_exam = defaultdict(list)
    for exam, item, who, y in rows:
        if words in exam:
            by_exam[exam].append((item, who, y))
    out = []
    for exam, data in sorted(by_exam.items()):
        _, diff = rasch_fit(data)
        cells = defaultdict(lambda: defaultdict(list))
        for item, who, y in data:
            cells[item][who].append(y)
        for item, table in sorted(cells.items()):
            runs = sum(len(v) for v in table.values())
            if runs < MIN_RUNS or len(table) < MIN_RESPONDENTS:
                continue
            rate = sum(sum(v) for v in table.values()) / runs
            p, rest = spread_p(table), rest_corr(item, data)
            cost_p = cost_spread_p((costs or {}).get((exam, item), {})) if costs is not None else None
            verdict = item_verdict(rate, p, rest)
            out.append({"exam": exam, "item": item, "runs": runs, "who": len(table), "rate": rate, "p": p,
                        "rest": rest, "b": diff[item], "cost_p": cost_p, "verdict": verdict,
                        "dead": verdict in DEAD and (cost_p is None or cost_p >= ALPHA)})
    out.sort(key=lambda r: (ORDER.index(r["verdict"]), r["exam"], r["item"]))
    return out


def report_lines(found: list[dict]) -> list[str]:
    lines = []
    for r in found:
        rest = "-" if r["rest"] is None else f"{r['rest']:+.2f}"
        cost = "" if r.get("cost_p") is None else f", cost p {r['cost_p']:.3f}"
        needle = COST_NEEDLE if r["verdict"] in DEAD and not r.get("dead", True) else NEEDLE[r["verdict"]]
        lines.append(f"{r['verdict']:<9} {r['exam']}:{r['item']}  rate {r['rate']:.0%} of {r['runs']} runs, "
                     f"{r['who']} arms, spread p {r['p']:.3f}, rest {rest}, b {r['b']:+.1f}{cost}  needle: {needle}")
    counts = defaultdict(int)
    for r in found:
        counts[r["verdict"]] += 1
    runs = sum(r["runs"] for r in found)
    quality = sum(r["runs"] for r in found if r["verdict"] in DEAD)
    dead = sum(r["runs"] for r in found if r.get("dead", r["verdict"] in DEAD))
    lines.append(f"ITEMS {len(found)} judged: " + ", ".join(f"{counts[v]} {v}" for v in ORDER if counts[v])
                 + (f"; {quality} of {runs} runs ({quality / runs:.0%}) went to questions that part no arms on RIGHT, "
                    f"{dead} ({dead / runs:.0%}) on neither RIGHT nor cost" if runs else ""))
    return lines


def arms_lines(rows: list[tuple[str, str, str, int]], words: str = "") -> list[str]:
    by_exam = defaultdict(list)
    for exam, item, who, y in rows:
        if words in exam:
            by_exam[exam].append((item, who, y))
    lines = []
    for exam, data in sorted(by_exam.items()):
        theta, _ = rasch_fit(data)
        runs = defaultdict(int)
        for _, who, _ in data:
            runs[who] += 1
        lines.append(f"{exam}: " + ", ".join(f"{who} {theta[who]:+.1f} ({runs[who]})"
                                             for who in sorted(theta, key=lambda w: -theta[w])))
    return lines


def fisher_info(theta: float, b: float) -> float:
    """What one run of an item of difficulty b tells about an ability theta, under Rasch: p (1 - p), p = P(RIGHT).
    Largest (1/4) where the arm is as likely RIGHT as WRONG (Lord 1980, ch. 9) (from memory, unchecked)."""
    p = sigmoid(theta - b)
    return p * (1 - p)


def next_items(rows: list[tuple[str, str, str, int]], costs: dict, who: str, words: str = "",
               theta: float | None = None) -> list[dict]:
    """The next question to ask respondent `who` (`model/arm`) on each exam whose name holds `words`, by computerized
    adaptive testing: the item whose Fisher information at its current Rasch ability is highest per dollar of the run's
    expected cost. One record per exam, `ranked` holding every item, best first.

    Ability: fitted with the exam's rows (rasch_fit); for a respondent with no rows there, `theta` if given, else 0,
    the ridge's own centre (a new arm is read as an average one until it has run). Expected cost of a run of the item:
    `who`'s own mean cost on it if it ran it; else the item's mean over the respondents that ran it (each respondent's
    mean once, so one arm's many runs do not set it) times `who`'s cost ratio (the geometric mean, over the items it
    ran, of its mean over the item's mean), 1 for a new arm; an item no run of which has a cost is priced at the
    exam's mean item cost times that ratio (said `no cost seen`). A free run is priced at MIN_USD so it cannot win by
    dividing by zero. `se` is the ability's standard error from the runs it has (1 / sqrt(information + RIDGE)), and
    `se_after` the same after one more run of the pick.

    Method: maximum-information item selection (Lord 1980, "Applications of Item Response Theory to Practical Testing
    Problems", ch. 9-10; Weiss 1982, Applied Psychological Measurement 6:473-492; Wainer et al. 2000, "Computerized
    Adaptive Testing: A Primer") (from memory, unchecked), with information divided by expected cost, as cost- and
    time-weighted selection does (van der Linden 2008, "Using response times for item selection in adaptive testing",
    J. Educational and Behavioral Statistics 33:5-20, picks by information per expected second) (from memory,
    unchecked). Unlike the GRE, a bench item may be asked again: a run is a fresh draw, not a remembered answer, so no
    item is used up; Rasch's local independence is assumed across repeat runs, which is a lead, not a ruling."""
    by_exam = defaultdict(list)
    for exam, item, r, y in rows:
        if words in exam:
            by_exam[exam].append((item, r, y))
    out = []
    for exam, data in sorted(by_exam.items()):
        known = any(r == who for _, r, _ in data)
        if not known and theta is None and not words:
            continue                                        # a new arm on every exam at once says nothing: name one
        ability, diff = rasch_fit(data)
        t = ability[who] if known else (theta or 0.0)
        mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
        item_usd = {}
        for item in diff:
            cells = (costs or {}).get((exam, item), {})
            item_usd[item] = mean([mean(v) for v in cells.values() if v]) if any(cells.values()) else None
        own = {item: mean(v) for item in diff if (v := (costs or {}).get((exam, item), {}).get(who))}
        logs = [math.log(own[i] / item_usd[i]) for i in own if item_usd.get(i) and own[i] > 0]
        ratio = math.exp(mean(logs)) if logs else 1.0
        seen = sum(fisher_info(t, diff[i]) for i, r, _ in data if r == who)
        typical = [v for v in item_usd.values() if v]
        ranked = []
        for item, b in sorted(diff.items()):
            priced = bool(own.get(item) or item_usd[item])
            usd = own.get(item) or (item_usd[item] or (mean(typical) if typical else 1.0)) * ratio
            info = fisher_info(t, b)
            ranked.append({"item": item, "b": b, "p": sigmoid(t - b), "info": info, "usd": max(usd, MIN_USD),
                           "per_usd": info / max(usd, MIN_USD), "priced": priced})
        ranked.sort(key=lambda x: (-round(x["per_usd"], 9), x["item"]))
        pick = ranked[0]
        out.append({"exam": exam, "who": who, "theta": t, "known": known, "runs": sum(r == who for _, r, _ in data),
                    "se": 1 / math.sqrt(seen + RIDGE), "se_after": 1 / math.sqrt(seen + pick["info"] + RIDGE),
                    "pick": pick, "ranked": ranked, "ratio": ratio})
    return out


MIN_USD = 0.001           # the least a run is priced at by next_items


def next_lines(found: list[dict], top: int = 3) -> list[str]:
    """`next <exam> for <who> (...): ask <item> (...); then <item> <info/$>, ...` one line an exam."""
    lines = []
    for r in found:
        p = r["pick"]
        whose = f"{r['runs']} runs" if r["known"] else "new, prior"
        rest = ", ".join(f"{x['item']} {x['per_usd']:.1f}/$" for x in r["ranked"][1:top])
        lines.append(f"next {r['exam']} for {r['who']} (ability {r['theta']:+.2f} +- {r['se']:.2f}, {whose}): ask "
                     f"{p['item']} (b {p['b']:+.2f}, P(RIGHT) {p['p']:.0%}, info {p['info']:.3f}, "
                     f"${p['usd']:.4f} a run{'' if p['priced'] else ' (no cost seen)'}, {p['per_usd']:.1f} info/$; "
                     f"se after {r['se_after']:.2f})" + (f"; then {rest}" if rest else ""))
    return lines or ["next: no exam matches, or the arm has no rows there (name an exam, or give --theta for a new arm)"]


def cat_phrase(found: list[dict]) -> str:
    """The one clause nextGHM prints beside its own pick: which question CAT would ask first, and why."""
    if not found:
        return ""
    p = found[0]["pick"]
    return (f"itemsGHM CAT would ask {p['item']} (info {p['info']:.2f} at ability {found[0]['theta']:+.1f}, "
            f"${p['usd']:.3f}, {p['per_usd']:.1f} info/$)")


def cat_cases(rows: list, strong: str, mid: str, weak: str) -> list[tuple[str, bool]]:
    """--next on the selftest's planted exam: the pick is the item nearest the arm's ability when runs cost alike, moves
    when that item is made dear, follows a new arm's prior, and an arm's cheapness carries to items it never ran."""
    cases = []
    cases.append(("Fisher information peaks at 1/4 where ability meets difficulty", fisher_info(1.3, 1.3) == 0.25
                  and abs(fisher_info(0, 2) - fisher_info(0, -2)) < 1e-12 and fisher_info(0, 2) < 0.25))
    flat = {("e", i): {w: [0.1] * 3 for w in (strong, mid, weak)} for i in ("sharp", "easy", "hard", "coin", "back", "also")}
    data = [(i, w, y) for _, i, w, y in rows]
    ability, diff = rasch_fit(data)
    for who in (strong, weak):
        found = next_items(rows, flat, who)
        near = min(diff, key=lambda i: (round(abs(ability[who] - diff[i]), 9), i))
        cases.append((f"CAT asks {who} the item nearest its ability when runs cost alike",
                      found[0]["pick"]["item"] == near and found[0]["se_after"] < found[0]["se"]))
    first = next_items(rows, flat, strong)[0]["pick"]["item"]
    dear = {**flat, ("e", first): {w: [5.0] * 3 for w in (strong, mid, weak)}}
    cases.append(("an item 50 times dearer is not asked first", next_items(rows, dear, strong)[0]["pick"]["item"] != first))
    hardest = max(diff, key=diff.get)
    cases.append(("a new arm with a high prior is asked the hardest item", next_items(rows, flat, "m/new", "e", theta=diff[hardest])
                  [0]["pick"]["item"] == hardest))
    cases.append(("a new arm with no exam named and no prior asks nothing", next_items(rows, flat, "m/new") == []
                  and next_lines([])[0].startswith("next: no exam")))
    two = [("f", "i1", "a", 1), ("f", "i1", "a", 0), ("f", "i2", "a", 1), ("f", "i2", "a", 0), ("f", "i1", "b", 1), ("f", "i1", "b", 0)]
    priced = {("f", "i1"): {"a": [1.0], "b": [0.5]}, ("f", "i2"): {"a": [1.0]}}
    got = {x["item"]: x for x in next_items(two, priced, "b")[0]["ranked"]}
    cases.append(("an arm half as dear on what it ran is priced so on what it did not", abs(got["i2"]["usd"] - 1.0 * 0.5 / 0.75) < 1e-9
                  and got["i1"]["usd"] == 0.5))
    line = next_lines(next_items(rows, flat, strong))[0]
    cases.append(("--next prints one line an exam with the pick and its info per dollar", line.startswith(f"next e for {strong}")
                  and f"ask {first}" in line and "info/$" in line and cat_phrase(next_items(rows, flat, strong)).startswith(
                      f"itemsGHM CAT would ask {first}")))
    return cases


def selftest() -> int:
    """Planted items of each verdict; a Rasch fit that orders arms and items; the chi-square tail; --next (cat_cases)."""
    cases = []
    rows = []

    def add(item, who, ys, exam="e"):
        rows.extend((exam, item, who, y) for y in ys)

    strong, mid, weak = "m/strong", "m/mid", "m/weak"
    for who, k in ((strong, 9), (mid, 5), (weak, 1)):          # sharp: tracks strength
        add("sharp", who, [1] * k + [0] * (10 - k))
        add("easy", who, [1] * 10)                               # ceiling
        add("hard", who, [0] * 10)                               # floor
        add("coin", who, [1, 0] * 5)                             # blind: same for all
        add("back", who, [1] * (10 - k) + [0] * k)               # backward
        add("also", who, [1] * k + [0] * (10 - k))               # a second sharp item, so rest has company
    add("few", strong, [1, 0])                                   # too few runs: not judged
    found = {r["item"]: r for r in items_report(rows)}
    cases.append(("a question every arm passes is ceiling", found["easy"]["verdict"] == "ceiling"))
    cases.append(("a question no arm passes is floor", found["hard"]["verdict"] == "floor"))
    cases.append(("a question that tracks strength is sharp", found["sharp"]["verdict"] == "sharp"))
    cases.append(("a coin-flip question is blind", found["coin"]["verdict"] == "blind"))
    cases.append(("a question stronger arms fail is backward", found["back"]["verdict"] == "backward"))
    cases.append(("too few runs is not judged", "few" not in found))
    theta, diff = rasch_fit([(i, w, y) for _, i, w, y in rows])
    cases.append(("Rasch orders the arms", theta[strong] > theta[mid] > theta[weak]))
    cases.append(("Rasch orders the items", diff["hard"] > diff["sharp"] > diff["easy"]))
    cases.append(("the chi-square tail is near its table", abs(chi2_sf(5.991, 2) - 0.05) < 0.01
                  and abs(chi2_sf(3.841, 1) - 0.05) < 0.02))
    lone = {"m/a": [1] * 6, "m/b": [0], "m/c": [1] * 5, "m/d": [1] * 5}      # 17 runs; the one WRONG by an arm that ran once
    cases.append(("one WRONG run by an arm that ran once is not sharp: it falls there by chance 1 time in 17",
                  abs(spread_p(lone) - 1 / 17) < 1e-12 and item_verdict(16 / 17, spread_p(lone), None) == "thin"))
    wide = ((2, 0), (2, 0), (3, 0), (3, 2), (4, 3), (4, 3))                  # 18 runs, 8 of the rarer verdict: 1,287 ways
    cases.append(("a sparse table drawn, not counted, gives the same p each time, near the counted one",
                  sparse_p(wide, 0) == sparse_p.__wrapped__(wide, 0) and abs(sparse_p(wide, 0) - sparse_p(wide)) < 0.03))
    try:      # 1,200 arms that ran once, one of them WRONG: few ways, but the count went 1,200 calls deep
        long = spread_p({f"m/{i}": [int(i > 0)] for i in range(1200)})
    except RecursionError:
        long = None
    cases.append(("a table of more arms than the count can go deep is drawn, not crashed on", long == 1.0))
    full = {"a": [1] * 9 + [0], "b": [1] * 5 + [0] * 5, "c": [1] + [0] * 9}  # no expected count under 1: statistic 12.8
    cases.append(("arms with runs enough keep the chi-square tail", abs(spread_p(full) - chi2_sf(12.8, 2)) < 1e-12))
    cases.append(("one item alone has no rest", rest_corr("x", [("x", "a", 1), ("x", "b", 0), ("x", "c", 1)]) is None))
    costs = {("e", "easy"): {strong: [0.1] * 10, mid: [0.1] * 10, weak: [0.1] * 10},
             ("e", "coin"): {strong: [0.1] * 10, mid: [0.5] * 10, weak: [0.9] * 10}}
    priced = {r["item"]: r for r in items_report(rows, costs=costs)}
    cases.append(("a ceiling question costing alike is dead", priced["easy"]["dead"] and priced["easy"]["cost_p"] == 1.0))
    cases.append(("a blind question that parts arms on cost is not dead", not priced["coin"]["dead"]
                  and priced["coin"]["cost_p"] < ALPHA))
    cases.append(("its needle says keep it for cost", COST_NEEDLE in "\n".join(report_lines(list(priced.values())))))
    cases.append(("Kruskal-Wallis sees no spread in one value", cost_spread_p({"a": [1, 1], "b": [1, 1]}) == 1.0))
    lines = report_lines(items_report(rows))
    cases.append(("the last line counts runs spent on nothing", lines[-1].startswith("ITEMS 6 judged")
                  and "part no arms on RIGHT" in lines[-1] and lines[0].startswith("backward")))
    cases.append(("--arms ranks strongest first", arms_lines(rows)[0].startswith(f"e: {strong}")))
    real = [{"arm": "a", "model": "m", "sheet": "x.toml 1", "q": "q", "verdict": "RIGHT", "cost_list_usd": 0.1},
            {"arm": "a", "model": "m", "sheet": "x.toml 1", "q": "q", "verdict": "ERROR", "cost_list_usd": 0.1}]
    cases.append(("ungraded rows are dropped, the sheet's sha too", item_rows(real) == [("x", "q", "m/a", 1)]))
    cases.extend(cat_cases(rows, strong, mid, weak))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("ITEMS " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    argv = sys.argv[1:]
    if "--selftest" in argv:
        sys.exit(selftest())
    words = " ".join(a for k, a in enumerate(argv) if not a.startswith("--") and not (k and argv[k - 1] in ("--next", "--theta")))
    data = item_rows(armsGHM.load()) if "--arms" in argv else []
    if "--next" in argv:
        if argv.index("--next") + 1 >= len(argv):
            sys.exit("usage: itemsGHM.py --next MODEL/ARM [WORDS] [--theta X]")
        theta = float(argv[argv.index("--theta") + 1]) if "--theta" in argv[:-1] else None
        rows = armsGHM.load()
        print("\n".join(next_lines(next_items(item_rows(rows), item_costs(rows), argv[argv.index("--next") + 1], words, theta))))
    elif "--arms" in argv:
        print("\n".join(arms_lines(data, words)))
    else:
        rows = armsGHM.load()
        found = items_report(item_rows(rows), words, item_costs(rows))
        print("\n".join([f"dead {r['exam']}:{r['item']}" for r in found if r["dead"]] if "--dead" in argv
                        else report_lines(found)))
    sys.exit(0)
