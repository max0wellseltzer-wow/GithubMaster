"""crownGHM: the one bar a preset clears to be called the best default. GHM's own exams and industry benchmarks, judged together.

    python -B workshop/bench/crownGHM.py status [ARM ...]        every panel: runs, RIGHT, $ a run, for each arm
    python -B workshop/bench/crownGHM.py verdict ARM [--rivals A,B,...]   exit 0 only if ARM is CROWNED
    python -B workshop/bench/crownGHM.py missing ARM [--rivals ...]       the runs still to buy, as commands
    python -B workshop/bench/crownGHM.py tripled ARM [...]       is quality tripled against bare, at bare's cost or less? By panel
    python -B workshop/bench/crownGHM.py orphans                   row files no panel reads and no write-up cites
    python -B workshop/bench/crownGHM.py --selftest

Why (Max, 2026-12-19): "build something so objectively awesome, combinations and testing/vetting wise, that you can
objectively call it the best", and "wins on the industry gold standard AI benchmarks as well". Before this, a default
was crowned on one exam (soupGHM proven: headroom-exam, haiku) or by word. This reads every panel at once.

PANELS (each is one kind of work; a unit is one run, or one task of a benchmark):
  ghm:headroom     usage.txt, headroom-exam (haiku): cost of a working session, checked answers
  ghm:long-cloud   usage.txt, long-cloud-exam (sonnet): long, context-heavy sessions
  ghm:hard-cloud   usage.txt, hard-cloud-exam (haiku): harder edits
  ghm:recall       usage.txt, recall-exam (haiku): finding things in a repo
  ghm:memory       workshop/research/**/rows-hard*.jsonl: the held-out three-session exam (memory across sessions),
                   score = checks passed / checks
  ghm:resume2      workshop/research/**/heldout/rows.jsonl: its two-session forerunner (8 checks)
  ghm:crucible     workshop/research/*/crucible_rows.jsonl: generated, validated four-session exams (a fresh repo
                   per seed, a correction between sessions, a memory probe), paired by seed; see its DESIGN.md
  ind:swe-verified workshop/research/*/swe*/rows.jsonl + reports/<arm>.json: SWE-bench Verified, official Docker grader
  ind:tbench       workshop/research/*/tbench_rows.jsonl: Terminal-Bench 2.0 via Harbor (its own tests)

THE BAR (written before any verdict; change it only in a commit that says why):
  1. COVERAGE  ARM and every rival have >= MIN_UNITS units on every REQUIRED panel (all ghm:* with rows for bare, plus
               ghm:memory and ghm:crucible always, and at least one ind:* panel). A panel nobody ran is reported MISSING, never skipped quietly.
  2. QUALITY   on every covered panel, against every rival: mean score no more than QUALITY_MARGIN points under
               (point estimate), and the bootstrap lower bound no more than WIDE_MARGIN points under.
  3. COST      pooled over the panels (geometric mean of per-panel cost ratios): cheaper than every rival, and the
               bootstrap upper bound of the ratio under 1.0 against bare. The bound's level is split over the rivals
               (Bonferroni): alpha = ALPHA / rivals, so more rivals make the bar harder, not easier.
  4. WINS      a panel is WON when ARM is at least level on quality and cheaper. ARM wins more panels than it loses
               against each rival.
TRIPLED (Max, 2026-11-29: "the quality of responses to be tripled well keeping usage where it is at or lower"; until
2026-12-26 nothing measured it): RIGHT cannot triple from 68%, so what is counted is what goes wrong. On a panel an arm
is TRIPLED when it fails a third as often as bare or less, at bare's cost or less; `sure` when the bootstrap's bound
says so too, `not sure yet` when only the average does. A panel where bare never fails has no room and counts for
neither. The arm is TRIPLED when every panel with room is, each one surely. Reads rows already paid for.
Bootstrap: DRAWS resamples of units within each panel (paired by task when both arms ran the same tasks), seed fixed.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))

MIN_UNITS = 6
QUALITY_MARGIN = 1.0        # points of score (0..100)
WIDE_MARGIN = 10.0          # points: the bootstrap's lower bound may not fall further
ALPHA = 0.10
DRAWS = 2000
SEED = 20261219
RIVALS = ("bare", "keel", "bone-ledger", "spark-long")
USAGE_PANELS = {"ghm:headroom": ("headroom-exam.toml", "haiku"), "ghm:long-cloud": ("long-cloud-exam.toml", "sonnet"),
                "ghm:hard-cloud": ("hard-cloud-exam.toml", "haiku"), "ghm:recall": ("recall-exam.toml", "haiku")}
HOW = {"ghm": "python3 -B workshop/bench/benchGHM.py --exam . --questions <sheet of {panel}> --model {model} --arm {arm}",
       "ghm:memory": "the three-session exam: workshop/research/2026-12-18_keel/README or RESULTS (heldout/gen.py), arm {arm}",
       "ghm:resume2": "its two-session forerunner, same folder (heldout/gen.py), arm {arm}",
       "ghm:crucible": "python3 -B workshop/research/2026-12-19_crucible/crucible.py run 1 {arm} --seeds 1-6 --model haiku",
       "ind:swe-verified": "python3 -B workshop/research/2026-12-17_start-layers/swe/swe_arms.py run {arm}; then grade",
       "ind:tbench": "python3 -B workshop/research/2026-12-19_crown/tbench_arms.py run {arm}; then rows"}


# ---- units: (panel, arm, task, score 0..1, cost $) -------------------------------------------------------------

def usage_units(rows: list[dict] | None = None) -> list[tuple]:
    import x22GHM
    out = []
    rows = x22GHM.usage_file_rows() if rows is None else rows
    for panel, (sheet, model) in USAGE_PANELS.items():
        mine: dict = {}
        for r in rows:          # an arm at a time: two arms' sessions that end together are not each other's steps
            if str(r.get("sheet", "")).split(" ")[0] == sheet and r.get("model") == model:
                mine.setdefault(r.get("arm"), []).append(r)
        for run in (run for arm in mine.values() for run in x22GHM.runs_of(arm)):
            if x22GHM.api_cut(run):
                continue
            cost = x22GHM.run_cost(run)
            if cost > 0:
                out.append((panel, run[0].get("arm"), "", float(x22GHM.run_right(run)), cost))
    return out


# Row files of the held-out multi-session exams, by panel. Recursive: until 2026-12-19 the glob was one folder deep
# and missed start-layers/heldout/rows-hard.jsonl, so its runs were never judged (found by `orphans`).
MEMORY_ROWS = {"ghm:memory": "**/rows-hard*.jsonl", "ghm:resume2": "**/heldout/rows.jsonl"}


def memory_units(root: Path = REPO / "workshop" / "research") -> list[tuple]:
    out = []
    for panel, pattern in MEMORY_ROWS.items():
        for path in sorted(root.glob(pattern)):
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                    done, of = (int(x) for x in str(r["checks"]).split("/"))
                except (ValueError, KeyError):
                    continue
                if r.get("saw_key") or not r.get("cost"):
                    continue                   # a run that read the answer key grades nothing
                out.append((panel, r["arm"], f"round{r.get('round', '')}", done / of, float(r["cost"])))
    return out


def orphans(root: Path = REPO / "workshop" / "research") -> list[str]:
    """Row files nothing uses (Max, 2026-12-19: "make sure everything we generate gets used"). A row file is used
    when a panel here reads it, or when a write-up (.md) in its folder or the folder above names it. Anything
    else is a bench spend that decides nothing: judge it, cite it, or say why not."""
    read = {p.resolve() for pattern in [*MEMORY_ROWS.values(), "*/crucible_rows.jsonl", "*/swe*/rows.jsonl",
                                        "*/tbench_rows.jsonl"] for p in root.glob(pattern)}
    out = []
    for path in sorted(root.glob("**/*.jsonl")):
        if path.resolve() in read or "archived" in path.parts:
            continue
        # cited by name, or its folder cited (`measured/`, `runs/*.jsonl`) in a write-up up to two folders above
        notes = [m for d in (path.parent, path.parent.parent, path.parent.parent.parent) for m in d.glob("*.md")]
        names = (path.name, path.parent.name + "/")
        readers = list(path.parent.glob("*.py"))            # or a script beside it reads it (odds.py, ...)
        if not any(n in m.read_text(encoding="utf-8", errors="replace") for m in notes for n in names) and \
                not any(path.stem in r.read_text(encoding="utf-8", errors="replace") and r.stem != path.stem
                        for r in readers):
            out.append(path.relative_to(REPO).as_posix())
    return out


def swe_units(root: Path = REPO / "workshop" / "research") -> list[tuple]:
    out = []
    for rows in sorted(root.glob("*/swe*/rows.jsonl")):
        reports = rows.parent / "reports"
        for line in rows.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            arm = r.get("arm", "")
            report = reports / (arm.replace(":", "+") + ".json")
            if not report.exists():
                continue
            resolved = set(json.loads(report.read_text(encoding="utf-8")).get("resolved_ids", []))
            out.append(("ind:swe-verified", arm, r["instance_id"], float(r["instance_id"] in resolved), float(r["cost"])))
    return out


def tbench_units(root: Path = REPO / "workshop" / "research") -> list[tuple]:
    out = []
    for path in sorted(root.glob("*/tbench_rows.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("cost_usd"):
                out.append(("ind:tbench", r["arm"], r["task"], float(r["reward"]), float(r["cost_usd"])))
    return out


def crucible_units(root: Path = REPO / "workshop" / "research") -> list[tuple]:
    """crucible: generated, validated, four-session exams (workshop/research/2026-12-19_crucible). A unit is one run
    on one seed; its score is checks passed / checks (code checks and the memory probe). Voided runs are left out."""
    out = []
    for path in sorted(root.glob("*/crucible_rows.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("saw_key") or not r.get("cost") or not r.get("of") or r.get("grader") != 2:
                continue                       # grader 1 cut the probe to one line (pilot, 2026-12-19): not comparable
            out.append(("ghm:crucible", r["arm"], f"{r.get('family', 'billing')}:{r['tier']}:{r['seed']}", r["passed"] / r["of"], float(r["cost"])))
    return out


def all_units() -> list[tuple]:
    return usage_units() + memory_units() + crucible_units() + swe_units() + tbench_units()


# ---- the math ------------------------------------------------------------------------------------------------

def compare(a: list[tuple], b: list[tuple], rng: random.Random, draws: int = DRAWS) -> dict:
    """Arm a against arm b on one panel. Paired by task when they share 3+ tasks, else two independent samples.
    Returns score points (a - b), cost ratio (a / b), and their bootstrap draws."""
    def summary(xs, ys):
        return (100 * (statistics.fmean(u[3] for u in xs) - statistics.fmean(u[3] for u in ys)),
                statistics.fmean(u[4] for u in xs) / statistics.fmean(u[4] for u in ys))
    shared = sorted({u[2] for u in a if u[2]} & {u[2] for u in b if u[2]})
    pts, ratio = summary(a, b)
    boot = []
    if len(shared) >= 3:
        ta = {t: [u for u in a if u[2] == t] for t in shared}
        tb = {t: [u for u in b if u[2] == t] for t in shared}
        for _ in range(draws):
            pick = [rng.choice(shared) for _ in shared]
            boot.append(summary([u for t in pick for u in ta[t]], [u for t in pick for u in tb[t]]))
    else:
        for _ in range(draws):
            boot.append(summary([rng.choice(a) for _ in a], [rng.choice(b) for _ in b]))
    return {"pts": pts, "ratio": ratio, "boot": boot, "paired": len(shared) >= 3, "n": (len(a), len(b))}


def quantile(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(q * len(xs))))]


def verdict(arm: str, rivals: list[str], units: list[tuple], draws: int = DRAWS) -> dict:
    rng = random.Random(SEED)
    panels = sorted({u[0] for u in units})
    by = {(p, x): [u for u in units if u[0] == p and u[1] == x] for p in panels for x in [arm, *rivals]}
    required = [p for p in panels if p.startswith("ghm:") and
                (sum(u[0] == p and u[1] == "bare" for u in units) >= MIN_UNITS or p in ("ghm:memory", "ghm:crucible"))]
    industry = [p for p in panels if p.startswith("ind:")]
    faults, missing, table = [], [], []
    for p in required + industry:
        for x in [arm, *rivals]:
            if len(by[(p, x)]) < MIN_UNITS:
                missing.append((p, x, MIN_UNITS - len(by[(p, x)])))
    if not any(all(len(by[(p, x)]) >= MIN_UNITS for x in [arm, *rivals]) for p in industry):
        faults.append("COVERAGE: no industry panel where every arm has %d+ units" % MIN_UNITS)
    if missing:
        faults.append(f"COVERAGE: {len(missing)} panel x arm cells short of {MIN_UNITS} units")
    alpha = ALPHA / max(1, len(rivals))
    for rival in rivals:
        won = lost = 0
        logs, boots = [], []
        for p in required + industry:
            a, b = by[(p, arm)], by[(p, rival)]
            if len(a) < MIN_UNITS or len(b) < MIN_UNITS:
                continue
            c = compare(a, b, rng, draws)
            low = quantile([d[0] for d in c["boot"]], alpha)
            table.append((rival, p, c["n"], c["pts"], low, c["ratio"], c["paired"]))
            if c["pts"] < -QUALITY_MARGIN or low < -WIDE_MARGIN:
                faults.append(f"QUALITY: {p} v {rival}: {c['pts']:+.1f} pts (lower bound {low:+.1f})")
            level, cheaper = c["pts"] >= -QUALITY_MARGIN, c["ratio"] < 1.0
            won += level and cheaper
            lost += not (level and cheaper)
            logs.append(math.log(c["ratio"]))
            boots.append([math.log(max(d[1], 1e-9)) for d in c["boot"]])
        if not logs:
            continue
        pooled = math.exp(statistics.fmean(logs))
        upper = math.exp(quantile([statistics.fmean(col) for col in zip(*boots)], 1 - alpha))
        table.append((rival, "POOLED", (0, 0), 0.0, 0.0, pooled, upper))
        if pooled >= 1.0:
            faults.append(f"COST: pooled {pooled:.2f}x {rival}, not cheaper")
        if rival == "bare" and upper >= 1.0:
            faults.append(f"COST: against bare the upper bound is {upper:.2f}x (needs < 1.0)")
        if won <= lost:
            faults.append(f"WINS: {won} panels won, {lost} not, against {rival}")
    return {"arm": arm, "rivals": rivals, "crowned": not faults, "faults": faults, "missing": missing, "table": table}


def tripled(arm: str, units: list[tuple], draws: int = DRAWS) -> tuple[bool, list[str]]:
    """(whether arm fails a third as often as bare or less at no more cost, surely, on every panel with room; its lines)."""
    rng, out, held = random.Random(SEED), [], []
    for p in sorted({u[0] for u in units}):
        a, b = ([u for u in units if u[0] == p and u[1] == x] for x in (arm, "bare"))
        if not b:
            continue
        slip = lambda us: 1 - statistics.fmean(u[3] for u in us)  # noqa: E731
        if len(a) < MIN_UNITS or len(b) < MIN_UNITS:
            out.append(f"  {p:17} NOT ENOUGH RUNS   {arm} {len(a)}, bare {len(b)} (needs {MIN_UNITS} each): {how(p, arm if len(a) < MIN_UNITS else 'bare')}")
            held.append(False)
            continue
        ratio = statistics.fmean(u[4] for u in a) / statistics.fmean(u[4] for u in b)
        said = f"fails {slip(a):.0%} against bare's {slip(b):.0%}, cost {ratio:.2f}x  n={len(a)}/{len(b)}"
        if slip(b) <= 0:
            out.append(f"  {p:17} NO ROOM           {said}")
            continue
        boot = [slip([rng.choice(b) for _ in b]) - 3 * slip([rng.choice(a) for _ in a]) for _ in range(draws)]
        # an arm with no failure resamples to none: the rule of three says how often it may still fail unseen
        sure = quantile(boot, ALPHA) >= 0 and (slip(a) > 0 or 3 * (3 / len(a)) <= slip(b))
        met = 3 * slip(a) <= slip(b) and ratio <= 1
        held.append(met and sure)
        out.append(f"  {p:17} {'TRIPLED, sure' if met and sure else 'TRIPLED, not sure' if met else 'NOT TRIPLED':17} {said}")
    return bool(held) and all(held), out


def show(v: dict) -> list[str]:
    out = [f"crownGHM verdict: {v['arm']} against {', '.join(v['rivals'])}"]
    for rival, p, n, pts, low, ratio, extra in v["table"]:
        if p == "POOLED":
            out.append(f"  v {rival:12} POOLED cost {ratio:.2f}x (upper {extra:.2f})")
        else:
            out.append(f"  v {rival:12} {p:17} n={n[0]}/{n[1]:<4} RIGHT {pts:+6.1f} pts (low {low:+6.1f})  "
                       f"cost {ratio:.2f}x{'  paired' if extra else ''}")
    out += [f"  MISSING {p} {x}: {k} more" for p, x, k in v["missing"]]
    out += ["  " + f for f in v["faults"]]
    out.append("CROWNED" if v["crowned"] else "NOT CROWNED")
    return out


def status(arms: list[str], units: list[tuple]) -> list[str]:
    out = [f"{'panel':17} {'arm':14} {'units':>5} {'RIGHT':>6} {'$ a unit':>9}"]
    for p in sorted({u[0] for u in units}):
        for x in arms:
            us = [u for u in units if u[0] == p and u[1] == x]
            if us:
                out.append(f"{p:17} {x:14} {len(us):5} {statistics.fmean(u[3] for u in us):6.0%} "
                           f"{statistics.fmean(u[4] for u in us):9.4f}")
            else:
                out.append(f"{p:17} {x:14} {0:5}      -         -")
    return out


def how(panel: str, arm: str) -> str:
    if panel in HOW:
        return HOW[panel].format(arm=arm)
    sheet, model = USAGE_PANELS.get(panel, ("?", "?"))
    return HOW["ghm"].format(panel=sheet, model=model, arm=arm)


# ---- selftest ------------------------------------------------------------------------------------------------

def selftest() -> bool:
    rng = random.Random(1)
    def fake(panel, arm, score, cost, n=8, tasks=False):
        return [(panel, arm, f"t{i}" if tasks else "", float(rng.random() < score), cost * (0.9 + 0.2 * rng.random()))
                for i in range(n)]
    good = (fake("ghm:headroom", "x", 1.0, 0.5) + fake("ghm:headroom", "bare", 1.0, 1.0) +
            fake("ind:tbench", "x", 1.0, 0.5, tasks=True) + fake("ind:tbench", "bare", 1.0, 1.0, tasks=True))
    v = verdict("x", ["bare"], good, draws=300)
    worse = [u if u[1] != "x" else (*u[:3], 0.0, u[4]) for u in good]
    w = verdict("x", ["bare"], worse, draws=300)
    no_ind = verdict("x", ["bare"], [u for u in good if u[0] != "ind:tbench"], draws=300)
    dear = verdict("x", ["bare"], [u if u[1] != "x" else (*u[:4], 2.0) for u in good], draws=300)
    short = verdict("x", ["bare"], good + fake("ghm:recall", "bare", 1.0, 1.0), draws=300)
    def trip(n, wrong, cost=0.5, bare=20):
        return [("ghm:recall", "x", "", float(i >= wrong), cost) for i in range(n)] + \
               [("ghm:recall", "bare", "", float(i >= bare), 1.0) for i in range(40)]
    checks = {"a cheaper, level arm is crowned": v["crowned"],
              "a worse arm is not": not w["crowned"] and any(f.startswith("QUALITY") for f in w["faults"]),
              "no industry panel, no crown": not no_ind["crowned"],
              "a dearer arm is not": not dear["crowned"] and any(f.startswith("COST") for f in dear["faults"]),
              "a panel bare ran but the arm did not is MISSING": not short["crowned"] and
                  any(m[0] == "ghm:recall" for m in short["missing"]),
              "rivals without bare are judged too": any(m[0] == "ghm:recall" for m in verdict(
                  "x", ["y"], good + fake("ghm:recall", "bare", 1.0, 1.0), draws=30)["missing"]),
              "no failure in 40 runs against half is tripled, and surely": tripled("x", trip(40, 0), draws=200)[0],
              "no failure in 8 runs is tripled, not surely": not tripled("x", trip(8, 0), draws=200)[0] and
                  "TRIPLED, not sure" in tripled("x", trip(8, 0), draws=200)[1][0],
              "one failure in 8 runs against half: tripled on average, not surely": "TRIPLED, not sure" in tripled("x", trip(8, 1), draws=400)[1][0]
                  and not tripled("x", trip(8, 1), draws=400)[0],
              "a panel still to run holds the verdict back": not tripled("x", trip(40, 0) + fake("ghm:headroom", "bare", 0.5, 1.0), draws=200)[0],
              "a panel with no room is said and does not count": tripled("x", trip(40, 0) + fake("ghm:headroom", "bare", 1.0, 1.0) +
                  fake("ghm:headroom", "x", 1.0, 1.0), draws=200)[0] and "NO ROOM" in tripled("x", trip(40, 0, bare=0), draws=200)[1][0],
              "half the failures is not a third": "NOT TRIPLED" in tripled("x", trip(40, 10), draws=200)[1][0],
              "tripled at more cost is not": "NOT TRIPLED" in tripled("x", trip(40, 0, cost=1.5), draws=200)[1][0],
              "a panel nobody can improve on is no proof": tripled("x", trip(40, 0, bare=0), draws=200)[0] is False,
              "a panel the arm never ran is told, with its command": "NOT ENOUGH RUNS" in tripled("x", trip(0, 0), draws=200)[1][0],
              "a session the API cut short is no loss": [u[3] for u in usage_units(
                  [{"t": f"2027-01-01T04:40:{s}", "arm": "x", "model": "haiku", "sheet": "hard-cloud-exam.toml a", "phase": n, "verdict": "RIGHT",
                    "cost_list_usd": 0.1, "stop": "api_error" if s == "50" and n == 3 else "completed"} for s in ("50", "55") for n in (1, 2, 3)])] == [1.0],
              "paired by task when tasks are shared": any(t[6] is True for t in v["table"] if t[1] == "ind:tbench")}
    bad = [k for k, ok in checks.items() if not ok]
    print("crownGHM selftest:", "ok" if not bad else "FAIL " + "; ".join(bad))
    return not bad


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if selftest() else 1
    rivals = list(RIVALS)
    if "--rivals" in argv:
        rivals = [r for r in argv[argv.index("--rivals") + 1].split(",") if r]
        argv = argv[:argv.index("--rivals")] + argv[argv.index("--rivals") + 2:]
    if argv[0] == "orphans":
        found = orphans()
        print("\n".join(found) or "every row file is judged or cited")
        return 1 if found else 0
    if argv[0] == "status":
        print("\n".join(status(argv[1:] or ["bare", *RIVALS[1:], "crown", "crown-map"], all_units())))
        return 0
    if argv[0] == "tripled" and len(argv) > 1:
        units, all_met = all_units(), True
        for arm in argv[1:]:
            met, lines = tripled(arm, units)
            print("\n".join([arm, *lines, f"  {'TRIPLED' if met else 'NOT TRIPLED YET'}: {arm}"]))
            all_met &= met
        return 0 if all_met else 1
    if argv[0] in ("verdict", "missing") and len(argv) > 1:
        arm = argv[1]
        v = verdict(arm, [r for r in rivals if r != arm], all_units())
        if argv[0] == "missing":
            print("\n".join(f"{k} more: {how(p, x)}" for p, x, k in v["missing"]) or "nothing missing")
            return 0
        print("\n".join(show(v)))
        return 0 if v["crowned"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
