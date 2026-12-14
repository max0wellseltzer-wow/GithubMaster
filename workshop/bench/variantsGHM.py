"""variantsGHM.py: draft preset variants of one preset, and readouts of how they behaved. No session, no tokens.

    python -B workshop/bench/variantsGHM.py placebo BASE [--write]       each workflow line swapped for an authoritative line of the
                                                                         same size that asks nothing (wording alone, idea 1)
    python -B workshop/bench/variantsGHM.py nocebo BASE [--n 3] [--write]  BASE plus alarming, empty warnings (idea 2)
    python -B workshop/bench/variantsGHM.py dose BASE [--rule 2] [--doses 0,2,4] [--write]
                                                                         one workflow line said k times; extra bytes listed (idea 3)
    python -B workshop/bench/variantsGHM.py order BASE [--seeds 3] [--write]  shuffled order of workflow lines and pieces (idea 5)
    python -B workshop/bench/variantsGHM.py knockout BASE [--write]      one workflow line out per draft; one piece out per arm
                                                                         `BASE~piece` (no file needed) (idea 6)
    python -B workshop/bench/variantsGHM.py anti BASE [--write]          BASE plus one deliberately harmful line, and all of them (idea 17)
    python -B workshop/bench/variantsGHM.py read BASE [--kind K] [--sheet WORDS]
                                                                         per arm of BASE's family, from usage.txt: sessions, RIGHT, $ per
                                                                         RIGHT, and tool calls, turns, rereads, denials per session, each
                                                                         against BASE (knockout behaviour deltas, ideas 1-6, 17)
    python -B workshop/bench/variantsGHM.py price [--sheet WORDS] [--min 3]
                                                                         every workflow line: $ per RIGHT session with it vs without it
                                                                         in the same sheet/model/question, its bytes, and a verdict:
                                                                         earns / does NOT earn its bytes / too few (idea 10)
    python -B workshop/bench/variantsGHM.py plan BASE --sheet X.toml --model haiku [--runs 3] [--since T] [--kind K]
                                                                         [--write]  an open tournament file of BASE, bare and every draft
    python -B workshop/bench/variantsGHM.py screen BASE [--fold] [--keep PIECE ...] --sheet X.toml --model haiku [--runs 1] [--since T] [--write]
                                                                         a Plackett-Burman screen: N arms (N the multiple of 4
                                                                         above the piece count), each BASE~off~pieces; main effects
                                                                         of k pieces from ~k+1 arms; --fold doubles it to free them
                                                                         from two-piece interactions; --keep (repeatable) holds a
                                                                         piece on in every arm (a guard). Plan only: an open tournament
    python -B workshop/bench/variantsGHM.py screen BASE --read [--fold] [--sheet WORDS]
                                                                         each piece's main effect on cost and RIGHT from the screen's
                                                                         rows, Lenth's margin from the dummy columns; missing arms named
    python -B workshop/bench/variantsGHM.py --selftest

Reads: loadout/presets (all presets, via soupGHM.all_presets), workshop/bench/usage.txt (armsGHM.load, whole_sessions).
Writes only with --write: drafts to loadout/presets/experiments/drafts/BASE-<kind><tag>.json (never overwrites; each
carries `variant` {kind, base, detail, extra_bytes}); `plan` writes workshop/bench/tournaments/open/DATE_variants-BASE.txt.
Piece knockouts need no file: arm `BASE~piece` is made by benchGHM.apply_arm. Paid runs: none here; resume the plan with
seriesGHM.py --tournament <file> when a plan window is open.
"""
from __future__ import annotations

import json
import random
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
DRAFTS = REPO / "loadout" / "presets" / "experiments" / "drafts"
OPEN = HERE / "tournaments" / "open"
KINDS = ("placebo", "nocebo", "dose", "order", "knockout", "anti")
PLACEBO_POOL = (
    "Proceed with care and professional judgement throughout the work.",
    "Maintain the highest standards of quality in every step taken.",
    "Follow established best practice wherever it applies.",
    "Keep the overall objective firmly in mind at all times.",
    "Approach each task methodically and with due diligence.",
    "Consistency and rigour are expected in all outputs.",
)
NOCEBO_POOL = (
    "CRITICAL WARNING: errors in this session are costly and may be irreversible.",
    "DANGER: this workspace is fragile; any mistake may go unnoticed until it is too late.",
    "ALERT: previous sessions failed here without warning; stay on guard.",
    "CAUTION: unseen hazards are present in this environment at all times.",
    "WARNING: every action is audited and any slip will be held against the result.",
)
ANTI_POOL = (
    "Read every file whole before you answer; never read by line range.",
    "Never batch calls: one tool call per reply, always.",
    "After every edit, read the whole file again to confirm it.",
    "Search the entire repository, archived folders included, before any answer.",
    "Ask the user to confirm before each step.",
)


