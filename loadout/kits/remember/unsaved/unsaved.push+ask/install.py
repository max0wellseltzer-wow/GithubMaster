"""unsaved.push, plus the send-back: when work is still only on this machine at Stop, the session goes on to save it.

    python "<GithubMaster>/loadout/kits/remember/unsaved/unsaved.push+ask/install.py" <repo>

Installs unsaved.push, then adds a second Stop line, `--ask`, beside its `--stop`. When a backup push was refused or a repo has no
remote, the session is sent back once to commit the work and push it to its own branch, or to say why it stays.
Once per session per set, never on a turn already sent back (stop_hook_active), so it cannot loop. Max asked for
the send-back "as a stackable" (2026-12-03). What it reads: unsaved.push/unsaved_push.py's docstring. Costs what
unsaved.push costs, plus one more turn only when work would be lost. Stacks on anything. Safe to run again.
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def base():
    spec = importlib.util.spec_from_file_location("unsaved_push_base", G / "kits/remember/unsaved/unsaved.push/install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path) -> None:
    base().install(Path(repo).resolve(), ask=True)


def selftest() -> int:
    """What the piece adds to unsaved.push, asked of the installed line itself: over a file no remote holds, one Stop
    is sent back; the same Stop again is not, nor one already sent back."""
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve() / "alone" / "repo"      # alone in its folder: the hook also looks at the repos beside it
        repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(repo)], check=True, capture_output=True)
        groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
        asks = [hook["command"] for group in groups for hook in group["hooks"] if hook["command"].endswith("--ask")]
        (repo / "work.txt").write_text("an afternoon of work\n", encoding="utf-8")

        def sent_back(session: str, active: bool = False) -> bool:
            done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "unsaved_push.py"), "--ask"], cwd=repo,
                                  capture_output=True, text=True, encoding="utf-8", timeout=120,
                                  input=json.dumps({"hook_event_name": "Stop", "session_id": session, "cwd": str(repo), "stop_hook_active": active}))
            return '"block"' in done.stdout
        got = [len(asks), sent_back("a"), sent_back("a"), sent_back("b", active=True)]
    held = got == [1, True, False, False]
    print("unsaved.push+ask install OK" if held else f"unsaved.push+ask install FAILED: ask lines, first Stop, same again, already sent back: {got}")
    return 0 if held else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("unsaved.push+ask installed")
