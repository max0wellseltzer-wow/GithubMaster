"""readme - the README's preset figures against the bench rows (ticket 38).

    python -B <GithubMaster>/workshop/bench/readmeGHM.py                 # one line a claim, the verdict counts first
    python -B <GithubMaster>/workshop/bench/readmeGHM.py --markdown      # the same as a table, for a ticket
    python -B <GithubMaster>/workshop/bench/readmeGHM.py [README] [--usage FILE]
    python -B <GithubMaster>/workshop/bench/readmeGHM.py --selftest

What it does: reads README.md, finds every table whose header has a `Preset` column, and pulls each percent figure in
the row's last cell ("-52% against bare ... (wide task, sonnet, 3 runs each; 2026-11-28)") with what the words around
it name: the preset (the row's, or a `backticked` preset in the figure's own clause), the other arm ("against X"), the
model, the task words, the run count and the date. It finds the rows of usage.txt that fit, groups them into runs
(x22GHM.runs_of: a run is several rows), takes each side's median run cost (x22GHM.run_cost), recomputes the figure and
prints one verdict a claim:
  MATCH    one sheet, model and arm fit and the rows give the README's figure within 2 points;
  DIFFERS  one fits and the rows give another figure (both are printed, with the sheet, runs and medians);
  CANNOT   no rows fit, or several fit (no sheet named, no arm named, no model named, or a task word that names several
           sheet labels): every candidate is listed with the figure it gives. It never picks one.
And for each claim whether its rows meet the repo's receipt rule: 3 or more runs a side and every run of the other arm
dearer than every run of the preset. A sheet TESTS.md voids (receiptsGHM.void_reason) is never a candidate.
How words are read: the other arm comes from the claim's own clause, or from a lead-in clause before it that has no
figure of its own ("against today's lean-long, haiku -52%, sonnet -56%"); a claim's "against X" does not carry to the
next claim. Model, task and date come from the clause, else the nearest clause before it, else the one the whole cell
names. A task word names the sheets whose file stem (less `-exam.toml`) is that word. A date keeps each side to its
rows of that day when the side has any (else all its rows, and the line says so).
When README states a run count and the other arm has more runs than that, the note also gives the figure from the other
arm's runs interleaved with the preset's (started within the span of the preset's runs, widened by their longest gap):
bench arms run in turn, so those are the runs of the same sitting. It is a note; the verdict stays on all the rows.

Why: ticket 30 found README figures that differ from usage.txt, by hand. This does it by rule, so the README cannot
drift from the rows unseen. It never edits README.

Cost every session: none. Reads two files, runs no model, writes nothing.
Quality floor, written before testing: on a built README and usage file the selftest gets one claim of each verdict
(MATCH, DIFFERS, CANNOT for several sheets, CANNOT for no rows) right, reads an unstated arm as ambiguous, never takes
a void sheet, and leaves the README byte for byte as it was.
Measured: the selftest (23 checks, among them runs of several phase rows, the 2-point edge, touching ranges, 2 v 2
runs, a claim left one candidate by elimination, '2/3 right') and one pass over the real README (ticket 38).
Not measured: figures whose source is not usage.txt (the skeleton and bone figures came from
workshop/research/2026-11-25_stack-experiments): they read CANNOT here; ticket 38 checks them by hand, by median.
"""

from __future__ import annotations

import re
import runpy
import statistics
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
README = REPO / "README.md"
TOLERANCE = 2          # points: a figure within this of the README's is a MATCH
MODELS = ("haiku", "sonnet", "opus", "fable")
DEFAULT_ARMS = ("bare", "lean-long")     # the arms README's figures are put against, when a claim names none

PCT = re.compile(r"([+-]\d+(?:\.\d+)?)%")
AGAINST = re.compile(r"against\s+(?:today's\s+|the\s+old\s+)?`?([A-Za-z][\w.-]*)`?")
RUNS = re.compile(r"(\d+)\s+runs?\b|(\d+)/(\d+)\s+right")
DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
TICK = re.compile(r"`([A-Za-z][\w.-]*)`")
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")


