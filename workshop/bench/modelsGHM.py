"""modelsGHM.py: pieces against models, from the rows usage.txt already holds. Reads only, except where noted. No session,
no tokens, no paid run: where a run is needed it writes the PLAN (an open tournament file) and stops.

    python -B workshop/bench/modelsGHM.py map                 piece x model table (S saves, H helps RIGHT, C costs, X hurts
                                                              RIGHT, . no clear effect, ? tangled/few questions); pieces that
                                                              help one model and hurt another; a piece list per model (idea 8)
    python -B workshop/bench/modelsGHM.py watch [--log]       models in first-seen order; for each newer model the pieces
                                                              that helped an older one and show nothing now (idea 40, 7).
                                                              --log appends new findings to workshop/bench/modelwatch.txt
    python -B workshop/bench/modelsGHM.py canary [--sheet NAME_OR_PATH] [--models a,b] [--arms x,y] [--runs N] [--write]
                                                              the weekly fixed exam as an open tournament (idea 7); with
                                                              --write: tournaments/open/YYYY-MM-DD_canary.txt. Never runs it
    python -B workshop/bench/modelsGHM.py bisect ARM [--model M] [--write]
                                                              when ARM's RIGHT-rate or cost moved between two pieces_sha
                                                              values: the commits between them that touched loadout/, and
                                                              the midpoint to run (idea 36); --write makes the plan file
    python -B workshop/bench/modelsGHM.py --selftest

Per-model effects are creditGHM's fit run on that model's rows alone (its call rules: 95% interval by question, FEW
QUESTIONS, TANGLED). A model with too few questions says `?`, never a verdict. Pieces named "pointless" are a reading of
rows, not a retirement: taking a piece out is Max's decision (article 12). pieces_sha is a hash of piece contents, not a
commit, so bisect brackets by the time each sha was first and last seen in usage.txt, not by commit id.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
WATCH = HERE / "modelwatch.txt"
OPEN = HERE / "tournaments" / "open"
sys.path.insert(0, str(HERE))
import creditGHM  # noqa: E402  (its `load` imports a tool by path; one copy of it)


def mdl_letters(verdict: str) -> str:
    """A credit verdict as the letters that map prints."""
    first = verdict.split(" (")[0]
    got = "".join(ch for word, ch in (("SAVES", "S"), ("HELPS RIGHT", "H"), ("COSTS", "C"), ("HURTS RIGHT", "X")) if word in first)
    return got or ("." if "NO CLEAR" in first else "?")


def mdl_order(rows: list) -> list:
    """Models, first-seen first: [(model, first day, rows)]."""
    first, count = {}, {}
    for r in rows:
        m, t = r.get("model"), str(r.get("t") or "")[:10]
        if m and t:
            count[m] = count.get(m, 0) + 1
            first[m] = min(first.get(m, t), t)
    return sorted(((m, first[m], count[m]) for m in first), key=lambda x: (x[1], x[0]))


def mdl_grid(rows: list, presets: dict, credit, min_rows: int = 30) -> dict:
    """{model: {piece: letters}} with creditGHM's fit per model (a model with under min_rows rows is left out)."""
    out = {}
    for model, _, n in mdl_order(rows):
        mine = [r for r in rows if r.get("model") == model]
        if len(mine) < min_rows:
            continue
        _, table = credit.report(mine, presets)
        out[model] = {d["piece"]: mdl_letters(d["verdict"]) for d in table}
    return out


def mdl_split(grid: dict) -> list:
    """[(piece, good models, bad models)] for pieces that help or save on one model and cost or hurt on another."""
    out = []
    for piece in sorted({p for g in grid.values() for p in g}):
        good = [m for m, g in grid.items() if set(g.get(piece, "")) & set("SH") and not set(g.get(piece, "")) & set("CX")]
        bad = [m for m, g in grid.items() if set(g.get(piece, "")) & set("CX") and not set(g.get(piece, "")) & set("SH")]
        if good and bad:
            out.append((piece, good, bad))
    return out


def mdl_keep(grid: dict) -> dict:
    """{model: (keep, drop)}: drop = pieces called C or X on that model; keep = every other judged piece."""
    return {m: (sorted(p for p, c in g.items() if not set(c) & set("CX")), sorted(p for p, c in g.items() if set(c) & set("CX")))
            for m, g in grid.items()}


