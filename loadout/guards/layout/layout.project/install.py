"""Install the layout guard with the project layout (the folders starts/project/project.base lays out), and wire it.

    python <GithubMaster>/loadout/guards/layout/layout.project/install.py <repo>
    python install.py --selftest

There is one layout guard, ../guard.py. This piece holds no guard code: it copies that file to
.claude/hooks/session_guard.py, and the guard picks the project layout because of where it sits.
One layout guard per workspace: refuses a repo that already has one (.claude/guard.py, from seed).
The guard also names a handoff older than 7 days by its age and leaves its body out (folded from dawn.age, 2026-12-18; selftest cases "stale handoff" in ../guard.py --selftest).
Safe to run again; it only adds. Run again on an older workspace, it replaces the old guard file.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/session_guard.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if (repo / ".claude" / "guard.py").is_file():
        raise SystemExit("REFUSED: " + str(repo) + " already has a layout guard (.claude/guard.py, from seed).")
    dest = repo / ".claude" / "hooks" / "session_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE.parent / "guard.py", dest)
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [{"type": "command", "command": HOOK}]},
                       {"matcher": "Bash", "hooks": [{"type": "command", "command": HOOK}]},
                       {"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}],
    }, ["Edit(.claude/hooks/session_guard.py)", "Write(.claude/hooks/session_guard.py)",
        "Edit(config/do-not-edit.txt)", "Write(config/do-not-edit.txt)"])


def selftest() -> int:
    """Installed into a throwaway git repo: the guard copied, its four hooks and its deny rules written, a second
    install changes nothing; a repo that already has seed's .claude/guard.py is refused with nothing written."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, seeded = Path(tmp) / "repo", Path(tmp) / "seeded"
        for folder in (repo, seeded):
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
        install(repo)
        guard = repo / ".claude" / "hooks" / "session_guard.py"
        bad += ["the guard was not copied as ../guard.py"] * (not guard.is_file() or guard.read_bytes() != (HERE.parent / "guard.py").read_bytes())
        settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        hooks = settings.get("hooks", {})
        starts = [h["command"] for g in hooks.get("SessionStart", []) for h in g["hooks"]]
        matchers = [g.get("matcher") for g in hooks.get("PreToolUse", []) if any(h["command"] == HOOK for h in g["hooks"])]
        bad += ["the SessionStart hook is missing"] * (starts != [HOOK + " --start"])
        bad += [f"the PreToolUse hooks are {matchers}"] * (matchers != ["Edit|Write|MultiEdit|NotebookEdit", "Bash", "Read"])
        deny = settings.get("permissions", {}).get("deny", [])
        bad += ["sessions may edit the guard or config/do-not-edit.txt"] * (not {"Edit(.claude/hooks/session_guard.py)",
                                                                            "Write(config/do-not-edit.txt)"} <= set(deny))
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        (seeded / ".claude").mkdir()
        (seeded / ".claude" / "guard.py").write_text("# seed's guard\n", encoding="utf-8")
        try:
            install(seeded)
            bad.append("a repo that already has a layout guard was not refused")
        except SystemExit as refusal:
            bad += ["the refusal does not say REFUSED"] * ("REFUSED" not in str(refusal))
        bad += ["a refused install wrote files"] * (set(tree(seeded)) != {".claude/guard.py"})
    for item in bad:
        print("  " + item)
    print("LAYOUT.PROJECT FAILED" if bad else "LAYOUT.PROJECT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("layout.project installed")
