"""The bench ledger: every measured run kept as one durable line a person can read, and summed per arm.

    python <GithubMaster>/loadout/kits/ledger/ledger.record/install.py <repo>
    python install.py --selftest

Copies ledger_record.py to .claude/hooks/ (a tool; no hook is wired, no settings change) and names it in
that folder's README where there is one. Then
`python .claude/hooks/ledger_record.py record <usage.txt> <ledger.md>` appends a line for every bench row the ledger
lacks, and `summary <ledger.md>` prints runs, right and min-median-max usd per (sheet, model, task, arm).
Why: usage.txt rows are 700-byte JSON no one reads and a rerun's file can be replaced; a decision to keep a piece
should rest on every run ever made, about 120 bytes each, never rewritten.
Cost every session: 0 bytes read at start, 0 hook runs; it runs only when called.
Quality floor: it must lose no run. Every well-formed row of the usage file is in the ledger after `record`
(0 missing, checked on this repo's own workshop/bench/usage.txt), and no earlier ledger line ever changes.
Not measured on the bench: it saves no tokens itself; it keeps the proof of what does.
Its selftest runs first and a failing tool is not installed. Refuses a <repo> that is not a folder. Safe to run again.
"""

import argparse
import contextlib
import io
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE)]
import settings_merge  # noqa: E402
import ledger_record  # noqa: E402


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"ledger.record: {repo} is not a folder; nothing installed")
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        failed = ledger_record.selftest()
    if failed:
        raise SystemExit("ledger.record: its selftest failed; nothing installed\n" + said.getvalue())
    dest = repo / ".claude" / "hooks" / "ledger_record.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "ledger_record.py", dest)
    settings_merge.name_in_readme(repo, ".claude/hooks/ledger_record.py", "kits/ledger/ledger.record")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        repo = Path(folder)
        first = install(repo).read_bytes()
        alone = subprocess.run([sys.executable, "-S", "-B", str(install(repo)), "selftest"], capture_output=True, text=True, cwd=repo)
        bad = ["the second install changed the tool"] * (install(repo).read_bytes() != first)
        bad += ["the copied tool does not pass alone: " + alone.stdout + alone.stderr] * (alone.returncode != 0)
        try:
            install(repo / "absent")
            bad.append("a missing repo was not refused")
        except SystemExit:
            bad += ["the refusal wrote into the missing repo"] * (repo / "absent").exists()
    print("\n".join("  " + item for item in bad) if bad else alone.stdout.strip().splitlines()[-1])
    return 1 if bad else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not args.repo:
        parser.error("give the workspace folder, or --selftest")
    install(args.repo)
    print("ledger.record installed")
