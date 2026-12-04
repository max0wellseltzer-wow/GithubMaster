"""shutdown.stub, plus one question at Stop: name what is open before leaving work uncommitted.

    python "<GithubMaster>/loadout/kits/remember/shutdown/shutdown.stub+ask/install.py" <repo>
    python install.py --selftest

Installs shutdown.stub first (the stub written at SessionEnd and PreCompact, shown once at the next fresh
start), then wires the same hook with --ask at Stop. When files are left uncommitted and the reply that ends
the turn has no RESULT / FILES / OPEN / Next line, the session is sent back once to write an OPEN line and a
Next line, or to commit. The stub is built from those lines, so it says what the session meant, not only what
git saw. Once per session, and never on a turn already sent back, so it cannot loop. What it reads and when:
shutdown.stub/shutdown_stub.py's docstring. Stacks on anything. Safe to run again.
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def base():
    spec = importlib.util.spec_from_file_location("shutdown_stub_base", G / "kits/remember/shutdown/shutdown.stub/install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    stub = base()
    stub.install(repo)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": stub.HOOK + " --ask"}]}]})


def selftest() -> int:
    """Installed into a throwaway git repo: shutdown.stub under it (shutdown_stub.py and its three hooks), the Stop
    hook with --ask once, a second install changes nothing; a flag where the repo goes is refused and makes no folder."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        install(repo)
        stub = base()
        copied = repo / ".claude" / "hooks" / "shutdown_stub.py"
        bad += ["shutdown_stub.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (G / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py").read_bytes())
        hooks = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        said = lambda event: [h["command"] for g in hooks.get(event, []) for h in g["hooks"]]
        bad += ["the Stop hook is not there once with --ask"] * (said("Stop").count(stub.HOOK + " --ask") != 1)
        bad += ["shutdown.stub's own hooks are missing"] * (said("SessionEnd") != [stub.HOOK + " --end"] or stub.HOOK + " --start" not in said("SessionStart"))
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "-x"], capture_output=True, text=True, cwd=tmp)
        bad += ["a flag for a repo was not refused, or made a folder"] * (done.returncode == 0 or (Path(tmp) / "-x").exists())
    for item in bad:
        print("  " + item)
    print("SHUTDOWN.STUB+ASK FAILED" if bad else "SHUTDOWN.STUB+ASK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("shutdown.stub+ask installed")