def mdl_pointless(grid: dict, order: list) -> list:
    """[(newer model, piece, older model, then, now)]: helped (S/H) on an older model, judged and flat or worse now."""
    names = [m for m, _, _ in order if m in grid]
    out = []
    for i, new in enumerate(names):
        for piece, now in sorted(grid[new].items()):
            if now in (".", "C", "X", "CX"):
                for old in names[:i]:
                    then = grid[old].get(piece, "")
                    if set(then) & set("SH") and not set(then) & set("CX"):
                        out.append((new, piece, old, then, now))
                        break
    return out


def mdl_log_new(found: list, existing: str, today: str) -> list:
    """Log lines for findings not yet logged (key: newer model + piece)."""
    have = {tuple(x.split(" | ")[1:3]) for x in existing.splitlines() if x.count(" | ") >= 4}
    return [f"{today} | {new} | {piece} | {old}:{then} | {new}:{now}" for new, piece, old, then, now in found if (new, piece) not in have]


def mdl_plan(day: str, title: str, why: str, series: list, extra: list = (), slug: str = "") -> str:
    """A tournament file as the ones in tournaments/open/ are written."""
    head = [f"# {day} {title}", f"why: {why}",
            "score: questions right (usage.txt checks), then cost. No verdict until 5 counted runs an arm (rule 2).",
            f"resume: python -B workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/{day}_{slug or title.split()[0].strip(":")}.txt",
            "status only: add --status. Runs resume from exams.txt; a worker restart costs only the run in flight."]
    tail = ["verdict: none yet. When status says DONE: a dated block in workshop/bench/PROOF.md naming this file, then git mv it to done/."]
    return "\n".join(head + list(extra) + [f"series: {s}" for s in series] + tail) + "\n"


def mdl_sheet(arg: str, rows: list) -> str:
    """A sheet path: the arg if a file, else the exam .toml named by it (or the sheet most models sat) under workshop/."""
    if arg and Path(arg).is_file():
        return str(arg)
    if not arg:
        seen = {}
        for r in rows:
            s = str(r.get("sheet") or "").split(" ")[0]
            if s.endswith(".toml") and r.get("model"):
                seen.setdefault(s, set()).add(r["model"])
        arg = max(seen, key=lambda s: (len(seen[s]), s)) if seen else ""
    hits = sorted(p for p in (GM / "workshop").rglob(arg) if "archived" not in p.parts) if arg else []
    return str(hits[0].relative_to(GM)).replace("\\", "/") if hits else arg


def mdl_series_line(sheet: str, model: str, arms: list, runs: int, since: str, repo: str = "") -> str:
    return f"--sheet {sheet} --model {model} --runs {runs} --since {since}" + (f" --repo {repo}" if repo else "") + "".join(f" --arm {a}" for a in arms)


def mdl_canary(rows: list, argv: list, today: str) -> tuple:
    opt = lambda f, d: argv[argv.index(f) + 1] if f in argv else d
    sheet = mdl_sheet(opt("--sheet", ""), rows)
    models = opt("--models", "").split(",") if opt("--models", "") else [m for m, _, _ in mdl_order(rows)]
    arms = opt("--arms", "").split(",") if opt("--arms", "") else ["bare"] + [a for a, _ in collections.Counter(
        str(r.get("arm")) for r in rows if "~" not in str(r.get("arm")) and "@" not in str(r.get("arm")) and r.get("arm") != "bare").most_common(1)]
    runs = int(opt("--runs", "5"))
    series = [mdl_series_line(sheet, m, arms, runs, today + "T00:00") for m in models]
    text = mdl_plan(today, "canary: the same exam, the same arms, every model, once a week",
                    "a fixed exam re-run weekly so a new model shows against old ones (modelsGHM watch names the pieces it made pointless).",
                    series, [f"arms: {', '.join(arms)} on {sheet}; after it runs: python -B workshop/bench/modelsGHM.py watch"], "canary")
    return text, today + "_canary.txt"


