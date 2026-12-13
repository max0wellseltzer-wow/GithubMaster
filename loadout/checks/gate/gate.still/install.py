"""gate.still: the gate, but the same failure with nothing changed is shown to the owner, not sent back again.

    python <GithubMaster>/loadout/checks/gate/gate.still/install.py <repo>
    python install.py --selftest

Installs gate.base first when the repo has no gate, copies still_gate.py to .claude/hooks/, and swaps check_gate.py's
Stop hook for still_gate.py's (only that hook; the rest of its group stays). check_gate.py itself, the list and the
pre-commit hook are untouched. What it does and why: still_gate.py's docstring. In no preset until measured
(ticket 22 wave 9: gatefire and gateown, arm still). Safe to run again.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/still_gate.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    target = repo / ".claude" / "settings.json"
    s = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    stops = s.get("hooks", {}).get("Stop", [])
    if not any("check_gate.py" in h.get("command", "") or "still_gate.py" in h.get("command", "")
               for g in stops for h in g.get("hooks", [])):
        settings_merge.piece(G / "checks" / "gate" / "gate.base" / "install.py").install(repo)
        s = json.loads(target.read_text(encoding="utf-8-sig"))
    dest = repo / ".claude" / "hooks" / "still_gate.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "still_gate.py", dest)
    kept = [{**g, "hooks": [h for h in g.get("hooks", []) if "check_gate.py" not in h.get("command", "")]}
            for g in s.get("hooks", {}).get("Stop", [])]
    s.setdefault("hooks", {})["Stop"] = [g for g in kept if g["hooks"]]
    settings_merge.save(target, s)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)
        s = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        cmds = [h["command"] for g in s["hooks"]["Stop"] for h in g["hooks"]]
        bad += ["check_gate's Stop hook is still there"] * any("check_gate.py" in c for c in cmds)
        bad += ["still_gate's Stop hook is not there exactly once"] * (sum("still_gate.py" in c for c in cmds) != 1)
        bad += ["check_gate.py (the list's runner) is gone"] * (not (repo / ".claude/hooks/check_gate.py").is_file())
    t = subprocess.run([sys.executable, "-B", str(HERE / "still_gate.py"), "--selftest"], capture_output=True, text=True)
    bad += [t.stdout.strip()] * (t.returncode != 0)
    for b in bad:
        print("  " + b)
    print("GATE STILL INSTALL FAILED" if bad else "GATE STILL INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("gate.still installed")
