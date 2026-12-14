"""index.shard: a trigram index split by top-level folder, so a one-file edit rebuilds one shard, not the whole index.

Card 184, bred from index.trigram x consistent-hash (crossover): the trigram index is split by directory, and only the
shard whose file changed is rebuilt.

    python -B install.py <repo>          copies shard.py and hookkit.py, wires PostToolUse Write|Edit to mark; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Hook cost: one run per Write or Edit, under 20 ms; 0 at start. The query side is run by hand: shard.py query "<text>".
Measured: not measured.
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
    settings_merge.kit(HERE, Path(repo), "shard.py", {"PostToolUse": "Write|Edit"}, "mark")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [g for g in settings.get("hooks", {}).get("PostToolUse", []) if "shard.py" in json.dumps(g)]
    bad += ["shard is not wired exactly once on Write|Edit"] * (len(wired) != 1 or wired[0].get("matcher") != "Write|Edit")
    hook = repo / ".claude" / "hooks" / "shard.py"
    bad += ["shard.py was not copied"] * (not hook.is_file())
    (repo / "docs").mkdir()
    (repo / "docs" / "note.md").write_text("hello\n", encoding="utf-8")
    event = {"hook_event_name": "PostToolUse", "cwd": str(repo), "tool_name": "Write",
             "tool_input": {"file_path": str(repo / "docs" / "note.md")}}
    ran = subprocess.run([sys.executable, "-S", "-B", str(hook), "mark"], input=json.dumps(event),
                         capture_output=True, text=True)
    bad += ["the hook crashed or spoke"] * (ran.returncode != 0 or ran.stdout.strip() != "")
    dirty = subprocess.run(["git", "-C", str(repo), "rev-parse", "--absolute-git-dir"], capture_output=True,
                           text=True).stdout.strip()
    marked = json.loads((Path(dirty) / "tri" / "dirty.json").read_text(encoding="utf-8")) if dirty else []
    bad += ["the touched shard was not marked dirty"] * ("docs" not in marked)
    print("\n".join("  " + item for item in bad))
    print("INDEX SHARD INSTALL FAILED" if bad else "INDEX SHARD INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.shard installed")
