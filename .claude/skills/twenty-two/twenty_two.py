"""twenty_two: the proof that every program in this skill still runs and still passes its own checks.

    python twenty_two.py --selftest

Runs each flow in flows/ through run.mjs on its own example, side by side, in a temp folder. The two that need a fresh
Claude (bottle, strangers) must stop at their first question. Without Node 18+ it says so and checks only the table.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASKS_CLAUDE = {"bottle", "strangers"}


def ids() -> list:
    return sorted(p.stem for p in (HERE / "flows").glob("*.mjs") if p.stem != "index")


def table() -> set:
    """The ids SKILL.md offers: the second cell of each row."""
    return set(re.findall(r"^\|[^|]+\| ([a-z]+) \|", (HERE / "SKILL.md").read_text(encoding="utf-8"), re.M)) - {"id"}


def node() -> str | None:
    found = shutil.which("node")
    if not found:
        return None
    said = subprocess.run([found, "--version"], capture_output=True, text=True).stdout
    major = re.match(r"v(\d+)", said)
    return found if major and int(major[1]) >= 18 else None


def run(exe: str, args: list, out: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "TT_ASK"}
    return subprocess.run([exe, str(HERE / "run.mjs"), *args, f"--out={out}"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=240, env=env)


def scratch_repo(folder: Path) -> Path:
    """Twelve files in four groups that change together: with fewer, files dealt out at random pair up nearly as often."""
    git = ["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
           "-c", f"core.hooksPath={folder}", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]
    folder.mkdir()
    subprocess.run([*git, "init", "-q"], check=True, capture_output=True)
    for turn in range(24):
        for name in ("abc", "def", "uvw", "xyz")[turn % 4]:
            (folder / f"{name}.txt").write_text(f"{turn}\n", encoding="utf-8")
        subprocess.run([*git, "add", "."], check=True, capture_output=True)
        subprocess.run([*git, "commit", "-q", "-m", f"turn {turn}"], check=True, capture_output=True)
    return folder


def selftest() -> int:
    assert table() == set(ids()), f"SKILL.md's table and flows/ differ: {sorted(table() ^ set(ids()))}"
    exe = node()
    if not exe:
        print("twenty_two selftest: ok (table only: no Node 18+ here)")
        return 0
    with tempfile.TemporaryDirectory() as t:
        given = {"stars": [str(scratch_repo(Path(t) / "repo"))]}

        def one(name: str) -> str | None:
            out = Path(t) / name
            got = run(exe, [name, *given.get(name, [])], out)
            if name in ASKS_CLAUDE:
                return None if got.returncode == 3 and list((out / "questions").glob("*.question.txt")) else f"{name}: did not ask"
            if got.returncode or not (out / "result.txt").is_file():
                return f"{name}: exit {got.returncode}: {(got.stdout + got.stderr)[-400:]}"
            return None
        with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
            bad = [b for b in pool.map(one, ids()) if b]
    assert not bad, "\n".join(bad)
    print(f"twenty_two selftest: ok ({len(ids())} programs)")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(__doc__)
    sys.exit(2)
