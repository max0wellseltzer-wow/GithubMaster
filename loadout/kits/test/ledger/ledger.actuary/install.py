"""ledger.actuary: How often did claims of this kind hold, from past ledger rows.

    python <GithubMaster>/loadout/kits/test/ledger/ledger.actuary/install.py <repo>
    python install.py --selftest

Copies actuary.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/actuary.py KIND [config/tries.jsonl]   rows {kind, held}; held/total for the kind and its 2 nearest kinds; says thin under 20 rows. Used by a rule line, not a hook.
Why: card 112 (bred from `actuarial-scientist` x `ledger.tries`): before trusting a new claim, a session can ask how often claims of its kind stood, from rows instead of a feeling. It reads and prints only; the one write is the copy.
Builds the core only: kinds are matched by spelling, and the rate is held/total of the rows, no model.
Cost every session: 0 at start; no hook is wired; one run a question. Stacks on anything. Safe to run again.
Measured: not measured (it changes no session).
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "actuary.py"


def install(repo: Path) -> None:
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder")
    settings_merge.place(HERE, repo, SCRIPT)


def selftest() -> int:
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / SCRIPT), "--selftest"], capture_output=True, text=True)
    bad = [f"the tool's own selftest failed: {ran.stdout[-200:]}"] * (ran.returncode != 0)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        install(repo)
        bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / SCRIPT).is_file())
    for item in bad:
        print("  " + item)
    print("ledger.actuary FAILED" if bad else "ledger.actuary OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.actuary installed")
