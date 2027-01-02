"""Give a repo a long-term memory: dated notes sorted by type, added and replaced, never edited.

    python <GithubMaster>/loadout/kits/remember/memory/memory.base/install.py <repo>
    python install.py --selftest

Copies memory.py, and secrets.write's detector (`add` refuses a note holding a secret), to .claude/hooks/ (the command, the SessionStart print and the edit guard: see its
docstring) and writes config/memory-types.txt, which sessions cannot edit. The start shows the two newest working notes
and two of each other type, each with its date and what git says has happened to it since (its PR merged, its file gone);
a note may carry a command that proves it, and drops out of the start when that fails. Replayed over 45 starts of
GithubMaster's own history: workshop/research/2026-12-24_deck-ideas/README.md.

Types: working (short-term), events, facts, procedures, decisions, failures, glossary, and drafts (the one
malleable folder). Each gets memory/<type>/ unless the repo already has a folder for that kind of note
(EXISTING below): then the type points at that folder, because a second decisions folder beside the first
is the duplicate this preset exists to prevent. A type already in the file is kept. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

TYPES = ["working", "events", "facts", "procedures", "decisions", "failures", "glossary", "drafts"]
EXISTING = {"decisions": "docs/50-decisions", "events": "docs/80-sessions/handoffs", "procedures": "docs/20-how-to"}
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/memory.py"'
FILE = "config/memory-types.txt"


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "memory.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "memory.py", dest)
    settings_merge.place(G / "guards" / "secrets" / "secrets.write", repo, "secrets_write.py")    # `add` asks it: no secret in a note
    settings_merge.place(G / "kits", repo, "hookkit.py")                                          # which it imports
    target = repo / FILE
    have = {line.split("=")[0].strip() for line in (target.read_text(encoding="utf-8").splitlines()
                                                    if target.is_file() else []) if "=" in line}
    lines = [f"{name} = {EXISTING[name] if (repo / EXISTING.get(name, '?')).is_dir() else 'memory/' + name}"
             for name in TYPES if name not in have]
    settings_merge.append_lines(target, lines, f"# type = folder. {settings_merge.owner()} adds a type; sessions cannot edit this file.", repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE], repo=repo)
    settings_merge.allow_new(repo, ["memory/*", FILE], "memory.base")
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])



def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'memory.py', 'secrets_write.py'], list(hooks.iterdir())
        import subprocess                               # the installed copy refuses a secret, without GithubMaster near
        token = "ghp_" + "q7Rk2ZtB9wLxC4mN8vYpD1sHf5JgT3aE6uKo"
        said = subprocess.run([sys.executable, "-B", str(hooks / "memory.py"), "add", "facts", "key", "--body", token],
                              cwd=repo, capture_output=True, text=True)
        assert said.returncode == 1 and "GitHub token" in said.stderr and not list((repo / "memory").rglob("*.md")), said
        assert (hooks / "memory.py").read_bytes() == (HERE / "memory.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PreToolUse', 'SessionStart'], cfg["hooks"]
        assert all("memory.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
        assert "decisions = memory/decisions" in (repo / "config" / "memory-types.txt").read_text(encoding="utf-8")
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
    print("memory.base installed")
