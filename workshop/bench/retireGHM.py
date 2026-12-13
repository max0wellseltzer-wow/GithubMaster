"""retireGHM.py: which pieces the bench says COST, and the lines that would take each out. Prints; never edits or runs.

    python -B workshop/bench/retireGHM.py                 the report, from usage.txt (the bench's own verdicts)
    python -B workshop/bench/retireGHM.py --selftest

CONSTITUTION article 11 promised this: "a piece whose measured rent is a cost is not yet taken out by anything".
This is the report half. It measures nothing: it reads `benchGHM.rent()`, whose COSTS means that dealing the runs of
the two sides out again gives a gap this large at most ODDS_ONE of the time, and `benchGHM.odds()`, which judges all
of a piece's questions as one test; only a piece odds() calls COSTS is given lines (retire_report says why). So it
cannot disagree with the bench (article 10). For each piece with a COSTS row it prints every verdict that piece has (a piece that COSTS on one
question and has a RECEIPT on another is mixed evidence, and the page says so), the presets and stacks that name it,
whether the preset's pieces have changed since the rows (article 8: then the rows are history), and two lines Max may
run: the preset edit and the workspace `--without`. A `too few runs` or `no receipt yet` row is never a retirement.
A COSTS line marked STALE is shown as a caution. Whole-preset rows are not pieces: listed apart, no lines given.
Taking a piece out is Max's decision (article 12); the lines are text. A cost is not a verdict on correctness (article
4): right-with / right-without is printed beside every row, and a piece whose side got fewer RIGHT is not a saving.
Coverage is printed first: rows read, piece rows, COSTS among them, whole-preset rows. A report with no COSTS piece
says so with that coverage, and is not "clean".
Cost to a session: nothing, it runs only when asked, reads files, writes none. Standard library only.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
WHOLE = "(whole preset, against bare)"


def retire_bench():
    """benchGHM.py loaded by its path: its rent() is the one judge of cost."""
    spec = importlib.util.spec_from_file_location("bench_for_retire", HERE / "benchGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def retire_rows(lines: list) -> list:
    """rent()'s table as dicts: piece, preset, sha, question, runs, right (with / without), verdict, stale (the note)."""
    out = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) != 11 or cells[0] in ("piece", "---") or set(cells[0]) <= {"-", "|"}:
            continue
        name, _, sha = cells[1].partition(" ")
        verdict, _, note = cells[10].partition(" (")
        out.append({"piece": cells[0], "preset": name, "sha": sha, "q": cells[2], "runs": cells[3], "cost": cells[4],
                    "right": cells[9], "verdict": verdict.strip(), "stale": note.rstrip(")")})
    return out


def retire_named(repo: Path, piece: str) -> tuple:
    """(presets, stacks) that name the piece: by its last path part, the first word of an entry or a line."""
    presets, stacks = [], []
    for path in sorted((repo / "loadout/presets/use").glob("*.json")):
        try:
            held = json.loads(path.read_text(encoding="utf-8")).get("pieces", [])
        except ValueError:
            continue
        if any(str(p).split()[:1] and str(p).split()[0].split("/")[-1] == piece for p in held):
            presets.append(path.stem)
    for path in sorted((repo / "loadout/stacks").glob("*.txt")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            words = line.split("#")[0].split()
            if words and words[0].split("/")[-1] == piece:
                stacks.append(path.stem)
                break
    return presets, stacks


def retire_called(lines: list) -> dict:
    """odds()'s table as {(piece, preset): call}: COSTS, SAVES or "not shown yet"."""
    out = {}
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) == 8 and cells[0] not in ("piece", "---") and not set(cells[0]) <= {"-", "|"}:
            out[(cells[0], cells[1])] = cells[7]
    return out