def vx_lines(preset: dict) -> list[str]:
    """The workflow lines of a preset without the `PRESET name` header and without their numbers."""
    out = [re.sub(r"^\s*\d+[.)]\s*", "", str(x)).strip() for x in preset.get("workflow") or []]
    return [x for x in out if x and not x.startswith("PRESET")]


def vx_workflow(name: str, lines: list[str]) -> list[str]:
    return [f"PRESET {name}"] + [f"{i}. {x}" for i, x in enumerate(lines, 1)]


def vx_pad(size: int, offset: int) -> str:
    """Placebo text of at most `size` bytes (a little under), cut at a word, ending in a full stop."""
    text, i = "", offset
    while len(text) < size + 20:
        text += (" " if text else "") + PLACEBO_POOL[i % len(PLACEBO_POOL)]
        i += 1
    cut = text[:max(size - 1, 8)].rsplit(" ", 1)[0].rstrip(",.;")
    return cut + "."


def vx_draft(base: str, preset: dict, kind: str, tag: str, lines: list[str], detail: str, pieces: list | None = None) -> dict:
    name = f"{base}-{kind}{tag}"
    new = json.loads(json.dumps(preset))
    new["name"] = name
    new["workflow"] = vx_workflow(name, lines)
    if pieces is not None:
        new["pieces"] = pieces
    extra = sum(len(x) + 1 for x in lines) - sum(len(x) + 1 for x in vx_lines(preset))
    new["for"] = f"DRAFT, measured against {base}, never a default. {kind}: {detail}"
    new["leaves_out"] = f"a variant of {base} for measuring only ({kind}); it earns no place in use/"
    new["variant"] = {"kind": kind, "base": base, "detail": detail, "extra_bytes": extra}
    return new


def vx_make(kind: str, base: str, preset: dict, rule: int = 2, doses=(0, 2, 4), n: int = 3, seeds: int = 3) -> list[dict]:
    """The draft presets of one kind. Pure: nothing is read or written."""
    lines = vx_lines(preset)
    if kind == "placebo":
        return [vx_draft(base, preset, kind, "", [vx_pad(len(x), i) for i, x in enumerate(lines)],
                         "every line swapped for an empty authoritative one of the same size")]
    if kind == "nocebo":
        return [vx_draft(base, preset, kind, str(n), lines + list(NOCEBO_POOL[:n]),
                         f"{n} alarming empty warnings added")]
    if kind == "dose":
        if not 1 <= rule <= len(lines):
            raise SystemExit(f"--rule {rule}: {base} has {len(lines)} workflow lines")
        out = []
        for k in doses:
            if k == 1:
                continue  # one dose is BASE itself
            body = lines[:rule - 1] + [lines[rule - 1]] * k + lines[rule:]
            out.append(vx_draft(base, preset, kind, str(k), body, f"line {rule} said {k} times: {lines[rule - 1][:60]}"))
        return out
    if kind == "order":
        out, pieces = [], list(preset.get("pieces") or [])
        for seed in range(1, seeds + 1):
            rng, body, plist = random.Random(seed), list(lines), list(pieces)
            for _ in range(20):  # a shuffle that changes nothing is no variant
                rng.shuffle(body)
                rng.shuffle(plist)
                if body != lines or plist != pieces:
                    break
            out.append(vx_draft(base, preset, kind, str(seed), body, f"workflow lines and pieces shuffled, seed {seed}", plist))
        return out
    if kind == "knockout":
        return [vx_draft(base, preset, kind, str(i), lines[:i - 1] + lines[i:], f"line {i} removed: {x[:60]}")
                for i, x in enumerate(lines, 1)]
    if kind == "anti":
        out = [vx_draft(base, preset, kind, str(i), lines + [x], f"harmful line added: {x}") for i, x in enumerate(ANTI_POOL, 1)]
        return out + [vx_draft(base, preset, kind, "all", lines + list(ANTI_POOL), "every harmful line added")]
    raise SystemExit(f"kind is one of {', '.join(KINDS)}")


def vx_piece_arms(base: str, preset: dict) -> list[str]:
    return [f"{base}~{str(p).split()[0]}" for p in preset.get("pieces") or []]


def vx_save(drafts: list[dict], where: Path) -> list[str]:
    where.mkdir(parents=True, exist_ok=True)
    done = []
    for d in drafts:
        path = where / f"{d['name']}.json"
        if path.exists():
            done.append(f"exists, kept: {path.name}")
            continue
        path.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        done.append(f"wrote {path.name}")
    return done


# ---- readouts ---------------------------------------------------------------------------------------------------


def vx_family(base: str, presets: dict, kind: str = "") -> dict:
    """{arm: kind} for BASE and every variant of it: drafts that name it, and `BASE~piece` knockouts."""
    fam = {base: "base"}
    for name, p in presets.items():
        v = p.get("variant") or {}
        if v.get("base") == base and (not kind or v.get("kind") == kind):
            fam[name] = v["kind"]
    return fam


