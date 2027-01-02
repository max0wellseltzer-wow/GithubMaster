"""run.weigh: a llama.cpp model that will not fit in the memory free now is refused before it starts and swaps.

    python <GithubMaster>/loadout/kits/limit/run/run.weigh/install.py <repo>
    python install.py --selftest

Copies run_weigh.py, kits/hookkit.py and run.cpu's run_cpu.py (read for this machine's memory, not wired here) to
.claude/hooks/ and adds one PreToolUse hook on Bash|PowerShell. Silent on every other command. Stacks on anything.
Not measured with a model: it adds no text until it refuses. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(G / "kits" / "limit" / "run" / "run.cpu", repo, "run_cpu.py")
    settings_merge.kit(HERE, repo, "run_weigh.py", {"PreToolUse": "Bash|PowerShell"})


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        install(Path(tmp))
        settings = Path(tmp) / ".claude" / "settings.json"
        before = settings.read_bytes()
        install(Path(tmp))
        bad += ["a second run changed the settings"] * (settings.read_bytes() != before)
        hooks = Path(tmp) / ".claude" / "hooks"
        bad += ["files missing"] * (not {"hookkit.py", "run_cpu.py", "run_weigh.py"} <= {p.name for p in hooks.iterdir()})
        ran = subprocess.run([sys.executable, "-B", str(hooks / "run_weigh.py"), "--selftest"], capture_output=True, text=True)
        bad += [f"the installed copy failed: {ran.stdout}{ran.stderr}"[:600]] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for b in bad:
        print("  " + b)
    print("RUN WEIGH INSTALL FAILED" if bad else "RUN WEIGH INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("run.weigh installed")