def mdl_git(repo: Path, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout


def mdl_shas(rows: list) -> list:
    """Per pieces_sha of one arm: {sha, n, right, cost, first, last}, oldest first (whole sessions)."""
    by = {}
    for r in rows:
        if r.get("pieces_sha") and r.get("t"):
            by.setdefault(r["pieces_sha"], []).append(r)
    out = []
    for sha, rs in by.items():
        ts = sorted(str(r["t"]) for r in rs)
        out.append({"sha": sha, "n": len(rs), "right": sum(r.get("verdict") == "RIGHT" for r in rs) / len(rs),
                    "cost": sum(r.get("cost_list_usd") or 0 for r in rs) / len(rs), "first": ts[0], "last": ts[-1]})
    return sorted(out, key=lambda d: d["first"])


def mdl_drop(shas: list, min_n: int = 3, right_drop: float = 0.2, cost_rise: float = 0.3):
    """The latest adjacent pair (before, after) with each side >= min_n runs and RIGHT down or cost up past the bars."""
    found = None
    for a, b in zip(shas, shas[1:]):
        if a["n"] >= min_n and b["n"] >= min_n and (a["right"] - b["right"] >= right_drop or (a["cost"] > 0 and b["cost"] / a["cost"] - 1 >= cost_rise)):
            found = (a, b)
    return found


def mdl_between(repo: Path, since: str, until: str) -> list:
    """[(sha, day, subject, files)] oldest first, commits in (since, until] that touched loadout/."""
    text = mdl_git(repo, "log", "--since=" + since, "--until=" + until, "--reverse", "--name-only", "--format=@%h|%cs|%s", "--", "loadout")
    out = []
    for line in text.splitlines():
        if line.startswith("@"):
            out.append([*line[1:].split("|", 2), []])
        elif line.strip() and out:
            out[-1][3].append(line.strip())
    return [tuple(x) for x in out]


def mdl_bisect(rows: list, arm: str, repo: Path, model: str = "") -> tuple:
    """(lines, plan dict or None). Plan: {before, after, commits, mid}."""
    mine = [r for r in rows if r.get("arm") == arm and (not model or r.get("model") == model)]
    shas = mdl_shas(mine)
    lines = [f"{arm}{' on ' + model if model else ''}: {len(mine)} sessions, {len(shas)} pieces_sha values"]
    lines += [f"  {s['sha']}  {s['first'][:16]}..{s['last'][:10]}  n={s['n']}  right {s['right']:.0%}  mean ${s['cost']:.2f}" for s in shas[-8:]]
    pair = mdl_drop(shas)
    if not pair:
        return lines + ["  no drop: no neighbouring pieces_sha pair (3+ runs each) lost 20 points RIGHT or cost 30% more"], None
    a, b = pair
    commits = mdl_between(repo, a["last"][:19], b["first"][:19])
    lines.append(f"  DROP between {a['sha']} (right {a['right']:.0%}, ${a['cost']:.2f}) and {b['sha']} (right {b['right']:.0%}, ${b['cost']:.2f})")
    lines.append(f"  {len(commits)} commits touched loadout/ between {a['last'][:16]} and {b['first'][:16]}:")
    lines += [f"    {c[0]} {c[1]} {c[2][:70]}  ({len(c[3])} files)" for c in commits[:25]]
    mid = commits[len(commits) // 2] if commits else None
    if mid:
        lines.append(f"  RUN NEXT: the arm at commit {mid[0]} (midpoint): worse than {a['sha']}'s runs -> the culprit is at or before it, else after it; halve again")
    else:
        lines.append("  no commit touched loadout/ in the window: the drop is not a piece change (model, exam or noise); nothing to bisect")
    return lines, {"before": a, "after": b, "commits": commits, "mid": mid}


def mdl_selftest() -> int:
    problems = []
    credit = creditGHM.load(HERE / "creditGHM.py", "credit_for_models")
    import random
    rng = random.Random(3)
    presets = {"P1": {"pieces": ["a", "b"]}, "P2": {"pieces": ["a", "c"]}, "P3": {"pieces": ["b", "c", "d"]}}
    rows = []
    for model, day, a_eff in (("haiku", "2026-11-01", -0.4), ("opus", "2026-12-01", 0.0)):
        for n in range(30):
            level = rng.uniform(-6, -3)
            for arm in ("bare", "P1", "P2", "P3", "P1~a"):
                on = credit.arm_pieces(arm, presets)
                for _ in range(2):
                    y = level + (a_eff if "a" in on else 0) + (0.3 if "c" in on and model == "haiku" else 0) + rng.gauss(0, 0.1)
                    rows.append({"arm": arm, "sheet": "s", "q": f"q{n}", "model": model, "t": day + "T10:00:00", "cost_list_usd": 2.718281828 ** y,
                                 "verdict": "RIGHT"})
    order = mdl_order(rows)
    if [m for m, _, _ in order] != ["haiku", "opus"]:
        problems.append(f"order wrong: {order}")
    grid = mdl_grid(rows, presets, credit)
    if "S" not in grid["haiku"].get("a", "") or grid["opus"].get("a") != ".":
        problems.append(f"a must save on haiku and be flat on opus: {grid['haiku'].get('a')} {grid['opus'].get('a')}")
    found = mdl_pointless(grid, order)
    if ("opus", "a", "haiku") not in [(f[0], f[1], f[2]) for f in found]:
        problems.append(f"a should be pointless on opus: {found}")
    if mdl_split({"m1": {"x": "S", "y": "S"}, "m2": {"x": "C", "y": "."}}) != [("x", ["m1"], ["m2"])]:
        problems.append("split must name x only")
    if mdl_keep({"m": {"x": "S", "y": "C", "z": "."}}) != {"m": (["x", "z"], ["y"])}:
        problems.append("keep/drop wrong")
    new = mdl_log_new(found, "", "2026-12-14")
    if not new or mdl_log_new(found, "\n".join(new), "2026-12-15"):
        problems.append("log must write each finding once")
    text, name = mdl_canary([{"model": "haiku", "t": "2026-11-01", "arm": "P1", "sheet": "x.toml h"}, {"model": "opus", "t": "2026-12-01", "arm": "bare"}],
                            ["--sheet", "x.toml", "--runs", "3"], "2026-12-14")
    if name != "2026-12-14_canary.txt" or text.count("series: ") != 2 or "--model opus" not in text or "--arm bare --arm P1" not in text or "--runs 3" not in text:
        problems.append(f"canary plan wrong: {text}")
    shas = [{"sha": "s1", "n": 5, "right": 1.0, "cost": 1.0, "first": "2026-12-01T00:00:00", "last": "2026-12-02T00:00:00"},
            {"sha": "s2", "n": 5, "right": 0.4, "cost": 1.0, "first": "2026-12-05T00:00:00", "last": "2026-12-06T00:00:00"},
            {"sha": "s3", "n": 1, "right": 0.0, "cost": 9.0, "first": "2026-12-09T00:00:00", "last": "2026-12-09T00:00:00"}]
    pair = mdl_drop(shas)
    if not pair or pair[1]["sha"] != "s2":
        problems.append(f"drop must be s1->s2, one-run s3 ignored: {pair}")
    with tempfile.TemporaryDirectory() as tmp:
        def git(day, *a):
            env = {"GIT_AUTHOR_DATE": day, "GIT_COMMITTER_DATE": day, "PATH": "/usr/bin:/bin:/usr/local/bin", "GIT_AUTHOR_NAME": "t",
                   "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
            subprocess.run(["git", "-C", tmp, *a], env=env, capture_output=True, check=True)
        git("2026-12-01T01:00:00", "init", "-q")
        for i, day in enumerate(("2026-12-03", "2026-12-04", "2026-12-05")):
            f = Path(tmp) / "loadout" / f"p{i}.py"
            f.parent.mkdir(exist_ok=True)
            f.write_text(str(i))
            (Path(tmp) / "other.txt").write_text(str(i))
            git(day + "T12:00:00", "add", "-A"); git(day + "T12:00:00", "commit", "-qm", f"c{i}")
        got = mdl_between(Path(tmp), "2026-12-02T00:00:00", "2026-12-04T23:00:00")
        if [c[2] for c in got] != ["c0", "c1"]:
            problems.append(f"between must give c0,c1 only: {got}")
        arm_rows = [{"arm": "P", "model": "m", "t": d + "T00:00:00", "pieces_sha": s, "verdict": v, "cost_list_usd": 1.0}
                    for d, s, v in (("2026-12-01", "s1", "RIGHT"),) * 3 + (("2026-12-05", "s2", "WRONG"),) * 3]
        lines, plan = mdl_bisect(arm_rows, "P", Path(tmp))
        if not plan or "RUN NEXT" not in "\n".join(lines):
            problems.append(f"bisect plan wrong: {lines}")
    print("\n".join("  " + p for p in problems) + ("\n" if problems else "") + "MODELS " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def mdl_load() -> tuple:
    armsm = creditGHM.load(HERE / "armsGHM.py", "arms_for_models")
    rows = armsm.whole_sessions(armsm.load())
    return rows, creditGHM.load(GM / "loadout" / "presets" / "presetGHM.py", "preset_for_models").presets(), creditGHM.load(HERE / "creditGHM.py", "credit_for_models")


def mdl_main(argv: list) -> int:
    if "--selftest" in argv:
        return mdl_selftest()
    cmd, rest = (argv[0] if argv else ""), argv[1:]
    opt = lambda f, d="": rest[rest.index(f) + 1] if f in rest else d
    today = date.today().isoformat()
    if cmd not in ("map", "watch", "canary", "bisect"):
        print(__doc__)
        return 2
    rows, presets, credit = mdl_load()
    if cmd == "canary":
        text, name = mdl_canary(rows, rest, today)
        if "--write" in rest:
            (OPEN / name).write_text(text, encoding="utf-8")
            print(f"wrote workshop/bench/tournaments/open/{name} (not run)")
        else:
            print(text, end="")
        return 0
    if cmd == "bisect":
        arm = next((a for a in rest if not a.startswith("--") and a != opt("--model")), "")
        lines, plan = mdl_bisect(rows, arm, GM, opt("--model"))
        print("\n".join(lines))
        if plan and plan["mid"] and "--write" in rest:
            sheet = mdl_sheet("", [r for r in rows if r.get("arm") == arm])
            series = [mdl_series_line(sheet, opt("--model") or "sonnet", [arm], 5, today + "T00:00", "../ghm-bisect")]
            extra = [f"checkout: git worktree add ../ghm-bisect {plan['mid'][0]}   (the midpoint; then run the series; halve again with the verdict)",
                     f"window: {plan['before']['sha']} (good) .. {plan['after']['sha']} (worse), {len(plan['commits'])} commits"]
            name = f"{today}_bisect-{arm.replace('~', '-').replace('@', '-')}.txt"
            (OPEN / name).write_text(mdl_plan(today, "bisect: " + arm, "a score moved between two pieces_sha values; find the commit", series, extra, name[11:-4]), encoding="utf-8")
            print(f"wrote workshop/bench/tournaments/open/{name} (not run)")
        return 0
    grid = mdl_grid(rows, presets, credit)
    order = mdl_order(rows)
    if cmd == "map":
        models = list(grid)
        print("piece".ljust(34) + "  ".join(m[:6].ljust(6) for m in models))
        for piece in sorted({p for g in grid.values() for p in g}, key=lambda p: ("".join(g.get(p, "") for g in grid.values()).count("?"), p)):
            print(piece[:33].ljust(34) + "  ".join(grid[m].get(piece, "-").ljust(6) for m in models))
        print("helps one model, hurts another:")
        print("\n".join(f"  {p}: helps {', '.join(g)}; hurts {', '.join(b)}" for p, g, b in mdl_split(grid)) or "  none")
        for m, (keep, drop) in mdl_keep(grid).items():
            print(f"preset for {m}: drop {', '.join(drop) or 'nothing'} ({len(keep)} pieces kept; text only, Max decides)")
        return 0
    found = mdl_pointless(grid, order)
    print("models by first row: " + ", ".join(f"{m} {d} ({n})" for m, d, n in order))
    print("\n".join(f"  {new}: {piece} helped on {old} ({then}), now {now}" for new, piece, old, then, now in found) or "  nothing made pointless")
    if "--log" in rest:
        new = mdl_log_new(found, WATCH.read_text(encoding="utf-8") if WATCH.is_file() else "", today)
        if new:
            with WATCH.open("a", encoding="utf-8") as f:
                f.write("\n".join(new) + "\n")
        print(f"logged {len(new)} new lines to workshop/bench/modelwatch.txt")
    return 0


if __name__ == "__main__":
    sys.exit(mdl_main(sys.argv[1:]))
