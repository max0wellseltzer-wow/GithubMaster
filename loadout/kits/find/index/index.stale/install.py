"""index.stale: names the notes an index misses, and the index lines that point at nothing.

Card 181, bred from index.changed x index-staleness-sweep (crossover): the child names the missing and the extra notes.

    python -B install.py <repo>          copies index_stale.py and hookkit.py, wires SessionStart (no matcher); safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Hook cost: 0 at start when the index is clean; at most 10 lines when stale; one run per session. Measured: not measured.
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
    settings_merge.kit(HERE, Path(repo), "index_stale.py", {"SessionStart": ""})


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [g for g in settings.get("hooks", {}).get("SessionStart", []) if "index_stale.py" in json.dumps(g)]
    bad += ["stale is not wired exactly once"] * (len(wired) != 1)
    hook = repo / ".claude" / "hooks" / "index_stale.py"
    bad += ["index_stale.py was not copied"] * (not hook.is_file())
    (repo / "note.md").write_text("# n\n", encoding="utf-8")
    (repo / "index.md").write_text("- missing.md\n", encoding="utf-8")
    ran = subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps({"cwd": str(repo)}),
                         capture_output=True, text=True)
    bad += ["the hook said nothing on a stale index"] * ("missing: missing.md" not in ran.stdout)
    bad += ["the hook crashed"] * (ran.returncode != 0)
    print("\n".join("  " + item for item in bad))
    print("INDEX STALE INSTALL FAILED" if bad else "INDEX STALE INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.stale installed")
