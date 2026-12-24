"""The fractal memory: the owner's rulings in chat kept at four sizes, said again at spaced turns, given back whole
after a compaction. See fractal_memory.py for the rules.

    python <GithubMaster>/loadout/kits/remember/memory/memory.fractal/install.py <repo>
    python install.py --selftest

UserPromptSubmit stores and says what is due; SessionStart (compact) gives back every live fact. Copies the
script and kits/hookkit.py to .claude/hooks/. State lives in the git folder, never tracked. Stacks on anything.
Safe to run again.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "fractal_memory.py", {"UserPromptSubmit": "", "SessionStart": "compact"}, "--hook")


def selftest() -> int:
    bad = []
    if subprocess.run([sys.executable, "-S", "-B", str(HERE / "fractal_memory.py"), "--selftest"]).returncode:
        bad.append("fractal_memory.py --selftest failed")
    repo = Path(tempfile.mkdtemp(prefix="fractal-mem-"))
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
    lines = [h["command"] for ev in ("UserPromptSubmit", "SessionStart") for g in hooks.get(ev, []) for h in g["hooks"]]
    bad += ["hooks not wired once each"] * (sum("fractal_memory.py" in x for x in lines) != 2)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "fractal_memory.py").is_file())
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("MEMORY FRACTAL INSTALL FAILED" if bad else "MEMORY FRACTAL INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.fractal installed")
