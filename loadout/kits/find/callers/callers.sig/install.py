"""callers.sig: a session that stops with a call that no longer fits a Python function it changed is sent back once.

    python <GithubMaster>/loadout/kits/find/callers/callers.sig/install.py <repo>
    python install.py --selftest

At a stop, the calls the repo makes of each function changed, renamed or removed since the session began are counted
against its new parameters, and only the ones left that do not fit are named. Copies callers_sig.py and kits/hookkit.py
to .claude/hooks/. Stacks on anything; its nearest piece is coupling.git (kits/find/coupling), which guesses from
history what usually changes together and does not read the code. Safe to run again.
Why: Deck's `callers` brace, made exact and moved to the stop (workshop/research/2026-12-24_deck-ideas/edits.md).
Cost every session: 0 bytes at start, one python -S run a stop; tokens only when a call was left broken.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"Stop": ""}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "callers_sig.py", EVENTS, "--hook")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == sorted(EVENTS), cfg["hooks"]
        assert (repo / ".claude" / "hooks" / "callers_sig.py").read_bytes() == (HERE / "callers_sig.py").read_bytes()
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap, "a second install changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("callers.sig installed")
