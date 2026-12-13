"""sleep.index: a night job rebuilds the trigram index and the definition map only when the tracked files changed.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.index/install.py <repo>
    python install.py --selftest

Card 082, bred from index.trigram (card 021) and index.defs (card 022). Copies sleep_index.py, trigram_index.py and
hookkit.py to .claude/hooks/ (defs_map.py too when dupes.graph is installed), adds one line to config/night.txt for
sleep.runner, and ignores graphify-out/. At session end the job compares size and mtime of every tracked file with the
last run: nothing changed -> nothing is rebuilt; else the index is rebuilt in full (so it equals a full rebuild, byte for
byte, by construction). Builds the core only: skip-when-fresh, no per-file patching, and card 024's change list is
this size-and-mtime test.
Why: the next session finds fresh indexes and does not pay for them at its start.
Cost every session: no bytes at start; seconds at session end, none when nothing changed. Measured: not measured.
Dies if a full rebuild is already under two seconds. Safe to run again; needs sleep.runner to be run at all.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = "index | 120 | python -S -B .claude/hooks/sleep_index.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_index.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.place(G / "kits" / "find" / "index" / "index.trigram", repo, "trigram_index.py")
    if (repo / ".claude" / "hooks" / "dupes_guard.py").is_file():
        settings_merge.place(G / "kits" / "find" / "index" / "index.defs", repo, "defs_map.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.index")
    settings_merge.ignore(repo, ["graphify-out/"], "sleep.index")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_index.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "trigram_index.py").is_file())
    bad += ["defs_map placed without dupes.graph"] * (repo / ".claude" / "hooks" / "defs_map.py").is_file()
    bad += ["graphify-out not ignored"] * ("graphify-out/" not in (repo / ".gitignore").read_text(encoding="utf-8"))
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.index FAILED" if bad else "sleep.index OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.index installed")
