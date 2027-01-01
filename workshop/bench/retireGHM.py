"""retireGHM.py: which pieces the bench says COST, and the lines that would take each out. Prints; never edits or runs.

    python -B workshop/bench/retireGHM.py                 the report, from usage.txt (the bench's own verdicts)
    python -B workshop/bench/retireGHM.py simplify PRESET PIECE [--margin 0.10] [--model M] [--sheet WORDS]
                                                          Fishtest's simplification test: is PRESET~PIECE no worse
    python -B workshop/bench/retireGHM.py simplify --all [--margin 0.10]   every PRESET~PIECE arm the bench has rows for
    python -B workshop/bench/retireGHM.py simplify PRESET PIECE --gsprt [--delta 0.15] [--tie 0.10] [--model M] [--sheet WORDS]
                                                          the same question by Fishtest's GSPRT: ties counted, not
                                                          dropped (trinomial); --penta pairs two rounds of a question
    python -B workshop/bench/retireGHM.py idle            pieces nothing uses and nothing measured (see retire_idle)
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

    python -B workshop/bench/retireGHM.py unheard [--days 30] [--projects DIR]   (idea #56, `ghm prune`)
usage input from real sessions: every piece a tracked workspace installs (its .claude/settings.json names the piece's
folder or script, or its moments table has a row for it), by what the ears heard on this computer (loadout/kits/ears.py):
the ones that woke and changed nothing, and the ones that never spoke. Until 2026-12-26 a piece was heard when its name stood anywhere in a
transcript, so a session that read a list of pieces kept them all. Only where no ears ran is the transcript asked, and the line says
so. A piece no dispatcher runs is not heard, so this is a proposal list beside `idle`, never a verdict.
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
sys.path.insert(0, str(HERE))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
WHOLE = "(whole preset, against bare)"


def retire_bench():
    """benchGHM.py loaded by its path: its rent() is the one judge of cost. Loaded once a process (LOADED): each load
    of its lines took about 0.23 s, and `ghm tune` asked once an arm (2.3 s of ghmGHM's selftest, 2026-12-26)."""
    if LOADED.get("bench") is None:
        spec = importlib.util.spec_from_file_location("bench_for_retire", HERE / "benchGHM.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        LOADED["bench"] = module
    return LOADED["bench"]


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


IDLE_HOMES = ("loadout", ".claude", "install", "apps", "config", ".github", "workshop/bench", "workshop/build",
              "cloud-environment")
IDLE_KINDS = {".py", ".json", ".txt", ".js", ".ts", ".sh", ".ps1", ".toml", ".yml", ".yaml", ""}
# Files that list pieces and run none: the speed budget, what people say when they look for one, the needs a preset covers, and
# the synth's picture of the repo, which name nearly every piece (they made `retireGHM idle` say 0 of 344, 2026-12-26).
IDLE_LISTS = ("loadout/hear.txt", "workshop/bench/panelGHM.py", "apps/modular/")


def idle_code(path: Path, text: str) -> str:
    """The text without what only talks: a Python file's docstrings and comments. Naming a piece there compares with it or
    credits it; it does not run it (2026-12-24: `retireGHM idle` said 2 of 450, because 60 more were only talked about)."""
    import re
    if path.suffix != ".py":
        return text
    text = re.sub(r'"""[\s\S]*?"""', '""', text)
    return re.sub(r"(?m)^\s*#.*$|\s{2,}#\s.*$", "", text)


def retire_idle(repo: Path, usage: str) -> list:
    """Pieces with nothing for or against them: no preset, stack, tool or other piece in use names them or their script in
    its code (docstrings, comments, notes, maps and IDLE_LISTS do not count, nor does a piece that is idle itself),
    the bench has no row naming them, and their own install.py says "Measured: not measured" (or "nothing"), or has no
    Measured line at all (2026-12-18: 97 pieces had none and were missed). Not a verdict: an idle piece may be good and
    unused; it is the list a person reads to keep (with a reason) or retire (renames.txt, Max's word).
    2026-12-18: 198 of 543."""
    import re
    from collections import Counter
    pieces = sorted(p.parent for p in repo.glob("loadout/**/install.py") if "archive" not in p.parts)
    by_name, corpus, scripts = {p.name: p for p in pieces}, [], Counter()
    for home in IDLE_HOMES:
        for f in (repo / home).rglob("*"):
            if (f.is_file() and f.suffix in IDLE_KINDS and not f.relative_to(repo).as_posix().startswith(IDLE_LISTS)
                    and not {"archive", "node_modules"} & set(f.parts)):
                scripts[f.name] += "loadout" in f.parts
                try:
                    corpus.append((f, f.read_text(encoding="utf-8", errors="ignore")))
                except OSError:
                    pass
    # a script stands for its piece only when no other file has its name (merge.py, pack.py: two do)
    stands = {f.name: p.name for p in pieces for f in p.glob("*.py")
              if f.name not in ("install.py", "conftest.py") and scripts[f.name] == 1}
    names = {*by_name, *stands}
    words = lambda text: {w.strip(".") for w in re.findall(r"[\w.+-]+", text)} & names  # noqa: E731
    named = {}                                  # {the piece that names, or "" for anything else: {pieces it names}}
    for f, text in corpus:
        if words(text):
            owner = next((p.name for p in f.parents if by_name.get(p.name) == p), "")
            named.setdefault(owner, set()).update(stands.get(w, w) for w in words(idle_code(f, text)))
    used, fresh = set(), named.get("", set())
    while fresh:                                # what a piece in use names is in use; two idle pieces naming each other are not
        used |= fresh
        fresh = {n for owner in fresh for n in named.get(owner, ())} - used
    out = []
    for p in pieces:
        doc = (p / "install.py").read_text(encoding="utf-8", errors="ignore")[:3000]
        if (p.name not in used and p.name not in usage
                and (re.search(r"Measured:\s+(not\s+measured|nothing|selftest only)", doc) or "Measured:" not in doc)):
            out.append(p.relative_to(repo).as_posix())
    return out


def retire_unheard(installed: dict, transcripts: list, days: float = 30, now: float | None = None) -> dict:
    """{workspace: [piece names it installs that no transcript of the last `days` days names]}. `installed` is
    {workspace: [piece names]}; `transcripts` is [(path, workspace)]. Bytes are searched as text: a piece is heard when
    its name is anywhere in a session's rows (hook output, a Bash command, a Skill call)."""
    import time
    cut = (now or time.time()) - days * 86400
    heard: dict = {}
    for path, ws in transcripts:
        try:
            if path.stat().st_mtime < cut:
                continue
            heard[ws] = heard.get(ws, "") + path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            pass
    return {ws: [p for p in pieces if p not in heard.get(ws, "")] for ws, pieces in installed.items()}


def retire_ears(pieces: list, found: dict) -> tuple:
    """(woke and changed nothing, never spoke) of these pieces, from wakesGHM.by_piece's tally: a mention is no use."""
    from wakesGHM import ears
    told = {p: sum(found[p]["came"][o] for o in ears.UNUSED) for p in pieces if p in found and not ears.used(found[p])}
    return [(p, n) for p, n in told.items() if n], [p for p in pieces if p not in found or set(found[p]["came"]) == {"silent"}]


def retire_unheard_inputs(projects: Path) -> tuple:
    """The tracked workspaces (~/.githubmaster/workspaces.txt, else this repo) with the piece names their settings
    name, and their transcripts (~/.claude/projects/<path with / as ->/*.jsonl)."""
    import os
    import re
    data = Path(os.environ.get("GHM_DATA", Path.home() / ".githubmaster"))
    listed = data / "workspaces.txt"
    lines = listed.read_text(encoding="utf-8").split("\n") if listed.is_file() else None
    spaces = [GM] if lines is None else [Path(x) for x in lines if x.strip() and not x.startswith("#")]     # ghm writes a header line
    names = {p.parent.name for p in GM.glob("loadout/**/install.py") if "archive" not in p.parts}
    installed, transcripts = {}, []
    for ws in spaces:
        settings = ws / ".claude/settings.json"
        text = settings.read_text(encoding="utf-8", errors="ignore") if settings.is_file() else ""
        try:                                                       # the sleeping pieces: one hook in the settings, a row each
            rows = {r["piece"] for r in json.loads((ws / ".claude/moments/moments.json").read_text(encoding="utf-8"))["rows"]}
        except (OSError, ValueError, KeyError, TypeError):
            rows = set()
        installed[str(ws)] = sorted(n for n in names if n in rows or n in text or n.replace(".", "_") in text)
        folder = projects / re.sub(r"[^A-Za-z0-9]", "-", str(ws))
        transcripts += [(f, str(ws)) for f in folder.glob("*.jsonl")]
    return installed, transcripts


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
                  f"{len({r['piece'] for r in cost if called.get((r['piece'], r['preset'])) == 'COSTS'})} called COSTS by odds()."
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
        out += ["  to take it out (nothing here ran this):"]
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


# ---- simplify: is the preset no worse without the piece? ---------------------------------------------------------
# Stockfish's Fishtest removes code with a "simplification" SPRT: it asks "no worse than a small loss without it?",
# not "proven to cost", and that needs far fewer games. Here a round is one run of PRESET~PIECE and one run of
# PRESET on the same sheet, question, model AND repo copy (the i-th of each, in time order): the copy changed one
# arm's cost on one sheet from $0.33 to $0.65 (2026-12-13), so rounds across copies would test the copy, not the
# piece. A round counts for "no worse" when the run without the piece is RIGHT and costs at most `margin` more; both
# WRONG is a draw; without-it WRONG and with-it RIGHT ends the test. p1 is the chance of a "no worse" round when the
# piece does nothing, from the bench's own cost noise (median CV, powerGHM.measured_cvs): Phi(margin / (cv * sqrt 2));
# p0 is 1 - p1. Words: SIMPLIFY (no worse without it: Max may take it out), KEEP, or MORE RUNS. Prints only.

def simplify_pairs(rows: list, preset: str, piece: str, model: str = "", sheet: str = "") -> tuple:
    """(rounds, unpaired runs, copies seen) for PRESET~PIECE against PRESET."""
    sys.path.insert(0, str(HERE))
    from armsGHM import whole_sessions
    from evolveGHM import qname
    without = f"{preset}~{piece}"
    groups: dict = {}
    sessions = whole_sessions(rows)
    # One version only: the newest pieces_sha BOTH sides ran (a `~piece` arm carries its preset's sha, as rent_sides
    # pairs them). An older version is another arm, and mixing versions once read SIMPLIFY where one version says MORE RUNS.
    last: dict = {}
    for r in sessions:
        if r.get("arm") in (preset, without):
            key = (r["arm"], r.get("pieces_sha") or "")
            last[key] = max(last.get(key, ""), r.get("t", ""))
    shared = {sha for (arm, sha) in last if arm == preset} & {sha for (arm, sha) in last if arm == without}
    keep = max(shared, key=lambda sha: max(last[(preset, sha)], last[(without, sha)]), default=None)
    for r in sessions:
        if r.get("arm") in (preset, without) and (r.get("pieces_sha") or "") != keep:
            continue
        if r.get("arm") in (preset, without) and model in (r.get("model") or "") and sheet in r.get("sheet", "") \
                and r.get("stop") != "api_error":
            groups.setdefault((r["sheet"], qname(r), r.get("model"), r.get("repo")), {}).setdefault(r["arm"], []).append(r)
    rounds, unpaired = [], 0
    for sides in groups.values():
        a = sorted(sides.get(without, []), key=lambda r: r.get("t", ""))
        b = sorted(sides.get(preset, []), key=lambda r: r.get("t", ""))
        rounds += list(zip(a, b))
        unpaired += abs(len(a) - len(b))
    rounds.sort(key=lambda ab: ab[0].get("t", ""))
    return rounds, unpaired, len({k[3] for k in groups})


def simplify(rows: list, preset: str, piece: str, margin: float = 0.10, model: str = "", sheet: str = "",
             cv: float | None = None) -> list:
    import math
    bench = retire_bench()
    if cv is None:
        from powerGHM import measured_cvs
        cvs = measured_cvs(rows)
        cv = cvs[len(cvs) // 2] if cvs else 0.18
    cv = max(cv, 0.01)              # rows with no spread at all would give no noise to divide by
    p1 = 0.5 * (1 + math.erf(margin / (cv * math.sqrt(2)) / math.sqrt(2)))
    rounds, unpaired, copies = simplify_pairs(rows, preset, piece, model, sheet)
    word, llr, used = bench.sprt(rounds, 1 - p1, p1, margin=margin, draws=True)
    verdict = {"better": "SIMPLIFY", "not better": "KEEP", "undecided": "MORE RUNS"}[word]
    upper = math.log((1 - bench.SPRT_BETA) / bench.SPRT_ALPHA)
    return [f"{preset} without {piece}: {verdict} (log ratio {llr:+.2f}, lines +-{upper:.2f}; {used} of {len(rounds)} rounds used)",
            f"  rounds pair runs on the same sheet, question, model and repo copy ({copies} copies); {unpaired} runs had no partner",
            f"  a round is 'no worse' when without-it is RIGHT and costs at most {margin:.0%} more; p1 {p1:.2f} from cost CV {cv:.2f}",
            "  SIMPLIFY means no worse without it: taking it out is Max's call (article 12). Nothing is edited."]


def simplify_all(rows: list, margin: float = 0.10) -> list:
    """simplify() for every `<preset>~<piece>` arm (one piece out) whose preset has rows too: one line each,
    SIMPLIFY first, then KEEP, then MORE RUNS by rounds."""
    arms = {r["arm"] for r in rows if r.get("arm")}
    found = sorted({tuple(a.split("~", 1)) for a in arms if a.count("~") == 1 and a.split("~")[0] in arms})
    from powerGHM import measured_cvs
    cvs = measured_cvs(rows)
    cv = cvs[len(cvs) // 2] if cvs else 0.18
    out = []
    for preset, piece in found:
        out.append(simplify(rows, preset, piece, margin, cv=cv)[0])
    rank = {"SIMPLIFY": 0, "KEEP": 1, "MORE RUNS": 2}
    out.sort(key=lambda line: (rank[next(w for w in rank if f": {w} " in line)], line))
    return out + [f"{len(found)} one-piece-out arms; margin {margin:.0%}; rounds pair one copy and the newest versions only. "
                  "SIMPLIFY is no worse without it, not proof it costs: taking it out is Max's call."]


# ---- simplify --gsprt: Fishtest's generalized SPRT, trinomial or pentanomial --------------------------------------
# The binomial test above throws ties away and ends at the first round without-it WRONG and with-it RIGHT: one
# unlucky run decides. Fishtest (official-stockfish/fishtest, server/fishtest/stats/LLRcalc.py, read 2026-12-14)
# scores each game L/D/W = 0, 1/2, 1 (trinomial), or each game PAIR LL, LD+DL, LW+DD+WL, DW+WD, WW = 0..1 in quarters
# (pentanomial), and runs a generalized SPRT on the mean score s: H0 s = s0 against H1 s = s1, the log likelihood ratio
# being N * sum_i phat_i log(p1_i / p0_i), where p_j is the most likely distribution over the same outcomes with mean
# s_j given the observed frequencies phat: p_j,i = phat_i / (1 + x (a_i - s_j)), x the root of the secular equation
# sum_i phat_i (a_i - s_j) / (1 + x (a_i - s_j)) = 0 (M. Van den Bergh, "Maximum likelihood estimation for multinomial
# distributions with given mean", cantate.be/Fishtest/support_MLE_multinomial.pdf, Prop. 1.1; empty cells get 1e-3,
# as LLRcalc.regularize does). Bounds are Wald's: ln(beta/(1-alpha)) and ln((1-beta)/alpha). Ties are not thrown
# away: a draw sits between s0 and s1's winning and losing outcomes and moves the ratio little, while it narrows the
# variance, which is why draws make Fishtest tests shorter. The pentanomial pairs two rounds of one question in one
# repo copy: it uses their correlation (a hard question is hard for both arms) instead of pretending rounds are apart.
# A simplification test sets H0 "without it is worse by delta" (s0 = 1/2 - delta) against H1 "no worse" (s1 = 1/2):
# accepting H1 (SIMPLIFY) needs far fewer rounds than proving a saving, because the piece has to show it is not
# worse, not that it is better by a margin it does not have. Fishtest's simplification bounds are [-1.75, 0.25]
# normalized Elo; here delta is in score units (0.15: without-it wins 35 rounds in 100 where it would have won 50).
# A round, scored from without-it's side: RIGHT against WRONG wins, WRONG against RIGHT loses, both WRONG draws; both
# RIGHT: cheaper by more than `tie` wins, dearer by more than `tie` loses, else a draw (a cost difference inside the
# bench's own noise says nothing).

SIMPLIFY_DELTA, SIMPLIFY_TIE = 0.15, 0.10
LOADED: dict = {}      # benchGHM, loaded once (4k lines) for its all_cost; GSPRT ratios by (counts, delta), solved once


def simplify_score(without: dict, base: dict, tie: float = SIMPLIFY_TIE) -> float:
    """One round from the without-it side: 1 win, 0.5 draw, 0 loss (the rule above)."""
    bench = LOADED.setdefault("bench", None) or LOADED.update(bench=retire_bench()) or LOADED["bench"]
    a, b = without.get("verdict") == "RIGHT", base.get("verdict") == "RIGHT"
    if a != b:
        return 1.0 if a else 0.0
    if not a:
        return 0.5
    ca, cb = bench.all_cost(without), bench.all_cost(base)
    return 1.0 if ca * (1 + tie) < cb else 0.0 if ca > cb * (1 + tie) else 0.5


def simplify_mle(pdf: list, s: float) -> list:
    """The distribution nearest `pdf` (max likelihood) on the same outcomes with mean s (Van den Bergh Prop. 1.1).
    pdf: [(score, share)], shares > 0. Solved by bisection, so no scipy."""
    shifted = [(a - s, p) for a, p in pdf]
    lo_a, hi_a = min(a for a, _ in shifted), max(a for a, _ in shifted)
    if lo_a >= 0 or hi_a <= 0:          # s outside the observed range: only reachable as a limit; push to the edge
        return pdf
    lo, hi = -1 / hi_a + 1e-12, -1 / lo_a - 1e-12
    f = lambda x: sum(p * a / (1 + x * a) for a, p in shifted)  # noqa: E731  (decreasing in x)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    x = (lo + hi) / 2
    return [(a + s, p / (1 + x * a)) for a, p in shifted]


def simplify_llr(counts: list, s0: float, s1: float) -> float:
    """Fishtest's generalized log likelihood ratio of H1 (mean s1) against H0 (mean s0) for outcome counts on the
    evenly spaced scores 0..1 (3 counts: L, D, W; 5 counts: pentanomial pairs). Zero counts get 1e-3."""
    reg = [c if c else 1e-3 for c in counts]
    n = sum(reg)
    pdf = [(i / (len(reg) - 1), c / n) for i, c in enumerate(reg)]
    p0, p1 = simplify_mle(pdf, s0), simplify_mle(pdf, s1)
    import math
    return n * sum(ph * (math.log(b) - math.log(a)) for (_, ph), (_, a), (_, b) in zip(pdf, p0, p1))


def simplify_gsprt(scores: list, delta: float = SIMPLIFY_DELTA, penta: bool = False, alpha: float = 0.05,
                   beta: float = 0.05) -> tuple:
    """(word, llr, rounds used, counts) over round scores in time order (pentanomial: consecutive scores are pairs, a
    lone last round waits). Checked after every round (every pair): SIMPLIFY at the upper line, KEEP at the lower."""
    import math
    upper, lower = math.log((1 - beta) / alpha), math.log(beta / (1 - alpha))
    size = 5 if penta else 3
    counts, llr = [0] * size, 0.0
    step = 2 if penta else 1
    for n in range(step, len(scores) + 1, step):
        score = sum(scores[n - step:n]) / step
        counts[round(score * (size - 1))] += 1
        key = (tuple(counts), delta)
        llr = LOADED.setdefault(key, None)
        if llr is None:             # the same counts recur across simulated tests: solve each once
            llr = LOADED[key] = simplify_llr(counts, 0.5 - delta, 0.5)
        if llr >= upper:
            return "SIMPLIFY", llr, n, counts
        if llr <= lower:
            return "KEEP", llr, n, counts
    return "MORE RUNS", llr, len(scores) - len(scores) % step, counts


def simplify_rounds(rows: list, preset: str, piece: str, model: str = "", sheet: str = "", tie: float = SIMPLIFY_TIE,
                    penta: bool = False) -> list:
    """Round scores of PRESET~PIECE against PRESET, as simplify_pairs pairs them. Pentanomial: the two rounds of a pair
    come from the same sheet, question, model and copy (rounds of a group with an odd count lose their last one)."""
    rounds = simplify_pairs(rows, preset, piece, model, sheet)[0]
    if not penta:
        return [simplify_score(a, b, tie) for a, b in rounds]
    from evolveGHM import qname
    groups: dict = {}
    for a, b in rounds:
        groups.setdefault((a.get("sheet"), qname(a), a.get("model"), a.get("repo")), []).append((a, b))
    pairs = []
    for rs in groups.values():
        pairs += [rs[i:i + 2] for i in range(0, len(rs) - 1, 2)]
    pairs.sort(key=lambda two: two[1][0].get("t", ""))
    return [simplify_score(a, b, tie) for two in pairs for a, b in two]


def simplify_gsprt_lines(rows: list, preset: str, piece: str, delta: float = SIMPLIFY_DELTA, tie: float = SIMPLIFY_TIE,
                         penta: bool = False, model: str = "", sheet: str = "") -> list:
    scores = simplify_rounds(rows, preset, piece, model, sheet, tie, penta)
    word, llr, used, counts = simplify_gsprt(scores, delta, penta)
    import math
    kind = "pentanomial (pairs LL, LD, LW+DD, DW, WW)" if penta else "trinomial (L, D, W)"
    mean = sum(scores[:used]) / used if used else float("nan")
    return [f"{preset} without {piece}: {word} (GSPRT log ratio {llr:+.2f}, lines +-{math.log(19):.2f}; {used} of {len(scores)} rounds)",
            f"  {kind} counts {counts}; mean score without-it {mean:.2f}; H0 {0.5 - delta:.2f} (worse by {delta}), H1 0.50 (no worse)",
            f"  a round: RIGHT beats WRONG; both RIGHT, cheaper/dearer by more than {tie:.0%} wins/loses, else a draw; both WRONG a draw",
            "  SIMPLIFY means no worse without it: taking it out is Max's call (article 12). Nothing is edited."]


def simplify_sim(true_s: float, draw: float, delta: float = SIMPLIFY_DELTA, penta: bool = False, runs: int = 300,
                 cap: int = 600, seed: int = 7) -> tuple:
    """Simulated tests: rounds drawn with win/draw/loss shares (true_s - draw/2, draw, rest). Returns (share that
    said SIMPLIFY, share KEEP, mean rounds to a decision). For error rates against alpha and beta."""
    import random
    rng = random.Random(seed)
    w = true_s - draw / 2
    said = {"SIMPLIFY": 0, "KEEP": 0, "MORE RUNS": 0}
    used = 0
    for _ in range(runs):
        scores = [1.0 if u < w else 0.5 if u < w + draw else 0.0 for u in (rng.random() for _ in range(cap))]
        word, _, n, _ = simplify_gsprt(scores, delta, penta)
        said[word] += 1
        used += n
    return said["SIMPLIFY"] / runs, said["KEEP"] / runs, used / runs


def retire_main() -> int:
    argv = sys.argv[1:]
    if argv[:1] == ["idle"]:
        usage = GM / "workshop/bench/usage.txt"
        idle = retire_idle(GM, rowsGHM.text(usage, "ignore"))      # usage.d/: one file per row
        total = sum(1 for p in GM.glob("loadout/**/install.py") if "archive" not in p.parts)
        print("\n".join(idle + [f"IDLE {len(idle)} of {total} pieces: nothing uses them, nothing measured them "
                                  "(keep each with a reason, or retire it on Max's word)"]))
        return 1 if idle else 0
    if argv[:1] == ["unheard"]:
        opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
        try:
            days = float(opt("--days", 30))
        except (IndexError, ValueError):
            print("REFUSED: --days takes a number of days")
            return 2
        installed, transcripts = retire_unheard_inputs(Path(opt("--projects", Path.home() / ".claude/projects")))
        import wakesGHM
        found = wakesGHM.by_piece(wakesGHM.ears.tally(days))
        for ws, pieces in installed.items() if found else ():
            dull, mute = retire_ears(pieces, found)
            print(f"{ws}: of {len(pieces)} installed pieces, in {days:g} days on this computer, {len(dull)} woke and changed nothing, {len(mute)} never spoke")
            print("".join(f"  {p}: nothing came of {n}\n" for p, n in dull) + "".join(f"  {p}: never spoke\n" for p in mute), end="")
        got = {} if found else retire_unheard(installed, transcripts, days)
        if got:
            print("no ears have run on this computer: a name anywhere in a transcript counts as heard, a mention too")
        for ws, pieces in got.items():
            n = sum(1 for _, w in transcripts if w == ws)
            print(f"{ws}: {len(pieces)} of {len(installed[ws])} installed pieces unheard in {n} transcripts, {days:g} days"
                  + ("" if n else " (no transcript: nothing can be said)"))
            print("".join(f"  {p}\n" for p in pieces) if n else "", end="")
        print("PROPOSAL only: a silent hook is unheard too; keep each with a reason or retire it on Max's word")
        return 0
    if argv[:2] == ["simplify", "--all"]:
        opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
        sys.path.insert(0, str(HERE))
        from nextGHM import graded
        print("\n".join(simplify_all(graded(), float(opt("--margin", 0.10)))))
        return 0
    if argv[:1] == ["simplify"] and len(argv) >= 3 and ("--gsprt" in argv or "--penta" in argv):
        opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
        sys.path.insert(0, str(HERE))
        from nextGHM import graded
        print("\n".join(simplify_gsprt_lines(graded(), argv[1], argv[2], float(opt("--delta", SIMPLIFY_DELTA)),
                                             float(opt("--tie", SIMPLIFY_TIE)), "--penta" in argv, opt("--model", ""), opt("--sheet", ""))))
        return 0
    if argv[:1] == ["simplify"] and len(argv) >= 3:
        opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
        sys.path.insert(0, str(HERE))
        from nextGHM import graded
        print("\n".join(simplify(graded(), argv[1], argv[2], float(opt("--margin", 0.10)), opt("--model", ""), opt("--sheet", ""))))
        return 0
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
    def run(arm, cost, ok=True, repo="/c1", i=0):
        return {"t": f"2026-12-13T00:00:{i:02d}", "sheet": "s", "q": "x", "model": "m", "arm": arm, "repo": repo,
                "verdict": "RIGHT" if ok else "WRONG", "cost_list_usd": cost}
    same = [run("p", 1.0, i=i) for i in range(12)] + [run("p~k", 1.02, i=i) for i in range(12)]
    dear = [run("p", 1.0, i=i) for i in range(12)] + [run("p~k", 1.5, i=i) for i in range(12)]
    apart = [run("p", 1.0, repo="/c1", i=i) for i in range(12)] + [run("p~k", 1.0, repo="/c2", i=i) for i in range(12)]
    bad += ["a piece that changes nothing was not SIMPLIFY"] * ("SIMPLIFY" not in simplify(same, "p", "k", cv=0.18)[0])
    bad += ["a piece that saves 33% was not KEEP"] * ("KEEP" not in simplify(dear, "p", "k", cv=0.18)[0])
    old = [dict(r, pieces_sha="old", t="2026-12-01" + r["t"][10:]) for r in same if r["arm"] == "p~k"]
    bad += ["an older version of an arm was paired"] * (len(simplify_pairs(same + old, "p", "k")[0]) != 12)
    every = simplify_all(same + [run("q", 1.0, i=i) for i in range(3)], 0.10)
    bad += ["simplify --all missed a one-piece-out arm"] * (not any(line.startswith("p without k: SIMPLIFY") for line in every))
    bad += ["runs on two repo copies were paired"] * (simplify_pairs(apart, "p", "k")[0] != [])
    # GSPRT: the MLE keeps the mean it was asked for; the ratio is 0 when s0 = s1; known decisions on planted runs
    near = simplify_mle([(0.0, 0.3), (0.5, 0.4), (1.0, 0.3)], 0.4)
    bad += ["the constrained MLE missed its mean"] * (abs(sum(a * p for a, p in near) - 0.4) > 1e-9 or abs(sum(p for _, p in near) - 1) > 1e-9)
    bad += ["the GSPRT ratio is not 0 for equal hypotheses"] * (abs(simplify_llr([3, 5, 4], 0.4, 0.4)) > 1e-9)
    bad += ["a piece that changes nothing was not SIMPLIFY (GSPRT)"] * ("SIMPLIFY" not in simplify_gsprt_lines(same, "p", "k")[0])
    bad += ["a piece whose absence costs 50% was not KEEP (GSPRT)"] * ("KEEP" not in simplify_gsprt_lines(dear, "p", "k")[0])
    lone_loss = [0.0] + [0.5, 1.0, 0.5, 0.0, 0.5, 1.0] * 8
    bad += ["one WRONG round still ends the GSPRT"] * (simplify_gsprt(lone_loss)[0] != "SIMPLIFY")
    bad += ["pentanomial pairs were not counted in fifths"] * (simplify_gsprt([1.0, 0.0, 0.5, 0.5, 1.0, 1.0], penta=True)[3] != [0, 0, 2, 0, 1])
    # error rates on simulated sequences, draws 40% (alpha = beta = 0.05; the GSPRT is approximate, so "roughly": under 0.10)
    for penta in (False, True):
        fa, _, n0 = simplify_sim(0.5 - SIMPLIFY_DELTA, 0.4, penta=penta)      # truly worse: SIMPLIFY is a false accept
        _, fr, n1 = simplify_sim(0.5, 0.4, penta=penta, seed=8)              # truly no worse: KEEP is a false reject
        tag = "penta" if penta else "tri"
        print(f"  GSPRT {tag}: false SIMPLIFY {fa:.3f} (alpha 0.05, {n0:.0f} rounds), false KEEP {fr:.3f} (beta 0.05, {n1:.0f} rounds)")
        bad += [f"GSPRT {tag} false SIMPLIFY {fa:.3f} above 0.10"] * (fa > 0.10)
        bad += [f"GSPRT {tag} false KEEP {fr:.3f} above 0.10"] * (fr > 0.10)
    # the point of a simplification test: a piece whose removal saves a little (true score 0.575, half of delta) is
    # accepted as "no worse" quickly, while proving that saving (H0 0.5 against H1 0.5 + delta) sits at its slowest
    simp = simplify_sim(0.5 + SIMPLIFY_DELTA / 2, 0.4, seed=9)[2]
    prove = simplify_sim(0.5 - SIMPLIFY_DELTA / 2, 0.4, seed=10)[2]     # mirrored: the saving test on the other side
    print(f"  rounds to decide on a piece whose removal saves {SIMPLIFY_DELTA / 2}: SIMPLIFY {simp:.0f}; prove the saving {prove:.0f}")
    bad += ["simplifying was not faster than proving a saving"] * (simp >= prove)
    # idle: in no preset, stack, tool or used piece's code, no bench row, and its doc says "Measured: not measured"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, doc in (("a.idle", "Measured: not measured."), ("a.used", "Measured: not measured."),
                          ("a.rows", "Measured: not measured."), ("a.proven", "Measured: 3 of 3 RIGHT."),
                          ("a.silent", "No line about measuring.")):
            (root / "loadout/kits/a" / name).mkdir(parents=True)
            (root / "loadout/kits/a" / name / "install.py").write_text(f'"""{name}: x.\n\n{doc}\n"""\n', encoding="utf-8")
        (root / "loadout/presets/use").mkdir(parents=True)
        (root / "loadout/presets/use/p.json").write_text('{"pieces": ["a.used"]}', encoding="utf-8")
        (root / "workshop/maps").mkdir(parents=True)
        (root / "workshop/maps/PIECES.md").write_text("a.idle a.used a.rows a.proven a.silent", encoding="utf-8")   # docs name all
        for listed in ("loadout/hear.txt", "apps/modular/page/modules.json"):    # lists run nothing
            (root / listed).parent.mkdir(parents=True, exist_ok=True)
            (root / listed).write_text("a.idle a.used a.rows a.proven a.silent", encoding="utf-8")
        got = retire_idle(root, '{"arm": "x~a.rows"}')
        # 2026-12-24: being talked about is not being used, and two idle pieces that call each other are both idle
        kit = root / "loadout/kits/a"
        (kit / "a.used/used.py").write_text(
            '"""Bred from a.idle; nearest: a.silent."""\nJOBS = [("x", "helper_job.py")]    # a.idle does more\n', encoding="utf-8")
        for name, script, code in (("a.helper", "helper_job.py", ""), ("a.ring", "ring_one.py", 'RUN = "ring_two.py"\n'),
                                   ("a.ring2", "ring_two.py", 'RUN = "ring_one.py"\n')):
            (kit / name).mkdir()
            (kit / name / "install.py").write_text(f'"""{name}: x.\n\nMeasured: not measured.\n"""\n', encoding="utf-8")
            (kit / name / script).write_text(code, encoding="utf-8")
        talked = [p.rsplit("/", 1)[-1] for p in retire_idle(root, '{"arm": "x~a.rows"}')]
    bad += [f"idle found {got}, not a.idle and a.silent"] * (got != ["loadout/kits/a/a.idle", "loadout/kits/a/a.silent"])
    bad += [f"idle found {talked}: a docstring counts as use, a script a used piece runs does not, or a closed ring does"
            ] * (talked != ["a.idle", "a.ring", "a.ring2", "a.silent"])
    # unheard: a piece named in a fresh transcript is heard; an old transcript does not count
    with tempfile.TemporaryDirectory() as tmp:
        import os
        fresh, old = Path(tmp) / "a.jsonl", Path(tmp) / "b.jsonl"
        fresh.write_text('{"attachment": {"content": "[compact.rejected: record it]"}}\n', encoding="utf-8")
        old.write_text('{"x": "memory.base said hi"}\n', encoding="utf-8")
        os.utime(old, (1, 1))
        got = retire_unheard({"w": ["compact.rejected", "memory.base", "gate.base"]}, [(fresh, "w"), (old, "w")], 30)
    import wakesGHM
    said = lambda **came: {"came": wakesGHM.ears.Counter(came), "sessions": {"a"}, "last": "x"}      # noqa: E731
    two = retire_ears(["a.used", "a.dull", "a.mute", "a.named"], {"a.used": said(changed=1, nothing=9), "a.dull": said(nothing=2, unclear=1), "a.mute": said(silent=3)})
    bad += [f"ears found {two}"] * (two != ([("a.dull", 2)], ["a.mute", "a.named"]))
    bad += [f"unheard found {got}"] * (got != {"w": ["memory.base", "gate.base"]})
    # the header line ghm writes into workspaces.txt is no workspace, and a --days that is no number is refused
    import contextlib
    import io
    with tempfile.TemporaryDirectory() as tmp:
        had, argv = os.environ.get("GHM_DATA"), sys.argv
        (Path(tmp) / "workspaces.txt").write_text(f"# The workspaces GithubMaster knows\n{Path(tmp).as_posix()}\n", encoding="utf-8")
        os.environ["GHM_DATA"], sys.argv = tmp, ["retireGHM.py", "unheard", "--days", "soon"]
        try:
            spaces = list(retire_unheard_inputs(Path(tmp) / "none")[0])
            with contextlib.redirect_stdout(io.StringIO()) as told:
                code = retire_main()
        finally:
            os.environ.pop("GHM_DATA") if had is None else os.environ.__setitem__("GHM_DATA", had)
            sys.argv = argv
    bad += [f"workspaces read as {spaces}"] * (spaces != [str(Path(tmp))])
    bad += [f"--days soon: {code} {told.getvalue()!r}"] * (code != 2 or not told.getvalue().startswith("REFUSED: "))
    print("RETIREGHM selftest:", "OK" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(retire_selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(retire_main())
