"""Say at the end of each turn which memory notes a cloud session would lose: not committed, or not pushed.

    python <GithubMaster>/loadout/kits/remember/memory/memory.cloud/install.py <repo>
    python install.py --selftest

Copies memory_cloud.py to .claude/hooks/ and adds it as a Stop hook. memory_cloud.py's docstring says what it names
and when. Why: a cloud session keeps only what is pushed (finding 10 of ticket 18), and memory.base writes notes
inside the repo where nobody commits them. Cost every session: nothing at start; one git status after each turn;
a one-line systemMessage only when a note is at risk (the owner's screen, no token in the context).
Quality floor (card 56 of ticket 19): it never commits or pushes by itself (selftest: HEAD and the index unchanged).
Kill test: memory is lost in a fresh clone (seen on real data, see ticket 34). Not measured in a live session: no
bench row, and it saves no billed token: it is a safeguard. Stacks on anything, memory.base included. Safe to run
again.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/memory_cloud.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "memory_cloud.py", hooks / "memory_cloud.py")
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    """Installed twice: one Stop hook, the file copied; then the copy's own selftest."""
    import json
    import tempfile
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    stops = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
    if len(stops) != 1 or "memory_cloud.py" not in stops[0]["hooks"][0]["command"] or not (repo / ".claude" / "hooks" / "memory_cloud.py").is_file():
        print("MEMORY CLOUD INSTALL FAILED:", stops)
        return 1
    return subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "memory_cloud.py"), "--selftest"]).returncode


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        import json
        import tempfile
        repo = Path(tempfile.mkdtemp())
        install(repo)
        install(repo)
        stops = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
        if len(stops) != 1 or "memory_cloud.py" not in stops[0]["hooks"][0]["command"] or not (repo / ".claude" / "hooks" / "memory_cloud.py").is_file():
            print("MEMORY CLOUD INSTALL FAILED:", stops)
            sys.exit(1)
        sys.exit(subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "memory_cloud.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.cloud installed")
