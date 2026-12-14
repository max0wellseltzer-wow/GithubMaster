"""Have /model ask, with the cost, before a mid-session switch empties a warm prompt cache.

    python <GithubMaster>/loadout/kits/limit/cache/cache.keep/install.py <repo>
    python install.py --selftest

Copies cache_keep.py to .claude/hooks/ and adds one PreModelSwitch hook (its docstring says when it asks
and when it stays silent). It runs only when a model switch is attempted: no cost per turn, per command
or at session start. Needs a Claude Code that has the PreModelSwitch event; on an older one the hook is
never called and nothing changes. Stacks on anything. Safe to run again.
No repo, a flag (`--help`) or a path that is no folder is refused: nothing is written and the two lines above are
printed (selftest).
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_keep.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_keep.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_keep.py", dest)
    settings_merge.merge(repo, {
        "PreModelSwitch": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    copy = repo / ".claude" / "hooks" / "cache_keep.py"
    groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"].get("PreModelSwitch", [])
    bad += [f"{len(groups)} PreModelSwitch hooks after two installs, not 1"] * (len(groups) != 1)
    bad += ["the hook was not copied byte for byte"] * (copy.read_bytes() != (HERE / "cache_keep.py").read_bytes())
    own = subprocess.run([sys.executable, "-S", "-B", str(copy), "--selftest"], capture_output=True, text=True, cwd=repo)
    bad += ["the copied hook's own selftest failed: " + own.stdout.strip()] * (own.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/hooks/
    for item in bad:
        print("  " + item)
    print("CACHE KEEP INSTALL FAILED" if bad else "CACHE KEEP INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.keep installed")
