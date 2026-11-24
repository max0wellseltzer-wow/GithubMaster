"""Keep every test run: one command records a run and what was decided from it, in a file the repo keeps.

    python <GithubMaster>/loadout/kits/ledger/ledger.record/install.py <repo>
    python install.py --selftest

Copies ledger.py to <repo>/.claude/hooks/ and names config/ledger.md as a file the repo may hold. `ledger.py add`
records a run (task, model, arm, verdict, dollars, transcript path, the row), `decide` records what was decided
and refuses a changed decision that gives no reason, `from-usage` takes every row of a bench usage file (sheet label and machine stay in the task's name, so rounds
are never pooled). The
file is indra's codebook form: an append-only log, and above it one current line an arm, rewritten from the log.
Why: a result that lives only in a session is lost with it (Max, 2026-11-24: "Record your tests well").
Cost every session: nothing is read at start and no hook is wired; the file is read only when someone asks.
Quality floor: 100 of 100 rows written by two writers at once are read back, none twice (the selftest runs it).
Kill test: one row lost or doubled there. Measured: not measured on the bench (it changes no session).
Safe to run again.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = "config/ledger.md"


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "ledger.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "ledger.py", dest)
    settings_merge.allow_new(repo, [FILE], "ledger.record")
    return dest


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    allowed = (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8")
    bad += ["the ledger file is allowed twice"] * (allowed.count(FILE) != 1)

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-S", "-B", str(tool), *args], cwd=repo, capture_output=True, text=True)

    def writer(arm: str) -> subprocess.Popen:      # 50 runs from one process, while another does the same
        code = (f"import sys; sys.argv=['x']; sys.path.insert(0, {str(tool.parent)!r}); import ledger\n"
                f"for i in range(50): ledger.main(['add','--task','t','--model','m','--arm',{arm!r},"
                "'--verdict','RIGHT','--usd',str(i/100),'--date',f'2026-01-01T00:00:{i:02d}'])")
        return subprocess.Popen([sys.executable, "-B", "-c", code], cwd=repo, stdout=subprocess.DEVNULL)

    pair = [writer("one"), writer("two")]
    bad += ["a writer failed"] * any(p.wait() for p in pair)
    text = (repo / FILE).read_text(encoding="utf-8")
    log = [line for line in text.splitlines() if "|run|" in line]
    bad += [f"two writers at once: {len(log)} rows kept of 100"] * (len(log) != 100)
    bad += ["a row was written twice"] * (len(set(log)) != len(log))
    bad += ["L1 does not hold one line an arm"] * (text.count("] runs 50; right 50;") != 2)
    bad += ["L0 does not count the runs"] * ("100 runs, 2 arms" not in text)
    bad += ["the same run was added again"] * ("0 row added" not in run(
        "add", "--task", "t", "--model", "m", "--arm", "one", "--verdict", "RIGHT", "--usd", "0.0", "--date", "2026-01-01T00:00:00").stdout)
    bad += ["a verdict that is neither RIGHT nor WRONG was accepted"] * (run(
        "add", "--task", "t", "--model", "m", "--arm", "one", "--verdict", "MAYBE").returncode == 0)
    key = ["--task", "t", "--model", "m", "--arm", "one"]
    run("decide", *key, "--decided", "keep", "--date", "2026-01-02")
    bad += ["a changed decision with no reason was accepted"] * (run("decide", *key, "--decided", "cut").returncode == 0)
    run("decide", *key, "--decided", "cut", "--because", "COSTS", "--date", "2026-01-03")
    shown = run("show").stdout
    bad += ["the old decision is not kept as was ... until ... because"] * (
        "decided cut since 2026-01-03; was keep until 2026-01-03 because COSTS" not in shown)
    usage = repo / "usage.txt"
    usage.write_text('{"t": "2026-01-05T00:00:00", "arm": "bare", "model": "m", "sheet": "s.toml abc", "q": "q1", '
                     '"verdict": "WRONG", "cost_list_usd": 0.5}\n', encoding="utf-8")
    run("from-usage", "usage.txt")
    bad += ["a bench usage row was not taken, or taken twice"] * (
        "0 rows added" not in run("from-usage", "usage.txt").stdout or "[s.toml@abc:q1@cloud|m|bare] runs 1; right 0" not in run("show").stdout)
    for item in bad:
        print("  " + item)
    print("LEDGER RECORD FAILED" if bad else "LEDGER RECORD OK (100 rows from two writers, decisions, a usage file)")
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
    install(a.repo)
    print("ledger.record installed")
