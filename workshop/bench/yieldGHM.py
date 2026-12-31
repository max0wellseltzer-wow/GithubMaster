"""yieldGHM.py: the multiplier. For a kind of task, which preset on which model gets the most RIGHT answers per dollar,
and how many times more than a bare session. Reads usage.txt only. No session, no tokens.

    python -B workshop/bench/yieldGHM.py                      every sheet: the bare baseline, the best pick, the multiplier
    python -B workshop/bench/yieldGHM.py pick "<the task>"    the sheets most like the task, and what to run for it
    python -B workshop/bench/yieldGHM.py workflows            each saved workflow's agents: which locating phases run on
                                                              the session's model; pinned no lower than Sonnet (D199)
    python -B workshop/bench/yieldGHM.py workflows --apply    write those model choices into the scripts, then flowGHM check
    python -B workshop/bench/yieldGHM.py route [WORDS]        per question, the arm and model sure of it at least cost: what
                                                              routing by question would buy over the one best pick
    python -B workshop/bench/yieldGHM.py --selftest

Why. The bench has about 8,700 graded rows (one per question asked), which make about 2,000 whole runs (x22GHM.runs_of
per sheet, model and arm; counted 2026-12-13), and nextGHM ranks arms within one model. Nothing put the two levers
together: which preset AND which model. The spread is wide: on headroom-exam (2026-12-13), bare on sonnet paid about
$2.01 per RIGHT run and the best pick on haiku about $0.15, some 13x (at least 5x). Prices here are dollars per RIGHT
run, not RIGHT rows per dollar; the pick changes as rows land, so run this for the current one. A session that is set
up and routed by what the rows say, not by habit, multiplies what each dollar buys. Each multiplier printed is
measured, never assumed.

How. Each (sheet, model) is judged by nextGHM.judge: an arm's price per RIGHT answer, drawn from its rows (a cheap
WRONG run is a loss, never a saving). Here those prices are put side by side across models. The baseline is `bare` on
the dearest model that has bare rows (opus, then fable, then sonnet, then haiku). A pick must hold quality: its share
of RIGHT may be at most FLOOR below the baseline's, and it needs MIN_RUNS whole runs. The multiplier is the baseline's
price over the pick's; "at least" is the baseline's 5th-percentile price over the pick's 95th, the figure that holds
even if the dice ran against the pick.
"fresh" asks whether the pick was luck. The best of many arms is partly the arm the dice liked, so its own rows flatter
it. Each question's runs are dealt into two halves, the pick is made on one half and priced on the other, SPLITS times;
"fresh" is the median multiplier on the half that did not choose it, "as right" the share of deals in which it still
held quality there. It needs FRESH_RUNS runs a question; "-" means too few to check, not that it holds. On 2026-12-23
headroom-exam's pick read 15.5x on its own rows and 9.8x on fresh ones, and held quality in 47% of deals.

What it cannot do: it knows only tasks someone wrote a sheet for; `pick` matches the task's words to the sheets' own
first comment lines and questions, so a task unlike every sheet gets the nearest sheet and says how near. Models are compared on
the questions each model ran, which can differ. Phases of a workflow are matched to sheets by their words, the same way.
It sees only rows whose sheet label is the sheet's sha as it stands now (nextGHM.sheets_now): when a sheet is edited,
every row it had drops out of the table until it is run again. long-cloud-exam is the plain case: about 4,000 rows,
the most of any sheet, and none at its current sha (30ba7e2a13e8, 2026-12-13), so it has no line here at all. Rows
graded before a key fix also keep their old verdicts (frugal's long-cloud tournament rows still read WRONG) until
they are regraded on the fixed sheet.
"""
from __future__ import annotations

import random
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from armsGHM import cost, whole_sessions  # noqa: E402  a run's whole cost, and what one run is
from nextGHM import GM, arms_of, core, graded, groups, judge, presets_now, qname, sheets_now  # noqa: E402  the one pricing of an arm per RIGHT answer

