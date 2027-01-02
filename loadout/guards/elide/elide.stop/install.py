"""Install elide.stop (elide_stop.py): an edit that writes "... existing code ..." where the code belongs is refused.

    python <GithubMaster>/loadout/guards/elide/elide.stop/install.py <repo>
    python install.py --selftest

Why: the editor puts that remark into the file and the code it stood for is gone; cut.ask speaks only at 40 lines or
more. Copies elide_stop.py and kits/hookkit.py to .claude/hooks/ and adds a PreToolUse hook on Write, Edit, MultiEdit and
NotebookEdit. Cost every session: nothing read at start; one hook run per edit (84 ms here), no output unless a line is caught. Measured on
other people's repos: 2 lines caught in 2.26 million lines of code, both remarks inside a template; on 90 unseen lines
from their documents it caught 7 of 19 real omission remarks and none of the 71 others, so it misses more than it
catches of the loose wordings (`# ... setup ...`). Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "elide_stop.py", {"PreToolUse": "Write|Edit|MultiEdit|NotebookEdit"})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        subprocess.run(["git", "init", "-q", t], check=True)
        install(repo)
        install(repo)
        wired = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        assert len(wired) == 1, wired
        event = json.dumps({"tool_name": "Write", "tool_input": {"file_path": "a.py", "content": "# ... existing code ..."}, "cwd": t})
        ran = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/elide_stop.py")], input=event, capture_output=True, text=True, cwd=t)
        assert json.loads(ran.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny", (ran.stdout, ran.stderr)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(settings_merge.repo_arg(sys.argv[1:], __doc__)).resolve())
    print("elide.stop installed")
