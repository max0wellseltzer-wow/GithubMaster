"""rowsGHM.py: the bench's append-only logs (usage.txt, exams.txt) kept as one file per row, so they never block a merge.

Many sessions add rows at once, each on its own branch. One shared file conflicted at every merge: rows added at the
same end of the same file, and GitHub's merge button ignores the `merge=union` driver in .gitattributes (session cards
2026-11-24_Z7V9VerX, 2026-11-27_zrRFsAQT). So a log named `<folder>/usage.txt` is now the folder `<folder>/usage.d/`:
every row a file of its own, named by its UTC time and a random id. Two branches that both add rows add different
files, and git merges them without asking. The rows from before the split are one frozen file, `00000000_legacy.txt`,
first by name; nothing appends to it.

Readers get one text, as the single file gave it: a single `usage.txt` where one is still there (a selftest's temp
log), then every row file in name order, which is time order. A writer adds a row file when the folder exists, and
appends to the single file otherwise, so a temp log in a selftest keeps working unchanged.

    python -B workshop/bench/rowsGHM.py --selftest
    python -B workshop/bench/rowsGHM.py cat usage.txt      every row of a log, oldest first (what `cat usage.txt` was)
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

LEGACY = "00000000_legacy.txt"      # the rows from before the split; sorts first


def folder(log: Path) -> Path:
    """usage.txt -> usage.d: where the log's row files are."""
    log = Path(log)
    return log.with_name(log.stem + ".d")


def parts(log: Path) -> list[Path]:
    """The files that hold the log's rows, oldest first."""
    log, rows = Path(log), folder(log)
    return ([log] if log.is_file() else []) + (sorted(p for p in rows.iterdir() if p.is_file() and p.suffix == ".txt")
                                               if rows.is_dir() else [])


def exists(log: Path) -> bool:
    """True when the log has a file or a row folder: what `log.is_file()` asked before the split."""
    return Path(log).is_file() or folder(log).is_dir()


def text(log: Path, errors: str = "strict") -> str:
    """Every row of the log as one text, each row ending in a newline: what `log.read_text()` gave before the split."""
    out = []
    for part in parts(log):
        body = part.read_text(encoding="utf-8", errors=errors)
        out.append(body if not body or body.endswith("\n") else body + "\n")
    return "".join(out)


def lines(log: Path, errors: str = "strict") -> list[str]:
    return text(log, errors).splitlines()


_LAST = 0   # the microsecond this process last named a row by: its next row's is later, so a coarse clock (Windows
            # ticks ~16 ms) cannot give two of its rows one stamp and leave their order to the random suffix


def append(log: Path, row: str) -> Path:
    """Add one row (one line, or several lines written as one run's record) and say which file holds it."""
    log, rows = Path(log), folder(log)
    body = row if row.endswith("\n") else row + "\n"
    if not rows.is_dir():
        with log.open("a", encoding="utf-8", newline="\n") as out:
            out.write(body)
        return log
    global _LAST
    _LAST = max(int(time.time() * 1_000_000), _LAST + 1)
    seconds, micro = divmod(_LAST, 1_000_000)
    name = time.strftime("%Y%m%dT%H%M%S", time.gmtime(seconds)) + f".{micro:06d}Z_" + os.urandom(4).hex() + ".txt"
    path = rows / name
    with path.open("x", encoding="utf-8", newline="\n") as out:   # "x": two writers never share a file
        out.write(body)
    return path


def merge_selftest(repo: Path) -> list[str]:
    """Two branches from one commit each add rows to both logs; each merges into the base with no conflict, as GitHub's
    merge button merges (no merge driver: .gitattributes is not read for these)."""
    import subprocess
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=env, timeout=60)  # noqa: E731
    repo.mkdir()
    git("init", "-q", "-b", "base")
    for log in ("usage.txt", "exams.txt"):
        folder(repo / log).mkdir()
        (folder(repo / log) / LEGACY).write_text("old\n", encoding="utf-8")
    git("add", "-A"), git("commit", "-qm", "base")
    for side in ("a", "b"):
        git("checkout", "-q", "-b", side, "base")
        for log in ("usage.txt", "exams.txt"):
            append(repo / log, f"row from {side}")
        git("add", "-A"), git("commit", "-qm", side)
    git("checkout", "-q", "base")
    merged = [git("merge", "-q", "--no-edit", side).returncode for side in ("a", "b")]
    got = sorted(lines(repo / "usage.txt"))
    return [f"two branches' rows did not merge cleanly: {merged} {got}"] * (merged != [0, 0] or got != ["old", "row from a", "row from b"])


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        single = Path(tmp) / "exams.txt"
        bad += ["no log: not empty"] * (text(single) != "" or exists(single))
        append(single, "a")
        append(single, "b\n")
        bad += ["no folder: rows not appended to the single file"] * (single.read_text(encoding="utf-8") != "a\nb\n")
        log = Path(tmp) / "usage.txt"
        folder(log).mkdir()
        bad += ["an empty folder is not a log that exists"] * (not exists(log) or text(log) != "")
        (folder(log) / LEGACY).write_text("old1\nold2", encoding="utf-8")    # no last newline: still a row of its own
        made = [append(log, f"new{i}") for i in range(3)]
        bad += ["a row went to the single file"] * log.exists()
        bad += ["rows not one file each"] * (len({p.name for p in made}) != 3 or any(p.parent != folder(log) for p in made))
        bad += [f"rows out of order: {lines(log)}"] * (lines(log) != ["old1", "old2", "new0", "new1", "new2"])
        (folder(log) / "notes.md").write_text("not a row\n", encoding="utf-8")
        bad += ["a file that is not .txt was read as rows"] * ("not a row" in text(log))
        log.write_text("first\n", encoding="utf-8")                          # a single file and a folder: the file first
        bad += ["single file not read first"] * (lines(log)[:2] != ["first", "old1"])
        tick, time.time = time.time, lambda: 1766500000.0          # a clock that does not move between rows (Windows)
        try:
            still = Path(tmp) / "still.txt"
            folder(still).mkdir()
            for i in range(5):
                append(still, f"r{i}")
        finally:
            time.time = tick
        bad += [f"rows in one clock tick out of order: {lines(still)}"] * (lines(still) != [f"r{i}" for i in range(5)])
        bad += merge_selftest(Path(tmp) / "repo")
    print("\n".join(bad) or "ROWS OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["cat"] and len(argv) == 2:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text(Path(argv[1]), "replace"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
