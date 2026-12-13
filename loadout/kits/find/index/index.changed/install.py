"""index.changed: Answers whether a file or a tree is unchanged since it was last digested, from a table of content hashes kept across sessions.

Card 024 (rests on far parent bloon). Copies changed.py and index.hash's digests.py to .claude/hooks/ and keeps
.claude/digests.json out of git (no hook). Cost every session: 0 at start. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "changed.py")
    settings_merge.place(settings_merge.find_piece("index.hash"), repo, "digests.py")
    settings_merge.ignore(repo, [".claude/digests.json"], "index.changed: this clone's record of what was digested")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad = [f"{n} not copied" for n in ("changed.py", "digests.py") if not (hooks / n).is_file()]
    if not bad:
        (repo / "f.txt").write_text("x\n", encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-S", "-B", str(hooks / "changed.py"), *a], capture_output=True, text=True, cwd=repo)  # noqa: E731
        bad += ["new file not reported new"] * ("new f.txt" not in run("f.txt").stdout)
        run("--mark", "f.txt")
        bad += ["marked file not unchanged"] * (run("f.txt").stdout.strip() != "unchanged f.txt")
    for item in bad:
        print("  " + item)
    print("index.changed FAILED" if bad else "index.changed OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.changed installed")
