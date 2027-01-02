"""Install cut.named (cut_named.py): cut.ask, except that a wipe the owner asked for by name goes through.

    python <GithubMaster>/loadout/guards/cut/cut.named/install.py <repo>
    python install.py --selftest

Copies cut_named.py, cut.ask's cut_ask.py and kits/hookkit.py to .claude/hooks/, wires cut_named.py as the
UserPromptSubmit and PreToolUse hook and takes cut.ask's own two hooks out of .claude/settings.json (cut_named.py
runs cut.ask itself, so leaving them would ask twice and undo this piece). Cost every session: nothing read at
start; one hook run per prompt and per matching tool call. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EDITS = "Write|Edit|MultiEdit|Bash|PowerShell|Monitor"


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "cut.ask", repo, "cut_ask.py")
    settings_merge.kit(HERE, repo, "cut_named.py", {"UserPromptSubmit": "", "PreToolUse": EDITS})
    settings_merge.unhook(Path(repo).resolve(), "cut_ask.py", script=True)


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def wired() -> str:
            return json.dumps(json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"])
        settings_merge.kit(HERE.parent / "cut.ask", repo, "cut_ask.py", {"UserPromptSubmit": "", "PreToolUse": EDITS})
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert {p.name for p in hooks.glob("*.py")} == {"cut_ask.py", "cut_named.py", "hookkit.py"}, sorted(hooks.iterdir())
        assert wired().count("cut_named.py") == 2 and "cut_ask.py" not in wired(), wired()
        before = wired()
        install(repo)
        assert wired() == before, "a second run changed the hooks"
        try:
            install(repo / "ghost-dir")
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not (repo / "ghost-dir").exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cut.named installed")
