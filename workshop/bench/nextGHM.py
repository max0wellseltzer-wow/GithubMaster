"""nextGHM.py: which bench run to pay for next, and where to stop paying. Reads usage.txt, and the runs already promised
from vows.py and crownGHM.py. No session, no tokens.

    python -B workshop/bench/nextGHM.py                  the exam sheets as they are now: a verdict each, then the next runs
    python -B workshop/bench/nextGHM.py headroom         only sheets whose name holds this
    python -B workshop/bench/nextGHM.py --all            old versions of sheets too (they are judged, never run again)
    python -B workshop/bench/nextGHM.py --selftest

The bench measures, evolveGHM bets, `--odds` asks whether a saving is chance. None of them says what the next dollar of
bench money should buy. This does, from the same rows, by asking one question of every sheet:

    If we picked the arm that looks best now and stopped measuring, how much would we overpay, on average, per RIGHT
    answer, against the arm that is truly best? And which one more exam run would shrink that overpayment the most,
    for what it costs?

How. Each arm on a sheet is a price per RIGHT answer: the cost of asking every question once, over how many of them it
gets right (a cheap WRONG run is a loss, never a saving, as in armsGHM). Its two unknowns are drawn many times from
what the rows allow: each question's chance of RIGHT from Beta(1 + right, 1 + wrong) (Bayes, 1763; Laplace's rule of
succession), each question's mean cost from a log-normal around the measured mean whose spread shrinks with the
square root of the runs. That gives, per arm, a spread of prices instead of one number. From it:

    P(best)        the share of draws in which the arm is the cheapest per RIGHT answer
    risk           the expected overpayment of picking the leader now (the "expected loss" of Bayesian decision theory,
                   Raiffa and Schlaifer 1961), as a share of the leader's price
    worth          for each arm, the risk one more full exam run of it would remove: its outcome is drawn from what the
                   rows predict, the arm's spread is drawn again with it, and the risk is measured again (the value of
                   sample information, Raiffa and Schlaifer; the "knowledge gradient" of Frazier, Powell and Dayanik,
                   2008). Divided by what the run costs, it ranks the next runs across every sheet.

A sheet where no arm got any question RIGHT is NOTHING RIGHT: it has no price per RIGHT answer, so it is never ranked
and no run on it is recommended; the sheet, its key or the model is what needs looking at. A sheet is SETTLED when the leader is best in at least 95% of draws or the risk is under 1% of its price: more runs
there buy almost nothing until a piece changes. A sheet the rows cannot settle says which run would. An arm whose
pieces changed after its rows were written (its pieces_sha now differs) is REMEASURE: its rows describe a piece that is
gone. If it leads or is cheapest in at least 5% of draws, the run that refreshes it comes first, even on a SETTLED
sheet: a settlement that rests on a piece that no longer exists is not settled. A changed arm that never contended
is marked and left alone. A pick in either list on a sheet whose judged questions itemsGHM calls dead, every one (past
runs of every arm parted on neither RIGHT nor cost), carries a DEAD line: seriesGHM refuses that series. The pick keeps
its place in the list, since a changed or new arm is the one reason to run it (seriesGHM's --anyway).

What it cannot do: it ranks arms on the questions a sheet asks, not on work nobody wrote a question for; it assumes the
runs of one arm on one question are alike (a model update breaks that: it compares one model at a time); and the draws
are seeded, so the same rows always give the same lines, but they are draws: a worth under 0.1% is noise.
Without --all it sees only rows whose sheet label holds the sheet's sha as it stands now (sheets_now): editing a
sheet, even to fix its key, hides every row it had. long-cloud-exam, the most-run sheet (about 4,000 rows), had none
at its current sha (30ba7e2a13e8) on 2026-12-13, so it gets no verdict here until it is run again; `--all` shows the
old versions. And a row keeps the verdict it was graded with: frugal's long-cloud tournament rows, graded before the
key fix, still read WRONG and score frugal at zero until they are regraded on the fixed sheet.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import random
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from armsGHM import cost, whole_sessions  # noqa: E402  the one definition of a run's whole cost (lead plus helpers), and of a run
from evolveGHM import qname  # noqa: E402  a question with its phase, as the bets name it
from receiptsGHM import void_row  # noqa: E402  why a row can decide nothing

GM = HERE.parents[1]
USAGE = HERE / "usage.txt"
SHEETS = GM / "workshop" / "vaults"
GRADED = ("RIGHT", "WRONG")
DRAWS, FUTURES, SEED = 800, 16, 1763          # draws of each arm's price; imagined next runs per arm; Bayes' year
SETTLED_BEST, SETTLED_RISK = 0.95, 0.01       # a sheet is settled at this P(best), or under this risk (share of price)
CONTENDER = 0.05                              # a changed arm is remeasured first only if it leads or is best this often
LOG_SPREAD = 0.35                             # a run's cost spread (log scale) when the sheet has too few repeats to say


def graded(path: Path = USAGE) -> list[dict]:
    """usage.txt's rows that carry a RIGHT or WRONG verdict, an arm, a sheet and a cost."""
    return _graded_text(rowsGHM.text(path))


