"""programsGHM - the programs GithubMaster's pieces run, kept inside GithubMaster.

    ghm programs                         each program: inside GHM, on this PC, or missing, and the command that fixes it
    ghm programs run <name> [args]       run a program GHM holds (deck, assay); needs nothing installed
    ghm programs install <name>          put a held program's command on PATH, as a small launcher that runs GHM's copy
    ghm programs sync <name> <clone>     take the program's newest commit from its own repo; refused when its tests fail
    ghm programs outside                 outside needs (a Python module, a program, another repo's folder) that GHM's code
                                         has and vendor/outside.txt does not explain; exit 1 if any
    python loadout/programsGHM.py --selftest

Why: GithubMaster called Deck and Assay but held neither, so a piece that used one did nothing on a PC without that
repo beside it (the owner, 2027-01-01: everything GHM uses is a part of GHM). vendor/ holds the copies and
vendor/programs.json says which commit each is, so a copy edited here by hand is told.

A `deck` already on PATH goes first: it is the owner's newer one, and both keep their notes in the same ~/.deck.
Programs GHM cannot hold (git, uv, graphify, rtk, claude) stay in loadout/README.md's table, with their commands.
Standard library only.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

G = Path(__file__).resolve().parent                      # loadout/
VENDOR = G.parent / "vendor"
RECORD = VENDOR / "programs.json"
OUTSIDE = VENDOR / "outside.txt"
LOOKED = ("loadout", "install", "apps", ".claude", "workshop/bench", "workshop/build", "cloud-environment")
RUNNERS = {"run", "Popen", "check_output", "check_call", "call", "which", "limited"}
# another of the owner's repos: at a fixed place (C:/brain, /home/user/brain), or beside this one (GM.parent / "assay")
OTHERS = r"(brain|deck|deck-lab|assay|herdr|forge|ember|autotrade\.2|Autotrade)"
SIBLING = re.compile(r"""["'](?:C:[/\\\\]+|/home/user/)%s\b|\.parents?(?:\[\d\])? / ["']%s["'/]""" % (OTHERS, OTHERS))


def record() -> dict:
    return json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.is_file() else {}


def files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def digest(folder: Path) -> str:
    """One hash of every file's name and text, line ends aside (a Windows checkout has its own)."""
    total = hashlib.sha256()
    for path in files(folder):
        total.update(path.relative_to(folder).as_posix().encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return total.hexdigest()[:16]


def held(name: str) -> list[str]:
    """The command that runs GHM's own copy; [] when GHM holds no such program."""
    row = record().get(name)
    start = VENDOR / name / row["start"] if row else None
    if not start or not start.is_file():
        return []
    if start.name != "__main__.py":
        return [sys.executable, "-B", str(start)]
    # a package is run by its name, with the folder that holds it first on the path: run as a file, its own folder would
    # be first, and deck/step, deck/see... would answer for modules of those names
    return [sys.executable, "-B", "-c", "import runpy, sys; sys.path[0] = sys.argv.pop(1); "
            f"runpy.run_module({start.parent.name!r}, run_name='__main__', alter_sys=True)", str(start.parents[1])]


def command(name: str) -> list[str]:
    """How to run a program here: the one on PATH, else GHM's own copy; [] when there is neither."""
    found = shutil.which(name)
    return [found] if found else held(name)


def own_skills() -> Path:
    """GHM's own skills as one flat folder, <name>/SKILL.md each, the shape of the owner's big library: what a tool
    that borrows skills uses on a computer without that library."""
    import skillsGHM
    top = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "own-skills"
    top.mkdir(parents=True, exist_ok=True)
    skillsGHM.install(top, skillsGHM.choose([], True))
    return top / ".claude" / "skills"


def launcher_folder() -> Path:
    return Path(sys.executable).parent if os.name == "nt" else Path.home() / ".local" / "bin"


def install(name: str, folder: Path | None = None) -> tuple[int, str]:
    if not held(name):
        return 1, f"REFUSED: GHM holds no program {name!r}. It holds: {', '.join(record())}"
    folder = folder or launcher_folder()
    target = folder / (name + (".cmd" if os.name == "nt" else ""))
    mine = "programsGHM.py"
    if target.is_symlink() or target.exists() and mine not in target.read_text(encoding="utf-8", errors="replace"):
        return 1, f"REFUSED: {target} is another program's; nothing was changed"
    folder.mkdir(parents=True, exist_ok=True)
    me = Path(__file__).resolve()
    if os.name == "nt":
        target.write_text(f'@"{sys.executable}" -B "{me}" run {name} %*\n', encoding="utf-8")
    else:
        import shlex
        target.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -B {shlex.quote(str(me))} run {name} \"$@\"\n",
                          encoding="utf-8", newline="\n")
        target.chmod(0o755)
    on = str(folder) in os.environ.get("PATH", "").split(os.pathsep)
    return 0, f"{name}: installed at {target}" + ("" if on else f"\nadd {folder} to PATH to type `{name}` anywhere")