def retire_report(rows: list, repo: Path, current=None, called: dict | None = None) -> list:
    """The report as lines. `current(preset)` is the preset's pieces_sha now (None: not asked). `called` is odds()'s
    calls by (piece, preset) (None: not asked, every COSTS row gets its lines, as before 2026-12-12).

    With `called`, the lines to take a piece out are given only when odds() calls it COSTS: all its questions as
    strata of one exact test, Benjamini-Hochberg across pieces. rent() judges each row alone at ODDS_ONE (1 in 20),
    so a piece with k testable rows has some row say COSTS by chance alone about 1 - 0.95**k of the time (43% at 11).
    workshop/research/2026-12-12_retire-noise-forge: on worlds with no effect the any-row rule listed a piece 75 times
    in 200, the pooled rule 7 in 120; both found a planted +25%. A piece odds() does not call is shown, with its rows,
    as evidence at the level of noise, and given no lines."""
    parts = [r for r in rows if r["piece"] != WHOLE]
    whole = [r for r in rows if r["piece"] == WHOLE]
    cost = [r for r in parts if r["verdict"] == "COSTS"]
    out = [f"coverage: {len(rows)} leave-one-out rows read: {len(parts)} piece rows ({len(cost)} COSTS), "
           f"{len(whole)} whole-preset rows ({sum(r['verdict'] == 'COSTS' for r in whole)} COSTS)."]
    if called is not None:
        out[0] += f" Pieces with a COSTS row: {len({r['piece'] for r in cost})}, " \
                  f"{len({(r['piece'], r['preset']) for r in cost if called.get((r['piece'], r['preset'])) == 'COSTS'})} called COSTS by odds()."
    for piece in sorted({r["piece"] for r in cost}):
        mine = [r for r in parts if r["piece"] == piece]
        tally = {v: sum(r["verdict"] == v for r in mine) for v in sorted({r["verdict"] for r in mine})}
        out += ["", f"{piece}: " + ", ".join(f"{n} {v}" for v, n in tally.items()) + f" (of {len(mine)} rows)"]
        for r in (r for r in mine if r["verdict"] == "COSTS"):
            now = current(r["preset"]) if current else None
            age = "" if now is None else (" rows and the pieces now are the same version" if now == r["sha"]
                                          else f" the preset's pieces changed since (rows {r['sha']}, now {now}): evidence is history, unless only line endings differ (a Windows checkout hashes differently)")
            out.append(f"  {r['preset']} {r['sha']} | {r['q']} | runs with/without {r['runs']} | absence costs {r['cost']} | "
                       f"right with / without {r['right']}" + (f" | caution: {r['stale']}" if r["stale"] else "") + f" |{age}")
        presets, stacks = retire_named(repo, piece)
        out.append(f"  named by: presets {presets or 'none'}; stacks {stacks or 'none'}")
        held = sorted({r["preset"] for r in mine if r["verdict"] == "COSTS"})
        if called is not None and not any(called.get((piece, p)) == "COSTS" for p in held):
            calls = ", ".join(f"{p} {called.get((piece, p), 'not tried')}" for p in held)
            out.append(f"{piece}: odds() over all its questions: not called COSTS ({calls}). Each row alone is judged at "
                       f"1 in 20, so a row like this comes from noise: not a retirement, no lines given.")
            continue
        out += [f"  to take it out (nothing here ran this):"]
        out += [f"    preset: delete the entry for {piece} in loadout/presets/use/{p}.json, then bench it again (article 5)" for p in presets]
        out += [f"    workspace: python loadout/applyGHM.py <repo> {s} --without {piece}   (removes nothing already installed)" for s in stacks]
        if not presets and not stacks:
            out.append("    no preset or stack here names it: nothing to edit in this repo")
    if whole:
        out += ["", "whole presets whose rows the bench calls COSTS (a preset, not a piece: a different decision, no lines given):"]
        out += [f"  {r['preset']} {r['sha']} | {r['q']} | runs {r['runs']} | right with / without {r['right']}"
                for r in whole if r["verdict"] == "COSTS"] or ["  none"]
    if not cost:
        out += ["", f"no piece has a COSTS row in {len(parts)} piece rows. That is what the bench says, not that no piece costs."]
    return out


def retire_main() -> int:
    bench = retire_bench()
    rows = retire_rows(bench.rent())
    called = retire_called(bench.odds())

    def now(preset: str):
        try:
            return bench.pieces_sha(preset)
        except (Exception, SystemExit):   # a preset renamed or gone: the age is then unknown, and the line says nothing of it
            return None
    print("\n".join(retire_report(rows, GM, now, called)))
    return 0


