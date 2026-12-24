"""Have a session well under way ask before it edits a file its prompt prefix is made of (settings, CLAUDE.md, skills).

    python <GithubMaster>/loadout/kits/limit/cache/cache.freeze/install.py <repo>
    python install.py --selftest

Copies cache_freeze.py and kits/hookkit.py to .claude/hooks/ and adds one PreToolUse hook for Edit, Write, MultiEdit, NotebookEdit,
Bash and PowerShell (its docstring says which files, when it asks and when it stays silent). It keeps which files it
asked about, per session, in .claude/cache-freeze.json, which the hook lists once in the clone's own .git/info/exclude. Cost: one
Python start per such tool call; no text unless it asks; nothing at session start. Not in any stack. Stacks on
anything. Safe to run again. To undo: delete the hook's line from .claude/settings.json. No repo, a flag
(`--help`) or a path that is no folder is refused: nothing is written and the two lines above are printed.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_freeze.py"'
MATCHER = "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell"


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_freeze.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_freeze.py", dest)
    settings_merge.place(G / "kits", repo, "hookkit.py")     # the hook keeps its state out of git with it
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": MATCHER, "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings.get("hooks", {}).get("PreToolUse", [])
    bad += [f"{len(groups)} PreToolUse groups after two installs, not 1"] * (len(groups) != 1)
    bad += ["the hook was not copied"] * (not (repo / ".claude" / "hooks" / "cache_freeze.py").is_file())
    bad += ["the installer wrote a .gitignore"] * (repo / ".gitignore").exists()
    run = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "cache_freeze.py")], input="not json",
                         capture_output=True, text=True, cwd=repo)
    bad += ["the hook did not exit 0 in silence on garbage"] * (run.returncode != 0 or run.stdout.strip() != "")
    own = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_freeze.py"), "--selftest"], capture_output=True, text=True)
    bad += ["cache_freeze.py --selftest failed: " + own.stdout.strip()] * (own.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("CACHE FREEZE INSTALL FAILED" if bad else "CACHE FREEZE INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.freeze installed")
