"""Other agents (Codex, Cursor, Gemini) get the rules this workspace's Claude follows, as a block for AGENTS.md.

    python <GithubMaster>/loadout/kits/mirror/mirror/mirror.agents/install.py <repo>
    python install.py --selftest

Copies mirror_agents.py and kits/hookkit.py to .claude/hooks/. No hook: run
`python .claude/hooks/mirror_agents.py` and paste what it prints into AGENTS.md. It never writes AGENTS.md itself,
because rules.base refuses a session that writes a rule file. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "mirror_agents.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'mirror_agents.py'], list(hooks.iterdir())
        assert (hooks / "mirror_agents.py").read_bytes() == (HERE / "mirror_agents.py").read_bytes()
        assert not (repo / ".claude" / "settings.json").exists()   # it wires no hook
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)                                   # safe to run again: nothing changes
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists()
    print("selftest ok")
    return 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("mirror.agents installed: python .claude/hooks/mirror_agents.py prints the block for AGENTS.md")
