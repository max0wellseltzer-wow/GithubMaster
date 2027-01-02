"""receipts - each piece's standing, derived from usage.txt alone (ticket 25, item 4).

    python -B <GithubMaster>/workshop/bench/receiptsGHM.py            # the table: every installable piece, one line each
    python -B <GithubMaster>/workshop/bench/receiptsGHM.py --disagree  # only the places the hand-kept list differs
    python -B <GithubMaster>/workshop/bench/receiptsGHM.py --shelf     # tested pieces that no stack uses (`ghm shelf`)
    python -B <GithubMaster>/workshop/bench/receiptsGHM.py --selftest

Standing, in four words:
  RECEIPT   an isolated leave-one-out comparison (`<preset>~<piece>` against `<preset>`) says the piece saves, by
            benchGHM's own rule (rent), and no isolated one says it costs;
  COSTS     the same comparison says it costs, and none says it saves;
  no receipt yet   it was run (alone in a leave-one-out arm, or inside a preset's rows) and no isolated comparison
            has decided it: too few runs, both sides in one band, or the two verdicts disagree (MIXED is shown);
  never run  no row of usage.txt names it, alone or inside a preset with rows.

Why: PIECES.md has no column for this. Ticket 23 keeps the same list by hand. This derives it, so the list cannot
drift from the rows. The integrator adds the column to the map generator by importing `standing()` (see the ticket).

What it reads: usage.txt (through benchGHM.rent for the comparisons, and benchGHM.pieces for the universe); the
presets' piece lists (to say which presets with rows a piece rides in). It writes nothing.
Group rows (`<preset>~a~b`, two or more pieces removed at once) are shown as "in a group" and never decide a piece:
they do not isolate it.
HAND is the list ticket 23 keeps by hand, with its line in that ticket, so disagreements can be named.

Cost every session: none. Reads two files and runs no model.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import runpy
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
USAGE = HERE / "usage.txt"

# what ticket 23 (every-saver-saved) and TESTS.md say by hand, short piece name -> (hand standing, where it is written).
# Eight of them follow the rows since 2027-01-01 (Max: "Follow the tests")
HAND = {
    "cache.keep": ("no receipt yet", "23 section 2: lead, alone 1 or 2 runs a question (race-short as a whole has its receipt)"),
    "tools.lean": ("no receipt yet", "23 section 2: lead, tool cut"),
    "subagents.lean": ("no receipt yet", "23 section 2: lead, lean helpers, 5 v 5 haiku"),
    "fractal.base": ("no receipt yet", "23 section 2: lead, cards before files (with fractal.rules)"),
    "fractal.rules": ("no receipt yet", "23 section 2: lead, cards before files (with fractal.base)"),
    "skills.lang": ("no receipt yet", "23 section 2: lead, the one needed skill installed"),
    "recall.focus": ("never run", "23 section 2: lead, focus.py, quality floor NOT met on brain handoffs; no row of usage.txt"),
    "compact.window": ("no receipt yet", "23 section 2: lead, n=1"),
    "budget.fresh": ("no receipt yet", "23 section 2: lead (ski rule)"),
    "compact.seal": ("no receipt yet", "23 section 2: lead"),
    "index.defs": ("RECEIPT", "23 section 1: definitions map, x-defs-where"),
    "graphify.base": ("no receipt yet", "23 section 2: lead (graph lookups)"),
    "trim.diff": ("no receipt yet", "23 section 2: lead, no billed row"),
    "trim.shell": ("no receipt yet", "23 section 2: lead, no billed row"),
    "trim.quiet": ("no receipt yet", "23 section 2: lead, no billed row"),
    "tools.unused": ("no receipt yet", "23 section 2: lead, one start"),
    "lift.changed": ("no receipt yet", "23 section 2: lead"),
}


def load_sibling(name: str):
    """A sibling bench tool, run from its file (its main() runs only under __main__): a namespace of its functions."""
    return types.SimpleNamespace(**runpy.run_path(str(HERE / f"{name}.py"), run_name=name))


def load_bench():
    return load_sibling("benchGHM")


def parse_rent(lines: list[str]) -> list[dict]:
    """benchGHM.rent's table, one dict a row. Whole-preset rows have piece "(whole preset, against bare)"."""
    out = []
    for line in lines:
        if not line.startswith("| ") or line.startswith("| piece") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if len(cells) != 11:
            continue
        piece, preset, question, runs, cost, with_r, without_r, cache, turns, right, verdict = cells
        whole = piece.startswith("(whole preset")
        names = [] if whole else [p.strip() for p in piece.split(" + ")]
        out.append({"pieces": names, "group": len(names) > 1, "whole": whole,
                    "preset": preset.split(" ")[0], "question": question, "runs": runs, "right": right,
                    "verdict": verdict.split(" (STALE")[0].strip(), "stale": "STALE" in verdict,
                    "cost": cost, "text": line})
    return out


