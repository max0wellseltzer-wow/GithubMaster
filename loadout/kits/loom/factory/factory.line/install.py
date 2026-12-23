"""factory.line: The ticket line: a GitHub issue labelled factory becomes a job whose every step is an event in an append-only ledger on the issue, and one pure function says what happens next.

    python -B install.py <repo>          copies factory.py (and hookkit.py) to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: Max, 2026-12-23, on Marshal Factory V2 (a ticket in, an isolated agent, a proved PR, merged or rolled back, the
owner asked when unclear, hosted on a paid cloud): "distill the spirit of the software factory this guy apparently
built and build one that is 3 times better because of how well it uses and networks within GHM for free or at very
little cost". That factory's queue, event store, reconciler and dashboard are a database and services that run and
bill all day. This piece keeps the same promises with nothing running between events: the issue is the ticket, one
comment on it is the ledger, its label is the stage, and `factory.py plan` derives the next step from the ledger
alone, so a crash, a lost event or a year's wait loses nothing (factory.py's docstring has the whole design).
What it adds: .claude/hooks/factory.py and .claude/hooks/hookkit.py. No hook, no setting, no rule.
It works with, and names when missing: breath.ship (GitHub through ship.py's `api`), bus.base (events on the loom
bus), factory.recipe, factory.work, factory.land.
Cost every session: 0 at start, 0 hook runs, 0 model calls. Measured: not measured (no job has run through it yet).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    settings_merge.place(G / "kits", repo, "hookkit.py")
    return settings_merge.place(HERE, repo, "factory.py")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    copied = install(repo)                                    # twice: the same two files, nothing else
    bad += ["factory.py is not the piece's"] * (copied.read_bytes() != (HERE / "factory.py").read_bytes())
    bad += ["hookkit.py was not copied beside it"] * (not (copied.parent / "hookkit.py").is_file())
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    hub = repo / "hub"
    for words in (["add", "Fix the login page"], ["plan"]):   # the installed copy runs alone, on a folder of tickets
        ran = subprocess.run([sys.executable, "-B", str(copied), "--hub", str(hub), *words], cwd=repo, capture_output=True, text=True)
    bad += [f"the installed copy did not plan a filed ticket: {(ran.stdout + ran.stderr).strip()[-200:]}"] * ("due a run: #1" not in ran.stdout)
    ran = subprocess.run([sys.executable, "-B", str(HERE / "factory.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"factory.py selftest: {ran.stdout.strip()[-300:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.line FAILED" if bad else "factory.line OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(f"factory.line installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))}")
