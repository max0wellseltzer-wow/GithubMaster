"""What this PC remembers: the workspaces it knows (data/workspaces.txt) and what its owner is called."""

from __future__ import annotations

import os
import re
from pathlib import Path

from engine import place

HEADER = "# The workspaces GithubMaster knows on this PC: `ghm update` brings each up to date. One folder per line.\n"
NOBODY = "the owner"
NAME = re.compile(r"[^\W_][\w .-]{0,39}")


def _file() -> Path:
    return place.data() / "workspaces.txt"


def known() -> list[Path]:
    lines = _file().read_text(encoding="utf-8").splitlines() if _file().is_file() else []
    seen = dict.fromkeys(line.strip() for line in lines)
    return [Path(line) for line in seen if line and not line.startswith("#")]


def _write(paths: list[Path]) -> None:
    place.data().mkdir(parents=True, exist_ok=True)
    _file().write_text(HEADER + "".join(f"{p.as_posix()}\n" for p in dict.fromkeys(paths)), encoding="utf-8")


def remember(folder: Path) -> None:
    text = str(folder)
    if len(text.splitlines()) > 1 or text.splitlines() != [text]:
        raise SystemExit(f"REFUSED: a folder with a line break in its name cannot be tracked: {text!r}")
    _write([*known(), Path(folder).resolve()])


def forget(folder: Path) -> None:
    gone = Path(folder).resolve()
    _write([path for path in known() if path != gone])


def is_workspace(folder: Path) -> bool:
    folder = Path(folder)
    return (folder / "config" / "stack.txt").is_file() or (folder / ".claude" / "preset.txt").is_file()


def owner() -> str:
    try:
        name = (os.environ.get("GHM_OWNER") or place.owner_file().read_text(encoding="utf-8")).strip()
    except OSError:
        name = ""
    return name if NAME.fullmatch(name) else NOBODY


def christen(name: str) -> str:
    name = name.strip()
    if not NAME.fullmatch(name):
        raise SystemExit(f"REFUSED: {name!r} cannot be the owner's name. It starts with a letter or a digit and holds "
                         "letters, digits, spaces, dots and hyphens, 40 at most: it becomes a file name and a note header.")
    target = place.owner_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(name + "\n", encoding="utf-8", newline="\n")
    return name
