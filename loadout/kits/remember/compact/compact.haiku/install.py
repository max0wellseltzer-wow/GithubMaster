"""compact.haiku: a haiku session nearing 100,000 tokens is stopped once and told to /compact (its price is 5x past it).

    python <GithubMaster>/loadout/kits/remember/compact/compact.haiku/install.py <repo>
    python install.py --selftest

Copies haiku_line.py to .claude/hooks/ and adds one UserPromptSubmit hook. What it does, why, and what it measured:
haiku_line.py's docstring. Stacks on compact.window (the reason it exists: one window for every model). In
lean-chat (Max, 2026-12-04: "do what you recommend"). Safe to run again.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/haiku_line.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "haiku_line.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "haiku_line.py", dest)
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)
        s = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        n = sum("haiku_line.py" in h["command"] for g in s["hooks"]["UserPromptSubmit"] for h in g["hooks"])
        bad += ["the hook is not there exactly once"] * (n != 1)
        plain = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/haiku_line.py")],
                               input='{"prompt": "hi"}', capture_output=True, text=True)
        bad += ["a message with no transcript was not let through"] * (plain.stdout.strip() != "" or plain.returncode)
    t = subprocess.run([sys.executable, "-S", "-B", str(HERE / "haiku_line.py"), "--selftest"], capture_output=True, text=True)
    bad += [t.stdout.strip() or t.stderr.strip()] * (t.returncode != 0)
    for b in bad:
        print("  " + b)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    print("COMPACT HAIKU FAILED" if bad else "COMPACT HAIKU OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.haiku installed")