def load(name: str):
    """A sibling bench tool as a namespace (receiptsGHM's own loader)."""
    receipts = types.SimpleNamespace(**runpy.run_path(str(HERE / "receiptsGHM.py"), run_name="receiptsGHM"))
    return receipts if name == "receiptsGHM" else receipts.load_sibling(name)


# ---------- the README side ----------

def clauses(text: str) -> list[str]:
    """The cell split at `,` and `;` outside parentheses."""
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += ch == "("
        depth -= ch == ")" and depth > 0
        if ch in ",;" and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [c for c in out if c]


def models_in(text: str) -> list[str]:
    return [m for m in MODELS if re.search(rf"\b{m}\b", text)]


def tasks_in(text: str, stems: set[str]) -> list[str]:
    return sorted({w for w in WORD.findall(text) if w in stems})


def runs_in(text: str) -> int | None:
    m = RUNS.search(text)
    return None if not m else int(m.group(1) or m.group(3))


def one(found: list[str]) -> list[str]:
    """The one value the whole cell names, or none when it names several."""
    return found[:1] if len(set(found)) == 1 else []


def claims(readme_text: str, stems: set[str]) -> list[dict]:
    """Every percent figure in the last cell of a preset table's rows, with what its words name."""
    out, in_table = [], False
    for n, line in enumerate(readme_text.splitlines(), 1):
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if any(c == "Preset" for c in cells):
            in_table, col = True, cells.index("Preset")
            continue
        if not in_table or set(line) <= set("|-: ") or len(cells) <= col:
            continue
        row_preset = cells[col].strip("`")
        cell = cells[-1]
        parts = clauses(cell)
        head = cell.split(":")[0] if ":" in cell else ""
        parent = (WORD.findall(head) or [None])[0]
        for i, part in enumerate(parts):
            for m in PCT.finditer(part):
                own_tick = [t for t in TICK.findall(part) if t != row_preset]
                preset = own_tick[0] if own_tick else row_preset
                arm = AGAINST.search(part)
                arm = arm.group(1) if arm else None
                arm_from = "clause" if arm else None
                if not arm:
                    for before in reversed(parts[:i]):
                        if PCT.search(before):
                            continue
                        hit = AGAINST.search(before)
                        if hit:
                            arm, arm_from = hit.group(1), "lead-in"
                            break

                own_models = models_in(part)

                def pick(find, whole_cell=True):
                    for text in [part] + list(reversed(parts[:i])):
                        if text is not part and own_models and models_in(text) not in ([], own_models):
                            whole_cell = False    # a clause about another model is another measurement: stop there
                            break
                        got = find(text)
                        if got:
                            return got
                    return one(find(cell)) if whole_cell else []
                out.append({
                    "line": n, "row_preset": row_preset, "preset": preset, "figure": float(m.group(1)),
                    "arm": arm, "arm_from": arm_from, "parent": parent if parent != preset else None,
                    "models": pick(models_in), "tasks": pick(lambda t: tasks_in(t, stems)),
                    "date": (pick(lambda t: DATE.findall(t)) or one(DATE.findall(cell)) or [None])[0],
                    "runs": runs_in(part) if runs_in(part) else (runs_in(cell) if preset == row_preset else None),
                    "text": part, "cell": cell})
    return out


# ---------- the rows side ----------

def stem(sheet: str) -> str:
    first = str(sheet).split(" ")[0]
    return re.sub(r"(-exam)?\.toml$", "", first)


def side(x22, rows: list[dict], arm: str, sheet: str, model: str, date: str | None) -> dict | None:
    mine = [r for r in rows if r.get("arm") == arm and r.get("sheet") == sheet and r.get("model") == model
            and r.get("cost_list_usd") is not None]
    if not mine:
        return None
    dated = [r for r in mine if date and str(r.get("t", "")).startswith(date)]
    use, note = (dated, date) if dated else (mine, "all dates" + (f", none on {date}" if date else ""))
    runs = x22.runs_of(use)
    costs = [x22.run_cost(r) for r in runs]
    rights = [x22.run_right(r) for r in runs]
    return {"runs": len(runs), "right": sum(rights), "rights": rights, "costs": costs,
            "median": statistics.median(costs), "dates": note, "starts": [str(r[0].get("t", "")) for r in runs]}


