"""callers_replay: every .py file a repo's last commits changed, put through callers.sig as the edit alone, and as the finished commit.

    python -B callers_replay.py REPO COMMITS [SHARD SHARDS]     EDIT and LEFT lines, then the counts (0 tokens)

EDIT: calls that did not fit right after that one file changed. LEFT: calls that still did not fit once the whole commit
was in, which is what the Stop hook would send a session back for.
"""
import collections
import subprocess
import sys
import tempfile
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(GHM / "loadout/kits/find/callers/callers.sig"), str(GHM / "loadout/kits")]


def main(repo: str, count: int, shard: int = 0, shards: int = 1) -> None:
    import callers_sig
    tree = Path(tempfile.mkdtemp()) / "tree"
    git = lambda *args, cwd=repo: subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace").stdout  # noqa: E731
    commits = git("rev-list", "--no-merges", f"--max-count={count}", "HEAD").split()
    git("worktree", "add", "--detach", "-q", str(tree), commits[0])
    n = collections.Counter()
    for sha in commits[shard::shards]:
        names = [row[2:] for row in git("diff-tree", "-r", "--no-commit-id", "--name-status", "--root", sha).splitlines()
                 if row.startswith("M\t") and row.endswith(".py")]
        todo = []
        for name in names if len(names) <= 80 else []:
            old, new = git("show", f"{sha}^:{name}"), git("show", f"{sha}:{name}")
            hit = callers_sig.changed(old, new)
            n["files"] += 1
            n["functions whose calls could break"] += len(hit)
            todo += [(name, old, new)] * bool(hit)
        if not todo:
            continue
        git("checkout", "-q", "-f", sha, cwd=tree)
        git("update-ref", "--no-deref", "HEAD", sha + "^", cwd=tree)
        for kind in ("LEFT", "EDIT"):
            for name, old, new in todo:
                if kind == "EDIT":
                    git("checkout", "-q", "-f", sha + "^", cwd=tree)
                    (tree / name).write_text(new, encoding="utf-8")
                for _, line in callers_sig.say(tree, tree / name, old, new):
                    n[kind] += 1
                    print(kind, sha[:9], name, line)
    git("worktree", "remove", "--force", str(tree))
    print(dict(n))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    main(sys.argv[1], *map(int, sys.argv[2:]))
