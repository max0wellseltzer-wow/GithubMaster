"""pair_verdict: is arm B cheaper than arm A, and does it recall as well, from rounds paired in the usage log, with a
stopping rule that says when to stop spending runs. It reads the ledger only; it runs nothing and costs nothing.

    python -B workshop/bench/pair_verdict.py A B             one line per kind of run both arms were measured in
    python -B workshop/bench/pair_verdict.py A B --model sonnet --sheet long-exam
    python -B workshop/bench/pair_verdict.py --all           every pair of arms; only the lines that make a call
    python -B workshop/bench/pair_verdict.py --selftest

What is paired. A round holds one run of each arm (the bench's --rounds writes `exp` and `round` on each row).
Rows without those keys (the ledger before 2026-11-27) are paired by time order: the k-th run of A with the k-th
run of B, which is weaker, and the line says so. A run's cost is the sum of `cost_list_usd` over its questions
(phases and turns included); a round counts only when both arms answered every question the two share.

What is never pooled. Rows that differ in sheet (its label holds the hash of its text), model, effort, CLI version,
compaction window, transcript_seen, usage_from, implements, between, gap_s or exp are different kinds of run: each
kind gets its own line and its own test, and the line names what kept it apart. An arm measured in several versions
of its pieces (`pieces_sha`) is judged in its newest one. A row that errored or did not stop `completed` is left out
and counted (a rule stated before the runs, so dropping it is not choosing); a /clear or /compact turn stops `clear`
or `compact` (the CLI's local_command) and is kept, since what the cut costs is part of what the arm costs.

The stopping rule (research note r24, section 4). Outcome per round: L = ln(cost B / cost A). Looks after rounds 5,
10, 15 and 20 only; at a look the mean of L gets a t interval at the Pocock bound for four looks (2.361 on the
normal scale, a per-look level of 1.82%). That bound assumes the spread is known; estimated from 5 to 20 rounds it
let 5.5% of false calls through (simulated, 2 x 20,000 trials), so the level used is 1.4% per look, which let 4.2 to
4.4% through. The call, at the last look reached:
    cheaper / dearer                 the interval excludes no change
    no difference worth having       the whole interval lies inside 10% either way
    keep running                     anything else before round 20 (and before round 5: no look yet)
    no call at 20 rounds             the interval is the answer; more runs are not bought
Recall is a veto, not a trade: per round each arm's share of RIGHT; an exact sign test over the rounds that parted
the arms, at the same per-look level. When B recalls less and the test says so, B is out whatever it saves. Fewer
than 6 rounds that parted them can reach no verdict at 5% (5 of 5 is p = 0.0625), and fewer than 8 none at the 1.4%
the veto uses (7 of 7 is p = 0.0156); the line says so.
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import random
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
USAGE = HERE / "usage.txt"

LOOKS = (5, 10, 15, 20)
POCOCK = 2.361                                 # normal-scale bound for 4 equally spaced looks, overall two-sided 5%
LEVEL = 0.014                                  # per-look two-sided level used (Pocock's own 0.0182 lets 5.5% through: docstring)
BAND = -math.log(0.90)                         # "no difference worth having": within 10% either way (0.90 .. 1.11)
APART = ("sheet", "model", "effort", "cli", "window", "transcript_seen", "usage_from", "implements", "between", "gap_s", "exp")
SCORED = ("RIGHT", "WRONG", "NO ANSWER")
VETO_FEWEST = next(n for n in range(1, 64) if 2 * 0.5 ** n < LEVEL)   # 8: rounds that must all part one way to reach LEVEL
DONE = ("completed", "clear", "compact")       # a /clear or /compact turn stops with its local_command, and its cost counts


def beta_part(a: float, b: float, x: float) -> float:
    """The regularized incomplete beta I_x(a, b), by the continued fraction (modified Lentz), for the t tail."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x > (a + 1) / (a + b + 2):
        return 1.0 - beta_part(b, a, 1.0 - x)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)) / a
    tiny, c, d = 1e-300, 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    f = d
    for m in range(1, 300):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            f *= c * d
        if abs(c * d - 1.0) < 1e-14:
            break
    return front * f


