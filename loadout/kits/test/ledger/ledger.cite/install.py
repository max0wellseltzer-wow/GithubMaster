"""Every number tied to its row: a number written with its row's name is recomputed from that row before a commit.

    python <GithubMaster>/loadout/kits/test/ledger/ledger.cite/install.py <repo> [--usage <rows file> ...]
    python install.py --selftest

Copies cite_check.py to <repo>/.claude/hooks/ and adds one line to the repo's check list, so the gate runs it at
session end and before a commit. A tag follows its number: `0.356 {row 2026-11-24T07:26:37 race-denytools
cost_list_usd}`; the check finds the bench usage row by time and arm and refuses a number that is not that
row's field at the precision written. `cite_check.py --suggest <page>` proposes tags for a page and writes
nothing. Why: numbers on the wayfinder pages were copied by hand from rows, and a copied number drifts (F8:
docstring numbers on wrong rows); a tag makes the copy checkable by code.
Cost every session: nothing at start; one check run at session end and commit (0.09 s over this repo's 271
tracked .md and .py files, 2026-11-24).
Quality floor (the card's): 10 of 10 planted wrong numbers caught; 0 refusals on pages once tagged.
Kill test: tagging the existing pages takes more than one session.
Seen on real data, 2026-11-24, with copies in a scratch folder (no page here was changed): the 26 wayfinder pages
of first-whole-preset hold 823 numbers of three digits or more. --suggest found 323 that one master usage row
alone holds (424 with the richer rows of claude/wizardly-gates-l99u1d), in 1.5 s; 307 were tagged by a script
and the check then refused 0. One refusal before that was real: a tag put after the 312 inside "73,312". Of 10
wrong numbers planted among ticket 17's 188 tags (last digit changed), 10 were caught. So the kill test does not
fire for numbers that are a row's value. Not met, said plainly: the other 500 are sums, medians, ranges, percents
against bare or not bench numbers at all, and this form cannot tag them; the card's "every number names its
row" holds only for a row's own fields. Untagged numbers are never refused.
Measured: not measured on the bench (it changes no session). Safe to run again.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402

COMMAND = "python -S -B .claude/hooks/cite_check.py"
# Real, as committed: the race-denytools row of workshop/bench/usage.txt (fields cut) and its line in ticket 17.
ROW = {"t": "2026-11-24T07:26:37", "arm": "race-denytools", "model": "sonnet", "sheet": "wide-exam.toml a0e042b033ff",
       "q": "wide-four", "verdict": "RIGHT", "in": 44, "out": 8831, "cache_read": 728369, "cache_write": 48654,
       "cache_write_1h": 48654, "turns": 22, "tool_calls": 21, "wall_s": 103, "cost_list_usd": 0.35585089999999986}
LINE = "| `race-denytools` | yes | 0.356 | -25% | 48,654 | 728,369 | 8,831 | 22 | 103 | 21 | none | 2 | 0 |"


def install(repo: Path, usage: list[str] | None = None) -> list[str]:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cite_check.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((HERE / "cite_check.py").read_bytes())
    line = COMMAND + "".join(f' --usage "{u}"' for u in usage or [])
    listed = repo / "config" / "checks.txt"
    new = line not in (listed.read_text(encoding="utf-8") if listed.is_file() else "")
    # through the gate's own install: a line in the list alone never runs, nothing at session end reads it (live, 2026-12-11)
    settings_merge.piece(settings_merge.find_piece("gate.base") / "install.py").install(repo, [line], by="ledger.cite")
    return [line] * new


def selftest() -> int:
    import subprocess
    import tempfile
    import cite_check as cite
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["the check line is missing or written twice"] * (
        (repo / "config" / "checks.txt").read_text(encoding="utf-8").count(COMMAND) != 1)
    bad += ["the gate is not wired: the check line would never run at session end"] * (
        "check_gate.py" not in (repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    keyed = {(ROW["t"], ROW["arm"]): [ROW]}
    tags = cite.suggest(LINE, keyed)
    tagged = LINE
    for tag in tags:
        written, name = tag.split(": ", 1)[1].split(" ", 1)
        tagged = tagged.replace(f" {written} ", f" {written} {name} ", 1)
    bad += [f"--suggest gave {len(tags)} tags, not the line's 5 numbers of three digits or more"] * (len(tags) != 5)
    bad += [f"the tagged line was refused: {cite.faults(tagged, keyed)}"] * bool(cite.faults(tagged, keyed))
    planted = [m for m in cite.TAG.finditer(tagged)]
    wrong = [tagged[:m.start(1)] + w + tagged[m.end(1):] for m in planted
             for w in (m.group(1)[:-1] + str((int(m.group(1)[-1]) + 1) % 10), m.group(1) + "1")]
    caught = sum(bool(cite.faults(text, keyed)) for text in wrong)
    bad += [f"{caught} of {len(wrong)} planted wrong numbers caught"] * (caught != len(wrong) or len(wrong) != 10)
    bad += ["a tag naming no row was passed"] * (not cite.faults(f"1 {{row {ROW['t'][:10]}T00:00:00 x turns}}", keyed))
    bad += ["a tag on a field that is not a number was passed"] * (not cite.faults(f"0 {{row {ROW['t']} {ROW['arm']} model}}", keyed))
    twice = {(ROW["t"], ROW["arm"]): [ROW, ROW]}
    bad += ["a tag naming two rows was passed"] * (not cite.faults(f"22 {{row {ROW['t']} {ROW['arm']} turns}}", twice))
    resumed = {**ROW, "phase": 2}
    damaged = [json.dumps(ROW)[:-9].encode(), b'{"t": "\xff"}', b"\xff\xfe", b"[1]"]   # cut short, not UTF-8, not a row
    (repo / "usage.txt").write_bytes(b"\n".join([json.dumps(ROW).encode(), json.dumps(resumed).encode(), *damaged]))
    read = cite.rows([repo / "usage.txt"])
    bad += [f"rows were not read from a usage file, or a damaged line was kept: {list(read)}"] * (
        read != {**keyed, (ROW["t"], ROW["arm"] + "#2"): [resumed]})
    shared = {**keyed, ("2026-11-24T00:00:00", "other"): [{**ROW, "t": "2026-11-24T00:00:00", "arm": "other"}]}
    bad += ["--suggest tagged a number two rows hold"] * bool(cite.suggest("48,654 tokens", shared))
    again = install(repo)
    bad += [f"install again added {again}"] * bool(again)
    bad += ["the first install did not say it added the one check line"] * (install(Path(tempfile.mkdtemp())) != [COMMAND])
    bad += ["install did not copy cite_check.py as it is"] * (
        not (repo / ".claude" / "hooks" / "cite_check.py").is_file() or (repo / ".claude" / "hooks" / "cite_check.py").read_bytes() != (HERE / "cite_check.py").read_bytes())
    run = lambda *w: subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "cite_check.py"), *w], cwd=repo, capture_output=True, text=True, timeout=60)  # noqa: E731
    (repo / "workshop" / "bench" / "usage.d").mkdir(parents=True)        # the default log: one file per row (rowsGHM)
    (repo / "workshop" / "bench" / "usage.d" / "20261124T072637Z_a.txt").write_text(json.dumps(ROW) + "\n", encoding="utf-8")
    tag = "{row 2026-11-24T07:26:37 race-denytools cost_list_usd}"
    (repo / "ok.md").write_text(f"first\n0.356 {tag} dollars\n", encoding="utf-8")
    (repo / "wrong.md").write_text(f"first\nsecond\n0.999 {tag} dollars\n", encoding="utf-8")
    good, bogus = run("ok.md"), run("wrong.md")
    bad += [f"a right tag on the default usage file: {good.returncode} {good.stdout!r}"] * (good.returncode != 0 or good.stdout.strip() != "CITE OK (1 files; every tagged number is its row's)")
    bad += [f"a wrong tag: {bogus.returncode} {bogus.stdout!r}"] * (bogus.returncode != 1 or not bogus.stdout.startswith("wrong.md line 3: 0.999 is not 2026-11-24T07:26:37 race-denytools cost_list_usd, which is 0.35585"))
    (repo / "page.md").write_text("The run cost 48,654 tokens and 5 turns.\n", encoding="utf-8")
    sug = run("--suggest", "page.md")
    bad += [f"--suggest: {sug.stdout!r}"] * (sug.returncode != 0 or sug.stdout.strip() != "line 1: 48,654 {row 2026-11-24T07:26:37 race-denytools cache_write}")
    (repo / "plain.md").write_text("nothing to tag here, only 7 and 12.\n", encoding="utf-8")
    bad += ["--suggest on a page with nothing to tag"] * ("no number on that page is one row's alone" not in run("--suggest", "plain.md").stdout)
    subprocess.run(["git", "init", "-q"], cwd=repo, capture_output=True)
    subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "add", "-A"], cwd=repo, capture_output=True)
    tracked = run()
    bad += [f"with no path the checked files are the tracked .md and .py ones: {tracked.stdout[:120]!r}"] * (tracked.returncode != 1 or "wrong.md line 3" not in tracked.stdout)
    (repo / "claims.jsonl").write_text('{"id":"c1","claim":"fast on linux","limit":"only on linux"}\n{"id":"c2","claim":"works"}\n'
                                       '{"id":"c3","source":"src.txt","date":"2020-01-01"}\n{"id":"c4","source":"old.txt","date":"2099-01-01"}\n', encoding="utf-8")
    (repo / "src.txt").write_text("x", encoding="utf-8")
    (repo / "old.txt").write_text("x", encoding="utf-8")
    q1, q2 = run("--quote", "c1", "claims.jsonl"), run("--quote", "c2", "claims.jsonl")
    bad += [f"--quote: {q1.stdout!r}"] * (q1.stdout.strip() != "c1: fast on linux | limit: only on linux")
    bad += [f"--quote with no limit: {q2.stdout!r}"] * (q2.stdout.strip() != "c2: works | limit: NO LIMIT")
    lin = run("--lineage", "claims.jsonl")
    bad += [f"--lineage: {lin.returncode} {lin.stdout!r}"] * (lin.returncode != 1 or "c3: src.txt written" not in lin.stdout or "c4" in lin.stdout)
    import datetime
    import os
    none = run("--quote", "c9", "claims.jsonl")
    bad += [f"--quote of an id no row has: {none.returncode} {none.stdout!r}"] * (none.returncode != 1 or none.stdout.strip() != "no row c9")
    (repo / "cut.jsonl").write_text('{"id":"c0","cla\n[1]\n{"id":"c1","claim":"fast","limit":"here"}\n', encoding="utf-8")
    cut = run("--quote", "c1", "cut.jsonl")
    bad += [f"--quote in a ledger with a damaged line: {cut.stdout!r}"] * (cut.stdout.strip() != "c1: fast | limit: here")
    (repo / "day.jsonl").write_text('{"id":"d1","source":"src.txt","date":"2026-01-02"}\n', encoding="utf-8")
    for day, wanted in ((2, 0), (3, 1)):                # a date alone ends that day: written on it is not after it
        noon = datetime.datetime(2026, 1, day, 12).timestamp()
        os.utime(repo / "src.txt", (noon, noon))
        aged = run("--lineage", "day.jsonl")
        bad += [f"--lineage, a row of January 2 and its source written January {day}: {aged.returncode} {aged.stdout!r}"] * (aged.returncode != wanted)
    for item in bad:
        print("  " + item)
    print("LEDGER CITE FAILED" if bad else f"LEDGER CITE OK (a real line tagged and passed, {len(wrong)} of {len(wrong)} planted wrong numbers caught)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--usage", action="append", metavar="PATH", help="a bench usage file the tags name rows of; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    added = install(a.repo, a.usage)
    print("ledger.cite installed" + (f"; {len(added)} check line added" if added else ""))
