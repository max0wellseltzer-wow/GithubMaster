"""Which memory is loaded at every start, in what order, and how big each part may grow. Installed by memory.tiers
as .claude/hooks/tiers.py, beside indra_check.py (memory.indra). Standard library only. No model.

    python tiers.py start [<repo>]     # the SessionStart hook: prints every tier, in the file's order
    python tiers.py check [<repo>]     # exit 1 when a tier is over its budget, missing, or the list is malformed

The list is <repo>/config/tiers.txt, one tier a line, in the order they are loaded:

    <budget in bytes>  <path in the repo>  [indra]

A plain tier is the whole file. A tier marked `indra` is the file's L0 and L1 only (its L2 is paged by id with
indra_check.py page). The order is the file's order and nothing else, and no line of what is printed carries a time, a count
or a size, so the text is byte for byte the same at every start until a tier's file changes: stable tiers first
means everything after them in the prompt can still be read from the cache when a later tier changes.

A budget is what a tier may cost every session, written down. `check` fails a tier that is over it; that is the
gate's line. At a start a tier over its budget is STILL LOADED WHOLE, with one line saying it is over: cutting a
memory at a byte count can cut a decision in half, and a session with half a rule is worse than a dear one.
A tier whose file is missing prints one line saying so, and `check` fails it.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "memory.indra"))            # installed: beside it. In GithubMaster: its piece
import indra_check  # noqa: E402

LIST = "config/tiers.txt"


def tiers(repo: Path) -> tuple[list[tuple[int, str, bool]], list[str]]:
    """([(budget, path, is indra), ...] in the list's order, the lines that are no tier)."""
    listed, bad, path = [], [], repo / LIST
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines() if path.is_file() else []:
        words = line.split()
        if not words or line.lstrip().startswith("#"):
            continue
        if len(words) in (2, 3) and words[0].isdigit() and int(words[0]) > 0 and words[2:] in ([], ["indra"]):
            listed.append((int(words[0]), words[1], words[2:] == ["indra"]))
        else:
            bad.append(line.strip())
    return listed, bad


def text_of(repo: Path, path: str, layered: bool) -> str | None:
    target = repo / path
    if not target.is_file():
        return None
    text = target.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    return indra_check.load(text) if layered else text.rstrip("\n") + "\n"


def start(repo: Path) -> str:
    out = []
    for budget, path, layered in tiers(repo)[0]:
        text = text_of(repo, path, layered)
        if text is None:
            out.append(f"[memory tier {path}: the file is missing]\n")
            continue
        over = len(text.encode("utf-8")) > budget
        out.append(f"[memory tier {path}" + (", its L0 and L1; a detail section: python .claude/hooks/indra_check.py page " + path + " <id>" if layered else "")
                   + ("; OVER ITS BUDGET, tell the owner" if over else "") + "]\n" + text)
    return "\n".join(out)


def check(repo: Path) -> list[str]:
    listed, bad = tiers(repo)
    faults = [f"{LIST}: not `<bytes> <path> [indra]`: {line[:80]}" for line in bad]
    faults += [f"{LIST} lists {path} twice" for path in sorted({p for _b, p, _l in listed}) if [p for _b, p, _l in listed].count(path) > 1]
    for budget, path, layered in listed:
        text = text_of(repo, path, layered)
        if text is None:
            faults.append(f"{path}: the file is missing")
            continue
        try:
            (repo / path).read_bytes().decode("utf-8")
        except UnicodeDecodeError as why:                  # a start still prints it, with a mark in place of the byte
            faults.append(f"{path}: byte {why.start} is not UTF-8 (saved by a program that writes another encoding): save it as UTF-8")
        if len(text.encode("utf-8")) > budget:
            size = len(text.encode("utf-8"))
            faults.append(f"{path}: {size:,} bytes loaded at every start, {size - budget:,} over its budget of {budget:,}")
    return faults


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="the memory loaded at every start: its order and its budgets")
    ap.add_argument("verb", choices=("start", "check"))
    ap.add_argument("repo", nargs="?", type=Path, default=None)
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    told = {}
    if a.repo is None and not sys.stdin.isatty():       # as a hook: the session's own folder (a worktree has its own memory files)
        try:
            told = json.loads(sys.stdin.read() or "{}")
            told = told if isinstance(told, dict) else {}
        except ValueError:
            told = {}
    repo = Path(a.repo or told.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or (HERE.parents[1] if HERE.parent.name == ".claude" else ".")).resolve()
    if not (repo / LIST).is_file() and os.environ.get("CLAUDE_PROJECT_DIR"):
        repo = Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()        # a folder inside the project: the project's list
    if a.verb == "start":
        print(start(repo), end="")
        return 0
    faults = check(repo)
    for line in faults:
        print(line)
    listed = tiers(repo)[0]
    print(f"memory tiers: {len(listed)} tiers, {len(faults)} faults")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
