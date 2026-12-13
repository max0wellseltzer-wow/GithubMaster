"""route.resumepin: on a resumed session, says the cost-rate ratio when the model's price moved by 20% or more.

Card 178, bred from model-at-resume-check x route.allowance (symbiogenesis): the child pins the budget to the model, so
a resume on a dearer model shows the new rate.

    python -B install.py <repo>          copies resumepin.py, prices.json and hookkit.py, wires SessionStart; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

The price table ships empty ({}): the rates are not invented here. Until a person fills prices.json with the model
rates, the hook stays silent. State lives in the git folder (resumepin.json), never tracked. Hook cost: one run at each
session start. Measured: not measured.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "resumepin.py", {"SessionStart": ""}, "--hook")
    settings_merge.place(HERE, Path(repo), "prices.json")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [h for group in settings.get("hooks", {}).get("SessionStart", []) for h in group.get("hooks", [])]
    bad += ["resumepin is not wired exactly once"] * (sum("resumepin.py" in h.get("command", "") for h in wired) != 1)
    bad += ["prices.json was not copied"] * (not (repo / ".claude" / "hooks" / "prices.json").is_file())
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "resumepin.py")],
                          input=json.dumps({"hook_event_name": "SessionStart", "source": "resume", "model": "x",
                                            "cwd": str(repo)}), capture_output=True, text=True, cwd=repo)
    bad += [f"hook crashed: {said.stderr[-120:]}"] * (said.returncode != 0 or bool(said.stderr.strip()))
    print("\n".join("  " + item for item in bad))
    print("ROUTE RESUMEPIN INSTALL FAILED" if bad else "ROUTE RESUMEPIN INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.resumepin installed")