def sync(name: str, clone: Path) -> tuple[int, str]:
    """Take the clone's committed files (the ones programs.json lists), once the clone's own tests pass."""
    rows = record()
    row = rows.get(name)
    if not row:
        return 1, f"REFUSED: GHM holds no program {name!r}. It holds: {', '.join(rows)}"

    def git(*words: str) -> str:
        done = subprocess.run(["git", "-C", str(clone), *words], capture_output=True, text=True, encoding="utf-8")
        return done.stdout.strip() if done.returncode == 0 else ""
    commit = git("rev-parse", "HEAD")
    if not commit:
        return 1, f"REFUSED: {clone} is not a git clone"
    if git("status", "--porcelain"):
        return 1, f"REFUSED: {clone} has edits that are not committed"
    now = VENDOR / name
    if now.is_dir() and row.get("digest") and digest(now) != row["digest"]:
        return 1, f"REFUSED: {now} was edited here. Put that edit in {row['repo']} first, or undo it"
    tests = subprocess.run([sys.executable, *row["tests"]], cwd=clone, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if tests.returncode:
        return 1, f"REFUSED: {name}'s own tests fail at {commit[:10]}:\n" + "\n".join((tests.stdout + tests.stderr).splitlines()[-15:])
    with tempfile.TemporaryDirectory(dir=VENDOR, prefix=".new-") as tmp:
        fresh = Path(tmp) / name
        for rel in git("ls-files", "-z", "--", *row["take"]).split("\0"):
            if rel and not any(rel == drop or rel.startswith(drop + "/") for drop in row.get("leave", [])):
                (fresh / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(clone / rel, fresh / rel)
        if not (fresh / row["start"]).is_file():
            return 1, f"REFUSED: {row['start']} is not in {clone} any more"
        if now.exists():
            now.rename(Path(tmp) / "old")
        fresh.rename(now)
    row.update(commit=commit, digest=digest(now))
    RECORD.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0, f"{name}: {len(files(now))} files from {row['repo']} at {commit[:10]}; its tests passed"


def status() -> tuple[int, str]:
    lines, bad = [], 0
    for name, row in record().items():
        folder = VENDOR / name
        state = ("MISSING from vendor" if not held(name) else
                 "EDITED here by hand: sync will refuse" if digest(folder) != row["digest"] else "inside GHM")
        bad += state != "inside GHM"
        on = shutil.which(name)
        lines.append(f"  {name:9} {state}, from {row['repo']} at {row['commit'][:10]}" + (f"; {on} on PATH goes first" if on else ""))
    import readyGHM
    for name, (how, what, _) in readyGHM.PROGRAMS.items():
        if name not in record():
            lines.append(f"  {name:9} " + ("on this PC" if readyGHM.there(name) else f"not on this PC: {how or 'install by hand'}") + f" ({what})")
    return int(bool(bad)), "PROGRAMS GHM's pieces run\n" + "\n".join(lines)


# ------------------------------------------------------------------ outside needs

def explained(text: str) -> dict:
    """`need | why it is not a fault` lines of outside.txt."""
    rows = (line.split("|", 1) for line in text.splitlines() if "|" in line and not line.startswith("#"))
    return {need.strip(): why.strip() for need, why in rows}


def needs_of(source: str, local: set) -> set:
    """The outside things one file asks for: `module x`, `program x`, `repo x`."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return set()
    out = set()
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
            [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
        out |= {f"module {top}" for top in (n.split(".")[0] for n in names) if top and top not in sys.stdlib_module_names and top not in local}
        if isinstance(node, ast.Call) and node.args:
            func = node.func
            called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            first, listed = node.args[0], False
            if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
                first, listed = first.elts[0], True
            owner = getattr(getattr(func, "value", None), "id", "")
            if called in RUNNERS and (called == "which" or listed and owner in ("subprocess", "warmrun")) \
                    and isinstance(first, ast.Constant) and isinstance(first.value, str) and re.fullmatch(r"[\w./-]+", first.value):
                out.add(f"program {first.value}")
    return out | {f"repo {fixed or beside}" for fixed, beside in SIBLING.findall(source)}


def outside(root: Path, known: dict) -> dict:
    """need -> the files that have it, for every need outside.txt does not explain."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "--", *LOOKED],
                            capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    every = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    local = {part.removesuffix(".py") for rel in (*every, *listed) for part in rel.split("/")}
    found: dict = {}
    for rel in listed:
        if rel.endswith(".py") and not {"vendor", "archived"} & set(rel.split("/")) and (root / rel).is_file():
            for need in needs_of((root / rel).read_text(encoding="utf-8", errors="replace"), local):
                if need not in known:
                    found.setdefault(need, []).append(rel)
    return found


def selftest() -> int:
    bad = []
    for name, row in record().items():
        bad += [f"{name}: vendor/{name} is not the copy programs.json names"] * (digest(VENDOR / name) != row["digest"])
        with tempfile.TemporaryDirectory() as tmp:            # a PC with no Deck, no Assay, no home and nothing on PATH
            env = {**os.environ, "HOME": tmp, "USERPROFILE": tmp, "DECK_HOME": tmp, "PATH": str(Path(shutil.which("git") or "git").parent)}
            done = subprocess.run([*held(name), *row["try"]], cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", stdin=subprocess.DEVNULL, timeout=120)
            bad += [f"{name} {' '.join(row['try'])}: exit {done.returncode} {done.stderr[-300:]}"] * (done.returncode != 0 or row["says"] not in done.stdout)
            code, said = install(name, Path(tmp) / "bin")
            target = Path(tmp) / "bin" / (name + (".cmd" if os.name == "nt" else ""))
            ran = subprocess.run([str(target), *row["try"]], cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", stdin=subprocess.DEVNULL, timeout=120) if not code else None
            bad += [f"{name}'s launcher does not run it: {said}"] * (ran is None or row["says"] not in ran.stdout)
            target.write_text("another program", encoding="utf-8")
            bad += [f"{name}: another program's command was overwritten"] * (install(name, Path(tmp) / "bin")[0] == 0)
    planted = "import os, leftpad\nimport subprocess\nsubprocess.run(['frobnicate', 'x'])\nP = '/home/user/brain/x'\nimport helper\n"
    got = needs_of(planted, {"helper"})
    bad += [f"planted needs, found {sorted(got)}"] * (got != {"module leftpad", "program frobnicate", "repo brain"})
    bad += [f"outside: {need} ({', '.join(where[:2])})" for need, where in
            outside(G.parent, explained(OUTSIDE.read_text(encoding="utf-8"))).items()] if (G.parent / ".git").exists() else []
    print("\n".join(bad) if bad else f"PROGRAMS OK: {', '.join(record())} run from inside GHM; every outside need is explained")
    return int(bool(bad))


def main(argv: list[str]) -> int:
    word, rest = (argv[0], argv[1:]) if argv else ("", [])
    if word == "--selftest":
        return selftest()
    if word == "run" and rest:
        start = held(rest[0])
        if not start:
            print(f"REFUSED: GHM holds no program {rest[0]!r}. It holds: {', '.join(record())}")
            return 1
        return subprocess.run([*start, *rest[1:]]).returncode
    if word == "install" and len(rest) == 1:
        code, said = install(rest[0])
    elif word == "sync" and len(rest) == 2:
        code, said = sync(rest[0], Path(rest[1]).resolve())
    elif word == "outside" and not rest:
        found = outside(G.parent, explained(OUTSIDE.read_text(encoding="utf-8")))
        code = int(bool(found))
        said = "\n".join(f"{need}: {', '.join(where[:4])}" for need, where in sorted(found.items())) or "every outside need is explained"
    elif not word:
        code, said = status()
    else:
        code, said = 2, "usage: " + (__doc__ or "").split("\n\n")[1].strip()
    print(said)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
