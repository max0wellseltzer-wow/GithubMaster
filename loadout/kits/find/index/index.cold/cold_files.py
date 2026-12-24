"""Folders no commit has touched in a year, kept out of a session's searches until someone needs them.

    python cold_files.py <repo> [--days N] [--min M]      the plan: each cold folder, its files and its last commit
    python cold_files.py <repo> --write                    put them in the repo's .ignore and .graphifyignore, in one block,
                                                           and one line in CLAUDE.md that says which folders are skipped
    python cold_files.py <repo> --undo                     take the block and the line out again
    python cold_files.py --dead <index.md> [--apply]      "N: line" for each index line whose file is gone; --apply removes them; exit 1 if any
    python cold_files.py --selftest

A Grep over a repo that holds old vendored code, a frozen archive or last year's experiments returns their hits too:
lines a session reads, does not need, and pays for on every later turn. Claude Code's Grep runs ripgrep (its Glob
still lists the files), and ripgrep skips what a `.ignore` file names (it is ripgrep's own file; git never reads it, so nothing
leaves the repo). This tool finds the folders where every file git tracks was last committed more than N days ago
(default 365) and that hold at least M files (default 5), keeps only the highest such folder of each branch, and
with --write puts them between two marker lines in <repo>/.ignore; --undo removes exactly that block and nothing
else. The same block goes in <repo>/.graphifyignore (gitignore lines, as graphify.base writes there), so the graph
and the map printed at start leave the cold folders out too; graphify.base's graph_fresh.py calls the graph stale
when that file is newer than it ("what the graph leaves out was changed"). A hidden folder is still there: Read opens
any file in it, a Grep that names the folder searches it, and `rg -uu` or the shell see it. Without a word a session
took "No files found" for "it does not exist" (2026-12-24), so --write also puts one line in CLAUDE.md that names the
folders. A repo that is no git repo, or has no cold folder, gets nothing written; a clone without its whole history
(git clone --depth) is told apart, since every file there looks as new as its first commit.
nearest: graphify's graph and index.trigram (what exists, by word); delta: this one decides what a search should not
see, by age. Cost every session: none until --write, then the line in CLAUDE.md (about 150 bytes); fewer search hits wherever it acts. Standard library only.
Carries the dead-line sweep (--dead, --apply) from index.tombstone (folded 2026-12-18): a line naming a file in backticks or
as a markdown link that exists neither beside the index nor from the git top is dead; live lines are kept byte for byte.
It keeps no record of removed lines (git history holds them). Cost the same: on demand only.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

DAYS, MIN = 365, 5
START, END = "# >>> index.cold: folders untouched in a long time; Read still opens them, `rg -uu` still sees them", "# <<< index.cold"


def ages(repo: Path) -> dict[str, float]:
    """Every tracked file and the time of the last commit that touched it, from one git log."""
    done = subprocess.run(["git", "-C", str(repo), "log", "--format=@%ct", "--name-only", "--no-renames"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    tracked = set(subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace").stdout.splitlines())
    out, when = {}, 0.0
    for line in done.stdout.splitlines():
        if line.startswith("@"):
            when = float(line[1:])
        elif line and line in tracked and line not in out:
            out[line] = when
    return out


def cold(repo: Path, days: int = DAYS, least: int = MIN, now: float | None = None) -> list[tuple[str, int, float]]:
    """(folder, files, newest commit) for each highest folder whose files are all older than `days`."""
    edge, files = (now or time.time()) - days * 86400, ages(repo)
    folders: dict[str, list[float]] = {}
    for path, when in files.items():
        parts = path.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            folders.setdefault("/".join(parts[:depth]), []).append(when)
    found = sorted(name for name, times in folders.items() if len(times) >= least and max(times) < edge)
    top = [name for name in found if not any(name.startswith(other + "/") for other in found)]
    return [(name, len(folders[name]), max(folders[name])) for name in top]


def block(text: str) -> tuple[str, str, str]:
    if START in text and END in text:
        head, rest = text.split(START, 1)
        return head, rest.split(END, 1)[0], rest.split(END, 1)[1]
    return text, "", ""


FILES = (".ignore", ".graphifyignore")     # ripgrep's (Glob, Grep), then graphify's (the graph and its map)


TOLD = "<!-- index.cold -->"                 # ends the line in CLAUDE.md, so --undo finds it


def write(repo: Path, names: list[str]) -> str:
    """The block, in each of FILES, and the line in CLAUDE.md. Returns the files written, for the line that says so."""
    for name in FILES:
        write_one(repo / name, names)
    untell(repo)
    note = repo / "CLAUDE.md"
    old = note.read_bytes().decode("utf-8") if note.is_file() else ""
    shown = ", ".join(f"{name}/" for name in names[:6]) + (f" and {len(names) - 6} more (.ignore)" if len(names) > 6 else "")
    line = f"A Grep skips {shown}: old code. No hit there is no proof; search it with the folder as `path`. {TOLD}\n"
    note.write_bytes((old + ("\n" if old and not old.endswith("\n") else "") + line).encode("utf-8"))
    return ", ".join((*FILES, "CLAUDE.md"))


def untell(repo: Path) -> bool:
    """The line taken out of CLAUDE.md, every other byte kept; a file that held nothing else goes. True when it was there."""
    note = repo / "CLAUDE.md"
    old = note.read_bytes().decode("utf-8", "surrogateescape") if note.is_file() else ""
    if TOLD not in old:
        return False
    rest = "".join(line for line in old.splitlines(True) if TOLD not in line)
    note.write_bytes(rest.encode("utf-8", "surrogateescape")) if rest else note.unlink()
    return True


def write_one(path: Path, names: list[str]) -> Path:
    head, _, tail = block(path.read_text(encoding="utf-8") if path.is_file() else "")
    lines = [START, *(f"/{name}/" for name in names), END]
    path.write_text(head.rstrip("\n") + ("\n" if head.strip() else "") + "\n".join(lines) + "\n" + tail.lstrip("\n"), encoding="utf-8")
    return path


def undo(repo: Path) -> bool:
    """The block taken out of each of FILES, and the line out of CLAUDE.md. True when one held it."""
    return any([untell(repo)] + [undo_one(repo / name) for name in FILES])


def undo_one(path: Path) -> bool:
    if not path.is_file():
        return False
    head, inside, tail = block(path.read_text(encoding="utf-8"))
    if not inside and START not in path.read_text(encoding="utf-8"):
        return False
    rest = (head.rstrip("\n") + "\n" + tail.lstrip("\n")).strip("\n")
    path.write_text(rest + "\n", encoding="utf-8") if rest else path.unlink()
    return True


NAMED = __import__("re").compile(r"`([^`\s]+\.[A-Za-z]\w*)`|\]\(([^)\s#]+)\)")


def dead_lines(index: Path, top: Path | None = None, apply: bool = False) -> list:
    """From index.tombstone: [(number, line)] of index lines naming a file that is gone; apply rewrites without them."""
    index = Path(index).resolve()
    if top is None:
        top = next((p for p in [index.parent, *index.parents] if (p / ".git").exists()), index.parent)
    with open(index, encoding="utf-8", newline="") as fh:
        lines = fh.readlines()
    dead = []
    for n, line in enumerate(lines, 1):
        found = NAMED.search(line)
        target = (found.group(1) or found.group(2)) if found else None
        if target and "://" not in target and not ((index.parent / target).exists() or (top / target).exists()):
            dead.append((n, line))
    if apply and dead:
        gone = {n for n, _ in dead}
        with open(index, "w", encoding="utf-8", newline="") as fh:
            fh.writelines(x for n, x in enumerate(lines, 1) if n not in gone)
    return dead


def selftest() -> int:
    import os
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    # 2026-12-04: a fixture repo must not take the machine's signing, hooks or line-ending config
    SAFE = ["-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]
    git = lambda *a, when=None: subprocess.run(["git", "-C", str(repo), *SAFE, *a], capture_output=True, text=True,  # noqa: E731
                                               env={**os.environ, **({"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else {})})
    git("init", "-q", "--template="), git("config", "user.email", "t@t"), git("config", "user.name", "t")
    for name in [f"vendor/old/lib{n}.py" for n in range(6)] + [f"vendor/old/deep/x{n}.py" for n in range(6)] + ["src/a.py"] * 1:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("x = 1\n", encoding="utf-8")
    for n in range(6):
        (repo / f"src/b{n}.py").write_text("y = 2\n", encoding="utf-8")
    git("add", "vendor"), git("commit", "-qm", "old", when="2020-01-01T00:00:00")
    git("add", "src"), git("commit", "-qm", "new")
    found = [row[0] for row in cold(repo)]
    bad += ["the cold folder was not found"] * ("vendor" not in found)
    bad += ["a folder inside a cold one was listed too"] * ("vendor/old" in found or "vendor/old/deep" in found)
    bad += ["a folder with new commits was called cold"] * ("src" in found)
    (repo / ".ignore").write_text("node_modules/\n", encoding="utf-8")
    write(repo, found)
    write(repo, found)
    text = (repo / ".ignore").read_text(encoding="utf-8")
    bad += ["the block was written twice"] * (text.count(START) != 1)
    bad += ["the owner's own line was lost"] * ("node_modules/" not in text)
    bad += ["the folder was not written"] * ("/vendor/" not in text)
    graph = (repo / ".graphifyignore").read_text(encoding="utf-8") if (repo / ".graphifyignore").is_file() else ""
    bad += ["the folder was not kept out of the graph too"] * ("/vendor/" not in graph or graph.count(START) != 1)
    told = (repo / "CLAUDE.md").read_text(encoding="utf-8") if (repo / "CLAUDE.md").is_file() else ""
    bad += ["a session is not told, once, which folders its searches skip"] * (told.count("vendor/") != 1)
    undo(repo)
    bad += ["--undo left the line in CLAUDE.md"] * (repo / "CLAUDE.md").exists()
    (repo / "CLAUDE.md").write_text("# Rules\n\nUse tabs.\n", encoding="utf-8")
    write(repo, found), undo(repo)
    bad += ["--write and --undo did not leave the owner's CLAUDE.md as it was"] * ((repo / "CLAUDE.md").read_text(encoding="utf-8") != "# Rules\n\nUse tabs.\n")
    (repo / "CLAUDE.md").unlink()
    thin = Path(tempfile.mkdtemp()) / "thin"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(thin)], capture_output=True)
    said = subprocess.run([sys.executable, "-B", __file__, str(thin)], capture_output=True, text=True).stdout
    bad += [f"a clone without its history was called warm: {said!r}"] * ("No folder" in said or "history" not in said)
    bad += ["--undo left the block or took the owner's line"] * ((repo / ".ignore").read_text(encoding="utf-8") != "node_modules/\n")
    bad += ["--undo left the block in .graphifyignore"] * (repo / ".graphifyignore").exists()
    # the edges: cold only when the last commit is older than the days (not equal), a folder needs the whole count of files,
    # the default is a year and five files, and nothing is written or taken out where there is nothing to do
    when = ages(repo)["vendor/old/lib0.py"]
    bad += ["a folder touched exactly N days ago was called cold"] * bool(cold(repo, 10, 5, now=when + 10 * 86400))
    bad += ["a folder touched N days and a second ago was not cold"] * (not cold(repo, 10, 5, now=when + 10 * 86400 + 1))
    bad += ["a folder of 12 files was not found at --min 12"] * (not cold(repo, 10, 12, now=when + 11 * 86400))
    bad += ["a folder of 12 files was found at --min 13"] * bool(cold(repo, 10, 13, now=when + 11 * 86400))
    bad += ["the default is not 365 days and 5 files"] * ((DAYS, MIN) != (365, 5) or bool(cold(repo, now=when + 365 * 86400)))
    bad += ["the first commit's folder was dated by its own file, not the newest"] * (cold(repo, 10, 5, now=when + 11 * 86400)[0][2] != when)
    bad += ["--undo answered True where there was no block"] * (undo(repo) is not False)
    (repo / ".ignore").write_text("keep/\n", encoding="utf-8")
    bad += ["--undo changed a file with no block"] * (undo(repo) is not False or (repo / ".ignore").read_text(encoding="utf-8") != "keep/\n")
    bad += ["a block with no end marker was read as a block"] * (block(START + "\nx/\n") != (START + "\nx/\n", "", ""))
    write(repo, ["vendor"])
    bad += ["the block was not written under the owner's lines"] * ((repo / ".ignore").read_text(encoding="utf-8").split("\n")[:2] != ["keep/", START])
    undo(repo)
    write_one(repo / "fresh", ["vendor"])
    bad += ["a new file did not start with the block"] * ((repo / "fresh").read_text(encoding="utf-8").split("\n")[0] != START)
    notes = Path(tempfile.mkdtemp())
    (notes / "a.md").write_text("A\n", encoding="utf-8")
    idx = notes / "index.md"
    orig = "# Index\r\n- [a](a.md)\r\n- `gone.py` old\r\n- [web](https://x.com/b.md)\r\nprose\r\n"
    idx.write_bytes(orig.encode("utf-8"))
    bad += ["--dead listed the wrong lines"] * ([n for n, _ in dead_lines(idx, notes)] != [3])
    bad += ["--dead without --apply changed the file"] * (idx.read_bytes().decode("utf-8") != orig)
    dead_lines(idx, notes, apply=True)
    bad += ["--apply did not remove only the dead line byte for byte"] * (idx.read_bytes().decode("utf-8") != orig.replace("- `gone.py` old\r\n", ""))
    bad += ["a clean index still lists dead lines"] * bool(dead_lines(idx, notes))
    for item in bad:
        print("  " + item)
    print("INDEX COLD FAILED" if bad else "INDEX COLD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--dead"] and len(sys.argv) > 2:
        found = dead_lines(Path(sys.argv[2]), apply="--apply" in sys.argv)
        for n, line in found:
            print(f"{n}: {line.rstrip()}")
        sys.exit(1 if found else 0)
    if not sys.argv[1:] or sys.argv[1].startswith("--"):
        sys.exit(__doc__)
    repo, rest = Path(sys.argv[1]).resolve(), sys.argv[2:]
    if not (repo / ".git").exists():
        sys.exit(f"REFUSED: {repo} is no git repo. Nothing was written.")
    if "--undo" in rest:
        print("index.cold taken out of .ignore, .graphifyignore and CLAUDE.md" if undo(repo) else "no index.cold block or line there")
        sys.exit(0)
    if subprocess.run(["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True).stdout.strip() == "true":
        print("This clone lacks its older history, so the age of its files cannot be told. `git fetch --unshallow` brings it. Nothing written.")
        sys.exit(0)
    days = int(rest[rest.index("--days") + 1]) if "--days" in rest else DAYS
    least = int(rest[rest.index("--min") + 1]) if "--min" in rest else MIN
    rows = cold(repo, days, least)
    for name, count, when in rows:
        print(f"{name}/  {count} files, last commit {time.strftime('%Y-%m-%d', time.localtime(when))}")
    if not rows:
        print(f"No folder of {least} or more files is untouched in {days} days. Nothing written.")
    elif "--write" in rest:
        print(f"written to {write(repo, [row[0] for row in rows])}")
    else:
        print(f"{len(rows)} cold folders. --write puts them in .ignore and .graphifyignore and names them in CLAUDE.md; --undo takes them out.")
