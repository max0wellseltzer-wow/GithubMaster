"""The programs pieces run (rtk, graphify, uv, python...): which are on this PC, which pieces need which, and the
banner that says so. The one table is loadout/README.md (program | needed by | install | what | also found at),
with a second table (program | macos | linux) for the other systems' install commands.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from engine import place

WIDTH = 78
DESKTOP = {"obsidian"}


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def _skip(first: str) -> bool:
    return first in ("program", "") or set(first) <= set("-")


@lru_cache(maxsize=None)
def table(system: str = sys.platform) -> tuple[dict, dict]:
    """PROGRAMS: name -> (install command or None, what it is, other places it counts as there).
    NEEDS: a piece's last part (or a family prefix ending in '.') -> program names."""
    text = (place.loadout() / "README.md").read_text(encoding="utf-8")
    column = {"darwin": 1}.get(system, 2 if system.startswith("linux") else 0)
    local = {}
    for cells in map(_cells, text.splitlines()):
        if column and len(cells) == 3 and not _skip(cells[0]):
            hit = re.fullmatch(r"`(.+)`", cells[column])
            if hit:
                local[cells[0]] = hit.group(1).replace("\\|", "|")
    programs, needs = {}, {}
    for cells in map(_cells, text.splitlines()):
        if len(cells) != 5 or _skip(cells[0]):
            continue
        name, users, how, what, places = cells
        hit = re.fullmatch(r"`(.+)`", how)
        command = local.get(name) or (hit.group(1).replace("\\|", "|") if hit else None)
        programs[name] = (command, what, re.findall(r"`([^`]+)`", places))
        for user in re.findall(r"`([^`]+)`", users):
            needs.setdefault(user[:-1] if user.endswith("*") else user, []).append(name)
    return programs, needs


def programs() -> dict:
    return table()[0]


def there(name: str) -> bool:
    if name == "python":
        found = shutil.which("python")
        if not found:
            return False
        try:
            done = subprocess.run([found, "-c", "import sys; print(sys.version_info >= (3, 11))"], capture_output=True,
                                  text=True, stdin=subprocess.DEVNULL, timeout=60)
        except subprocess.TimeoutExpired:
            return False
        return done.stdout.strip() == "True"
    if name == "obsidian":
        return bool(shutil.which("obsidian")) or any(Path(p).expanduser().exists() for p in programs()[name][2])
    if name == "graphify" and os.name == "nt":
        merge = place.sdk("settings_merge")
        server = merge.piece(merge.find_piece("graphify.base") / "install.py").GRAPHIFY_PY
        return bool(shutil.which("graphify")) and server.exists()
    return bool(shutil.which(name))


def needs(pieces: list[str]) -> dict:
    """program -> the pieces (by last part) that run it, in the table's order."""
    found: dict = {}
    for piece in pieces:
        tail = piece.rsplit("/", 1)[-1]
        for key, names in table()[1].items():
            if tail == key or (key.endswith(".") and tail.startswith(key)):
                for name in names:
                    found.setdefault(name, []).append(tail)
    found["git"] = found["python"] = ["every piece"] if pieces else []
    return {name: found[name] for name in programs() if found.get(name)}


def missing(pieces: list[str]) -> dict:
    return {name: users for name, users in needs(pieces).items() if not there(name)}


def banner(gaps: dict, where: str, fixer: str | None = None) -> str:
    if not gaps:
        return ""
    fixer = fixer or f'python "{(place.loadout() / "readyGHM.py").as_posix()}"'
    band = ("▓▒░ " * (WIDTH // 4 + 2))[:WIDTH]
    title = f"⚠  GITHUBMASTER: {len(gaps)} PROGRAM{'S' if len(gaps) > 1 else ''} NOT READY. THE PIECES BELOW WILL NOT WORK  ⚠"
    lines = [band, title.center(WIDTH), band]
    for name, users in gaps.items():
        lines += [f"  ✗ {name:9} {programs()[name][1]}", f"      stops:  {', '.join(dict.fromkeys(users))}",
                  "      fix:    " + (programs()[name][0] or "by hand: there is no command to give")]
    return "\n".join(lines + ["", f"  fix all:  {fixer} {where} --install-tools", band])