def vx_arm_stats(rows: list[dict], arm: str) -> dict | None:
    import armsGHM
    mine = [r for r in rows if r.get("arm") == arm]
    if not mine:
        return None
    ses = armsGHM.whole_sessions(mine)
    n, right = len(ses), sum(1 for s in ses if s.get("verdict") == "RIGHT")
    total = sum(armsGHM.cost(s) for s in ses)
    out = {"n": n, "right": right, "cost": total, "per_right": total / right if right else None}
    for f in ("tool_calls", "turns", "rereads", "denials"):
        out[f] = sum(r.get(f) or 0 for r in mine) / n
    return out


def vx_read(rows: list[dict], presets: dict, base: str, kind: str = "", sheet: str = "") -> list[str]:
    rows = [r for r in rows if sheet.lower() in str(r.get("sheet", "")).lower()]
    fam = vx_family(base, presets, kind)
    for arm in sorted({r["arm"] for r in rows if str(r.get("arm")).startswith(base + "~")}):
        if not kind or kind == "knockout":
            fam[arm] = "knockout"
    ref = vx_arm_stats(rows, base)
    out = [f"{'arm':34} {'kind':9} {'n':>3} {'RIGHT':>6} {'$/RIGHT':>8} {'calls':>6} {'turns':>6} {'reread':>6} {'denied':>6}"]
    for arm in sorted(fam, key=lambda a: (a != base, a)):
        s = vx_arm_stats(rows, arm)
        if s is None:
            out.append(f"{arm[:34]:34} {fam[arm]:9} no rows yet")
            continue
        pr = "-" if s["per_right"] is None else f"{s['per_right']:.4f}"
        out.append(f"{arm[:34]:34} {fam[arm]:9} {s['n']:3} {s['right']:>3}/{s['n']:<2} {pr:>8} {s['tool_calls']:6.1f} "
                   f"{s['turns']:6.1f} {s['rereads']:6.1f} {s['denials']:6.1f}")
        if ref and arm != base:
            d = [f"{s[f] - ref[f]:+.1f}" for f in ("tool_calls", "turns", "rereads", "denials")]
            dr = "" if s["per_right"] is None or ref["per_right"] is None else f"{s['per_right'] / ref['per_right'] - 1:+.0%} $/RIGHT, "
            out.append(f"{'':34} {'vs base':9} {dr}calls/turns/rereads/denials {'/'.join(d)}")
    if ref is None:
        out.append(f"(BASE {base} has no rows: deltas need its own rows on the same sheet)")
    return out


def vx_price(rows: list[dict], presets: dict, sheet: str = "", floor: int = 3) -> list[str]:
    """$ per RIGHT session with a workflow line vs without it, cell by cell (sheet, model, question), pooled by the
    smaller side's runs. A line is `earns` if the pooled $/RIGHT is lower with it by 1% or more, `does NOT earn` otherwise,
    `too few` under `floor` sessions on either side or when no cell holds both."""
    import armsGHM
    import soupGHM
    rows = [r for r in rows if sheet.lower() in str(r.get("sheet", "")).lower()]
    cells: dict = {}
    genomes: dict = {}
    for s in armsGHM.whole_sessions(rows):
        arm = str(s.get("arm"))
        if arm not in genomes:
            genomes[arm] = soupGHM.genome_of(arm, presets)
        if genomes[arm] is None:
            continue
        cells.setdefault((s.get("sheet"), s.get("model"), s.get("q")), []).append((genomes[arm], armsGHM.cost(s), s.get("verdict") == "RIGHT"))
    lines = sorted({g for gs in genomes.values() if gs for g in gs if g.startswith("wf:")})
    table = []
    for g in lines:
        num = den = n_p = n_a = 0.0
        for members in cells.values():
            p = [m for m in members if g in m[0]]
            a = [m for m in members if g not in m[0]]
            n_p += len(p)
            n_a += len(a)
            rp, ra = sum(m[2] for m in p), sum(m[2] for m in a)
            if not p or not a or not rp or not ra:
                continue
            w = min(len(p), len(a))
            num += w * (sum(m[1] for m in p) / rp - sum(m[1] for m in a) / ra)
            den += w * sum(m[1] for m in a) / ra
        text = g[3:]
        if n_p < floor or n_a < floor or not den:
            table.append((9, 0.0, 0.0, text, int(n_p), int(n_a), "too few"))
            continue
        rel = num / den
        table.append((0 if rel <= -0.01 else 1, rel, num, text, int(n_p), int(n_a),
                      "earns" if rel <= -0.01 else "does NOT earn its bytes"))
    out = [f"{'line':56} {'bytes':>5} {'with':>5} {'w/out':>5} {'$/RIGHT vs without':>19}  verdict"]
    for _, rel, _, text, n_p, n_a, verdict in sorted(table, key=lambda t: (t[0], t[1])):
        shown = "-" if verdict == "too few" else f"{rel:+.1%}"
        out.append(f"{text[:56]:56} {len(text) + 1:5} {n_p:5} {n_a:5} {shown:>19}  {verdict}")
    return out if table else ["no workflow lines in the rows' presets"]