def standing(bench, rows: list[dict] | None = None, universe: list[str] | None = None) -> dict:
    """{short piece name: {standing, rests_on, group_rows, rides_in, named}} for every installable piece (or `universe`)."""
    rows = rows if rows is not None else load_sibling("x22GHM").usage_file_rows()
    parsed = parse_rent(bench.rent(rows))
    universe = universe if universe is not None else [bench.short(p) for p in bench.pieces()]
    named = {}
    for row in rows:
        for term in str(row.get("arm") or "").split("~")[1:]:
            named.setdefault(term.split("@")[0], set()).add(row["arm"])
    whole_arms = {row.get("arm") for row in rows if row.get("arm") and "~" not in str(row.get("arm")) and row.get("arm") != "bare"}
    presets = {}
    for path in (REPO / "loadout" / "presets").rglob("*.json"):
        try:
            preset = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        presets[preset.get("name", path.stem)] = {str(p).split()[0] for p in preset.get("pieces") or []}
    result = {}
    for piece in universe:
        alone = [r for r in parsed if not r["group"] and not r["whole"] and r["pieces"] == [piece]]
        group = [r for r in parsed if r["group"] and piece in r["pieces"]]
        verdicts = {r["verdict"] for r in alone if not r["stale"]}   # a STALE row (two sides not one round) decides nothing
        if "RECEIPT" in verdicts and "COSTS" in verdicts:
            word, why = "no receipt yet", "MIXED: RECEIPT and COSTS on different questions"
        elif "RECEIPT" in verdicts:
            word, why = "RECEIPT", ""
        elif "COSTS" in verdicts:
            word, why = "COSTS", ""
        elif piece in named or any(p in whole_arms for p in presets if piece in presets[p]):
            word, why = "no receipt yet", "not decided alone" if alone or group else "only inside preset rows"
        else:
            word, why = "never run", ""
        result[piece] = {
            "standing": word,
            "why": why,
            "rests_on": [f"{r['preset']} {r['question']}: runs {r['runs']} {r['verdict']}{' (STALE)' if r['stale'] else ''}" for r in alone],
            "group_rows": len(group),
            "rides_in": sorted(p for p in whole_arms if piece in presets.get(p, set())),
            "named": sorted(named.get(piece, set())),
        }
    return result


VOID = {   # sheet labels TESTS.md voids: their rows cannot grade right or wrong, so they cannot decide anything
    "b3d04fd9397b": "[void]: the copy held the hidden test (TESTS.md L1, 2026-11-24)",
    "a0e042b033ff": "[void]: the copy held the hidden test (TESTS.md L1, 2026-11-24)",
    "fd814c2aa64f": "[void-2]: a copy with no tracked files; 0 of 30 right (TESTS.md L1, 2026-11-27)",
}


def void_reason(sheet: str) -> str:
    for label, why in VOID.items():
        if label in str(sheet):
            return why
    return ""


VOID_SPANS = {   # (sheet label, first t, last t): rows of that sheet in that window graded a spoiled copy
    ("d0d6ea331103", "2026-12-18T09:50:00", "2026-12-18T10:26:00"):
        "[void-3]: doctorGHM's whole path walked exam sessions into the real GHM, and later copies held their answers (2026-12-18)",
}


VOID_QUESTIONS = {   # (sheet label, question): its key refuses a right answer, so its rows decide nothing for any arm, RIGHT ones too
    ("caf8bb7bf7b4", "where-rule-names"):
        "[void-4]: keel installs its own copy of that file (.claude/moments/rule_guard.py), and the key takes the original only (2027-01-01)",
}


