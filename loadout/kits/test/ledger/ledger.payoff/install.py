"""ledger.payoff: Cost per catch by task kind from a tries ledger.

    python -B install.py <repo>          copies payoff.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

`python .claude/hooks/payoff.py LEDGER` reads JSON lines (kind, tokens, caught), prints tokens per catch by task
kind and the kinds that caught nothing. Card 105, bred from `verifier-payoff-ledger` x `ledger.tries`
(heterosis). Builds the core only: the ledger is its own small JSON-lines file, since ledger.tries has no
catches column here; no hook is wired.
Why: verifier runs cost tokens, and only a per-kind cost per catch says which to keep or cut.
Cost every session: nothing at start, no hook; it runs only when asked.
Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, "payoff.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        tool = install(repo)
        install(repo)
    except SystemExit as stop:
        print(f"install refused: {stop}")
        return 1
    bad += ["payoff.py not copied"] * (not tool.is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "--selftest"], capture_output=True, text=True)
    bad += ["payoff selftest failed"] * (done.returncode != 0 or "PAYOFF OK" not in done.stdout)
    for item in bad:
        print("  " + item)
    print("ledger.payoff FAILED" if bad else "ledger.payoff OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.payoff installed")