def _graded_text(text: str) -> list[dict]:
    """graded() on text. A session that stopped on an API error (`stop: api_error`) is no answer about the arm and is
    left out, as paired() does: on 2026-11-25, 101 such sessions were graded WRONG, 97 of them at $0, and they made
    WRONG runs read three times cheaper than RIGHT ones (median ratio 0.33; 0.96 without them). Measured 2026-12-13,
    workshop/research/2026-12-13_cross-pollination."""
    rows = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if (row.get("verdict") in GRADED and row.get("arm") and row.get("sheet") and row.get("cost_list_usd") is not None
                and row.get("stop") != "api_error" and not void_row(row)):
            rows.append(row)
    return rows


def sheets_now(root: Path = SHEETS) -> dict[str, tuple[str, Path]]:
    """Every question sheet on disk: its file name -> (the label benchGHM --exam writes for it now, its path)."""
    out = {}
    for path in sorted(root.rglob("*.toml")):
        text = path.read_text(encoding="utf-8")
        out.setdefault(path.name, (f"{path.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}", path))
    return out


def presets_now() -> tuple[set, object]:
    """(the preset names, a function name -> pieces_sha as the pieces stand now), by benchGHM's own code;
    (set(), None) when the bench cannot load, which means no REMEASURE marks, never a crash."""
    try:
        spec = importlib.util.spec_from_file_location("bench_for_next", HERE / "benchGHM.py")
        bench = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bench)
        names = set(bench.preset_tool().presets())
    except (Exception, SystemExit):     # noqa: BLE001
        return set(), None

    def sha(name: str):
        try:
            return bench.pieces_sha(name)
        except (Exception, SystemExit):  # noqa: BLE001
            return "?"
    return names, sha


# ---- one sheet on one model --------------------------------------------------------------------------------------


def arms_of(rows: list[dict]) -> dict[str, dict]:
    """arm -> {"sha", "copies", "cells": {question: (right, wrong, [costs])}}: each arm's newest pieces_sha only.
    `copies` is how many repo copies its rows ran on: one arm on one sheet cost $0.33 to $0.65 across 7 copies
    (wide-exam bare, 2026-12-13), so a cell pooling copies mixes the copy's effect into the arm's.
    A run is a whole session (whole_sessions): a task of six turns writes six rows, all RIGHT or all WRONG together and
    dear or cheap together, so until 2026-12-04 five sessions with four right read "24/30 right", each turn drew its own
    chance of RIGHT and its own cost, and the price range came out narrower than five runs allow."""
    by = defaultdict(lambda: defaultdict(list))
    for row in whole_sessions(rows):
        by[row["arm"]][row.get("pieces_sha") or ""].append(row)
    out = {}
    for arm, versions in by.items():
        sha, runs = max(versions.items(), key=lambda kv: max(r.get("t", "") for r in kv[1]))
        cells = defaultdict(lambda: [0, 0, []])
        for r in runs:
            cell = cells[qname(r)]
            cell[0 if r["verdict"] == "RIGHT" else 1] += 1
            cell[2].append(cost(r))
        out[arm] = {"sha": sha, "copies": len({r.get("repo") for r in runs}), "cells": {q: tuple(c) for q, c in cells.items()}}
    return out


