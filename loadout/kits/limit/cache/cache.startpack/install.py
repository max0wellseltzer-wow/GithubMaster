"""cache.startpack: one SessionStart entry that runs the start hooks listed in .claude/startpack.txt in parallel and
gives back one deduped, stable-first, byte-capped packet, logging each hook's bytes and ms to ~/.githubmaster/startbytes.tsv.

Why: this repo fired 16 SessionStart hooks (workshop/research/2026-12-18_full-use/IDEAS.md, ideas #1, #2, #3, #13, #47):
16 Python starts and 16 blocks of start text that every turn re-reads, with nothing deduping, ordering or counting them.
Cost every session: one hook run at SessionStart plus the hooks it lists (in parallel); the packet is at most
GHM_STARTPACK_CAP bytes (6000). Measured: throwaway clone of GithubMaster, 2026-12-18 (build-A.md): the numbers are there.
The hook itself is cache_startpack.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies cache_startpack.py and hookkit.py to .claude/hooks/, wires SessionStart
    python -B install.py --selftest
Then move the repo's other SessionStart hooks into .claude/startpack.txt (`cache_startpack.py adopt <repo>` prints it).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_startpack.py", {'SessionStart': ''}, "--hook")


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert "cache_startpack.py\\\" --hook" in json.dumps(cfg["hooks"]["SessionStart"]), cfg
        assert (repo / ".claude" / "hooks" / "cache_startpack.py").read_bytes() == (HERE / "cache_startpack.py").read_bytes()
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap, "not safe to run twice"
    done = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_startpack.py"), "--selftest"],
                          capture_output=True, text=True)
    print(done.stdout.strip())
    return done.returncode


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.startpack installed")