def void_row(row: dict) -> str:
    """Why one usage.txt row cannot decide anything, or "": its sheet or its question is void, it lies in a void window, or the session
    worked in the real checkout instead of its copy (`escaped`, benchGHM.escaped)."""
    sheet, t = str(row.get("sheet") or ""), str(row.get("t") or "")
    if row.get("escaped"):
        return f"[escaped]: {row['escaped']} tool calls named the real checkout"
    for (label, first, last), why in VOID_SPANS.items():
        if label in sheet and first <= t <= last:
            return why
    for (label, question), why in VOID_QUESTIONS.items():
        if label in sheet and row.get("q") == question:
            return why
    return void_reason(sheet)


def preset_standing(bench, rows: list[dict]) -> dict:
    """{preset name: {standing, rests_on}}: RECEIPT, COSTS or no receipt yet from rent's whole-preset rows (against
    bare); a preset with rows but no whole-preset comparison is no receipt yet; a preset no row names is never run."""
    out = {}
    for row in parse_rent(bench.rent(rows)):
        if not row["whole"]:
            continue
        entry = out.setdefault(row["preset"], {"verdicts": set(), "rests_on": []})
        entry["verdicts"].add(row["verdict"])
        entry["rests_on"].append(f"{row['question']}: runs {row['runs']} {row['verdict']}")
    ran = {str(r.get("arm")).split("~")[0] for r in rows if r.get("arm") not in (None, "", "bare")}
    for name in {r.get("arm") for r in rows} - {None, "", "bare"}:
        if "~" not in str(name):
            out.setdefault(name, {"verdicts": set(), "rests_on": []})
    for name, entry in out.items():
        v = entry["verdicts"]
        entry["standing"] = ("no receipt yet" if {"RECEIPT", "COSTS"} <= v else "RECEIPT" if "RECEIPT" in v
                             else "COSTS" if "COSTS" in v else "no receipt yet" if name in ran else "never run")
    return out


def use_presets() -> dict:
    """{name: set of short piece names} for every preset in loadout/presets/use/, and the default every session gets,
    which may stand elsewhere (keel is in experiments/: until 2026-12-24 its pieces read `in no preset in use`)."""
    out, home = {}, REPO / "loadout" / "presets"
    said = re.search(r'^DEFAULT = "([\w.+-]+)"', (home / "everywhereGHM.py").read_text(encoding="utf-8"), re.M) if (home / "everywhereGHM.py").is_file() else None
    default = [p for p in home.rglob(f"{said[1]}.json") if "archive" not in p.parts][:1] if said else []
    for path in sorted({*(home / "use").glob("*.json"), *default}):
        preset = json.loads(path.read_text(encoding="utf-8"))
        out[preset.get("name", path.stem)] = {str(p).split()[0] for p in preset.get("pieces") or []}
    return out


def bare_deciders(rows: list[dict]) -> dict:
    """{(sheet, model): {runs, right, median, void}} for every sheet and model with bare rows. A run is a session
    through the sheet's phases (x22GHM.runs_of), its cost the sum of its phases; the median is the rough price of
    one run there. A sheet TESTS.md voids is kept, marked, and never chosen."""
    import statistics
    x22 = load_sibling("x22GHM")
    groups = {}
    for row in rows:
        if row.get("arm") == "bare" and row.get("cost_list_usd") is not None:
            groups.setdefault((row.get("sheet"), row.get("model")), []).append(row)
    out = {}
    for key, v in groups.items():
        sessions = x22.runs_of(v)
        out[key] = {"runs": len(sessions), "right": sum(x22.run_right(x) for x in sessions),
                    "median": statistics.median(x22.run_cost(x) for x in sessions), "void": void_reason(key[0])}
    return out