def core(arms: dict) -> list[str]:
    """The questions an arm must have answered to be compared: bare's, else those the most arms ran."""
    if "bare" in arms:
        return sorted(arms["bare"]["cells"])
    seen = defaultdict(int)
    for a in arms.values():
        for q in a["cells"]:
            seen[q] += 1
    top = max(seen.values(), default=0)
    return sorted(q for q, n in seen.items() if n == top)


def spread(arms: dict) -> float:
    """The sheet's own run-to-run cost spread on the log scale, pooled over every question run twice or more."""
    devs = []
    for a in arms.values():
        for _, _, costs in a["cells"].values():
            if len(costs) > 1 and all(c > 0 for c in costs):
                mid = statistics.mean(map(math.log, costs))
                devs += [math.log(c) - mid for c in costs]
    return math.sqrt(sum(d * d for d in devs) / len(devs)) if len(devs) > 4 else LOG_SPREAD


def prices(cells: dict, questions: list, s: float, rng: random.Random, n: int = DRAWS) -> list[float]:
    """n draws of the arm's price per RIGHT answer: the sum of its question costs over the sum of its chances of RIGHT."""
    plan = [(1 + cells[q][0], 1 + cells[q][1], max(statistics.mean(cells[q][2]), 1e-9), s / math.sqrt(len(cells[q][2])))
            for q in questions]
    plan = [(a, b, mean, -sd * sd / 2, sd) for a, b, mean, sd in plan]
    out, beta, gauss, exp = [], rng.betavariate, rng.gauss, math.exp    # names looked up once: the draws' hot loop
    for _ in range(n):
        paid = right = 0.0
        for a, b, mean, mu, sd in plan:
            right += beta(a, b)
            paid += mean * exp(gauss(mu, sd))
        out.append(paid / right)
    return out


def risk(draws: dict[str, list[float]]) -> tuple[str, dict, float]:
    """(the leader by mean price, P(best) of every arm, the leader's expected overpayment against the true best)."""
    names = sorted(draws)
    lead = min(names, key=lambda a: (statistics.mean(draws[a]), a))
    wins, loss, n = dict.fromkeys(names, 0), 0.0, len(draws[lead])
    for i, row in zip(range(n), zip(*(draws[a] for a in names))):   # draw i of every arm, in the names' order
        best = min(zip(row, names))
        wins[best[1]] += 1
        loss += draws[lead][i] - best[0]
    return lead, {a: w / n for a, w in wins.items()}, loss / n


def worth(arm: str, cells: dict, questions: list, s: float, draws: dict, seed: int) -> float:
    """The risk one more exam run of `arm` would remove: FUTURES imagined runs, each drawn from what the rows predict,
    each followed by the arm's prices drawn again with that run added. Before and after use the same seed, so the
    difference is the run's and not the dice's."""
    removed = []
    for k in range(FUTURES):
        rng = random.Random(seed * 1000 + k)
        future = {}
        for q in questions:
            right, wrong, costs = cells[q]
            hit = rng.random() < rng.betavariate(1 + right, 1 + wrong)
            future[q] = (right + hit, wrong + (not hit), costs + [statistics.mean(costs) * math.exp(rng.gauss(-s * s / 2, s))])
        now = {**draws, arm: prices(cells, questions, s, random.Random(seed * 7919 + k))}
        then = {**draws, arm: prices(future, questions, s, random.Random(seed * 7919 + k))}
        removed.append(risk(now)[2] - risk(then)[2])
    return max(0.0, statistics.mean(removed))