def retire_selftest() -> int:
    """A made-up repo and made-up rent rows: a piece that COSTS gets its lines; one with a RECEIPT, one with too few
    runs and a whole preset do not; a STALE caution and a changed sha are shown; nothing is written; the coverage
    counts equal the rows given (a halting comparison, not a printed one)."""
    head = ["| piece | preset | question | runs (with/without) | its absence costs $ | $ with | $ without | cache write | turns "
            "| right with / without | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]

    def row(piece, preset, verdict, q="q1 (m)"):
        return f"| {piece} | {preset} | {q} | 3/3 | -0.300 | 1-2 | 1-1 | -1 | +0.0 | 3/3 / 3/3 | {verdict} |"
    lines = head + [row("a.cost", "p1 aaaaaaaaaaaa", "COSTS"), row("a.cost", "p1 aaaaaaaaaaaa", "RECEIPT", "q2 (m)"),
                    row("b.save", "p1 aaaaaaaaaaaa", "RECEIPT"), row("c.few", "p1 aaaaaaaaaaaa", "too few runs"),
                    row("d.stale", "p1 aaaaaaaaaaaa", "COSTS (STALE: the two sides ran on different machines)"),
                    row(WHOLE, "p1 aaaaaaaaaaaa", "COSTS")]
    bad = []
    with tempfile.TemporaryDirectory() as folder:
        repo = Path(folder)
        (repo / "loadout/presets/use").mkdir(parents=True)
        (repo / "loadout/stacks").mkdir(parents=True)
        (repo / "loadout/presets/use/p1.json").write_text(json.dumps({"pieces": ["kits/x/a/a.cost", "kits/x/d/d.stale --f"]}), encoding="utf-8")
        (repo / "loadout/stacks/s1.txt").write_text("# s\nkits/x/a/a.cost --x  # c\n", encoding="utf-8")
        before = sorted(p.as_posix() for p in repo.rglob("*"))
        rows = retire_rows(lines)
        text = "\n".join(retire_report(rows, repo, lambda p: "bbbbbbbbbbbb"))
        bad += [f"rows read {len(rows)}, expected 6"] * (len(rows) != 6)
        bad += ["coverage line wrong"] * ("6 leave-one-out rows read: 5 piece rows (2 COSTS), 1 whole-preset rows (1 COSTS)" not in text)
        bad += ["a.cost not reported"] * ("a.cost: 1 COSTS, 1 RECEIPT (of 2 rows)" not in text)
        bad += ["no preset line"] * ("delete the entry for a.cost in loadout/presets/use/p1.json" not in text)
        bad += ["no stack line"] * ("applyGHM.py <repo> s1 --without a.cost" not in text)
        bad += ["changed sha not shown"] * ("changed since (rows aaaaaaaaaaaa, now bbbbbbbbbbbb)" not in text)
        bad += ["stale caution lost"] * ("caution: STALE" not in text)
        bad += ["a receipt piece was reported"] * ("b.save" in text or "c.few" in text)
        bad += ["whole preset given lines"] * ("preset: delete the entry for (whole" in text)
        bad += ["whole preset not listed apart"] * ("a preset, not a piece" not in text)
        bad += ["wrote a file"] * (sorted(p.as_posix() for p in repo.rglob("*")) != before)
        pooled = "\n".join(retire_report(rows, repo, lambda p: "bbbbbbbbbbbb", called={("a.cost", "p1"): "COSTS"}))
        bad += ["a piece odds() calls COSTS lost its lines"] * ("delete the entry for a.cost in loadout/presets/use/p1.json" not in pooled)
        bad += ["a piece odds() does not call was given lines"] * ("delete the entry for d.stale" in pooled)
        bad += ["a noise-level piece was not said to be one"] * ("d.stale: odds() over all its questions: not called" not in pooled)
        bad += ["the pooled rule was not named in the coverage"] * ("1 called COSTS by odds()" not in pooled)
        none = "\n".join(retire_report(retire_rows(head + [row("b.save", "p1 aaaaaaaaaaaa", "RECEIPT")]), repo))
        bad += ["an empty result claimed clean"] * ("not that no piece costs" not in none or "1 piece rows" not in none)
    print("RETIREGHM selftest:", "OK" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(retire_selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(retire_main())