def interleaved(mine: dict, other: dict) -> dict | None:
    """The other arm's runs that start among the preset's own: within the span of the preset's run starts, widened on
    each side by the longest gap between two of them. Bench arms are run in turn, so these are the runs of the same
    sitting. None when the preset has under 2 runs or a time does not parse."""
    from datetime import datetime
    try:
        mine_t = sorted(datetime.fromisoformat(t) for t in mine["starts"])
        other_t = [datetime.fromisoformat(t) for t in other["starts"]]
    except ValueError:
        return None
    if len(mine_t) < 2:
        return None
    pad = max(b - a for a, b in zip(mine_t, mine_t[1:]))
    keep = [i for i, t in enumerate(other_t) if mine_t[0] - pad <= t <= mine_t[-1] + pad]
    if not keep:
        return None
    costs = [other["costs"][i] for i in keep]
    return {"runs": len(keep), "right": sum(other["rights"][i] for i in keep), "costs": costs,
            "median": statistics.median(costs),
            "span": f"{other['starts'][keep[0]][11:16]}-{other['starts'][keep[-1]][11:16]}"}


def check(claim: dict, rows: list[dict], x22, receipts) -> dict:
    """The candidates that fit a claim, each with its figure, and the verdict."""
    preset = claim["preset"]
    arms = [claim["arm"]] if claim["arm"] else [a for a in (*DEFAULT_ARMS, claim["parent"]) if a and a != preset]
    sheets = sorted({r.get("sheet") for r in rows if r.get("sheet")})
    voided = sorted(s for s in sheets if receipts.void_reason(s))
    sheets = [s for s in sheets if not receipts.void_reason(s)]
    if claim["tasks"]:
        sheets = [s for s in sheets if stem(s) in claim["tasks"]]
    models = claim["models"] or list(MODELS)
    cands = []
    for sheet in sheets:
        for model in models:
            mine = side(x22, rows, preset, sheet, model, claim["date"])
            if not mine:
                continue
            for arm in dict.fromkeys(arms):
                other = side(x22, rows, arm, sheet, model, claim["date"])
                if not other:
                    continue
                fig = (mine["median"] / other["median"] - 1) * 100 if other["median"] else float("nan")
                receipt = mine["runs"] >= 3 and other["runs"] >= 3 and max(mine["costs"]) < min(other["costs"])
                cands.append({"sheet": sheet, "model": model, "arm": arm, "figure": fig, "with": mine, "without": other,
                              "receipt": receipt})
    why = []
    if not claim["arm"]:
        why.append("no arm named")
    if not claim["models"]:
        why.append("no model named")
    if not claim["tasks"]:
        why.append("no sheet named")
    if len(cands) == 1:
        c = cands[0]
        verdict = "MATCH" if abs(round(c["figure"]) - claim["figure"]) <= TOLERANCE else "DIFFERS"
        if why:
            verdict, why = "CANNOT", why + ["one candidate fits, but by elimination, not by name"]
        both = re.search(r"runs? each|runs? a side", claim["cell"])
        if claim["runs"] and (claim["runs"] != c["with"]["runs"] or (both and claim["runs"] != c["without"]["runs"])):
            why.append(f"README says {claim['runs']} runs; rows have {c['with']['runs']} v {c['without']['runs']}")
            win = interleaved(c["with"], c["without"]) if c["with"]["runs"] == claim["runs"] else None
            if win and win["runs"] < c["without"]["runs"]:
                fig = (c["with"]["median"] / win["median"] - 1) * 100
                rec = c["with"]["runs"] >= 3 and win["runs"] >= 3 and max(c["with"]["costs"]) < min(win["costs"])
                why.append(f"the {win['runs']} {c['arm']} runs interleaved with the preset's ({win['span']}) give "
                           f"{round(fig):+d}% (right {win['right']}/{win['runs']}, median ${win['median']:.4f}; receipt rule {'met' if rec else 'not met'})")
    elif not cands:
        verdict = "CANNOT"
        why = why + [f"no rows: {preset} and {' or '.join(arms) or '?'} share no sheet and model"
                     + (f" among {', '.join(claim['tasks'])}" if claim["tasks"] else "")]
    else:
        verdict = "CANNOT"
        if claim["tasks"] and len({c['sheet'] for c in cands}) > 1:
            why.append("several sheets fit")
    return {"claim": claim, "verdict": verdict, "why": why, "cands": cands, "voided": voided}


