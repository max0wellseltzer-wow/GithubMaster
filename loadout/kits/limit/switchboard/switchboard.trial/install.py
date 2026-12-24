"""switchboard.trial: is a hook worth its place? A coin leaves it out of half the ordinary sessions, and `read` answers.

    python <GithubMaster>/loadout/kits/limit/switchboard/switchboard.trial/install.py <repo>
    python install.py --selftest

Copies switchboard_trial.py, and bill.py with its prices.json (which price a session), beside the repo's switchboard in
.claude/hooks/. Adds no hook: `ghm context trial start SLOT` puts slots on trial, the switchboard tosses the coin. Needs
switchboard.base; its nearest piece is workshop/bench/armsGHM.py's `ab`, which swaps whole stacks by hand between
sessions and gives no odds. Safe to run again.
Why: Deck's registered trials (workshop/research/2026-12-24_deck-ideas/trials.md).
Cost every session: 0 bytes, 0 processes; one hash per slot on trial per event.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

BILL = settings_merge.LOADOUT / "kits/limit/budget/budget.bill"


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo)
    if not (repo / ".claude" / "switchboard.json").is_file():
        raise SystemExit("REFUSED: switchboard.trial needs switchboard.base installed first (it tries that board's slots)")
    settings_merge.place(HERE.parent / "switchboard.base", repo, "switchboard.py")
    settings_merge.place(HERE, repo, "switchboard_trial.py")
    settings_merge.place(BILL, repo, "bill.py")
    settings_merge.place(BILL, repo, "prices.json")


def selftest() -> int:
    import json
    import os
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        try:
            install(repo)
        except SystemExit as err:
            assert "switchboard.base" in str(err), err
        else:
            raise AssertionError("installed with no switchboard")
        settings_merge.kit(HERE.parents[2] / "shrink/trim/trim.ansi", repo, "trim_ansi.py", {"PostToolUse": "Bash"}, "--hook")
        settings_merge.piece(HERE.parent / "switchboard.base" / "install.py").install(repo)
        install(repo)
        ask = lambda *words: subprocess.run([sys.executable, "-B", str(repo / ".claude/hooks/switchboard.py"), "trial", *words], cwd=repo,  # noqa: E731
                                            capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}).stdout
        assert "on trial: PostToolUse:trim_ansi" in ask("start", "trim_ansi"), ask("read")
        assert "0 sessions with, 0 without" in ask("read"), ask("read")
        assert "1 slot(s) off trial" in ask("stop", "trim_ansi")
        assert not any(s.get("trial") for s in json.loads((repo / ".claude/switchboard.json").read_text(encoding="utf-8"))["slots"])
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap, "a second install changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("switchboard.trial installed")