def judge(sheet: str, model: str, rows: list[dict], shas: dict | None = None, seed: int = SEED, value: bool = True) -> dict:
    """One sheet on one model: who leads, how sure, what picking now risks, and what one more run of each arm is worth.
    `value=False` leaves that last part at 0: it is nearly all of the time, and a caller that wants only prices skips it."""
    arms = arms_of(rows)
    questions = core(arms)
    racing = {a: v for a, v in arms.items() if questions and all(q in v["cells"] for q in questions)}
    out = {"sheet": sheet, "model": model, "questions": questions, "arms": {},
           "left_out": {a: f"{len(set(questions) & set(v['cells']))} of {len(questions)} questions"
                        for a, v in arms.items() if a not in racing},
           "stale": sorted(a for a, v in racing.items() if shas and shas.get(a) not in (None, "?", v["sha"]))}
    if len(racing) < 2:
        out["state"] = "ALONE"
        return out
    if not any(c[0] for v in racing.values() for q, c in v["cells"].items() if q in questions):
        out["state"] = "NOTHING RIGHT"      # no arm got any question right: there is no price per RIGHT to compare
        return out
    s = spread(racing)
    order = sorted(racing)
    draws = {a: prices(racing[a]["cells"], questions, s, random.Random(seed + i)) for i, a in enumerate(order)}
    lead, best, loss = risk(draws)
    price = statistics.mean(draws[lead])
    out.update(lead=lead, risk=loss / price, risk_usd=loss, spread=s,
               state="SETTLED" if best[lead] >= SETTLED_BEST or loss / price < SETTLED_RISK else "OPEN")
    for i, a in enumerate(order):
        cells, ranked = racing[a]["cells"], sorted(draws[a])
        gain = 0.0 if out["state"] == "SETTLED" or not value else worth(a, cells, questions, s, draws, seed + 101 * (i + 1)) / price
        out["arms"][a] = {"price": statistics.mean(draws[a]), "low": ranked[len(ranked) // 20], "high": ranked[-1 - len(ranked) // 20],
                          "best": best[a], "worth": gain, "run_usd": sum(statistics.mean(cells[q][2]) for q in questions),
                          "runs": min(len(cells[q][2]) for q in questions), "right": sum(cells[q][0] for q in questions),
                          "graded": sum(cells[q][0] + cells[q][1] for q in questions)}
    return out


# ---- every sheet -------------------------------------------------------------------------------------------------


def groups(rows: list[dict], want: str = "", every: bool = False, now: dict | None = None) -> list[tuple]:
    """(sheet, model, rows, its file or None) for each sheet worth judging: only as it is on disk now, unless `every`."""
    labels = {label: path for label, path in (sheets_now() if now is None else now).values()}
    by = defaultdict(list)
    for row in rows:
        if row.get("sheet") and want in row["sheet"]:       # a job's or a live run's row names no sheet: soupGHM hands in every row
            by[(row["sheet"], row.get("model", "?"))].append(row)
    return [(sheet, model, rs, labels.get(sheet))
            for (sheet, model), rs in sorted(by.items(), key=lambda kv: max(r.get("t", "") for r in kv[1]), reverse=True)
            if sheet in labels or every]


def command(model: str, arm: str, path: Path, repo: str) -> str:
    """The bench line that buys the run. The repo the sheet last ran on, when it is on this computer; else <repo>."""
    where = path.relative_to(GM).as_posix() if path.is_relative_to(GM) else str(path)
    repo = repo if repo and Path(repo).is_dir() else "<repo>"
    return f"python -B workshop/bench/benchGHM.py --exam {repo} --questions {where} --model {model} --arm {arm}"


def report(rows: list[dict], want: str = "", every: bool = False, shas: dict | None = None, now: dict | None = None,
           top: int = 6, cat=None, dead: dict | None = None) -> list[str]:
    """The report. `cat(model, arm, sheet)`, when given, returns one clause (itemsGHM.cat_phrase: the question
    computerized adaptive testing would ask that arm first) printed under each Learn pick, so the two tools' answers
    sit side by side: this one buys a whole exam run to settle a price, that one a single question to place an arm.
    `dead` (dead_sheets): a Refresh or Learn pick on one of its exams gets a DEAD line under it (2026-12-26: a $1.33
    run on repay-exam, whose one judged question is dead and which seriesGHM refuses, was listed with no word of it)."""
    def warn(sheet: str) -> str:
        names = (dead or {}).get(str(sheet).split()[0].removesuffix(".toml"))
        return (f"\n   DEAD by itemsGHM: every judged question of this sheet ({', '.join(names)}) parted past runs of every arm "
                "on neither RIGHT nor cost, so this run would buy no proof; seriesGHM refuses the series without --anyway") if names else ""
    found = groups(rows, want, every, now)
    if not found:
        return ["no graded rows on a sheet as it is now: run benchGHM.py --exam with two arms or more (or pass --all)"]
    lines, nexts, settled, spent, changed = [], [], 0, 0.0, 0
    for sheet, model, rs, path in found:
        v = judge(sheet, model, rs, shas)
        repo = max(rs, key=lambda r: r.get("t", "")).get("repo", "<repo>")
        spent += sum(cost(r) for r in rs)
        lines.append(f"## {sheet} on {model}" + ("" if path else " (an old version: judged, never run again)"))
        left = ", ".join(f"{a} ({n})" for a, n in sorted(v["left_out"].items()))
        if v["state"] == "NOTHING RIGHT":
            lines += [f"NOTHING RIGHT: none of {', '.join(sorted({r['arm'] for r in rs} - set(v['left_out'])))} "
                      "answered any question right. Not a price question and no run is worth buying here: the sheet, its key "
                      "or the model is the problem. Read a transcript before spending more.", ""]
            continue
        if v["state"] == "ALONE":
            lines += [f"ALONE: fewer than two arms answered all {len(v['questions'])} questions" + (f"; left out: {left}" if left else ""), ""]
            continue
        settled += v["state"] == "SETTLED"
        lines += [f"{v['state']}: {v['lead']} leads, cheapest per RIGHT answer in {v['arms'][v['lead']]['best']:.0%} of draws; "
                  f"picking it now risks paying {v['risk']:.1%} more per RIGHT answer than the true best (${v['risk_usd']:.4f}).",
                  "", "| arm | right | runs a question | price per RIGHT (90% range) | P(best) | a run costs | a run removes |",
                  "|---|---|---|---|---|---|---|"]
        for a, x in sorted(v["arms"].items(), key=lambda kv: kv[1]["price"]):
            lines.append(f"| {a}{' REMEASURE' if a in v['stale'] else ''} | {x['right']}/{x['graded']} | {x['runs']} | "
                         f"${x['price']:.4f} (${x['low']:.4f}-${x['high']:.4f}) | {x['best']:.0%} | ${x['run_usd']:.3f} | "
                         f"{'-' if v['state'] == 'SETTLED' else format(x['worth'], '.2%')} |")
            stale = a in v["stale"] and (a == v["lead"] or x["best"] >= CONTENDER)
            if path and (v["state"] == "OPEN" or stale):
                nexts.append((stale, -x["best"] if stale else -x["worth"] / max(x["run_usd"], 1e-6), a, v, x,
                              command(model, a, path, repo)))
            changed += a in v["stale"]
        lines += ([f"Left out, did not answer every question: {left}"] if left else []) + [""]
    nexts.sort(key=lambda n: (n[1], n[2]))
    refresh, learn = [n for n in nexts if n[0]], [n for n in nexts if not n[0] and n[4]["worth"] > 0]
    head = [f"# What to run next: {len(found)} sheets, {settled} settled; usage.txt spent ${spent:.2f} on them. "
            f"{changed} arm-sheet pairs rest on rows written before their pieces last changed.", "",
            f"## Refresh: a leader or contender measured before its pieces last changed ({len(refresh)}; most likely best first)",
            "Its verdict rests on a piece that is gone; until it runs again, the verdict is about history.", ""]
    head += [f"{i}. {a} on {v['sheet']} ({v['model']}): {'leads' if a == v.get('lead') else 'contends'}, cheapest in "
             f"{x['best']:.0%} of draws; a run costs ${x['run_usd']:.3f}{warn(v['sheet'])}\n   {cmd}"
             for i, (_, _, a, v, x, cmd) in enumerate(refresh[:top], 1)] or ["Nothing: every verdict rests on its pieces as they are."]
    head += ["", f"## Learn: the runs that remove the most price risk per dollar ({len(learn)} worth anything)", ""]
    head += [f"{i}. {a} on {v['sheet']} ({v['model']}): removes {x['worth']:.2%} of the price risk for ${x['run_usd']:.3f}"
             + warn(v["sheet"]) + (f"\n   beside it: {said}" if cat and (said := cat(v["model"], a, v["sheet"])) else "")
             + f"\n   {cmd}" for i, (_, _, a, v, x, cmd) in enumerate(learn[:top], 1)] or \
        ["Nothing to buy: every sheet as it is now is settled or has one arm. Change a piece, or write a new sheet."]
    return head + [""] + lines


WAVES = GM / "workshop" / "research" / "2026-12-26_wave-system"


def promised(vows_text: str, crown_text: str, preset: str) -> list[str]:
    """The runs already promised, read from the two tools that keep the promises: vows.py's owed lines (a piece said it
    would be measured) and crownGHM.py's missing lines (runs the default preset still lacks for its crown). A promise
    is bought before an optional run: until 2026-12-29 this page ranked only the optional ones, and 6 vows and 11 crown
    lines waited 15 to 21 days beside it."""
    owed = [line.split(None, 4) for line in vows_text.splitlines() if line.startswith("owed")]
    crown = [line for line in crown_text.splitlines() if re.match(r"^\d+ more:", line)]
    if not owed and not crown:
        return []
    out = [f"## Owed first: runs already promised ({len(owed)} vows owed, {len(crown)} crown lines for {preset})", ""]
    out += [f"- {p[3]}: promised {p[1]} days ago. {p[4][:110] if len(p) > 4 else ''}".rstrip() for p in owed if len(p) > 3]
    out += [f"- crown {preset}: {line}" for line in crown]
    return out + [""]


def promised_now() -> list[str]:
    """promised() over this checkout: the default preset as everywhereGHM names it. A tool that cannot run adds no line."""
    found = re.search(r'^DEFAULT = "([^"]+)"', (GM / "loadout/presets/everywhereGHM.py").read_text(encoding="utf-8"), re.M)
    preset = found.group(1) if found else "keel"

    def said(*cmd) -> str:
        try:
            return subprocess.run([sys.executable, "-B", *map(str, cmd)], cwd=GM, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=300).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    return promised(said(WAVES / "vows.py"), said(HERE / "crownGHM.py", "missing", preset), preset)


def dead_sheets(found: list[dict]) -> dict[str, list[str]]:
    """exam -> its judged questions, for each exam every judged question of which itemsGHM calls dead (`found`:
    itemsGHM.items_report's records). The sheets seriesGHM.dead_refusal refuses; one dead question among live ones
    does not make a sheet dead."""
    by = defaultdict(list)
    for r in found:
        by[r["exam"]].append(r)
    return {exam: [r["item"] for r in rs] for exam, rs in by.items() if all(r["dead"] for r in rs)}


def cat_beside():
    """(itemsGHM's adaptive-testing pick for (model, arm, sheet), fitted once on usage.txt's rows: the clause nextGHM
    prints under each Learn pick; the dead exams of the same rows, for report's `dead`). (None, None), nothing printed,
    when itemsGHM cannot load."""
    try:
        import armsGHM
        import itemsGHM
    except ImportError:
        return None, None
    rows = armsGHM.load()
    data, costs = itemsGHM.item_rows(rows), itemsGHM.item_costs(rows)

    def said(model: str, arm: str, sheet: str) -> str:
        exam = str(sheet).split()[0].removesuffix(".toml")
        return itemsGHM.cat_phrase([r for r in itemsGHM.next_items([x for x in data if x[0] == exam], costs,
                                                                   f"{model}/{arm}", exam) if r["exam"] == exam])
    return said, dead_sheets(itemsGHM.items_report(data, "", costs))


# ---- selftest ----------------------------------------------------------------------------------------------------


def selftest() -> int:
    """Made-up rows on three sheets. 'clear': an arm at half bare's cost, always RIGHT, 20 runs each: SETTLED, nothing
    to buy there. 'close': two arms within 5% of bare's price with 2 runs a question, and a dear arm that is mostly
    WRONG: OPEN, the first run to buy is on it, and the dear arm is worth the least. 'cheapwrong': an arm at half bare's
    cost that is RIGHT one time in four loses to bare (cheapest in under a fifth of draws). 'nobody': every arm
    always WRONG is NOTHING RIGHT, never priced or bought. A changed arm comes first. The same rows give the same lines."""
    rows, t = [], iter(range(10**6))

    def add(sheet, arm, q, verdict, usd, n, sha=""):
        rows.extend({"t": f"2026-11-30T{next(t):08d}", "sheet": sheet, "model": "m", "arm": arm, "q": q, "verdict": verdict,
                     "cost_list_usd": usd, "repo": "/r", "pieces_sha": sha} for _ in range(n))
    for q, base in (("a", 1.0), ("b", 2.0)):
        add("clear", "bare", q, "RIGHT", base, 20)
        add("clear", "lean", q, "RIGHT", base * 0.5, 20, "s1")
        add("close", "bare", q, "RIGHT", base, 2)
        add("close", "x", q, "RIGHT", base * 0.95, 1, "s2")
        add("close", "x", q, "WRONG", base * 0.95, 1, "s2")
        add("close", "y", q, "RIGHT", base * 1.05, 2, "s3")
        add("close", "dear", q, "WRONG", base * 3, 3, "s4")
        add("close", "dear", q, "RIGHT", base * 3, 1, "s4")
        add("cheapwrong", "bare", q, "RIGHT", base, 8)
        add("cheapwrong", "cheap", q, "RIGHT", base * 0.5, 2, "s5")
        add("cheapwrong", "cheap", q, "WRONG", base * 0.5, 6, "s5")
        add("nobody", "bare", q, "WRONG", base, 3)
        add("nobody", "lean", q, "WRONG", base * 0.5, 3, "s6")
    one = lambda s, shas=None: judge(s, "m", [r for r in rows if r["sheet"] == s], shas)  # noqa: E731
    clear, close, cw = one("clear"), one("close"), one("cheapwrong")
    now = {s: (s, GM / f"{s}.toml") for s in ("clear", "close", "cheapwrong", "nobody")}
    lines = report(rows, now=now)
    picks = [line for line in lines[lines.index(next(x for x in lines if x.startswith("## Learn"))):] if line[:3] in ("1. ", "2. ", "3. ")]
    changed = report(rows, now=now, shas={"lean": "new"})
    live, gone = {"exam": "close", "item": "a", "dead": False}, {"exam": "clear", "item": "a", "dead": True}
    marked = [x for x in report(rows, now=now, shas={"lean": "new"}, dead={"close": ["a", "b"], "clear": ["a", "b"]})
              if x[:3] in ("1. ", "2. ", "3. ")]
    checks = {
        "a pick on a sheet whose judged questions are all dead says DEAD, in Refresh and in Learn": len(marked) > 1 and all(
            x.split("\n")[1].startswith("   DEAD by itemsGHM: every judged question of this sheet (a, b)") for x in marked)
        and any("leads" in x for x in marked) and any("removes" in x for x in marked),
        "no dead sheet, no DEAD line": not any("DEAD" in x for x in lines + changed + report(rows, now=now, dead={"other": ["q"]})),
        "a sheet is dead only when every judged question is": dead_sheets([gone, dict(gone, item="b"), live, dict(live, item="b", dead=True)])
        == {"clear": ["a", "b"]},
        "clear is settled on lean": clear["state"] == "SETTLED" and clear["lead"] == "lean",
        "close is open": close["state"] == "OPEN",
        "the dear arm is worth least": close["arms"]["dear"]["worth"] <= min(close["arms"][a]["worth"] for a in ("bare", "x", "y")),
        "the first run to buy is on close, not the dear arm": bool(picks) and "on close" in picks[0] and " dear " not in picks[0],
        "a settled sheet buys nothing": not any("on clear" in p for p in picks),
        "cheap and wrong loses": cw["lead"] == "bare" and cw["arms"]["cheap"]["best"] < 0.2,
        "a changed leader is refreshed, even settled": changed[5].startswith("1. lean on clear (m): leads"),
        "a sheet nobody answers is not priced": one("nobody")["state"] == "NOTHING RIGHT" and not any("on nobody" in x for x in lines),
        "a row that names no sheet (a job's, a live run's) is passed over": groups([{"arm": "bare", "t": "9"}, *rows], now=now) == groups(rows, now=now),
        "same rows, same lines": lines == report(rows, now=now),
        "itemsGHM's CAT pick sits beside each Learn pick": (lambda said: bool(said) and all(
            x.split("\n")[1] == f"   beside it: CAT m/{x.split()[1]} {x.split()[3]}" for x in said))(
            [x for x in report(rows, now=now, cat=lambda model, arm, sheet: f"CAT {model}/{arm} {sheet}")
             if x[:3] in ("1. ", "2. ", "3. ") and "removes" in x]),
        "a crashed API call is no verdict": len(_graded_text('{"verdict": "WRONG", "arm": "a", "sheet": "s", "cost_list_usd": 0, "stop": "api_error"}\n'
                                                         '{"verdict": "WRONG", "arm": "a", "sheet": "s", "cost_list_usd": 1, "stop": "completed"}')) == 1,
        "the promised runs come first, each from its own tool": promised(
            "7 promises\nkept, unsaid   21 days  20 rows    budget.fresh   x\nowed           17 days             skills.lang  Not yet measured",
            "6 more: python3 -B workshop/bench/benchGHM.py --exam . --arm keel\nnoise", "keel") == [
            "## Owed first: runs already promised (1 vows owed, 1 crown lines for keel)", "",
            "- skills.lang: promised 17 days ago. Not yet measured",
            "- crown keel: 6 more: python3 -B workshop/bench/benchGHM.py --exam . --arm keel", ""]
            and promised("nothing owed", "", "keel") == [],
        "a void run (its copy held the answers, or it worked in the real repo) is no verdict":
            _graded_text('{"verdict": "RIGHT", "arm": "a", "sheet": "wide-exam.toml b3d04fd9397b", "cost_list_usd": 1}\n'
                         '{"verdict": "RIGHT", "arm": "a", "sheet": "s", "cost_list_usd": 1, "escaped": 2}') == [],
        "an arm run on two repo copies says so": arms_of([dict(r, repo=f"/c{i % 2}") for i, r in enumerate(rows)
                                                          if r["sheet"] == "clear"])["lean"].get("copies") == 2,
    }
    for name, ok in checks.items():
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    args = sys.argv[1:]
    if "--selftest" in args:
        sys.exit(selftest())
    found = graded()
    names, sha = presets_now()
    shas = {a: sha(a) for a in {r["arm"] for r in found} if a in names} if sha else {}
    cat, dead = cat_beside()
    print("\n".join(promised_now() + report(found, next((a for a in args if not a.startswith("--")), ""), "--all" in args,
                                            shas, cat=cat, dead=dead)))