def describe(c: dict) -> str:
    w, o = c["with"], c["without"]
    return (f"{c['sheet']}, {c['model']}, vs {c['arm']}: {round(c['figure']):+d}% "
            f"({w['runs']} v {o['runs']} runs, right {w['right']}/{w['runs']} v {o['right']}/{o['runs']}, "
            f"median ${w['median']:.4f} v ${o['median']:.4f}; {w['dates']} / {o['dates']}; "
            f"receipt rule {'met' if c['receipt'] else 'not met'})")


def receipt_word(res: dict) -> str:
    if len(res["cands"]) == 1:
        return "meets" if res["cands"][0]["receipt"] else "fails"
    if not res["cands"]:
        return "no rows"
    return "met by " + (", ".join(c["sheet"] + "/" + c["arm"] for c in res["cands"] if c["receipt"]) or "none")


def audit(readme: Path, usage: Path) -> list[dict]:
    x22, receipts = load("x22GHM"), load("receiptsGHM")
    rows = x22.usage_file_rows(usage)
    stems = {stem(r.get("sheet")) for r in rows if r.get("sheet")}
    return [check(c, rows, x22, receipts) for c in claims(readme.read_text(encoding="utf-8"), stems)]


def counts(results: list[dict]) -> str:
    n = {v: sum(r["verdict"] == v for r in results) for v in ("MATCH", "DIFFERS", "CANNOT")}
    return f"{len(results)} claims: MATCH {n['MATCH']}, DIFFERS {n['DIFFERS']}, CANNOT {n['CANNOT']}"


def lines(results: list[dict]) -> list[str]:
    out = [counts(results)]
    for r in results:
        c = r["claim"]
        head = (f"{r['verdict']:7} README line {c['line']}: {c['preset']} {c['figure']:+g}% vs {c['arm'] or '(arm not named)'}"
                f" [{', '.join(c['models']) or 'model?'}; {', '.join(c['tasks']) or 'task?'}; runs {c['runs'] or '?'};"
                f" {c['date'] or 'no date'}]  receipt: {receipt_word(r)}")
        out.append(head)
        if r["why"]:
            out.append("        note: " + "; ".join(r["why"]))
        for cand in r["cands"]:
            out.append("        rows: " + describe(cand))
    return out


def markdown(results: list[dict]) -> list[str]:
    out = [counts(results), "", "| line | preset | README says | vs | model; task; runs; date | verdict | rows say (each candidate) | receipt rule |",
           "|---|---|---|---|---|---|---|---|"]
    for r in results:
        c = r["claim"]
        rows_say = "<br>".join(describe(x) for x in r["cands"]) or "-"
        if r["why"]:
            rows_say = "note: " + "; ".join(r["why"]) + ("<br>" + rows_say if r["cands"] else "")
        out.append(f"| {c['line']} | {c['preset']} | {c['figure']:+g}% | {c['arm'] or '(not named)'} | "
                   f"{', '.join(c['models']) or '?'}; {', '.join(c['tasks']) or '?'}; {c['runs'] or '?'}; {c['date'] or '-'} | "
                   f"{r['verdict']} | {rows_say} | {receipt_word(r)} |")
    return out


