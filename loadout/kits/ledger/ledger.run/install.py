"""Every test run recorded where the repo keeps it: one command writes the arm, the task, the model, the run's row,
the path of its transcript and what was decided from it.

    python <GithubMaster>/loadout/kits/ledger/ledger.run/install.py <repo>
    python install.py --selftest

Copies ledger_run.py to <repo>/.claude/hooks/ (its docstring is the two commands, add and show, and what names a
row), installs memory.changelog beside it (the file form and its checker), and registers ledger/ as the piece's
own folder: one line in config/allowed-new.txt, so a layout guard lets the ledger be made there, and, where the
workspace's root has a README.md, one line in it that names the folder. Why: a result that lives only in a
session is lost with it (Max, 2026-11-24: "Record your tests well to it would be a shame to loose this memory"),
and a bench row alone does not say what was decided from it or where its transcript is. With `--usage` the cost
and verdict come from the bench's row, never from a typed number.

nearest: the bench's usage.txt (one line a question a run); delta: one standing line an arm with what was decided,
a change log beneath it, and `show --asof <date>`.
Cost every session: none. No hook, no setting, nothing read at start; one process a recorded run.
Quality floor, written before testing (card 001 of ticket 19): "no run is recorded twice and none is lost: 200
adds from two processes at once give 200 lines."
Measured (the selftest): 200 runs added by two writers started together on one arm leave runs=200 and 200 rows in
the log; the same row a second time is refused, by the duplicate check and by nothing else. Measured once by hand
(cloud, 2026-11-24): every row of this repo's workshop/bench/usage.txt was added to a scratch ledger; the count is
in ticket 19 under "Built so far". Not measured: whether a session answers "which run decided X" better from the
ledger than from usage.txt (the card's kill test); no bench row exists. Not tested on Windows.
Safe to run again: the copies in the workspace are replaced by these.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "ledger_run.py"
FORM = G / "kits" / "memory" / "memory.changelog" / "install.py"


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir() or not (HERE / NAME).is_file():
        raise SystemExit(f"REFUSED: {repo} is not a folder, or {NAME} is missing from this piece. Nothing was written.")
    settings_merge.piece(FORM).install(repo)
    dest = repo / ".claude" / "hooks" / NAME
    shutil.copyfile(HERE / NAME, dest)
    settings_merge.allow_new(repo, ["ledger/*"], "ledger.run")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    allowed = (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8")
    bad += ["a second install registered the ledger folder twice"] * (allowed.count("ledger/*") != 1)
    try:
        install(repo / "no" / "such")
        bad.append("a repo path that is no folder was installed into")
    except SystemExit:
        bad += ["a refused install still made the folder"] * (repo / "no").exists()
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)  # noqa: E731
    said = lambda done: done.stdout + done.stderr  # noqa: E731
    ledger, usage = repo / "ledger" / "runs.md", repo / "usage.txt"
    row = lambda t, verdict, cost, **more: {"t": t, "arm": "bare", "model": "sonnet", "q": "wide", "verdict": verdict,  # noqa: E731
                                            "cost_list_usd": cost, **more}
    rows = [row("2026-11-20T00:00:00", "RIGHT", 0.5), row("2026-11-20T01:00:00", "WRONG", 0.25), row("2026-11-20T02:00:00", "RIGHT", 0.75),
            row("2026-11-20T03:00:00", "RIGHT", 0.1, phase=1), row("2026-11-20T03:00:00", "RIGHT", 0.2, phase=2),   # one t, two rows
            row("2026-11-20T04:00:00", "RIGHT", None), row("2026-11-20T05:00:00", "NO KEY", 0.3)]
    usage.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    base = ["add", "--arm", "bare", "--task", "wide", "--model", "sonnet", "--transcript", "t.jsonl"]
    swap = lambda old, new: [new if w == old else w for w in base]  # noqa: E731
    real = repo / "real.jsonl"
    real.write_text("{}\n", encoding="utf-8")
    for n in range(3):
        done = run(*(base if n else swap("t.jsonl", str(real))), "--row", rows[n]["t"], "--usage", str(usage), "--date", f"2026-11-2{n}",
                   *(["--decided", "bare is the control"] if n == 2 else []))
        bad += [f"add {n} failed: {said(done)}"] * (done.returncode != 0)
        bad += [f"add {n}: the note about a transcript not on this machine is wrong: {done.stdout.strip()}"] * (
            ("not on this machine" in done.stdout) != bool(n))
    shown = run("show").stdout
    for want in ("wide/sonnet/bare", "runs=3", "right=2", "cost_min=0.2500", "cost_max=0.7500", "decided=bare is the control",
                 "last_row=2026-11-20T02:00:00"):
        bad += [f"after three runs `show` lacks {want}: {shown.strip()}"] * (want not in shown)
    early = run("show", "--asof", "2026-11-20").stdout
    bad += [f"`show --asof` the first day is not one run: {early.strip()}"] * ("runs=1" not in early or "decided" in early)
    bad += ["the ledger default is not <repo>/ledger/runs.md"] * (not ledger.is_file())

    # Each refusal, by its own reason: the dates are in order, so nothing else can be what refuses.
    late = ["--date", "2026-11-23"]
    refusals = {
        "one row recorded twice": (run(*base, "--row", rows[0]["t"], "--usage", str(usage), *late), "already recorded"),
        "an arm that differs from the row": (run(*swap("bare", "lean-long"), "--row", rows[1]["t"], "--usage", str(usage), *late), "has 0 rows"),
        "a model that differs from the row": (run(*swap("sonnet", "opus"), "--row", rows[1]["t"], "--usage", str(usage), *late), "has 0 rows"),
        "a task that differs from the row": (run(*swap("wide", "narrow"), "--row", rows[1]["t"], "--usage", str(usage), *late), "has 0 rows"),
        "a row the usage file lacks": (run(*base, "--row", "nope", "--usage", str(usage), *late), "No row has that t"),
        "a t that stands on two rows, with no phase": (run(*base, "--row", rows[3]["t"], "--usage", str(usage), *late), "Give --phase"),
        "a row with no cost": (run(*base, "--row", rows[5]["t"], "--usage", str(usage), *late), "has no cost"),
        "a typed cost beside a usage file": (run(*base, "--row", rows[1]["t"], "--usage", str(usage), "--cost", "9", *late), "leave --cost"),
        "a run with no cost and no usage file": (run(*base, "--row", "r9", *late), "give --usage"),
        "a misspelled option": (run(*base, "--row", "r9", "--cost", "1", "--verdikt", "RIGHT"), "unrecognized arguments"),
        "a verdict the bench does not write": (run(*base, "--row", "r9", "--cost", "1", "--verdict", "OK"), "invalid choice"),
        "a cost that is not a number": (run(*base, "--row", "r9", "--cost", "nan", "--verdict", "RIGHT", *late), "zero or more"),
        "a cost below zero": (run(*base, "--row", "r9", "--cost=-1", "--verdict", "RIGHT", *late), "zero or more"),
        "a model with a / in it": (run(*swap("sonnet", "a/b"), "--row", "r9", "--cost", "1", "--verdict", "RIGHT", *late), "holds a /"),
        "a row with a space in it": (run(*base, "--row", "r 9", "--cost", "1", "--verdict", "RIGHT", *late), "holds a space"),
    }
    for what, (done, reason) in refusals.items():
        bad += [f"{what}: exit {done.returncode}, said {said(done).strip()[-150:]!r}"] * (
            done.returncode == 0 or reason not in said(done) or "Traceback" in said(done))
    bad += ["a refused add changed the ledger"] * (run("show").stdout != shown)
    fresh = repo / "ledger" / "fresh.md"
    run(*base, "--row", "r1", "--cost", "1", "--verdict", "RIGHT", "--decided", "lean > bare", "--ledger", str(fresh))
    bad += ["a refused add left an empty ledger behind"] * fresh.exists()

    # What must go through: both phases of one t, a row whose name starts another's, a verdict that is not RIGHT.
    for phase in ("1", "2"):
        done = run(*base, "--row", rows[3]["t"], "--phase", phase, "--usage", str(usage), *late)
        bad += [f"phase {phase} of a doubled t was refused: {said(done)}"] * (done.returncode != 0)
    bad += ["a phase recorded once was recorded again"] * (
        "already recorded" not in said(run(*base, "--row", rows[3]["t"], "--phase", "1", "--usage", str(usage), *late)))
    for name in ("r2b", "r2"):
        done = run(*base, "--row", name, "--cost", "0.5", "--verdict", "RIGHT", *late)
        bad += [f"row {name} was refused (a name that starts another's is another row): {said(done)}"] * (done.returncode != 0)
    done = run(*base, "--row", rows[6]["t"], "--usage", str(usage), *late)
    bad += [f"a NO KEY row was refused: {said(done)}"] * (done.returncode != 0)
    final = run("show").stdout
    bad += [f"after 8 runs, 6 of them right: {final.strip()}"] * ("runs=8" not in final or "right=6" not in final or "cost_min=0.1000" not in final)
    check = subprocess.run([sys.executable, "-S", "-B", str(tool.parent / "changelog.py"), "check", str(ledger)], capture_output=True, text=True)
    bad += [f"the ledger fails its own form: {check.stdout.strip()}"] * (check.returncode != 0)

    # The floor: 200 adds from two processes started together, on ONE arm of a ledger that does not exist yet.
    both, go = repo / "ledger" / "two-writers.md", repo / "go"
    script = ("import sys, time, pathlib; sys.path.insert(0, sys.argv[1]); import ledger_run\n"
              "while not pathlib.Path(sys.argv[4]).exists(): time.sleep(0.001)\n"
              "for n in range(100): ledger_run.add(sys.argv[2], 'bare', 'wide', 'sonnet', sys.argv[3] + str(n), 't.jsonl', 0.5, 'RIGHT')")
    writers = [subprocess.Popen([sys.executable, "-S", "-B", "-c", script, str(tool.parent), str(both), who, str(go)]) for who in "ab"]
    go.touch()
    codes = [w.wait() for w in writers]
    after = run("show", "--ledger", str(both)).stdout
    lines = [line for line in both.read_text(encoding="utf-8").split("\n") if "|runs|" in line and not line.startswith("item|")] if both.is_file() else []
    bad += [f"a writer failed (exit codes {codes})"] * any(codes)
    bad += [f"two writers of 100 runs each: {after.strip()[:120]}"] * ("runs=200" not in after or "right=200" not in after)
    bad += [f"two writers of 100 runs each left {len(lines)} run lines in the log, {len({line.split('|')[4] for line in lines})} of them distinct"] * (
        len(lines) != 200 or len({line.split("|")[4].split(" ")[0] for line in lines}) != 200)

    for item in bad:
        print("  " + item)
    print("LEDGER RUN FAILED" if bad else f"LEDGER RUN OK (8 runs from a usage file and by hand; {len(refusals)} refusals each by its own reason; "
          "200 of 200 runs from two writers)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"ledger.run installed: {install(a.repo)}")