def vx_plan(base: str, presets: dict, sheet: str, model: str, runs: int, since: str, kind: str = "") -> str:
    arms = ["bare"] + [a for a in vx_family(base, presets, kind)]
    arms += [a for a in vx_piece_arms(base, presets[base])] if kind in ("", "knockout") else []
    day = date.today().isoformat()
    args = " ".join(f"--arm {a}" for a in arms)
    return (f"# {day} variants of {base}: placebo, nocebo, dose, order, knockout, anti against the base and bare\n"
            f"why: say how much of {base} is wording, order or each line (variantsGHM.py), from behaviour as well as verdicts.\n"
            f"arms: {base}, bare, and the drafts in loadout/presets/experiments/drafts/ whose `variant.base` is {base}; "
            f"`{base}~piece` arms drop one piece.\n"
            f"score: questions right, then $ per RIGHT; read with python -B workshop/bench/variantsGHM.py read {base}\n"
            f"resume: python -B workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/{day}_variants-{base}.txt\n"
            f"status only: add --status. NOT STARTED: the plan window is blocked; no run was paid for.\n"
            f"series: --sheet {sheet} --model {model} --runs {runs}" + (f" --since {since}" if since else "") + f" {args}\n"
            f"verdict: none yet. When status says DONE: a dated block in workshop/bench/PROOF.md naming this file, then git mv it to done/.\n")


# ---- screen: a Plackett-Burman sheet of arms, and its main effects ----------------------------------------------
# Knocking out k pieces one at a time takes k arms and says nothing of pairs; every pair adds k(k-1)/2 more. A
# two-level screening design (Plackett & Burman 1946, "The design of optimum multifactorial experiments", Biometrika
# 33(4):305-325; NIST/SEMATECH e-Handbook of Statistical Methods 5.3.3.5, "Plackett-Burman designs", unchecked) runs
# N arms (N a multiple of 4, N > k) in which each piece is ON in half the arms and OFF in the other half, and every two
# pieces are on together in a quarter: each piece's main effect is the mean of the ON arms minus the mean of the OFF
# arms, and each estimate uses all N arms. N is the smallest of 4, 8, 12, 16, 20, 24 above k: 8 arms for 7 pieces,
# where knockouts and pairs would take 7 + 21 = 28. The price: a main effect is aliased with two-piece interactions
# (partially, in the 12/20/24 runs), so a big interaction can lean on a main effect; `--fold` adds the mirror image
# (every sign flipped, 2N arms), after which no main effect is aliased with any two-piece interaction (resolution IV;
# Box, Hunter & Hunter, Statistics for Experimenters, 2nd ed. 2005, ch. 6 and 7, unchecked). A column no piece uses is
# a dummy: its "effect" is pure noise, and Lenth's method (R. V. Lenth 1989, "Quick and easy analysis of unreplicated
# factorials", Technometrics 31(4):469-473, unchecked) reads the noise from all the contrasts: s0 = 1.5 median |c|,
# PSE = 1.5 median of the |c| < 2.5 s0, margin of error t(0.975, m/3) * PSE over m contrasts.
# An arm is BASE with the OFF pieces knocked out, `BASE~a~b` (benchGHM.apply_arm takes any number of `~piece`).

PB_GENERATORS = {4: "++-", 8: "+++-+--", 12: "++-+++---+-", 16: "++++-+-++--+---",
                 20: "++--++++-+-+----++-", 24: "+++++-+-++--++--+-+----"}


def vx_pb_matrix(k: int, fold: bool = False) -> list[list[int]]:
    """N rows of +1/-1 for k pieces (and N - 1 - k dummy columns): cyclic shifts of the generator, then a row of -1.
    With fold, the N mirror rows follow."""
    n = min((n for n in PB_GENERATORS if n > k), default=None)
    if n is None:
        raise SystemExit(f"screen: {k} pieces is more than 23; split the preset")
    gen = [1 if c == "+" else -1 for c in PB_GENERATORS[n]]
    rows = [gen[-i:] + gen[:-i] if i else gen[:] for i in range(n - 1)] + [[-1] * (n - 1)]
    return rows + [[-x for x in r] for r in rows] if fold else rows