FLOOR = 0.10                 # a pick's share of RIGHT may fall at most this far below the baseline's
MIN_RUNS = 2                 # whole runs an arm needs on every core question before it may be picked
FRESH_RUNS, SPLITS = 4, 100  # runs a question an arm needs before its runs can be dealt in two halves; how many deals
DEAR = ("opus", "fable", "sonnet", "haiku")      # the baseline is bare on the first of these with rows
WORKFLOWS = GM / ".claude" / "workflows"
# A workflow phase whose title holds one of these only reads and locates: it is matched to the recall sheets. Phases
# that judge (distill, rank, compare, design, judge, disprove) are left out: no recall row says a cheap model judges well.
LOCATE = ("find", "scout", "survey", "probe", "hunt")
WORD = re.compile(r"[a-z]{3,}")
# Words that say nothing about the kind of task, left out of the match.
COMMON = frozenset("the and for with from that this one each its into run any all are was has have not but you your "
                   "then than make made some them they".split())


# ---- the table ---------------------------------------------------------------------------------------------------


def priced(rows: list[dict], want: str = "", now: dict | None = None, every: bool = False) -> dict[str, dict]:
    """sheet -> {(model, arm): its judged numbers plus `share` (RIGHT / graded)}, for sheets as they are on disk
    (`every`: old versions of sheets too)."""
    out: dict[str, dict] = {}
    for sheet, model, rs, _ in groups(rows, want, every, now):
        repos: dict = {}
        for r in rs:
            repos.setdefault(r["arm"], set()).add(r.get("repo"))
        for arm, v in judge(sheet, model, rs, value=False).get("arms", {}).items():
            out.setdefault(sheet, {})[(model, arm)] = {**v, "share": v["right"] / v["graded"] if v["graded"] else 0.0,
                                                      "repos": repos.get(arm, set())}
    return out


def base_of(cells: dict) -> tuple | None:
    """The baseline: bare on the dearest model that has it."""
    for model in DEAR:
        if (model, "bare") in cells:
            return (model, "bare")
    return next((k for k in sorted(cells) if k[1] == "bare"), None)


def best_of(cells: dict, base: tuple | None) -> tuple | None:
    """The cheapest price per RIGHT among arms that hold quality against the baseline and ran enough."""
    floor = cells[base]["share"] - FLOOR if base else 0.0
    ok = [k for k, v in cells.items() if v["runs"] >= MIN_RUNS and v["right"] and v["share"] >= floor]
    return min(ok, key=lambda k: (cells[k]["price"], k)) if ok else None


def verdict(cells: dict) -> dict:
    """One sheet: baseline, pick, multiplier, and the multiplier that holds even against the dice."""
    base = base_of(cells)
    best = best_of(cells, base)
    out = {"base": base, "best": best}
    if base and best and base != best and cells[base].get("repos") and cells[best].get("repos") \
            and not cells[base]["repos"] & cells[best]["repos"]:
        out["apart"] = True     # no repo copy in common: the copy's own effect on cost (up to 2x, 2026-12-13) is in the x
    if base and best and cells[best]["price"] > 0 and cells[best]["high"] > 0:   # a pick that cost 0 (rows without cost) has no multiplier
        b, p = cells[base], cells[best]
        out.update(times=b["price"] / p["price"], at_least=b["low"] / p["high"])
    return out


def run_lists(rows: list[dict]) -> dict[str, dict]:
    """arm -> {question: [(RIGHT?, cost), ...]}, one entry a whole run, each arm's newest pieces_sha only (as arms_of)."""
    by: dict = {}
    for r in whole_sessions(rows):
        by.setdefault(r["arm"], {}).setdefault(r.get("pieces_sha") or "", []).append(r)
    out = {}
    for arm, versions in by.items():
        for r in max(versions.values(), key=lambda rs: max(r.get("t", "") for r in rs)):
            out.setdefault(arm, {}).setdefault(qname(r), []).append((r["verdict"] == "RIGHT", cost(r)))
    return out


