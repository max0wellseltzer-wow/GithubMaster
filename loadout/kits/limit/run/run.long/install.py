"""run.long: lean-long mode. A message that starts with `long:` is done by leanp; the session's model is not called.

    python <GithubMaster>/loadout/kits/limit/run/run.long/install.py <repo>
    python install.py --selftest

Installs run.lean first (leanp.py in .claude/bin), copies long_mode.py to .claude/hooks/ and adds one
UserPromptSubmit hook (timeout one hour). Every other message costs one hook process and nothing more: the hook
reads the first five characters and exits. How to use it and what it costs: long_mode.py's docstring.
Stacks on any preset; in none until it is measured on a job (ticket 22 wave 9: the route job, arm longmode).
Safe to run again.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/long_mode.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.piece(G / "kits" / "limit" / "run" / "run.lean" / "install.py").install(repo)
    dest = repo / ".claude" / "hooks" / "long_mode.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "long_mode.py", dest)
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK, "timeout": settings_merge.limit("UserPromptSubmit", {"command": HOOK})}]}]})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)
        s = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        hooks = [h for g in s["hooks"]["UserPromptSubmit"] for h in g["hooks"] if "long_mode.py" in h["command"]]
        bad = ["the hook is not there exactly once"] * (len(hooks) != 1)
        bad += ["leanp.py or the hook file is missing"] * (not (repo / ".claude/bin/leanp.py").is_file()
                                                           or not (repo / ".claude/hooks/long_mode.py").is_file())
        plain = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/long_mode.py")], input='{"prompt": "hi"}',
                               capture_output=True, text=True)
        bad += ["a plain message was not let through untouched"] * (plain.stdout.strip() != "" or plain.returncode)
    t = subprocess.run([sys.executable, "-B", str(HERE / "long_mode.py"), "--selftest"], capture_output=True, text=True)
    bad += [t.stdout.strip()] * (t.returncode != 0)
    for b in bad:
        print("  " + b)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    print("RUN LONG FAILED" if bad else "RUN LONG OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("run.long installed")