def t_upper(t: float, df: int) -> float:
    """P(T > t) for Student's t with df degrees of freedom."""
    tail = 0.5 * beta_part(df / 2, 0.5, df / (df + t * t))
    return tail if t >= 0 else 1.0 - tail


@functools.lru_cache(maxsize=None)
def t_bound(level: float, df: int) -> float:
    """The two-sided critical value of Student's t: P(|T| > value) = level. Bisection on t_upper."""
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_upper(mid, df) > level / 2 else (lo, mid)
    return (lo + hi) / 2


def coin_split(more: int, fewer: int) -> float:
    """Exact two-sided sign test p over the rounds that parted the arms: the bench's own sign_test. A bench that
    predates it (the BENCH branch forked before paired() landed) gets the same exact tail from the beta function,
    P(X <= k) = I_1/2(n - k, k + 1); once the branches are merged the bench's is the one used."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import benchGHM

    if hasattr(benchGHM, "sign_test"):
        return benchGHM.sign_test(more, fewer)
    n, k = more + fewer, min(more, fewer)
    return min(1.0, 2 * beta_part(n - k, k + 1, 0.5)) if n and k < n else 1.0


def look_at(logs: list[float]) -> dict:
    """The stopping rule on the rounds so far (in run order): which look was reached, the mean of L, its interval
    at the Pocock bound, and the call. Rounds past the last look reached wait for the next look."""
    n = len(logs)
    look = max((k for k in LOOKS if k <= n), default=0)
    if not look:
        return {"look": 0, "n": n, "call": "keep running", "why": f"{n} paired rounds: the first look is at {LOOKS[0]}"}
    part = logs[:look]
    mean = sum(part) / look
    sd = math.sqrt(sum((x - mean) ** 2 for x in part) / (look - 1))
    half = t_bound(LEVEL, look - 1) * sd / math.sqrt(look)
    low, high = mean - half, mean + half
    if high < 0:
        call = "cheaper"
    elif low > 0:
        call = "dearer"
    elif -BAND < low and high < BAND:
        call = "no difference worth having"
    elif look >= LOOKS[-1]:
        call = "no call at 20 rounds"
    else:
        call = "keep running"
    return {"look": look, "n": n, "mean": mean, "low": low, "high": high, "sd": sd, "call": call}


def sequence(logs: list[float]) -> dict:
    """The rule as it is meant to be run: look after each of LOOKS in turn and stop at the first call that is not
    'keep running'. look_at() on a finished ledger gives the last look; this gives where the runs should have stopped."""
    got = look_at([])
    for k in LOOKS:
        if len(logs) < k:
            break
        got = look_at(logs[:k])
        if got["call"] != "keep running":
            break
    return got


def ledger(path: Path | None = None) -> list[dict]:
    """The usage log as rows (usage.d/ through rowsGHM, or a single usage.txt); a line that is not JSON is skipped."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import rowsGHM

    rows = []
    for line in rowsGHM.lines(path or USAGE, errors="replace"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def kind_of(row: dict) -> tuple:
    """The values that make two rows the same kind of run (APART), in that order."""
    window = (row.get("autocompact_state") or {}).get("effective_window") if isinstance(row.get("autocompact_state"), dict) else None
    got = {name: row.get(name) for name in APART}
    got["window"] = window
    got["transcript_seen"] = bool(row.get("transcript_seen"))
    got["implements"] = bool(row.get("implements"))
    got["exp"] = row.get("exp") if row.get("round") is not None else None
    return tuple(str(got[name]) for name in APART)


def rounds_of(rows: list[dict]) -> tuple[dict, str]:
    """One arm's rows of one kind -> {round: {question: [cost, rights, scored]}}, and how they were paired."""
    by_round: dict = {}
    if all(row.get("round") is not None for row in rows):
        how = "exp and round"
        for row in rows:
            by_round.setdefault(int(row["round"]), []).append(row)
    else:
        how = "time order (rows carry no exp/round: weaker)"
        seen: dict = {}
        for row in sorted(rows, key=lambda r: str(r.get("t") or "")):
            key = (row.get("q"), row.get("phase"), row.get("turn"))
            seen[key] = seen.get(key, 0) + 1
            by_round.setdefault(seen[key], []).append(row)
    out = {}
    for number, group in by_round.items():
        qs: dict = {}
        for row in group:
            got = qs.setdefault((str(row.get("q")), str(row.get("phase")), str(row.get("turn"))), [0.0, 0, 0])
            got[0] += float(row.get("cost_list_usd") or 0)
            got[1] += row.get("verdict") == "RIGHT"
            got[2] += row.get("verdict") in SCORED
        out[number] = qs
    return out, how


def newest(rows: list[dict]) -> tuple[list[dict], int]:
    """An arm's rows in its newest version of pieces, and how many older versions were left out."""
    versions: dict = {}
    for row in rows:
        versions.setdefault(str(row.get("pieces_sha") or ""), []).append(row)
    last = max(versions, key=lambda v: max(str(r.get("t") or "") for r in versions[v]))
    return versions[last], len(versions) - 1


def compare(a: str, b: str, rows: list[dict] | None = None, model: str = "", sheet: str = "") -> list[dict]:
    """One result per kind of run in which both arms were measured: the paired rounds, the cost call, recall."""
    rows = ledger() if rows is None else rows
    cells: dict = {}
    dropped: dict = {}
    for row in rows:
        if row.get("arm") not in (a, b) or (model and row.get("model") != model) or (sheet and sheet not in str(row.get("sheet"))):
            continue
        kind = kind_of(row)
        if row.get("error") or (row.get("stop") is not None and row.get("stop") not in DONE):
            dropped[kind] = dropped.get(kind, 0) + 1
            continue
        cells.setdefault(kind, {}).setdefault(row["arm"], []).append(row)
    results = []
    for kind, arms in sorted(cells.items(), key=str):
        if a not in arms or b not in arms:
            continue
        (rows_a, old_a), (rows_b, old_b) = newest(arms[a]), newest(arms[b])
        (ra, how_a), (rb, how_b) = rounds_of(rows_a), rounds_of(rows_b)
        shared = {q for r in ra.values() for q in r} & {q for r in rb.values() for q in r}
        if not shared:
            continue
        logs, parted, ties, rounds = [], [0, 0], 0, []
        for number in sorted(set(ra) & set(rb)):
            if not (shared <= set(ra[number]) and shared <= set(rb[number])):
                continue
            ca, cb = sum(ra[number][q][0] for q in shared), sum(rb[number][q][0] for q in shared)
            if ca <= 0 or cb <= 0:
                continue
            rounds.append(number)
            logs.append(math.log(cb / ca))
            sa, sb = (sum(r[number][q][2] for q in shared) for r in (ra, rb))
            if sa and sb:
                share_a, share_b = sum(ra[number][q][1] for q in shared) / sa, sum(rb[number][q][1] for q in shared) / sb
                if share_b > share_a:
                    parted[0] += 1
                elif share_b < share_a:
                    parted[1] += 1
                else:
                    ties += 1
        if not logs:
            continue
        got = look_at(logs)
        p = coin_split(*parted)
        recall = {"better": parted[0], "worse": parted[1], "same": ties, "p": p,
                  "veto": parted[1] > parted[0] and p < LEVEL, "scored": sum(parted) + ties}
        if recall["veto"]:
            got["call"] = "out: recall lower"
        results.append({"a": a, "b": b, "kind": dict(zip(APART, kind)), "rounds": len(logs), "paired_by": how_a if how_a == how_b else f"{how_a} / {how_b}",
                        "questions": len(shared), "left_out": dropped.get(kind, 0), "older": {a: old_a, b: old_b}, "recall": recall, **got})
    return results


def apart_from(results: list[dict]) -> list[str]:
    """The keys whose values differ between the kinds of run that got separate lines."""
    return [name for name in APART if len({r["kind"][name] for r in results}) > 1]


def line(r: dict) -> str:
    """One result as one line of text."""
    k = r["kind"]
    head = f"{r['call'].upper()} | {r['b']} against {r['a']} | {k['sheet']} ({k['model']}) | {r['rounds']} paired rounds, {r['questions']} question{'s' * (r['questions'] != 1)} each"
    if r["look"]:
        cost = (f"looked at round {r['look']}: cost ratio {math.exp(r['mean']):.2f} (geometric mean), interval "
                f"{math.exp(r['low']):.2f}..{math.exp(r['high']):.2f} at the Pocock bound, sd of ln {r['sd']:.2f}")
    else:
        cost = r["why"]
    rc = r["recall"]
    if not rc["scored"]:
        recall = "recall: no scored answers"
    else:
        recall = (f"recall: {r['b']} better in {rc['better']} rounds, worse in {rc['worse']}, the same in {rc['same']}, sign test p = {rc['p']:.4f}"
                  + (f" (under {VETO_FEWEST} rounds parted them: no split of so few reaches the veto's {LEVEL:.1%}"
                     + (", nor 5% under 6)" if rc["better"] + rc["worse"] < 6 else ")") if rc["better"] + rc["worse"] < VETO_FEWEST else ""))
    more = [f"paired by {r['paired_by']}"]
    more += [f"{r['left_out']} rows left out (errored or not completed)"] * bool(r["left_out"])
    more += [f"{n} older versions of {arm} left out" for arm, n in r["older"].items() if n]
    extra = [f"{name}={k[name]}" for name in ("effort", "cli", "window", "exp", "between", "gap_s") if k[name] != "None"]
    more += [" ".join(extra)] * bool(extra)
    more += ["transcript not seen"] * (k["transcript_seen"] != "True") + [f"usage_from={k['usage_from']}", f"implements={k['implements']}"]
    return " | ".join([head, cost, recall, *more])


def report(a: str, b: str, rows: list[dict] | None = None, model: str = "", sheet: str = "") -> list[str]:
    """The lines for `A B`: one per kind of run, then what kept them apart."""
    if a == b:
        return [f"{a} against itself is no comparison"]
    results = compare(a, b, rows, model, sheet)
    if not results:
        return [f"no round of one kind holds both {a} and {b}"]
    out = [line(r) for r in results]
    if len(results) > 1:
        out.append(f"{len(results)} kinds of run kept apart, never pooled: they differ in {', '.join(apart_from(results))}")
    return out


def every(rows: list[dict] | None = None, model: str = "", sheet: str = "") -> list[str]:
    """Every pair of arms measured in one kind of run; only the lines that make a call (cheaper, dearer, no difference,
    out). Many pairs are many chances of a false call: the count of pairs looked at is printed with them."""
    rows = ledger() if rows is None else rows
    arms: dict = {}
    for row in rows:
        if row.get("arm"):
            arms.setdefault(kind_of(row), set()).add(row["arm"])
    pairs = sorted({tuple(sorted((x, y))) for names in arms.values() for x in names for y in names if x < y})
    calls, looked = [], 0
    for x, y in pairs:
        for r in compare(x, y, rows, model, sheet):
            looked += bool(r["look"])
            if r["call"] not in ("keep running", "no call at 20 rounds"):
                calls.append(line(r))
    return calls + [f"{looked} arm pairs by kind of run reached a look (5+ paired rounds), {len(calls)} make a call; each look is a chance "
                    f"of a false call (under 5% when nothing differs), so about {looked * 0.05:.1f} false calls could hide among these"]


def planted(rng: random.Random, n: int, saving: float, sd: float, q: int = 2, rounds: bool = True, right: tuple = (0.8, 0.8)) -> list[dict]:
    """A made-up ledger: n rounds of arms 'a' and 'b' on q questions; b costs (1 - saving) of a in expectation on
    the log scale, with a shared round effect (what pairing removes) and spread sd on ln(b / a)."""
    rows = []
    for k in range(1, n + 1):
        shared = rng.gauss(0, 0.3)
        for arm, shift, hit in (("a", 0.0, right[0]), ("b", math.log(1 - saving) + rng.gauss(0, sd), right[1])):
            for i in range(q):
                rows.append({"t": f"2026-11-27T{k:04d}{arm}", "arm": arm, "sheet": "s 1", "model": "m", "q": f"q{i}", "stop": "completed",
                             "cost_list_usd": 0.1 * math.exp(shared + shift), "verdict": "RIGHT" if rng.random() < hit else "WRONG",
                             **({"exp": "e", "round": k} if rounds else {})})
    return rows


def selftest() -> bool:
    """The t and beta arithmetic against values worked elsewhere; the four calls; what is paired, kept apart and left
    out; then the rule's error rates by simulation: a planted 0% wrongly called cheaper or dearer in under 5% of
    2,000 seeded trials, a planted 20% saving (sd of the paired difference 0.14, the opus wide and 5m sheets) called
    cheaper by round 15 in at least 95% of 500, and at the noisier 0.25 (sonnet build task) in at least 60%."""
    arith = (abs(t_bound(0.05, 4) - 2.7764) < 1e-3 and abs(t_bound(0.05, 1000) - 1.9623) < 1e-3 and abs(t_bound(0.01, 9) - 3.2498) < 1e-3
             and abs(math.erfc(POCOCK / math.sqrt(2)) - 0.01823) < 1e-4 and abs(coin_split(5, 0) - 0.0625) < 1e-12 and abs(coin_split(8, 0) - 0.0078125) < 1e-12
             and abs(t_upper(0.0, 7) - 0.5) < 1e-12 and all(abs(min(1.0, 2 * beta_part(n - k, k + 1, 0.5)) - coin_split(n - k, k)) < 1e-9 for n in range(1, 21) for k in range(n // 2 + 1)) and abs(beta_part(2, 3, 0.4) - 0.5248) < 1e-4)
    calls = (look_at([0.1] * 4)["call"] == "keep running" and look_at([-0.5, -0.4, -0.6, -0.45, -0.55])["call"] == "cheaper"
             and look_at([0.5, 0.4, 0.6, 0.45, 0.55])["call"] == "dearer"
             and look_at([0.01, -0.01, 0.02, -0.02, 0.0, 0.01, -0.01, 0.0, 0.02, -0.02])["call"] == "no difference worth having"
             and look_at([0.3, -0.3] * 3)["call"] == "keep running" and look_at([0.3, -0.3] * 3)["look"] == 5
             and look_at([0.3, -0.3] * 10)["call"] == "no call at 20 rounds")
    rng = random.Random(11)
    base = planted(rng, 10, 0.4, 0.1)
    one = compare("a", "b", base)
    legacy = compare("a", "b", planted(random.Random(11), 10, 0.4, 0.1, rounds=False))
    other_cli = base + [dict(r, cli="9.9") for r in planted(random.Random(3), 5, 0.4, 0.1)]
    apart = report("a", "b", other_cli)
    broken = base + [dict(base[0], error=True)]
    short = [r for r in base if not (r["arm"] == "b" and r["round"] == 3 and r["q"] == "q1")]   # round 3 lacks a question of b
    veto = compare("a", "b", planted(random.Random(5), 10, 0.4, 0.1, right=(1.0, 0.0)))
    cut = [dict(r, q="cut", stop="compact", verdict=None, cost_list_usd=r["cost_list_usd"] * 9) for r in base if r["q"] == "q0"]
    with_cut = compare("a", "b", base + cut)                 # a /compact turn's cost is kept, not left out as unfinished
    paired = (len(one) == 1 and one[0]["call"] == "cheaper" and one[0]["rounds"] == 10 and one[0]["paired_by"] == "exp and round"
              and legacy[0]["paired_by"].startswith("time order") and legacy[0]["call"] == "cheaper"
              and len(apart) == 3 and "differ in cli" in apart[-1] and sum("cli=9.9" in x for x in apart) == 1
              and compare("a", "b", broken)[0]["left_out"] == 1 and compare("a", "b", short)[0]["rounds"] == 9
              and veto[0]["call"] == "out: recall lower" and VETO_FEWEST == 8
              and with_cut[0]["left_out"] == 0 and with_cut[0]["questions"] == 3 and with_cut[0]["rounds"] == 10
              and "under 8 rounds parted them" in line(dict(one[0], recall=dict(one[0]["recall"], better=4, worse=3, scored=7)))
              and report("a", "a", base)[0].endswith("no comparison")
              and report("a", "z", base)[0].startswith("no round") and "CHEAPER | b against a | s 1 (m) | 10 paired rounds" in line(one[0]))
    sim = random.Random(2026)
    false = sum(sequence([sim.gauss(0, 0.25) for _ in range(20)])["call"] in ("cheaper", "dearer") for _ in range(2000))
    found_tight = sum(sequence([sim.gauss(math.log(0.8), 0.14) for _ in range(15)])["call"] == "cheaper" for _ in range(500))
    found_noisy = sum(sequence([sim.gauss(math.log(0.8), 0.25) for _ in range(15)])["call"] == "cheaper" for _ in range(500))
    rates = false < 0.05 * 2000 and found_tight >= 0.95 * 500 and found_noisy >= 0.60 * 500
    with tempfile.TemporaryDirectory() as tmp:               # the log is a folder of row files (rowsGHM), or one file
        (Path(tmp) / "usage.d").mkdir()
        (Path(tmp) / "usage.d" / "20261219_a.txt").write_text(json.dumps(base[0]) + "\nnot json\n", encoding="utf-8")
        (Path(tmp) / "single.txt").write_text(json.dumps(base[1]) + "\n", encoding="utf-8")
        read = (ledger(Path(tmp) / "usage.txt") == [base[0]] and ledger(Path(tmp) / "single.txt") == [base[1]]
                and ledger(Path(tmp) / "none.txt") == [])
    if "-v" in sys.argv:
        print(f"arith {arith} calls {calls} paired {paired} ledger {read}; false calls at 0%: {false}/2000; 20% found by round 15: "
              f"{found_tight}/500 at sd 0.14, {found_noisy}/500 at sd 0.25")
    return arith and calls and paired and rates and read


def main(argv: list[str] | None = None) -> int:
    """The command line: two arms, or --all, or --selftest."""
    ap = argparse.ArgumentParser(prog="pair_verdict", description=__doc__.split("\n")[0])
    ap.add_argument("arms", nargs="*", metavar="ARM", help="A B: is B cheaper than A")
    ap.add_argument("--all", action="store_true", help="every pair of arms; print only the calls")
    ap.add_argument("--model", default="")
    ap.add_argument("--sheet", default="", help="a part of the sheet label")
    ap.add_argument("--ledger", type=Path, default=None, help="another usage.txt")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("-v", action="store_true", help="with --selftest: print the simulated rates")
    a = ap.parse_args(argv)
    if a.selftest:
        ok = selftest()
        print("pair_verdict selftest: " + ("ok" if ok else "FAILED"))
        return 0 if ok else 1
    rows = ledger(a.ledger)
    if a.all:
        print("\n".join(every(rows, a.model, a.sheet)))
        return 0
    if len(a.arms) != 2:
        ap.error("name two arms (A B), or --all")
    print("\n".join(report(a.arms[0], a.arms[1], rows, a.model, a.sheet)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