def proof_queue(bench, rows: list[dict], result: dict, presets_in_use: dict | None = None) -> list[dict]:
    """The proof queue: every preset in use/ and every piece in them whose standing is not RECEIPT (COSTS is left out:
    it is not a proof to run). Each line names its decider: the cheapest headroom sheet and model (bare right some of
    the time, not every time, so a lost answer would show; not void; at least three bare sessions; a run is a session
    through the phases, x22GHM.runs_of). Five runs a side. Per preset: the preset side and the bare side, counting only
    the sessions not already in usage.txt on that sheet. Per piece: its `<preset>~<piece>` side, five sessions less
    what is already there. Cost = sessions to run x the median bare session on that sheet (an upper bound)."""
    x22 = load_sibling("x22GHM")
    presets_in_use = presets_in_use if presets_in_use is not None else use_presets()
    presets = preset_standing(bench, rows)
    deciders = bare_deciders(rows)
    usable = {k: v for k, v in deciders.items() if not v["void"] and v["runs"] >= 3}
    headroom = {k: v for k, v in usable.items() if 0 < v["right"] < v["runs"]}
    have = {}
    for row_group in _groups(rows, "arm").items():
        arm, members = row_group
        for key, v in _groups(members, "sheet_model").items():
            have[(arm, key)] = len(x22.runs_of(v))
    out = []
    chosen = {}
    for name in sorted(presets_in_use):
        pool = [k for k in headroom if have.get((name, k), 0) >= 3] or list(headroom)
        if not pool:
            continue
        sheet = min(pool, key=lambda k: headroom[k]["median"])
        chosen[name] = sheet
    for name in sorted(presets_in_use):
        if name not in chosen:
            continue
        key = chosen[name]
        info = headroom[key]
        if presets.get(name, {}).get("standing") in ("RECEIPT", "COSTS"):
            continue
        preset_side = max(0, 5 - have.get((name, key), 0))
        bare_side = max(0, 5 - info["runs"])
        sessions = preset_side + bare_side
        out.append({"kind": "preset", "item": name, "standing": presets.get(name, {}).get("standing", "never run"),
                    "sheet": key[0], "model": key[1], "bare": f"{info['right']}/{info['runs']} sessions",
                    "sessions": sessions, "cost": sessions * info["median"],
                    "note": f"preset side {preset_side}, bare side {bare_side}; shared by its pieces"})
    seen = set()
    for name in sorted(presets_in_use):
        if name not in chosen:
            continue
        key = chosen[name]
        info = headroom[key]
        for piece in sorted(presets_in_use[name]):
            if piece in seen or piece not in result or result[piece]["standing"] in ("RECEIPT", "COSTS"):
                continue
            seen.add(piece)
            removal = max(0, 5 - have.get((f"{name}~{piece}", key), 0))
            out.append({"kind": "piece", "item": piece, "standing": result[piece]["standing"], "sheet": key[0],
                        "model": key[1], "bare": f"{info['right']}/{info['runs']} sessions", "sessions": removal,
                        "cost": removal * info["median"], "note": f"{name}~{piece}: {removal} sessions to run"})
    out.sort(key=lambda row: (row["cost"], row["kind"], row["item"]))
    return out