def half_cell(runs: dict) -> dict:
    """{question: [(RIGHT?, cost)]} -> the numbers best_of reads: price per RIGHT (rates shrunk as in `rate`) and share."""
    right = {q: sum(ok for ok, _ in v) for q, v in runs.items()}
    paid = sum(sum(c for _, c in v) / len(v) for v in runs.values())
    return {"price": paid / sum(rate((right[q], len(v) - right[q])) for q, v in runs.items()), "right": sum(right.values()),
            "share": sum(right.values()) / sum(map(len, runs.values())), "runs": min(map(len, runs.values()))}


def fresh(cells: dict, splits: int = SPLITS) -> tuple[float, float] | None:
    """(the multiplier on runs that did not choose the pick, the share of deals in which it held quality there), or None
    when fewer than two arms, the baseline among them, have FRESH_RUNS runs on every baseline question.
    cells: (model, arm) -> run_lists' {question: [(RIGHT?, cost)]}."""
    base = base_of(cells)
    if not base:
        return None
    asked = sorted(cells[base])
    full = {k: v for k, v in cells.items() if all(len(v.get(q, [])) >= FRESH_RUNS for q in asked)}
    if base not in full or len(full) < 2:
        return None
    times, held = [], []
    for deal in range(splits):
        rng, seen, new = random.Random(deal), {}, {}
        for k in sorted(full):
            dealt = {q: rng.sample(full[k][q], len(full[k][q])) for q in asked}
            seen[k] = half_cell({q: v[:len(v) // 2] for q, v in dealt.items()})
            new[k] = half_cell({q: v[len(v) // 2:] for q, v in dealt.items()})
        k = best_of(seen, base)
        if k and new[k]["price"] > 0:
            times.append(new[base]["price"] / new[k]["price"])
            held.append(new[k]["share"] >= new[base]["share"] - FLOOR)
    return (statistics.median(times), sum(held) / len(held)) if times else None


def fresh_by_sheet(rows: list[dict], want: str = "", now: dict | None = None, every: bool = False) -> dict[str, tuple | None]:
    cells: dict[str, dict] = {}
    for sheet, model, rs, _ in groups(rows, want, every, now):
        for arm, runs in run_lists(rs).items():
            cells.setdefault(sheet, {})[(model, arm)] = runs
    return {sheet: fresh(c) for sheet, c in cells.items()}


def name(k: tuple | None) -> str:
    return f"{k[1]}@{k[0]}" if k else "-"


def table(rows: list[dict], want: str = "") -> list[str]:
    lines = [f"{'sheet':32} {'baseline':16} {'$/RIGHT':>8}  {'best pick':30} {'$/RIGHT':>8} {'RIGHT':>6}  {'x':>6} {'at least':>8} {'fresh':>6} {'as right':>8}"]
    checked = fresh_by_sheet(rows, want)
    for sheet, cells in sorted(priced(rows, want).items()):
        v = verdict(cells)
        b, p = cells.get(v["base"]), cells.get(v["best"])
        lines.append(f"{sheet.split()[0][:32]:32} {name(v['base']):16} {b['price'] if b else 0:8.3f}  {name(v['best'])[:30]:30} "
                     f"{p['price'] if p else 0:8.3f} {p['share'] if p else 0:6.0%}  "
                     + (f"{v['times']:6.1f} {v['at_least']:8.1f}" if "times" in v else f"{'-':>6} {'-':>8}")
                     + (f" {checked[sheet][0]:6.1f} {checked[sheet][1]:8.0%}" if checked.get(sheet) else f" {'-':>6} {'-':>8}")
                     + ("  ≠copy" if v.get("apart") else ""))
    lines.append(f"x = baseline price over pick price per RIGHT. A pick keeps its RIGHT share within {FLOOR:.0%} of the baseline's"
                 f" and has {MIN_RUNS}+ runs. 'at least' = baseline low over pick high (90% band).")
    lines.append(f"fresh = the x on runs that did not choose the pick, as right = how often it held quality there; - = under"
                 f" {FRESH_RUNS} runs a question, so the x is not checked and may be luck.")
    lines.append("≠copy: pick and baseline never ran on one repo copy, so the x mixes in the copy's own effect"
                 " (one arm cost $0.33-$0.65 across copies, 2026-12-13).")
    return lines


# ---- route: each question to the arm that is sure of it ------------------------------------------------------------
# Taken from GEPA (Agrawal et al. 2025, arXiv 2507.19457): keep every candidate that is best on at least one instance,
# not only the best on average, because the per-instance Pareto front holds what an average hides. Here the instances
# are a sheet's questions and the candidates are (model, arm) cells. `table` asks "which ONE pick"; `route` asks "if a
# session were set up per kind of question, what would that buy", and names the arms that are never best anywhere.
# Honest limits: chosen and scored on the same rows (an upper bound, not a promise); rates are shrunk toward 1/2 by
# one RIGHT and one WRONG (Laplace), so 1 of 1 never reads as sure; a cell needs MIN_RUNS runs on a question to be
# routed to. A run's price is its summed mean cost over the chance that every question in it is RIGHT, the same
# whole-run rule as armsGHM (a cheap WRONG is a loss): sum(cost) / prod(rate). ROUTE_SEARCH caps the exact search.

ROUTE_SEARCH = 200_000


def rate(cell: tuple) -> float:
    """A question's chance of RIGHT for one cell, shrunk: (right + 1) / (runs + 2)."""
    return (cell[0] + 1) / (cell[0] + cell[1] + 2)


def _price(picks: list[tuple[float, float]]) -> float:
    p = 1.0
    for r, _ in picks:
        p *= r
    return sum(c for _, c in picks) / p if p else float("inf")


def route_cells(cells: dict, questions: list[str]) -> dict:
    """cells: (model, arm) -> {question: (right, wrong, [costs])}. The best single cell, the best route, and the
    cells on some question's front. Exact over each question's (rate, cost) Pareto front when small, else greedy."""
    full = {k: v for k, v in cells.items()
            if all(q in v and v[q][0] + v[q][1] >= MIN_RUNS for q in questions)}
    if not full or not questions:
        return {}
    num = {k: {q: (rate(v[q]), sum(v[q][2]) / len(v[q][2]) if v[q][2] else 0.0) for q in questions} for k, v in full.items()}
    single = min(num, key=lambda k: (_price([num[k][q] for q in questions]), k))
    fronts = {}
    for q in questions:
        opts = sorted(num, key=lambda k: (-num[k][q][0], num[k][q][1], k))
        front, cheapest = [], float("inf")
        for k in opts:                                  # highest rate first; keep one only if it is also cheaper
            if num[k][q][1] < cheapest:
                front.append(k)
                cheapest = num[k][q][1]
        fronts[q] = front
    size = 1
    for q in questions:
        size *= len(fronts[q])
    if size <= ROUTE_SEARCH:
        best, best_price = None, float("inf")
        import itertools
        for combo in itertools.product(*(fronts[q] for q in questions)):
            pr = _price([num[k][q] for k, q in zip(combo, questions)])
            if pr < best_price:
                best, best_price = combo, pr
        chosen = dict(zip(questions, best))
    else:
        chosen = {q: min(fronts[q], key=lambda k: (num[k][q][1] / num[k][q][0], k)) for q in questions}
    single_price = _price([num[single][q] for q in questions])
    route_price = _price([num[chosen[q]][q] for q in questions])
    on_front = sorted({k for f in fronts.values() for k in f})
    return {"single": single, "single_price": single_price, "route": chosen, "route_price": route_price,
            "headroom": single_price / route_price if route_price else 1.0, "front": on_front,
            "never": sorted(set(num) - set(on_front)), "cells": len(num)}


def route(rows: list[dict], want: str = "", now: dict | None = None) -> list[str]:
    by_sheet: dict[str, dict] = {}
    copies: dict = {}
    for sheet, model, rs, _ in groups(rows, want, False, now):
        for arm, v in arms_of(rs).items():
            by_sheet.setdefault(sheet, {})[(model, arm)] = v["cells"]
            copies[(sheet, model, arm)] = v.get("copies", 1)
    lines = []

    def mixed(sheet, k):        # a cell whose runs come from 2+ repo copies: the copy moves cost too (2026-12-13)
        n = copies.get((sheet, k[0], k[1]), 1)
        return f" [{n} copies]" if n > 1 else ""
    for sheet, cells in sorted(by_sheet.items()):
        base = base_of({k: None for k in cells})
        questions = sorted(cells[base]) if base else core({f"{m}/{a}": {"cells": c} for (m, a), c in cells.items()})
        r = route_cells(cells, questions)
        if not r:
            lines.append(f"{sheet.split()[0]}: no two cells with {MIN_RUNS}+ runs on every question")
            continue
        used = sorted(set(r["route"].values()))
        if len(questions) == 1:      # one question (a whole session): no route, only the rate-vs-cost Pareto front
            lines.append(f"{sheet.split()[0]}: 1 question, so no route; pick {name(r['single'])} ${r['single_price']:.3f}"
                         f"/RIGHT run; Pareto front (sure vs cheap) {', '.join(name(k) + mixed(sheet, k) for k in r['front'])}"
                         f" ({len(r['front'])} of {r['cells']})")
        else:
            lines.append(f"{sheet.split()[0]}: {len(questions)} questions; one pick {name(r['single'])} "
                         f"${r['single_price']:.3f}/RIGHT run; route ${r['route_price']:.3f} ({r['headroom']:.2f}x) over "
                         f"{len(used)} cell(s); {len(r['front'])} of {r['cells']} cells best somewhere")
        if len(used) > 1:
            for q in questions:
                lines.append(f"    {q[:40]:40} -> {name(r['route'][q])}")
        if r["never"]:
            lines.append(f"    dominated everywhere (another cell as sure and cheaper): {', '.join(name(k) for k in r['never'][:8])}"
                         + (f" (+{len(r['never']) - 8})" if len(r["never"]) > 8 else ""))
    lines.append("In-sample (chosen and scored on the same rows): an upper bound on what routing by question buys. "
                 "Rates shrunk (right+1)/(runs+2); a cell needs %d+ runs per question. [N copies]: its runs pool N repo copies, "
                 "whose own effect on cost is mixed in (pair by copy: retireGHM.py simplify)." % MIN_RUNS)
    return lines or ["no graded rows on a sheet as it is now"]


# ---- pick: a task to a sheet -------------------------------------------------------------------------------------


def about(path: Path) -> set[str]:
    """A sheet's words: its file name, its first comment lines (each sheet says what task it is) and its questions."""
    head, top = [], True
    for line in path.read_text(encoding="utf-8").splitlines():
        top = top and line.startswith("#")
        if top or line.startswith("ask ="):        # the opening comment, then each question's own words
            head.append(line)
    return set(WORD.findall((path.stem.replace("-", " ") + " " + " ".join(head)).lower())) - COMMON


def nearest(task: str, now: dict | None = None) -> list[tuple[float, str]]:
    """(likeness, sheet label) for every sheet on disk, nearest first. Likeness: the share of the task's words the sheet has."""
    want = set(WORD.findall(task.lower())) - COMMON
    if not want:
        return []
    out = [(len(want & about(path)) / len(want), label) for label, path in (sheets_now() if now is None else now).values()]
    return sorted(out, key=lambda x: (-x[0], x[1]))


def by_file(rows: list[dict]) -> dict[str, dict]:
    """sheet file name -> its priced cells: the version on disk now when it has a pick, else the newest older version
    that has one. Routing wants every measured run; a sheet edited since its rows were written still asks that task."""
    out: dict[str, dict] = {}
    now = {label for label, _ in sheets_now().values()}
    for label, cells in sorted(priced(rows, every=True).items(), key=lambda kv: kv[0] in now):
        if verdict(cells).get("best"):
            out[label.split()[0]] = cells
            LABEL[label.split()[0]] = label
    return out


LABEL: dict[str, str] = {}       # sheet file name -> the full label by_file took its cells from


def pick(rows: list[dict], task: str, top: int = 3) -> list[str]:
    files = by_file(rows)
    table_ = {label: files[label.split()[0]] for label, _ in sheets_now().values() if label.split()[0] in files}
    near = [(s, label) for s, label in nearest(task) if label in table_]
    if not near:
        return ["no priced sheet matches: run benchGHM.py --exam on a sheet like the task, with two arms or more"]
    lines = [f"task: {task}"]
    for likeness, label in near[:top]:
        cells = table_[label]
        v = {**verdict(cells), "sheet": LABEL.get(label.split()[0], label)}
        model, arm = v["best"]
        line = f"  {likeness:4.0%} like {label.split()[0]}: {arm} on {model}"
        if "times" in v:
            line += f", {v['times']:.1f}x the RIGHT answers per dollar of {name(v['base'])} (at least {v['at_least']:.1f}x)"
            got = fresh_by_sheet(rows, v["sheet"], every=True).get(v["sheet"])
            line += (f"; {got[0]:.1f}x on runs that did not choose it, as right in {got[1]:.0%} of deals" if got
                     else f"; not checked on fresh runs (under {FRESH_RUNS} a question)")
        lines.append(line)
    model, arm = verdict(table_[near[0][1]])["best"]
    presets = presets_now()[0]
    if arm == "bare":
        step = "  1. no preset: a bare session is the pick"
    elif arm in presets:
        step = f"  1. ghm preset apply {arm} <repo>"
    else:
        step = f"  1. {arm} is a bench arm, not a saved preset: the preset it starts from is the part before ~ or +"
    lines += ["do this:", step, f"  2. claude --model {model}"]
    if near[0][0] < 0.3:
        lines.append(f"  warning: the nearest sheet shares only {near[0][0]:.0%} of the task's words; the pick is a guess from it")
    return lines


# ---- workflows: phases on a model the bench says holds -----------------------------------------------------------


# An agent's options object: { label: ..., phase: "X", ... }; a template's ${...} may sit inside it.
_IN = r"(?:[^{}]|\$\{[^{}]*\})*?"
CALL = re.compile(r"\{\s*label:" + _IN + r"phase:\s*['\"`]([^'\"`]+)['\"`]" + _IN + r"\}", re.S)


def recall_model(rows: list[dict]) -> tuple[str | None, str]:
    """The model to send locating phases to: the cheapest per RIGHT among bare and low-effort arms on recall sheets,
    holding quality against bare on the dearest model. (None, why) when the rows cannot say. One sheet version is judged,
    the one with the most such runs: two versions ask different questions, and until 2026-12-23 their cells were laid
    over each other, so one version's bare could be the baseline for another version's arm."""
    sheets = [{k: v for k, v in c.items() if k[1] == "bare" or "effort" in k[1]} for c in priced(rows, "recall", every=True).values()]
    cells = max(sheets, key=lambda c: (len(c) > 1, sum(v["graded"] for v in c.values())), default={})
    if not cells:
        return None, "no recall rows"
    v = verdict(cells)
    if not v["best"]:
        return None, "no recall arm holds quality"
    return v["best"][0], f"{name(v['best'])} on recall sheets" + (f", {v['times']:.1f}x {name(v['base'])}" if "times" in v else "")


def calls(text: str) -> list[tuple[int, int, str, bool]]:
    """(start, end, phase, has a model) for each agent options object that names a phase."""
    return [(m.start(), m.end(), m.group(1), "model:" in m.group(0)) for m in CALL.finditer(text)]


# Max's ruling D199 (2026-11-02): subagents stay Sonnet or better, "very very rarely haiku"; flowGHM warns on a
# haiku agent. A workflow's agents are subagents, so a cheaper pick is raised to this floor unless Max says otherwise.
SUBAGENT_FLOOR = "sonnet"
RANK = {"haiku": 0, "sonnet": 1, "fable": 2, "opus": 3}


def workflows(rows: list[dict], apply: bool = False, root: Path = WORKFLOWS) -> list[str]:
    best, why = recall_model(rows)
    model = best and max(best, SUBAGENT_FLOOR, key=lambda m: RANK.get(m, 1))
    lines = [f"locating phases -> {model or 'unchanged'} ({why}"
             + (f"; raised to {model}: Max's D199 keeps subagents Sonnet or better" if model != best else "")
             + "); other phases stay on the session's model (no row says a cheaper one reasons as well)",
             f"  pays only when the session runs above {model}; on a {model} session it changes nothing"]
    for path in sorted(root.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        found = calls(text)
        move = [c for c in found if not c[3] and any(w in c[2].lower() for w in LOCATE)]
        lines.append(f"  {path.stem:14} {len(found):2} agent calls, {sum(c[3] for c in found)} set a model; "
                     f"{len(move)} locating to move: {', '.join(sorted({c[2] for c in move})) or '-'}")
        if apply and model and move:
            for start, end, _, _ in sorted(move, reverse=True):
                obj = text[start:end]
                text = text[:start] + obj[:-1].rstrip() + f", model: '{model}' }}" + text[end:]
            path.write_text(text, encoding="utf-8")
            ok = subprocess.run([sys.executable, "-B", str(GM / "workshop/build/flowGHM.py"), "check", path.stem],
                                capture_output=True, text=True, cwd=GM)
            warns = [w.strip() for w in ok.stdout.splitlines() if w.startswith("WARN")]
            lines.append(f"    written; flowGHM check: {'FLOW OK' if ok.returncode == 0 else 'FAILED: ' + ok.stdout[-300:]}")
            lines += [f"    {w}" for w in warns]
    if not apply:
        lines.append("nothing written: add --apply to write them (each script is then checked by flowGHM)")
    return lines


# ---- selftest ----------------------------------------------------------------------------------------------------


def selftest() -> int:
    def cell(price, low, high, right, graded_, runs=3):
        return {"price": price, "low": low, "high": high, "right": right, "graded": graded_, "runs": runs,
                "share": right / graded_}
    cells = {("sonnet", "bare"): cell(1.0, 0.8, 1.2, 9, 10), ("haiku", "x"): cell(0.1, 0.08, 0.12, 9, 10),
             ("haiku", "cheapwrong"): cell(0.01, 0.01, 0.01, 2, 10), ("haiku", "once"): cell(0.05, 0.05, 0.05, 9, 10, runs=1)}
    v = verdict(cells)
    checks = [
        ("baseline is bare on the dearest model", v["base"] == ("sonnet", "bare")),
        ("a cheap arm that is often WRONG is never picked", v["best"] == ("haiku", "x")),
        ("an arm with too few runs is never picked", v["best"] != ("haiku", "once")),
        ("multiplier is baseline over pick", abs(v["times"] - 10.0) < 1e-9),
        ("at least uses the band against the pick", abs(v["at_least"] - 0.8 / 0.12) < 1e-9),
        ("a pick that cost 0 does not crash", "times" not in verdict({("s", "bare"): dict(cells[("haiku", "x")]), ("s", "z"): dict(cells[("haiku", "x")], price=0.0, high=0.0)})),
        ("no bare, no multiplier", "times" not in verdict({("haiku", "x"): cells[("haiku", "x")]})),
    ]
    dice = random.Random(1)
    runs = lambda p, usd, n=12: {"q": [(dice.random() < p, usd * dice.uniform(0.6, 1.4)) for _ in range(n)]}     # noqa: E731
    bare, own, new = ("haiku", "bare"), [], []
    for _ in range(40):                              # 40 worlds in which every arm is bare under another name: the true x is 1
        same = {bare: runs(1, 1.0), **{("haiku", f"twin{i}"): runs(1, 1.0) for i in range(20)}}
        flat = {k: half_cell(v) for k, v in same.items()}
        own.append(flat[bare]["price"] / flat[best_of(flat, bare)]["price"])
        new.append(fresh(same, 10)[0])
    real = fresh({bare: runs(1, 1.0), ("haiku", "x"): runs(1, 0.2)})
    checks += [("20 copies of bare: the best looks better on its own rows, not on fresh ones", statistics.mean(own) > 1.1 and abs(statistics.mean(new) - 1) < 0.05),
               ("a true 5x saving is still there on fresh runs", 4 < real[0] < 6 and real[1] == 1.0),
               ("under FRESH_RUNS runs nothing is claimed", fresh({k: runs(1, 1.0, FRESH_RUNS - 1) for k in list(same)[:2]}) is None)]
    js = ("agent(`a`, { label: 'x', phase: \"Scout\", schema: S, effort: 'low' })\nagent(`b`, { label: 'y', phase: 'Write', model: 'opus' })\n"
          "agent(`c`, { label: `hunt:${round}`, phase: \"Find\", schema: L })")
    found = calls(js)
    checks += [("workflow calls are read with their phase, ${...} labels too", [c[2] for c in found] == ["Scout", "Write", "Find"]),
               ("a call that sets a model is seen", [c[3] for c in found] == [False, True, False])]
    tmp = Path(__import__("tempfile").mkdtemp())
    (tmp / "w.js").write_text(js, encoding="utf-8")
    saved = recall_model
    globals()["recall_model"] = lambda rows: ("haiku", "test")
    try:
        workflows([], apply=False, root=tmp)
        untouched = (tmp / "w.js").read_text(encoding="utf-8") == js
    finally:
        globals()["recall_model"] = saved
    checks.append(("without --apply nothing is written", untouched))
    globals()["recall_model"] = lambda rows: ("haiku", "test")
    try:
        said = workflows([], apply=False, root=tmp)[0]
    finally:
        globals()["recall_model"] = saved
    checks.append(("a haiku pick is raised to the D199 floor for subagents", f"-> {SUBAGENT_FLOOR} (" in said and "D199" in said))
    sheet = tmp / "recall-exam.toml"
    sheet.write_text("# recall across the repo: where-is questions\n[[q]]\n", encoding="utf-8")
    other = tmp / "wide-exam.toml"
    other.write_text("# four changes in four big files\n[[q]]\n", encoding="utf-8")
    near = nearest("where is the recall function", {"a": ("A", sheet), "b": ("B", other)})
    checks.append(("a task is matched to the sheet that says it", near[0][1] == "A"))
    apart = {k: dict(v, repos={"/c1"}) for k, v in cells.items()}
    apart[("haiku", "x")]["repos"] = {"/c2"}
    checks += [("a pick that shares no repo copy with the baseline is marked", verdict(apart).get("apart") is True),
               ("a pick on the baseline's copy is not marked", not verdict({k: dict(v, repos={"/c1"}) for k, v in cells.items()}).get("apart"))]
    # route: two arms each best on one question; the route mixes them and beats both
    mixed = {("haiku", "a"): {"q1": (5, 0, [0.1] * 5), "q2": (1, 4, [0.1] * 5)},
             ("haiku", "b"): {"q1": (1, 4, [0.1] * 5), "q2": (5, 0, [0.1] * 5)},
             ("haiku", "thin"): {"q1": (1, 0, [0.001]), "q2": (1, 0, [0.001])}}
    r = route_cells(mixed, ["q1", "q2"])
    checks += [("route takes each question from the arm that is sure of it", r["route"] == {"q1": ("haiku", "a"), "q2": ("haiku", "b")}),
               ("route is cheaper per RIGHT run than the best single arm", r["route_price"] < r["single_price"]),
               ("an arm with fewer than MIN_RUNS runs on a question is not routed to", ("haiku", "thin") not in r["route"].values()),
               ("rates are shrunk: 5 of 5 RIGHT reads below 100%", abs(rate((5, 0, [])) - 6 / 7) < 1e-9),
               ("one arm best everywhere: route equals it, headroom 1.0",
                abs(route_cells({k: mixed[k] for k in [("haiku", "a")]}, ["q1"])["headroom"] - 1.0) < 1e-9)]
    bad = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("ok    " if ok else "FAIL  ") + label)
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    rows = graded()
    if argv[:1] == ["pick"] and len(argv) > 1:
        print("\n".join(pick(rows, " ".join(argv[1:]))))
    elif argv[:1] == ["route"]:
        print("\n".join(route(rows, " ".join(argv[1:]))))
    elif argv[:1] == ["workflows"]:
        print("\n".join(workflows(rows, apply="--apply" in argv)))
    else:
        print("\n".join(table(rows, argv[0] if argv else "")))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
