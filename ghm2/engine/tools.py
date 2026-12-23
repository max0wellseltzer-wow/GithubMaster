"""Installing the programs pieces run (--install-tools), and the pieces a workspace recorded.

The table of programs and their install commands is engine/programs.py's (loadout/README.md). A launcher that is
missing too is installed first (uv before graphify); a `pkg <name>` command becomes this Linux's own package manager.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from engine import catalog, place, programs

ACCEPT = ["--accept-source-agreements", "--accept-package-agreements"]
MANAGERS = (("apt-get", ["install", "-y"]), ("dnf", ["install", "-y"]), ("pacman", ["-S", "--noconfirm"]),
            ("zypper", ["install", "-y"]), ("apk", ["add"]))


def command(name: str) -> list[str]:
    words = shlex.split(programs.programs()[name][0] or "")
    if words[:1] == ["pkg"]:
        manager = next(((tool, flags) for tool, flags in MANAGERS if shutil.which(tool)), None)
        if not manager:
            return []
        root = not hasattr(os, "geteuid") or os.geteuid() == 0
        words = (["sudo"] if not root and shutil.which("sudo") else []) + [manager[0], *manager[1], *words[1:]]
    return words + ACCEPT if words[:1] == ["winget"] else words


def order(gaps: dict) -> list[str]:
    out: list[str] = []
    for name in gaps:
        launcher = (command(name) or [""])[0]
        if launcher in programs.programs() and launcher not in out and (launcher in gaps or not programs.there(launcher)):
            out.append(launcher)
        if name not in out:
            out.append(name)
    return out


def repath() -> None:
    """Windows: PATH made what the registry says now (winget adds a program's folder there only)."""
    if os.name != "nt":
        return
    import winreg
    places = [(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
              (winreg.HKEY_CURRENT_USER, "Environment")]
    current = os.environ.get("PATH", "").split(os.pathsep)
    added: list = []
    for root, key in places:
        try:
            with winreg.OpenKey(root, key) as opened:
                value = os.path.expandvars(winreg.QueryValueEx(opened, "Path")[0])
        except OSError:
            continue
        added += [p for p in value.split(os.pathsep) if p and p not in current]
    os.environ["PATH"] = os.pathsep.join(current + added)


def install(gaps: dict, run=subprocess.run) -> list[str]:
    said, names, table = [], order(gaps), programs.programs()
    for name in names:
        words, what = command(name), table[name][1]
        found = shutil.which(words[0]) if words else None
        if not words:
            said.append(f"  {name}: no command to give. {what}")
        elif not found and words[0] not in names:
            said.append(f"  {name}: not installed, {words[0]} is not on this PC. By hand: {table[name][0]}")
        else:
            print(f"installing {name}: {table[name][0]}", flush=True)
            done = run([found or words[0], *words[1:]])
            if done.returncode == 0:
                repath()
            said.append(f"  {name}: " + ("ready" if programs.there(name) else
                                         "installed. Open a new terminal: this one's PATH is older" if done.returncode == 0 else
                                         f"the command failed (exit {done.returncode})"))
    return said


def presetmod():
    """loadout/presets/presetGHM.py, a piece-kind file: the one reader of presets."""
    folder = str(place.loadout() / "presets")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import presetGHM
    return presetGHM


def pieceset(repo: Path) -> list[str]:
    """Every piece a workspace recorded: its stacks less what it left out, plus what it added, plus its preset's."""
    record = catalog.Record.read(repo)
    pieces = [row.piece for row in catalog.lineup(record.stacks, record.extra, record.without)]
    preset = Path(repo) / ".claude" / "preset.txt"
    if preset.is_file():
        name = (preset.read_text(encoding="utf-8").split() or [""])[0]
        pieces += [p.split()[0] for p in presetmod().presets().get(name, {}).get("pieces", [])]
    return pieces