def selftest() -> int:
    """Can fail. A built README with one claim of each verdict, and usage rows built to give each one."""
    import hashlib
    import json
    failed = []

    def ok(label, cond):
        print(("ok   " if cond else "FAIL ") + label)
        if not cond:
            failed.append(label)

    def runs(arm, sheet, model, costs, day="2026-11-28"):
        return [{"arm": arm, "sheet": sheet, "model": model, "t": f"{day}T1{i}:00:00", "verdict": "RIGHT",
                 "cost_list_usd": c} for i, c in enumerate(costs)]

    readme = ("# x\n\n| Situation | Preset | Why |\n|---|---|---|\n"
              "| a | `p-match` | short: -50% against bare, -20% against lean-long (wide task, sonnet, 3 runs each; 2026-11-28) |\n"
              "| b | `p-two` | -30% against bare on the deep task, 3/3 right; `p-other` measured -10% there |\n"
              "| c | `p-none` | base plus x: against today's lean-long, haiku recall -40% (15 runs), sonnet edit -30% |\n"
              "| d | `p-void` | -10% against bare (void task, sonnet) |\n"
              "| e | `p-phase` | -70% against bare (phase task, sonnet, 3 runs each) |\n"
              "| f | `p-edge` | -28% against bare (edge task, sonnet), -33% against lean-long (edge task, sonnet) |\n"
              "| g | `p-duo` | -50% against bare (duo task, sonnet) |\n"
              "| h | `p-frac` | -50% against bare (frac task, sonnet, 2/3 right) |\n"
              "| i | `p-elim` | -50% against bare on the solo task |\n"
              "| j | `p-kid` | p-base plus x: -20% on the kin task, sonnet |\n"
              "| k | `p-loose` | -40% against bare, sonnet |\n"
              "| l | `p-win` | -50% against bare (win task, sonnet, 3 runs each) |\n")
    rows = (runs("p-match", "wide-exam.toml aaa", "sonnet", [0.50, 0.49, 0.51])
            + runs("bare", "wide-exam.toml aaa", "sonnet", [1.00, 1.10, 0.90, 1.00])          # 4 runs: README says 3
            + runs("bare", "wide-exam.toml aaa", "sonnet", [9.0, 9.0, 9.0], day="2026-11-20")    # another day: ignored
            + runs("lean-long", "wide-exam.toml aaa", "sonnet", [0.80, 0.50, 0.70])            # -29% vs README -20%
            + runs("p-two", "deep-exam.toml d1", "haiku", [0.7, 0.7, 0.7]) + runs("bare", "deep-exam.toml d1", "haiku", [1.0] * 3)
            + runs("p-two", "deep-exam.toml d2", "haiku", [0.5] * 3) + runs("bare", "deep-exam.toml d2", "haiku", [1.0] * 3)
            + runs("p-other", "deep-exam.toml d1", "haiku", [0.9] * 3) + runs("lean-long", "deep-exam.toml d1", "haiku", [0.9] * 3)
            + runs("lean-long", "recall-exam.toml r", "haiku", [0.1] * 3)
            + runs("p-void", "void-exam.toml b3d04fd9397b", "sonnet", [0.9] * 3)
            + runs("bare", "void-exam.toml b3d04fd9397b", "sonnet", [1.0] * 3)
            # a run is several rows: 3 runs of phases 1-3 at $0.10 a phase, so $0.30 a run
            + [{"arm": "p-phase", "sheet": "phase-exam.toml ph", "model": "sonnet", "t": f"2026-11-28T1{i}:00:0{k}",
                "phase": k, "verdict": "RIGHT", "cost_list_usd": 0.10} for i in range(3) for k in (1, 2, 3)]
            + runs("bare", "phase-exam.toml ph", "sonnet", [1.0] * 3)
            + runs("p-edge", "edge-exam.toml e", "sonnet", [0.7] * 3) + runs("bare", "edge-exam.toml e", "sonnet", [1.0] * 3)
            + runs("lean-long", "edge-exam.toml e", "sonnet", [0.7, 1.0, 1.0])     # touches p-edge's $0.70
            + runs("p-duo", "duo-exam.toml u", "sonnet", [0.5] * 2) + runs("bare", "duo-exam.toml u", "sonnet", [1.0] * 2)
            + runs("p-frac", "frac-exam.toml f", "sonnet", [0.5] * 3) + runs("bare", "frac-exam.toml f", "sonnet", [1.0] * 3)
            + runs("p-elim", "solo-exam.toml s", "sonnet", [0.5] * 3) + runs("bare", "solo-exam.toml s", "sonnet", [1.0] * 3)
            + runs("p-kid", "kin-exam.toml k", "sonnet", [0.8] * 3) + runs("p-base", "kin-exam.toml k", "sonnet", [1.0] * 3)
            + [dict(r, cost_list_usd=None) for r in runs("bare", "kin-exam.toml k", "sonnet", [0] * 3)]   # no cost: no side
            + runs("p-loose", "l1-exam.toml a", "sonnet", [0.6] * 3) + runs("bare", "l1-exam.toml a", "sonnet", [1.0] * 3)
            + runs("p-loose", "l2-exam.toml b", "sonnet", [0.6] * 3) + runs("bare", "l2-exam.toml b", "sonnet", [1.0] * 3)
            # p-win at 14:00, 14:30, 15:00; bare in the same sitting at $1.00, and cheap (wrong) bare runs hours away
            + [{"arm": "p-win", "sheet": "win-exam.toml w", "model": "sonnet", "t": t, "verdict": "RIGHT", "cost_list_usd": 0.5}
               for t in ("2026-11-28T14:00:00", "2026-11-28T14:30:00", "2026-11-28T15:00:00")]
            + [{"arm": "bare", "sheet": "win-exam.toml w", "model": "sonnet", "t": t, "verdict": v, "cost_list_usd": c}
               for t, v, c in (("2026-11-28T09:00:00", "WRONG", 0.3), ("2026-11-28T10:00:00", "WRONG", 0.3),
                               ("2026-11-28T13:45:00", "RIGHT", 1.0), ("2026-11-28T14:15:00", "RIGHT", 1.0),
                               ("2026-11-28T14:45:00", "RIGHT", 1.0), ("2026-11-28T18:00:00", "WRONG", 0.3),
                               ("2026-11-28T19:00:00", "WRONG", 0.3))]
            + [{"arm": "bare", "sheet": "win-exam.toml w", "model": "sonnet", "t": "2026-11-28T20:00:00",
                "verdict": "WRONG", "cost_list_usd": 0.3}])
    with tempfile.TemporaryDirectory() as tmp:
        rpath, upath = Path(tmp) / "README.md", Path(tmp) / "usage.txt"
        rpath.write_text(readme, encoding="utf-8")
        upath.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        before = hashlib.sha256(rpath.read_bytes()).hexdigest()
        res = audit(rpath, upath)
        ok("README left byte for byte", hashlib.sha256(rpath.read_bytes()).hexdigest() == before)
    got = {(r["claim"]["preset"], r["claim"]["figure"]): r for r in res}
    ok("sixteen claims found in the preset table", len(res) == 16)
    m = got.get(("p-match", -50.0))
    ok("MATCH: the day's rows give -50% (the other day's bare rows are left out)",
       m and m["verdict"] == "MATCH" and round(m["cands"][0]["figure"]) == -50)
    ok("a MATCH whose every bare run is dearer meets the receipt rule", m and receipt_word(m) == "meets")
    d = got.get(("p-match", -20.0))
    ok("DIFFERS: README -20%, rows -29%; the shared parenthetical gives model, task and runs",
       d and d["verdict"] == "DIFFERS" and round(d["cands"][0]["figure"]) == -29 and d["claim"]["models"] == ["sonnet"]
       and d["claim"]["runs"] == 3)
    ok("ranges that overlap fail the receipt rule", d and receipt_word(d) == "fails")
    two = got.get(("p-two", -30.0))
    ok("CANNOT: two sheet labels of one task fit; both listed with their figures",
       two and two["verdict"] == "CANNOT" and "several sheets fit" in two["why"]
       and sorted(round(c["figure"]) for c in two["cands"]) == [-50, -30])
    other = got.get(("p-other", -10.0))
    ok("a claim with no arm of its own does not take the arm of the claim before it",
       other and other["claim"]["arm"] is None and other["verdict"] == "CANNOT" and "no arm named" in other["why"])
    ok("...but takes the task named before it ('there')", other and other["claim"]["tasks"] == ["deep"])
    none = got.get(("p-none", -40.0))
    ok("CANNOT: no rows for the preset; the arm comes from the lead-in clause",
       none and none["verdict"] == "CANNOT" and none["claim"]["arm"] == "lean-long" and not none["cands"]
       and none["claim"]["runs"] == 15)
    edit = got.get(("p-none", -30.0))
    ok("a clause on another model does not take the task of the clause before it",
       edit and edit["claim"]["tasks"] == [] and edit["claim"]["models"] == ["sonnet"] and edit["claim"]["arm"] == "lean-long")
    ok("a MATCH whose run count differs from README's says so, and one whose count agrees does not",
       m and "README says 3 runs; rows have 3 v 4" in m["why"] and d and not any("README says" in w for w in d["why"]))
    void = got.get(("p-void", -10.0))
    ok("a void sheet is never a candidate", void and not void["cands"] and void["verdict"] == "CANNOT")
    ph = got.get(("p-phase", -70.0))
    ok("a run of three phase rows is one run: 3 v 3 runs, median run $0.30, -70% MATCH",
       ph and ph["verdict"] == "MATCH" and len(ph["cands"]) == 1 and ph["cands"][0]["with"]["runs"] == 3
       and abs(ph["cands"][0]["with"]["median"] - 0.30) < 1e-9 and not any("README says" in w for w in ph["why"]))
    e2 = got.get(("p-edge", -28.0))
    ok("2 points off is a MATCH (rows -30%, README -28%)", e2 and e2["verdict"] == "MATCH")
    e3 = got.get(("p-edge", -33.0))
    ok("3 points off is DIFFERS (rows -30%, README -33%)", e3 and e3["verdict"] == "DIFFERS")
    ok("ranges that exactly touch ($0.70 = $0.70) fail the receipt rule; disjoint 3 v 3 meets it",
       e3 and receipt_word(e3) == "fails" and e2 and receipt_word(e2) == "meets")
    duo = got.get(("p-duo", -50.0))
    ok("2 v 2 runs, every bare run dearer, still fail the receipt rule (3 a side)",
       duo and duo["verdict"] == "MATCH" and receipt_word(duo) == "fails")
    fr = got.get(("p-frac", -50.0))
    ok("'2/3 right' reads as 3 runs", fr and fr["claim"]["runs"] == 3 and not any("README says" in w for w in fr["why"]))
    el = got.get(("p-elim", -50.0))
    ok("one candidate left only by elimination (no model named) is CANNOT, not MATCH",
       el and len(el["cands"]) == 1 and el["verdict"] == "CANNOT" and any("elimination" in w for w in el["why"]))
    kid = got.get(("p-kid", -20.0))
    ok("a claim with no arm is also read against the row's parent preset; a side with no cost is no side",
       kid and [c["arm"] for c in kid["cands"]] == ["p-base"] and round(kid["cands"][0]["figure"]) == -20)
    lo = got.get(("p-loose", -40.0))
    ok("no task named: 'no sheet named', not 'several sheets fit'; both sheets listed",
       lo and lo["verdict"] == "CANNOT" and "no sheet named" in lo["why"] and "several sheets fit" not in lo["why"]
       and len(lo["cands"]) == 2)
    win = got.get(("p-win", -50.0))
    ok("pooled bare rows give +67% (DIFFERS); the 3 bare runs interleaved with the preset's give README's -50%",
       win and win["verdict"] == "DIFFERS" and round(win["cands"][0]["figure"]) == 67
       and any("3 bare runs interleaved" in w and "give -50%" in w and "right 3/3" in w and "receipt rule met" in w
               for w in win["why"]))
    print("readme selftest: " + ("ALL OK" if not failed else f"{len(failed)} FAILED: " + "; ".join(failed)))
    return 0 if not failed else 1


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    usage = HERE / "usage.txt"
    if "--usage" in argv:
        usage = Path(argv[argv.index("--usage") + 1])
    paths = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--usage")]
    readme = Path(paths[0]) if paths else README
    results = audit(readme, usage)
    print("\n".join(markdown(results) if "--markdown" in argv else lines(results)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
