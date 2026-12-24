"""Install keel (keel.py): a folder's working memory kept by code - the owner's words, edits, checks and obligations
as data in the git folder, a small register shown at each session start, a conflict check when new owner words
override old ones, and a Stop gate while an obligation is open. Stacks on any preset.

    python <GithubMaster>/loadout/kits/remember/keel/keel.os/install.py <repo>
    python install.py --selftest

Copies keel.py and kits/hookkit.py to .claude/hooks/ and wires SessionStart, UserPromptSubmit, PostToolUse (edits and
shell commands), PostToolUseFailure (a check that failed) and Stop. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"SessionStart": "", "UserPromptSubmit": "", "PostToolUse": "Edit|Write|MultiEdit|NotebookEdit|Bash",
          "PostToolUseFailure": "Bash", "Stop": ""}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "keel.py", EVENTS)


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "keel.py"]
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == sorted(EVENTS), sorted(wired)
        for event, groups in wired.items():
            assert len([h for g in groups for h in g["hooks"] if "keel.py" in h["command"]]) == 1, (event, groups)
        install(repo)                                          # again: same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        out = subprocess.run([sys.executable, "-S", "-B", str(hooks / "keel.py"), "todo", "x"], cwd=repo,
                             capture_output=True, text=True).stdout
        assert out.startswith("kept #1"), out                  # the installed copy runs beside its hookkit
    return subprocess.run([sys.executable, "-B", str(HERE / "keel.py"), "--selftest"]).returncode


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        code = selftest()
        print("keel.os install selftest " + ("OK" if code == 0 else "FAILED"))
        sys.exit(code)
    target = settings_merge.repo_arg(sys.argv[1:], __doc__)
    install(target)
    print(f"keel installed in {target}")
