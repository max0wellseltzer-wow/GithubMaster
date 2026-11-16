"""bench - which pieces stack on which. Installs every ordered pair of pieces in a temp folder and
writes the result as a grid to bench/STACKS.md. The grid is generated; never edit it by hand.

    python C:/GithubMaster/bench/bench.py              # run every pair, rewrite STACKS.md
    python C:/GithubMaster/bench/bench.py --stack starts/seed/seed.base kits/deny/deny.base ...
                                                       # install these in order, say whether the stack holds

A piece is any folder under guards/ or kits/ with an install.py, plus each start. A new piece shows up
in the grid on the next run; give it a line in ARGS only if its install.py needs arguments.

A cell is "row installed first, then column on top". It is a cross only when something observable went
wrong, and the word says what:
    needs-X            the piece refuses without X
    duplicate-guard    a second layout guard on one workspace
    needs-empty        a start on a folder that is not empty
    drops              an entry another piece added to a shared file is gone
    overwrites         a file another piece installed has different content
    not-idempotent     installing both a second time changed something
    breaks-check       the start's own check no longer passes
    error              anything else (the message is printed on stderr)

Exit code 1 if a cell in EXPECT comes out differently: those are the facts already proven by hand.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

G = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "STACKS.md"
# Files more than one install adds to. Their entries are compared one by one (entries()), not as a whole.
SHARED = {".claude/settings.json", "config/allowed-new.txt", ".gitignore", ".mcp.json",
          ".claude/hooks/stop_check.py"}
SKIP_DIRS = {".git", "graphify-out", "__pycache__"}

# How to start a workspace, and the command that proves it still works afterwards.
STARTS = {
    "starts/seed/seed.base": (["seed.py", "{repo}", "--purpose", "bench", "--name", "benchpkg"],
                              ["tools/check.py"]),
    "starts/project/project.base": (["new_project.py", "{repo}", "--purpose", "bench", "--name", "benchpkg",
                                     "--no-graph"], ["-I", "tests/test_benchpkg.py"]),
}
# Arguments an install.py needs. graphify is installed without building a graph: the bench tests
# stacking, not graphify, and a real build is slow.
ARGS = {
    "guards/sweep/sweep.repokit": ["--check", "python -c pass"],
    "kits/templates/templates.base": ["--dest", "docs/00-templates"],
    "kits/obsidian/obsidian.base": ["--templates", "docs/00-templates", "--new-notes", "docs/70-research/ideas"],
    "kits/graphify/graphify.base": ["--no-graph"],
}
REASONS = [
    (r"already has a layout guard", "duplicate-guard"),
    (r"needs (\S+) installed first", r"needs-\1"),
    (r"is not empty", "needs-empty"),
]
# Proven by hand before the bench existed (handoff 2026-11-15). (first, then) -> cell.
EXPECT = {
    ("starts/seed/seed.base", "guards/layout/layout.repokit"): "duplicate-guard",
    ("starts/seed/seed.base", "guards/rules/rules.base"): "ok",
    ("starts/seed/seed.base", "kits/deny/deny.base"): "ok",
    ("starts/seed/seed.base", "kits/templates/templates.base"): "ok",
    ("starts/seed/seed.base", "kits/obsidian/obsidian.base"): "ok",
    ("starts/seed/seed.base", "kits/graphify/graphify.base"): "ok",
    ("guards/layout/layout.repokit", "guards/sweep/sweep.repokit"): "ok",
    ("kits/deny/deny.base", "guards/sweep/sweep.repokit"): "needs-layout.repokit",
}


def pieces() -> list[str]:
    found = sorted(p.parent.relative_to(G).as_posix() for kind in ("guards", "kits")
                   for p in (G / kind).glob("*/*/install.py"))
    return list(STARTS) + found


def short(piece: str) -> str:
    return piece.rsplit("/", 1)[-1]


def install(piece: str, repo: Path) -> str:
    """Install one piece. Returns 'ok' or the reason word."""
    if piece in STARTS:
        args = [str(G / piece / STARTS[piece][0][0])] + [a.replace("{repo}", str(repo)) for a in STARTS[piece][0][1:]]
    else:
        if not (repo / ".git").exists():
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        args = [str(G / piece / "install.py"), str(repo), *ARGS.get(piece, [])]
    done = subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    if done.returncode == 0:
        return "ok"
    text = done.stderr + done.stdout
    for pattern, word in REASONS:
        hit = re.search(pattern, text)
        if hit:
            return hit.expand(word).rstrip(".")
    print(f"[{piece}] {text.strip()[-400:]}", file=sys.stderr)
    return "error"


def files(repo: Path) -> dict[str, str]:
    out = {}
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = Path(root) / name
            out[path.relative_to(repo).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def entries(repo: Path) -> set[str]:
    """Every entry in the shared files, as comparable strings: what one piece must never take from another."""
    out = set()
    settings = repo / ".claude/settings.json"
    if settings.is_file():
        data = json.loads(settings.read_text(encoding="utf-8"))
        out |= {"deny:" + rule for rule in data.get("permissions", {}).get("deny", [])}
        for event, groups in data.get("hooks", {}).items():
            out |= {"hook:" + event + ":" + json.dumps(group, sort_keys=True) for group in groups}
    mcp = repo / ".mcp.json"
    if mcp.is_file():
        out |= {"mcp:" + name for name in json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})}
    sweep = repo / ".claude/hooks/stop_check.py"
    if sweep.is_file():
        line = re.search(r"^CHECKS: list\[str\] = (\[.*\])  # set by", sweep.read_text(encoding="utf-8"), re.M)
        out |= {"check:" + cmd for cmd in (json.loads(line.group(1)) if line else [])}
    for name in ("config/allowed-new.txt", ".gitignore"):
        path = repo / name
        if path.is_file():
            out |= {name + ":" + line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
    return out


def check(start: str, repo: Path) -> bool:
    done = subprocess.run([sys.executable, "-B", *STARTS[start][1]], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.returncode == 0


def stack(order: list[str]) -> tuple[str, str]:
    """Install the pieces in order in one temp folder. Returns (verdict, the piece it stopped at)."""
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        for piece in order:
            before_files, before_entries = files(repo), entries(repo)
            verdict = install(piece, repo)
            if verdict != "ok":
                return verdict, piece
            if before_entries - entries(repo):
                return "drops", piece
            after = files(repo)
            if any(after.get(name) != digest for name, digest in before_files.items() if name not in SHARED):
                return "overwrites", piece
        settled = files(repo)
        for piece in order:
            if piece not in STARTS and install(piece, repo) != "ok":
                return "not-idempotent", piece
        if files(repo) != settled:
            return "not-idempotent", order[-1]
        for piece in order:
            if piece in STARTS and not check(piece, repo):
                return "breaks-check", piece
    return "ok", ""


def grid(names: list[str]) -> dict[tuple[str, str], str]:
    cells = {}
    for first in names:
        alone = stack([first])[0]
        for then in names:
            if alone != "ok":
                cells[first, then] = "first:" + alone
            elif first == then and first not in STARTS:
                cells[first, then] = "ok"      # stack([first]) already installed it twice
            else:
                cells[first, then] = stack([first, then])[0]
        print(f"{short(first):16} " + " ".join("." if cells[first, t] == "ok" else "x" for t in names), flush=True)
    return cells


def render(names: list[str], cells: dict[tuple[str, str], str]) -> str:
    lines = ["# What stacks on what", "",
             "Generated by `bench/bench.py`. Never edited by hand: run it again instead.", "",
             "Row = installed first. Column = installed on top of it. ✓ = both installed, nothing of the "
             "first was dropped or overwritten, a second install changed nothing, and the start's own check "
             "still passes.", "",
             "| first \\ then | " + " | ".join(short(n) for n in names) + " |",
             "|---|" + "---|" * len(names)]
    for first in names:
        row = cells[first, names[0]]
        if row.startswith("first:"):
            lines.append(f"| **{short(first)}** | " + f"cannot go first: {row[6:]} |" + " |" * (len(names) - 1))
            continue
        lines.append(f"| **{short(first)}** | " + " | ".join(
            "✓" if cells[first, t] == "ok" else "✗ " + cells[first, t] for t in names) + " |")
    no_installer = sorted(p.relative_to(G).as_posix() for kind in ("guards", "kits")
                          for p in (G / kind).glob("*/*") if p.is_dir() and not (p / "install.py").is_file())
    lines += ["", "No `install.py`, so not in the grid: " + (", ".join(f"`{p}`" for p in no_installer) or "none") + "."]
    return "\n".join(lines) + "\n"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", nargs="+", metavar="PIECE", help="install these pieces in order and report")
    a = ap.parse_args()
    if a.stack:
        unknown = [p for p in a.stack if p not in pieces()]
        if unknown:
            print("REFUSED: not a piece: " + ", ".join(unknown), file=sys.stderr)
            return 1
        verdict, at = stack(a.stack)
        print("STACK OK  " + " + ".join(short(p) for p in a.stack) if verdict == "ok"
              else f"STACK FAILS at {short(at)}: {verdict}")
        return 0 if verdict == "ok" else 1
    names = pieces()
    cells = grid(names)
    OUT.write_text(render(names, cells), encoding="utf-8", newline="\n")
    wrong = [(k, v, cells.get(k)) for k, v in EXPECT.items() if cells.get(k) != v]
    for (first, then), want, got in wrong:
        print(f"UNEXPECTED {short(first)} then {short(then)}: wanted {want}, got {got}", file=sys.stderr)
    print(f"wrote {OUT}  ({len(names)} pieces, {sum(v != 'ok' for v in cells.values())} crosses)")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
