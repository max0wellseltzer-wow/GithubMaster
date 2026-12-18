"""index.ring: a hash ring that puts each key in one shard file, so adding a shard moves about 1/n of the keys, not all.

Card 182, bred from index.chunks x consistent-hash (grafting): chunks go to shards by a hash ring, so adding a shard
moves about 1/n of them.

    python -B install.py <repo>          copies ring.py and hookkit.py to .claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

A library with no hook: other index cards import it. Cost every session: 0 at start; disk only. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "ring.py")
    settings_merge.place(G / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += ["ring.py was not copied"] * (not (hooks / "ring.py").is_file())
    bad += ["hookkit.py was not copied"] * (not (hooks / "hookkit.py").is_file())
    ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "ring.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy failed: {ran.stdout.strip()[-120:]}"] * (ran.returncode != 0)
    print("\n".join("  " + item for item in bad))
    print("INDEX RING INSTALL FAILED" if bad else "INDEX RING INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.ring installed")