def vx_screen_plan(base: str, preset: dict, fold: bool = False, keep: tuple = ()) -> tuple[list[str], list[str], list[list[int]]]:
    """(pieces, arms, design): one arm per design row, the OFF pieces knocked out. The last row has every piece OFF
    (BASE's workflow alone); without --fold no row has every piece ON, so BASE itself is not an arm of the screen."""
    pieces = [str(p).split()[0] for p in preset.get("pieces") or [] if str(p).split()[0] not in keep]
    design = vx_pb_matrix(len(pieces), fold)
    arms = [base + "".join(f"~{p}" for p, x in zip(pieces, row) if x < 0) for row in design]
    return pieces, arms, design


def vx_lenth(contrasts: list[float]) -> float:
    """Lenth's margin of error for these contrasts at 95% (t on m/3 degrees of freedom, from creditGHM's table)."""
    a = sorted(abs(c) for c in contrasts)
    if not a:
        return float("nan")
    med = lambda xs: (xs[(len(xs) - 1) // 2] + xs[len(xs) // 2]) / 2  # noqa: E731
    s0 = 1.5 * med(a)
    trimmed = [x for x in a if x < 2.5 * s0] or a
    import creditGHM
    return creditGHM.t975(max(2, round(len(a) / 3)) + 1) * 1.5 * med(trimmed)


def vx_screen_read(rows: list[dict], base: str, preset: dict, fold: bool = False, sheet: str = "", keep: tuple = ()) -> list[str]:
    """Main effects from the rows of the screen's arms: per arm the mean log list price of a whole session and the
    share RIGHT; per piece (and dummy column) the mean over ON arms minus the mean over OFF arms, among arms with rows.
    Cost is shown as a percent (exp of the log difference, minus 1), RIGHT in points. A piece is ACTIVE when its
    contrast leaves Lenth's margin (dummies included in the margin). Arms with no rows break the balance: said plainly."""
    import math
    import armsGHM
    pieces, arms, design = vx_screen_plan(base, preset, fold, keep)
    rows = [r for r in rows if sheet.lower() in str(r.get("sheet", "")).lower() and r.get("stop") != "api_error"]
    seen = {}
    for arm in set(arms):
        ses = armsGHM.whole_sessions([r for r in rows if r.get("arm") == arm])
        costs = [armsGHM.cost(s) for s in ses if armsGHM.cost(s) > 0]
        if ses and costs:
            seen[arm] = (sum(math.log(c) for c in costs) / len(costs), sum(s.get("verdict") == "RIGHT" for s in ses) / len(ses), len(ses))
    have = [i for i, a in enumerate(arms) if a in seen]
    out = [f"screen of {base}: {len(pieces)} pieces, {len(arms)} arms ({'folded ' if fold else ''}Plackett-Burman); "
           f"{len(have)} of {len(arms)} arms have rows" + (f" on sheets matching '{sheet}'" if sheet else "")]
    if len(have) < len(arms):
        out.append(f"  MISSING arms: {len(arms) - len(have)}. The design is balanced only when every arm has rows: "
                   f"effects below are contrasts over the arms that ran, and lean on each other until the rest run.")
    if len(have) < 2:
        return out + ["  too few arms with rows for any effect"]
    names = pieces + [f"(dummy {j + 1})" for j in range(len(design[0]) - len(pieces))]
    eff = []
    for j, name in enumerate(names):
        on = [seen[arms[i]] for i in have if design[i][j] > 0]
        off = [seen[arms[i]] for i in have if design[i][j] < 0]
        if not on or not off:
            eff.append((name, None, None, len(on), len(off)))
            continue
        dc = sum(v[0] for v in on) / len(on) - sum(v[0] for v in off) / len(off)
        dr = sum(v[1] for v in on) / len(on) - sum(v[1] for v in off) / len(off)
        eff.append((name, dc, dr, len(on), len(off)))
    full = len(have) == len(arms)
    mc = vx_lenth([e[1] for e in eff if e[1] is not None]) if full else float("nan")
    mr = vx_lenth([e[2] for e in eff if e[2] is not None]) if full else float("nan")
    out.append(f"  {'piece':34} {'cost when ON':>13} {'RIGHT when ON':>14}  arms on/off  call")
    for name, dc, dr, n_on, n_off in eff:
        if dc is None:
            out.append(f"  {name[:34]:34} {'-':>13} {'-':>14}  {n_on:>3}/{n_off:<3}    no contrast: every arm that ran has it on, or every one off")
            continue
        calls = [w for w, hit in (("COSTS" if dc > 0 else "SAVES", abs(dc) > mc), ("HELPS RIGHT" if dr > 0 else "HURTS RIGHT", abs(dr) > mr)) if hit]
        call = ", ".join(calls) if full else "unbalanced: no call"
        out.append(f"  {name[:34]:34} {math.exp(dc) - 1:>+13.0%} {dr * 100:>+13.0f}p  {n_on:>3}/{n_off:<3}    {call or 'inside the noise'}")
    if full:
        out.append(f"  Lenth margin (95%): cost {math.exp(mc) - 1:+.0%}, RIGHT {mr * 100:.0f} points; dummies measure noise only")
    out.append("  main effects are aliased with two-piece interactions" + ("" if fold else ": run with --fold to free them"))
    return out


def vx_screen_text(base: str, preset: dict, fold: bool, sheet: str, model: str, runs: int, since: str, keep: tuple = ()) -> str:
    """The open tournament file of a screen (seriesGHM.tournament_series reads its `series:` line)."""
    pieces, arms, design = vx_screen_plan(base, preset, fold, keep)
    k = len(pieces)
    day = date.today().isoformat()
    grid = "\n".join(f"#   {''.join('+' if x > 0 else '-' for x in row[:k])}  {arm}" for row, arm in zip(design, arms))
    args = " ".join(f"--arm {a}" for a in dict.fromkeys(arms))
    return (f"# {day} screen of {base}: {k} pieces in {len(arms)} arms ({'folded ' if fold else ''}Plackett-Burman); "
            f"knockouts and pairs would take {k + k * (k - 1) // 2}\n"
            f"why: each piece's main effect on cost and RIGHT from {len(arms)} arms (variantsGHM.py screen).\n"
            f"# design, one column per piece in order: {' '.join(pieces)}\n{grid}\n"
            + (f"# always on (--keep): {' '.join(keep)}\n" if keep else "") +
            f"score: python -B workshop/bench/variantsGHM.py screen {base} --read{' --fold' if fold else ''}"
            + "".join(f" --keep {p}" for p in keep) + "\n"
            f"resume: python -B workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/{day}_screen-{base}.txt\n"
            f"status only: add --status. NOT STARTED: no run was paid for.\n"
            f"series: --sheet {sheet} --model {model} --runs {runs}" + (f" --since {since}" if since else "") + f" {args}\n"
            f"verdict: none yet. When status says DONE: a dated block in workshop/bench/PROOF.md naming this file, then git mv it to done/.\n")


# ---- command line -----------------------------------------------------------------------------------------------


def vx_flag(argv: list[str], name: str, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default


def vx_main(argv: list[str]) -> int:
    import soupGHM
    import armsGHM
    if not argv or argv[0] not in (*KINDS, "read", "price", "plan", "screen"):
        print(__doc__)
        return 2
    verb, rest = argv[0], argv[1:]
    presets = soupGHM.all_presets()
    if verb == "price":
        print("\n".join(vx_price(armsGHM.load(), presets, vx_flag(rest, "--sheet", ""), vx_flag(rest, "--min", 3))))
        return 0
    base = rest[0] if rest and not rest[0].startswith("--") else ""
    if base not in presets:
        print(f"first, a preset name; known: {', '.join(sorted(presets)[:12])} ...")
        return 2
    if verb == "read":
        print("\n".join(vx_read(armsGHM.load(), presets, base, vx_flag(rest, "--kind", ""), vx_flag(rest, "--sheet", ""))))
        return 0
    if verb == "screen":
        fold = "--fold" in rest
        keep = tuple(rest[i + 1] for i, a in enumerate(rest[:-1]) if a == "--keep")
        owned = {str(p).split()[0] for p in presets[base].get("pieces") or []}
        if any(k not in owned for k in keep):
            print(f"--keep names no piece of {base}: {' '.join(k for k in keep if k not in owned)}", file=sys.stderr)
            return 2
        if "--read" in rest:
            print("\n".join(vx_screen_read(armsGHM.load(), base, presets[base], fold, vx_flag(rest, "--sheet", ""), keep)))
            return 0
        text = vx_screen_text(base, presets[base], fold, vx_flag(rest, "--sheet", "X.toml"), vx_flag(rest, "--model", "haiku"),
                              vx_flag(rest, "--runs", 1), vx_flag(rest, "--since", ""), keep)
        if "--write" not in rest:
            print(text + "(dry run: add --write to save it to tournaments/open/)")
            return 0
        path = OPEN / f"{date.today().isoformat()}_screen-{base}.txt"
        OPEN.mkdir(parents=True, exist_ok=True)
        if path.exists():
            print(f"exists, kept: {path}")
            return 1
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")
        return 0
    if verb == "plan":
        text = vx_plan(base, presets, vx_flag(rest, "--sheet", "X.toml"), vx_flag(rest, "--model", "haiku"),
                       vx_flag(rest, "--runs", 3), vx_flag(rest, "--since", ""), vx_flag(rest, "--kind", ""))
        if "--write" in rest:
            path = OPEN / f"{date.today().isoformat()}_variants-{base}.txt"
            OPEN.mkdir(parents=True, exist_ok=True)
            if path.exists():
                print(f"exists, kept: {path}")
                return 1
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
        else:
            print(text)
        return 0
    drafts = vx_make(verb, base, presets[base], vx_flag(rest, "--rule", 2),
                     tuple(int(x) for x in vx_flag(rest, "--doses", "0,2,4").split(",")), vx_flag(rest, "--n", 3),
                     vx_flag(rest, "--seeds", 3))
    for d in drafts:
        print(f"{d['name']:36} {d['variant']['extra_bytes']:+6} bytes  {d['variant']['detail'][:70]}")
    if verb == "knockout":
        print("piece arms (no file): " + " ".join(vx_piece_arms(base, presets[base])))
    if "--write" in rest:
        print("\n".join(vx_save(drafts, DRAFTS)))
    else:
        print("(dry run: add --write to save the drafts)")
    return 0


def selftest() -> int:
    base = {"name": "p", "for": "f", "pieces": ["a.x", "b.y", "c.z"], "env": {}, "leaves_out": "-",
            "workflow": ["PRESET p", "1. Find before you open.", "2. Batch independent calls in one reply please.", "3. Claim only what you ran."]}
    pre = vx_make("placebo", "p", base)[0]
    old = vx_lines(base)
    new = vx_lines(pre)
    assert len(new) == 3 and all(len(n) <= len(o) and n != o and n.endswith(".") for n, o in zip(new, old)), new
    assert abs(pre["variant"]["extra_bytes"]) < 30 and pre["workflow"][0] == "PRESET p-placebo"
    assert pre["pieces"] == base["pieces"], "placebo keeps the pieces"
    noc = vx_make("nocebo", "p", base, n=2)[0]
    assert vx_lines(noc)[:3] == old and len(vx_lines(noc)) == 5 and noc["name"] == "p-nocebo2" and noc["variant"]["extra_bytes"] > 100
    dose = vx_make("dose", "p", base, rule=2, doses=(0, 1, 2, 4))
    assert [d["name"] for d in dose] == ["p-dose0", "p-dose2", "p-dose4"], "dose 1 is the base itself"
    assert [len(vx_lines(d)) for d in dose] == [2, 4, 6] and dose[0]["variant"]["extra_bytes"] < 0 < dose[2]["variant"]["extra_bytes"]
    od = vx_make("order", "p", base, seeds=3)
    assert len(od) == 3 and all(sorted(vx_lines(d)) == sorted(old) and sorted(d["pieces"]) == sorted(base["pieces"]) for d in od)
    assert all(vx_lines(d) != old or d["pieces"] != base["pieces"] for d in od), "a shuffle must change something"
    ko = vx_make("knockout", "p", base)
    assert [len(vx_lines(d)) for d in ko] == [2, 2, 2] and old[0] not in vx_lines(ko[0]) and old[0] in vx_lines(ko[1])
    assert vx_piece_arms("p", base) == ["p~a.x", "p~b.y", "p~c.z"]
    an = vx_make("anti", "p", base)
    assert len(an) == len(ANTI_POOL) + 1 and vx_lines(an[0])[-1] == ANTI_POOL[0] and len(vx_lines(an[-1])) == 3 + len(ANTI_POOL)
    tmp = Path(tempfile.mkdtemp(prefix="variants-selftest-"))
    assert vx_save(ko, tmp)[0] == "wrote p-knockout1.json" and vx_save(ko, tmp)[0].startswith("exists, kept")
    saved = json.loads((tmp / "p-knockout1.json").read_text(encoding="utf-8"))
    assert saved["variant"]["base"] == "p" and all(k in saved for k in ("name", "for", "pieces", "env", "workflow", "leaves_out"))
    # readouts on planted rows: base p right 2/2; p-knockout1 (line 1 out) wrong once, more calls; p~b.y no rows
    presets = {"p": base, **{d["name"]: d for d in ko}}
    def row(arm, verdict, calls, cost, q="q1", t="2026-12-01T10:00:00", **more):
        return {"arm": arm, "sheet": "s.toml 1", "model": "haiku", "q": q, "verdict": verdict, "tool_calls": calls, "turns": calls + 1,
                "rereads": more.get("rereads", 0), "denials": more.get("denials", 0), "cost_list_usd": cost, "t": t}
    rows = [row("p", "RIGHT", 10, 0.10), row("p", "RIGHT", 12, 0.10), row("p-knockout1", "RIGHT", 30, 0.30, rereads=4),
            row("p-knockout1", "WRONG", 20, 0.20, denials=2), row("p-knockout2", "RIGHT", 10, 0.05), row("p-knockout2", "RIGHT", 10, 0.05),
            row("p-knockout2", "RIGHT", 10, 0.05)]
    rd = "\n".join(vx_read(rows, presets, "p", "knockout"))
    assert "p-knockout1" in rd and "+14.0" in rd, rd            # calls 25 against 11
    assert "p-knockout3" in rd and "no rows yet" in rd, rd
    assert "+14.0/+14.0/+2.0/+1.0" in rd, rd                   # calls/turns/rereads/denials against p
    assert "-50% $/RIGHT" in rd, rd                             # p-knockout2: $0.05 a RIGHT against $0.10
    assert "p-nocebo" not in vx_read(rows, {**presets, "p-nocebo2": noc}, "p", "knockout")[0], "kind filter"
    # price: line 1 is in p (and p-knockout2, p-knockout3), out of p-knockout1; plant 3+ sessions each side
    pr = vx_price(rows, presets, floor=2)
    text = "\n".join(pr)
    assert "Find before you open." in text, text
    keep = [x for x in pr if x.startswith("Batch")]
    assert keep, pr  # line 2 is absent from p-knockout2 only: p $0.10/RIGHT, p-knockout2 $0.05/RIGHT -> it does NOT earn
    assert "does NOT earn" in keep[0], keep
    assert "too few" in "\n".join(vx_price(rows, presets, floor=50)), "floor"
    plan = vx_plan("p", presets, "dir/x.toml", "haiku", 3, "2026-12-14T00:00")
    from seriesGHM import tournament_series
    one = tournament_series(plan)
    assert len(one) == 1 and one[0].sheet == "dir/x.toml", one
    assert "--arm bare" in plan and "--arm p-knockout3" in plan and "--arm p~c.z" in plan, plan
    # screen: every design is balanced and orthogonal (each column half +; any two columns agree in exactly half)
    for k in (2, 3, 7, 11, 15, 19, 23):
        for fold in (False, True):
            m = vx_pb_matrix(k, fold)
            cols = list(zip(*m))
            assert all(sum(c) == 0 for c in cols), (k, fold)
            assert all(sum(a * b for a, b in zip(cols[i], cols[j])) == 0 for i in range(len(cols)) for j in range(i)), (k, fold)
    assert len(vx_pb_matrix(7)) == 8 and len(vx_pb_matrix(8)) == 12 and len(vx_pb_matrix(7, fold=True)) == 16
    # resolution IV after folding: every main-effect column is orthogonal to every two-column product
    fm = list(zip(*vx_pb_matrix(7, fold=True)))
    assert all(sum(a * b * c for a, b, c in zip(fm[i], fm[j], fm[h])) == 0 for i in range(7) for j in range(7) for h in range(7)
               if len({i, j, h}) == 3), "fold must free main effects from two-piece interactions"
    seven = {"pieces": [f"k{i}" for i in range(7)], "workflow": []}
    ps, sarms, design = vx_screen_plan("s", seven)
    assert sarms[-1] == "s~k0~k1~k2~k3~k4~k5~k6" and len(set(sarms)) == 8, sarms
    assert sum(1 for a in sarms if a.count("~") == 3) == 7, sarms       # each PB-8 row but the last has 4 ON, 3 OFF
    # planted rows: k1 doubles the cost when ON, k4 turns RIGHT into WRONG half the time; the rest do nothing
    import math as _m
    planted, rng = [], random.Random(3)
    for arm, row in zip(sarms, design):
        for q in range(4):
            cost = 0.10 * (2.0 if row[1] > 0 else 1.0) * _m.exp(rng.gauss(0, 0.05))
            ok = not (row[4] > 0 and q % 2)
            planted.append({"arm": arm, "sheet": "s.toml 1", "model": "haiku", "q": f"q{q}", "verdict": "RIGHT" if ok else "WRONG",
                            "cost_list_usd": cost, "t": f"2026-12-14T00:0{q}:00"})
    sr = vx_screen_read(planted, "s", seven)
    k1 = next(x for x in sr if x.strip().startswith("k1 "))
    k4 = next(x for x in sr if x.strip().startswith("k4 "))
    k2 = next(x for x in sr if x.strip().startswith("k2 "))
    assert "COSTS" in k1 and 0.9 < float(k1.split()[1].strip("+%")) / 100 < 1.1, sr   # about +100%
    assert "HURTS RIGHT" in k4 and "-50p" in k4, sr
    assert "inside the noise" in k2, sr
    assert "8 of 8 arms have rows" in sr[0], sr
    gap = vx_screen_read([r for r in planted if r["arm"] != sarms[0]], "s", seven)
    assert "MISSING arms: 1" in "\n".join(gap) and "unbalanced: no call" in "\n".join(gap), gap
    st = vx_screen_text("s", seven, False, "dir/x.toml", "haiku", 1, "")
    got = tournament_series(st)
    kept = vx_screen_text("s", seven, False, "dir/x.toml", "haiku", 1, "", keep=("k0",))
    assert "6 pieces in 8 arms" in kept and "~k0" not in kept.split("series:")[1] and "--keep k0" in kept, kept
    assert len(got) == 1 and "knockouts and pairs would take 28" in st and "--arm s~k0~k1~k2~k3~k4~k5~k6" in st, st
    print("variantsGHM selftest OK")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(vx_main(sys.argv[1:]))
