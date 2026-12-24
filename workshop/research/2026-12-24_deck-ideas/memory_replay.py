"""memory_replay: what a session was shown at start, at every commit of master that changed memory/, by an old and a new memory.py.

    python -B memory_replay.py OLD_MEMORY.PY MERGED.TXT [SHARD SHARDS]     one JSON row a commit (0 tokens)

MERGED.TXT holds `<PR number> <merged_at>` a line, from GitHub (gh api repos/OWNER/REPO/pulls?state=closed), so that what
counts as merged is not read from the same git log the new memory.py reads. The new one is this checkout's own.
A note counts as `stale` when it names a PR GitHub had merged by then and does not itself say so. Two notes that name
a PR only to say where something was built are left out by name (KEPT_OUT).
"""
import collections
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]
KEPT_OUT = "Burst control|Context switchboard live"


def git(*args, cwd=GHM) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace").stdout


def stamp(text: str) -> float:
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def main(old: str, merged_file: str, shard: int = 0, shards: int = 1) -> None:
    merged = {int(a): stamp(b) for a, b in (row.split() for row in Path(merged_file).read_text().splitlines())}
    commits = [row.split() for row in git("log", "--first-parent", "-m", "-s", "--format=%h %cI", "origin/master", "--", "memory").splitlines() if row.strip()]
    tree = Path(tempfile.mkdtemp()) / "tree"
    git("worktree", "add", "--detach", "-q", str(tree), commits[0][0])
    arms = {"old": Path(old).read_text(encoding="utf-8"), "new": (GHM / ".claude/hooks/memory.py").read_text(encoding="utf-8")}
    kit = (GHM / "loadout/kits/hookkit.py").read_text(encoding="utf-8")
    for sha, when in commits[shard::shards]:
        git("checkout", "-q", "-f", sha, cwd=tree)
        if not (tree / "config/memory-types.txt").is_file():
            continue
        notes = {}
        for path in (tree / "memory").rglob("*.md"):
            text = path.read_text(encoding="utf-8", errors="replace")
            title = re.search(r"^# (.+)$", text, re.M)
            if title:
                notes[title[1].strip()] = text
        row = {"sha": sha, "when": when, "notes": len(notes)}
        for arm, code in arms.items():
            (tree / ".claude/hooks/memory.py").write_text(code, encoding="utf-8")
            (tree / ".claude/hooks/hookkit.py").write_text(kit, encoding="utf-8")
            out = subprocess.run([sys.executable, "-S", "-B", str(tree / ".claude/hooks/memory.py"), "--start"], stdin=subprocess.DEVNULL,
                                 capture_output=True, text=True, cwd=tree, env={**os.environ, "CLAUDE_PROJECT_DIR": str(tree)}).stdout
            types, stale, said = collections.Counter(), 0, 0
            for line in out.splitlines():
                hit = re.match(r"\[(\w+)\] (.*)", line)
                if not hit:
                    continue
                types[hit[1]] += 1
                body = next((t for name, t in notes.items() if hit[2].startswith(name[:40])), "") if hit[1] == "working" else ""
                named = {int(x) for x in re.findall(r"(?:PR |#|pull/)(\d{2,4})\b", body)}
                done = [n for n in named if merged.get(n, 9e12) <= stamp(when) and not re.search(
                    rf"(?:PR |#|pull/){n}\b[^.\n]{{0,60}}\bmerged|\bmerged\b[^.\n]{{0,40}}(?:PR |#|pull/){n}\b", body, re.I)]
                if done and not re.match(KEPT_OUT, hit[2]):
                    stale, said = stale + 1, said + ("merged" in line.split("): ")[0])
            row[arm] = {"types": types, "bytes": len(out.encode()), "stale": stale, "said merged": said}
        print(json.dumps(row), flush=True)
    git("worktree", "remove", "--force", str(tree))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    main(*sys.argv[1:3], *map(int, sys.argv[3:]))