def stack_names() -> set[str]:
    """Every short piece name a stack file names (the last path part of a line's first word)."""
    out = set()
    for path in sorted((REPO / "loadout" / "stacks").glob("*.txt")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            word = line.split("#")[0].split()
            out.update([word[0].split("/")[-1]] if word else [])
    return out


def shelf(result: dict, stacked: set[str], in_use: dict) -> list[str]:
    """The pieces a run has tested and no stack names, best standing first, with the presets in use that hold each.
    Tested is any standing but `never run`; only RECEIPT means the bench showed that the piece itself pays."""
    order = ["RECEIPT", "no receipt yet", "COSTS"]
    found = sorted((order.index(s["standing"]), p) for p, s in result.items() if s["standing"] in order and p not in stacked)
    held = {p: sorted(n for n, pieces in in_use.items() if p in pieces) for _, p in found}
    out = [f"{len(found)} tested pieces are in no stack; {sum(not v for v in held.values())} of them are in no preset in use either."]
    for rank, title in enumerate(("RECEIPT: the bench showed it pays", "no receipt yet: it ran, and nothing is decided",
                                  "COSTS: the bench showed it costs; leave it on the shelf")):
        mine = [p for r, p in found if r == rank]
        if mine:
            out += ["", f"{title} ({len(mine)})"]
            out += [f"  {p}" + (f"  in presets: {', '.join(held[p][:4])}{f' +{len(held[p]) - 4}' if len(held[p]) > 4 else ''}" if held[p] else "  in no preset in use")
                    for p in mine]
    return out


def _groups(rows: list[dict], by: str) -> dict:
    """Rows grouped: by arm name (returns {arm: rows}), or by (sheet, model) (returns {key: rows})."""
    groups = {}
    for row in rows:
        key = row.get("arm") if by == "arm" else (row.get("sheet"), row.get("model"))
        if key in (None, "") or (by == "arm" and key == "bare"):
            continue
        groups.setdefault(key, []).append(row)
    return groups

def hand_disagreements(result: dict) -> list[str]:
    out = []
    for piece, (hand, where) in HAND.items():
        got = result.get(piece, {}).get("standing", "not a piece")
        if got != hand:
            out.append(f"{piece}: by hand `{hand}` ({where}); by code `{got}`")
    return out


def table(result: dict) -> list[str]:
    lines = ["| piece | standing | why | rests on (isolated rows) | in a group | rides in (presets with rows) |",
             "|---|---|---|---|---|---|"]
    for piece, s in sorted(result.items(), key=lambda kv: (["RECEIPT", "COSTS", "no receipt yet", "never run"].index(kv[1]["standing"]), kv[0])):
        rests = "; ".join(s["rests_on"]) or "-"
        riders = ", ".join(s["rides_in"]) or "-"
        lines.append(f"| {piece} | {s['standing']} | {s['why'] or '-'} | {rests} | {s['group_rows']} | {riders} |")
    return lines


def main(argv: list[str]) -> int:
    if "--help" in argv or "-h" in argv:        # `ghm shelf --help` printed the shelf until 2026-12-31
        print(__doc__)
        return 0
    bench = load_bench()
    if "--selftest" in argv:
        return selftest(bench)
    result = standing(bench)
    if "--shelf" in argv:
        print("\n".join(shelf(result, stack_names(), use_presets())))
        return 0
    if "--disagree" in argv:
        print("\n".join(hand_disagreements(result)) or "no disagreements")
        return 0
    if "--queue" in argv:
        queue = proof_queue(bench, load_sibling("x22GHM").usage_file_rows(), result)
        print("| order | item | kind | standing now | sheet | model | bare right (sessions) | median bare session $ | sessions to run | rough $ | note |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for n, row in enumerate(queue, 1):
            print(f"| {n} | {row['item']} | {row['kind']} | {row['standing']} | {row['sheet']} | {row['model']} | {row['bare']} | "
                  f"{row['cost'] / row['sessions']:.4f} | {row['sessions']} | {row['cost']:.2f} | {row['note']} |" if row["sessions"]
                  else f"| {n} | {row['item']} | {row['kind']} | {row['standing']} | {row['sheet']} | {row['model']} | {row['bare']} | - | 0 | 0.00 | {row['note']} |")
        print(f"\ntotal: {len(queue)} lines, {sum(r['sessions'] for r in queue)} sessions, ${sum(r['cost'] for r in queue):.2f} "
              "(upper bound: the median bare session on each sheet)")
        return 0
    counts = {}
    for s_ in result.values():
        counts[s_["standing"]] = counts.get(s_["standing"], 0) + 1
    print("counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print()
    print("\n".join(table(result)))
    print()
    print("disagreements with the hand list:")
    print("\n".join("  " + d for d in hand_disagreements(result)) or "  none")
    return 0

def selftest(bench) -> int:
    """Can fail. Synthetic rows: a receipt, a cost, a mixed pair, a never-run piece, and a piece only in a group."""
    failed = []

    def check(label, ok):
        print(("ok   " if ok else "FAIL ") + label)
        if not ok:
            failed.append(label)

    def arm(name, q, verdict_side, cost, n=3, sheet="s1"):
        return [{"arm": name, "sheet": sheet, "q": q, "phase": None, "model": "haiku", "t": f"2026-11-2{i}T10:00:00",
                 "verdict": "RIGHT", "cost_list_usd": cost, "cache_read": 1, "cache_write": 1, "turns": 3,
                 "repo": "/x", "implements": True, "pieces_sha": "aa", "tools": {}, "in": 1, "out": 1}
                for i in range(n)]

    rows = []
    rows += arm("lean-x", "q1", 0, 0.10) + arm("lean-x~keep.one", "q1", 0, 0.20)   # keep.one: removing it costs more -> RECEIPT
    rows += arm("lean-x", "q2", 0, 0.10) + arm("lean-x~keep.two", "q2", 0, 0.05)   # keep.two: removing it costs less -> COSTS
    rows += arm("lean-x~mixed.one", "q3", 0, 0.05) + arm("lean-x", "q3", 0, 0.10)  # with lean-x, cheaper: mixed with q4
    rows += arm("lean-x~mixed.one", "q4", 0, 0.10) + arm("lean-x", "q4", 0, 0.05)
    rows += arm("lean-x~group.a~group.b", "q5", 0, 0.30) + arm("lean-x", "q5", 0, 0.10)
    result = standing(bench, rows, ["keep.one", "keep.two", "mixed.one", "group.a", "group.b", "tools.lean"])
    check("a piece whose removal costs more is RECEIPT", result["keep.one"]["standing"] == "RECEIPT")
    check("a piece whose removal saves is COSTS", result["keep.two"]["standing"] == "COSTS")
    win = [dict(r, repo="C:\\x") for r in arm("lean-x~stale.one", "q6", 0, 0.05)]   # other machine than lean-x: STALE
    check("a STALE COSTS decides nothing", standing(bench, win + arm("lean-x", "q6", 0, 0.10), ["stale.one"])["stale.one"]["standing"] == "no receipt yet")
    check("receipt and cost on different questions read as no receipt yet", result["mixed.one"]["standing"] == "no receipt yet"
          and "MIXED" in result["mixed.one"]["why"])
    check("a piece only inside a group is not isolated: no receipt yet, counted under the group",
          result["group.a"]["standing"] == "no receipt yet" and result["group.a"]["group_rows"] == 1)
    check("an installable piece no row names is never run", result["tools.lean"]["standing"] == "never run"
          and result["tools.lean"]["named"] == [])
    check("a sheet TESTS.md voids is void; an ordinary one is not",
          bool(void_reason("wide-exam.toml b3d04fd9397b")) and not void_reason("wide-exam.toml c8fc1f123a30"))
    check("a question whose key refuses a right answer is void for every arm, the sheet's others are not",
          all(void_row({"sheet": "r.toml caf8bb7bf7b4", "q": "where-rule-names", "arm": a, "verdict": v}) for a, v in (("keel", "WRONG"), ("bare", "RIGHT")))
          and not void_row({"sheet": "r.toml caf8bb7bf7b4", "q": "where-forms"}))
    check("a row is void by its sheet, its window or its escape; an ordinary row is not",
          bool(void_row({"sheet": "h.toml d0d6ea331103", "t": "2026-12-18T10:03:27"})) and bool(void_row({"escaped": 3}))
          and bool(void_row({"sheet": "wide-exam.toml b3d04fd9397b"})) and not void_row({"sheet": "h.toml d0d6ea331103", "t": "2026-12-18T10:36:13"}))
    parsed = parse_rent(["| tools.lean | lean-long 7291 | momentum (sonnet) | 6/5 | +0.079 | 0.16-0.54 | 0.21-0.54 | +10,210 | +4.8 | 6/6 / 5/5 | COSTS (STALE: x) |"])
    check("a rent row parses to its piece, preset and verdict without the STALE note",
          parsed and parsed[0]["pieces"] == ["tools.lean"] and parsed[0]["verdict"] == "COSTS" and parsed[0]["stale"])
    said = shelf({"paid": {"standing": "RECEIPT"}, "open": {"standing": "no receipt yet"}, "dear": {"standing": "COSTS"},
                  "new": {"standing": "never run"}, "stacked": {"standing": "RECEIPT"}}, {"stacked"}, {"p1": {"open"}, "p2": {"stacked"}})
    check("the shelf holds tested pieces in no stack, best first, and says which no preset uses",
          said[0].startswith("3 tested pieces are in no stack; 2 of them") and [x.split()[0] for x in said if x.startswith("  ")] == ["paid", "open", "dear"]
          and "in presets: p1" in "\n".join(said) and "new" not in " ".join(said).split() and "stacked" not in " ".join(said).split())
    check("stack files are read", len(stack_names()) > 20)
    with contextlib.redirect_stdout(io.StringIO()) as told:
        code = main(["--shelf", "--help"])
    check("--help says how to use it instead of running", code == 0 and told.getvalue() == __doc__ + "\n")
    print("receipts selftest: " + ("ALL OK" if not failed else f"{len(failed)} FAILED: " + "; ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
