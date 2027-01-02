"""bridge.deck: GHM's clinic findings, memory notes, pulse and rejected ledger sent to Deck once each, dry-run by default.

    python -B install.py <repo>          copies loom_deck.py and handoff_dirs.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: 2026-12-18 full-use research (IDEAS.md #15, #17, #18, #22, #23): GHM and Deck keep three memories, two handoff
stores and two "ruled out" ledgers that never meet; Deck's uptake showed 0 Deck handoffs reached a session.
`loom_deck.py findings|memory|pulse|rejected|handoff|all [<repo>] [--go]` sends each new item once (hash ledger in
.claude/state/loom-deck-sent.json): findings become `deck task add --flow bugfix`, memory notes and `dead:` lines
become `deck note` (same key = revision, found by `deck recall`), pulse a note + a `deck log` line on the board, the
newest GHM handoff a `deck handoff`. Live-checked 2026-12-18 with a throwaway DECK_HOME: `deck recall passthrough`
found a rejected-ledger line, and a second --go sent nothing.
What it adds: .claude/hooks/loom_deck.py and handoff_dirs.py (the one list of handoff folders). No hook, no setting (a Stop/SessionEnd hook is wiring for the integrator).
Cost every session: 0 at start, 0 hook runs. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "handoff_dirs.py")   # the one list of handoff folders
    return settings_merge.place(HERE, repo, "loom_deck.py")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    copied = repo / ".claude" / "hooks" / "loom_deck.py"
    bad += ["loom_deck.py not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "loom_deck.py").read_bytes())
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    ran = subprocess.run([sys.executable, "-B", str(HERE / "loom_deck.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"loom_deck selftest: {ran.stdout.strip()[-300:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("bridge.deck FAILED" if bad else "bridge.deck OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bridge.deck installed")
