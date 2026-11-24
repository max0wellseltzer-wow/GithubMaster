"""Every test run recorded where the repo keeps it: one command writes the arm, the task, the model, the run's row,
the path of its transcript and what was decided from it.

    python <GithubMaster>/loadout/kits/ledger/ledger.run/install.py <repo>
    python install.py --selftest

Copies ledger_run.py to <repo>/.claude/hooks/ (its docstring is the two commands, add and show), installs
memory.changelog beside it (the file form and its checker), and registers ledger/ as the piece's own folder so a
layout guard lets the ledger be made there. Why: a result that lives only in a session is lost with it (Max,
2026-11-24: "Record your tests well to it would be a shame to loose this memory"), and a bench row alone does
not say what was decided from it or where its transcript is. With `--usage` the cost and verdict come from the
bench's row, never from a typed number.

nearest: the bench's usage.txt (one line a question a run); delta: one standing line an arm with what was decided,
a change log beneath it, and `show --asof <date>`.
Cost every session: none. No hook, no setting, nothing read at start; one process a recorded run.
Quality floor, written before testing (card 001 of ticket 19): no run is recorded twice and none is lost; 200
adds from two processes at once give 200 runs.
Measured (the selftest): 200 of 200 from two writers on one arm; a second add of one row refused. Not measured:
whether a session answers "which run decided X" better from the ledger than from usage.txt (the card's kill
test); no bench row exists.
Safe to run again.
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
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)  # noqa: E731
    ledger, usage = repo / "ledger" / "runs.md", repo / "usage.txt"
    rows = [{"t": f"2026-11-24T0{n}:00:00", "arm": "bare", "model": "sonnet", "q": "wide", "verdict": v, "cost_list_usd": c}
            for n, (v, c) in enumerate([("RIGHT", 0.5), ("WRONG", 0.25), ("RIGHT", 0.75)])]
    usage.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    base = ["add", "--arm", "bare", "--task", "wide", "--model", "sonnet", "--transcript", "t.jsonl"]
    for n, row in enumerate(rows):
        done = run(*base, "--row", row["t"], "--usage", str(usage), "--date", f"2026-11-2{n + 4}",
                   *(["--decided", "bare is the control"] if n == 2 else []))
        bad += [f"add {n} failed: {done.stdout}{done.stderr}"] * (done.returncode != 0)
    shown = run("show").stdout
    for want in ("wide/sonnet/bare", "runs=3", "right=2", "cost_min=0.2500", "cost_max=0.7500", "decided=bare is the control",
                 "last_row=2026-11-24T02:00:00"):
        bad += [f"after three runs `show` lacks {want}: {shown.strip()}"] * (want not in shown)
    early = run("show", "--asof", "2026-11-24").stdout
    bad += [f"`show --asof` the first day is not one run: {early.strip()}"] * ("runs=1" not in early or "decided" in early)
    bad += ["the ledger default is not <repo>/ledger/runs.md"] * (not ledger.is_file())
    bad += ["one row was recorded twice"] * (run(*base, "--row", rows[0]["t"], "--usage", str(usage)).returncode == 0)
    bad += ["an arm that differs from the row was accepted"] * (
        run(*[w if w != "bare" else "lean-long" for w in base], "--row", rows[1]["t"], "--usage", str(usage)).returncode == 0)
    bad += ["a row the usage file lacks was accepted"] * (run(*base, "--row", "nope", "--usage", str(usage)).returncode == 0)
    bad += ["a run with no cost and no usage file was accepted"] * (run(*base, "--row", "r9").returncode == 0)
    bad += ["a misspelled option was accepted"] * (run(*base, "--row", "r9", "--cost", "1", "--verdikt", "RIGHT").returncode == 0)
    bad += ["a verdict that is neither RIGHT nor WRONG was accepted"] * (run(*base, "--row", "r9", "--cost", "1", "--verdict", "OK").returncode == 0)
    check = subprocess.run([sys.executable, "-S", "-B", str(tool.parent / "changelog.py"), "check", str(ledger)], capture_output=True, text=True)
    bad += [f"the ledger fails its own form: {check.stdout.strip()}"] * (check.returncode != 0)

    # The floor: 200 adds from two processes at once, on ONE arm of a ledger that does not exist yet, give 200 runs.
    both = repo / "ledger" / "two-writers.md"
    script = ("import sys; sys.path.insert(0, sys.argv[1]); import ledger_run\n"
              "for n in range(100): ledger_run.add(sys.argv[2], 'bare', 'wide', 'sonnet', sys.argv[3] + str(n), 't.jsonl', 0.5, 'RIGHT')")
    writers = [subprocess.Popen([sys.executable, "-S", "-B", "-c", script, str(tool.parent), str(both), who]) for who in "ab"]
    codes = [w.wait() for w in writers]
    after = run("show", "--ledger", str(both)).stdout
    bad += [f"a writer failed (exit codes {codes})"] * any(codes)
    bad += [f"two writers of 100 runs each: {after.strip()[:120]}"] * ("runs=200" not in after or "right=200" not in after)

    for item in bad:
        print("  " + item)
    print("LEDGER RUN FAILED" if bad else "LEDGER RUN OK (3 runs from a usage file; 200 of 200 runs from two writers; one row never twice)")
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
