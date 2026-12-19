"""The catalog: every stack (loadout/stacks/*.txt) and every piece (a folder under loadout/ holding install.py),
read as data. A Lineup is the ordered pieces a set of stacks resolves to, with the floor pieces last.

A Piece is named by its path under loadout/ (`kits/limit/breath/breath.ladder`); its last part (`breath.ladder`)
finds it at any depth, and a `+option` suffix falls back to the bare name.
"""

from __future__ import annotations

import ast
import difflib
import re
import shlex
import textwrap
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path, PurePosixPath, PureWindowsPath

from engine import place

FLOOR = ("kits/limit/breath/breath.ladder", "checks/doctor/doctor.base")
RECORD = "config/stack.txt"
NOTED = "# The stacks applied here."


def plural(count: int) -> str:
    return f"{count} piece{'' if count == 1 else 's'}"


# ------------------------------------------------------------------ pieces

@lru_cache(maxsize=None)
def _index(root: str) -> dict:
    found: dict = {}
    for script in sorted(Path(root).rglob("install.py")):
        if "__pycache__" not in script.parts:
            found.setdefault(script.parent.name, []).append(script.parent)
    return found


def locate(name: str) -> str:
    """A recorded or typed piece name to its path under loadout/ as it is now; unknown names are kept as written."""
    root = place.loadout()
    last = name.replace("\\", "/").rstrip("/").split("/")[-1]
    for want in dict.fromkeys([last, last.split("+")[0]]):
        hits = _index(str(root)).get(want, [])
        if len(hits) == 1:
            return hits[0].relative_to(root).as_posix()
        if len(hits) > 1:
            break
    return name


def every_piece() -> list[str]:
    root = place.loadout()
    return sorted(folder.relative_to(root).as_posix() for folders in _index(str(root)).values() for folder in folders
                  if folder.name.split(".")[0].split("+")[0] == folder.parent.name)


def typed(word: str) -> str:
    """The piece a person typed: its path or a last part only one piece has."""
    have = every_piece()
    tail = word.replace("\\", "/").strip("/").rsplit("/", 1)[-1]
    hits = [piece for piece in have if piece.rsplit("/", 1)[-1] == tail]
    if len(hits) == 1:
        return hits[0]
    near = difflib.get_close_matches(word, have + [piece.rsplit("/", 1)[-1] for piece in have], 3, 0.5)
    pieces_map = (place.home() / "workshop" / "maps" / "PIECES.md").as_posix()
    raise SystemExit(f"REFUSED: {word!r} is not a piece." + (f" Did you mean {' or '.join(near)}?" if near else "")
                     + f" Every piece is listed in {pieces_map}.")


def blurb(script: Path) -> str:
    """A piece (or start) in one sentence: the first sentence of its script's docstring."""
    doc = ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or ""
    first = " ".join(doc.split("\n\n")[0].split())
    return first.split(". ")[0].rstrip(".") + "."


def describe(piece: str) -> str:
    return blurb(place.loadout() / piece / "install.py")


def prerequisites(piece: str) -> list[str]:
    script = place.loadout() / piece / "install.py"
    text = script.read_text(encoding="utf-8") if script.is_file() else ""
    found = re.findall(r"needs ([\w.+]+) installed first", text) + re.findall(r'needs=\("[^"]+",\s*"([\w.+]+)"\)', text)
    if not found:
        return []
    tails = {piece.rsplit("/", 1)[-1] for piece in every_piece()}
    return [need for need in found if need in tails]


# ------------------------------------------------------------------ stacks

def stacks() -> list[str]:
    return sorted(path.stem for path in (place.loadout() / "stacks").glob("*.txt"))


def _outside(word: str) -> bool:
    return bool(PureWindowsPath(word).anchor or PurePosixPath(word).is_absolute()
                or ".." in Path(word.replace("\\", "/")).parts)


def stack(name: str, seen: tuple = ()) -> list[tuple[str, list]]:
    folder = place.loadout() / "stacks"
    path = folder / f"{name}.txt"
    if not re.fullmatch(r"[\w.+-]+", name) or not path.is_file() or name in seen:
        raise SystemExit(f"REFUSED: there is no stack named {name!r} in {folder}. The stacks: {', '.join(stacks())}.")
    out: list = []
    for line in path.read_text(encoding="utf-8").splitlines():
        words = shlex.split(line, comments=True)
        if not words:
            continue
        if words[0] == "stack":
            out += stack(words[1], seen + (name,))
            continue
        if _outside(words[0]):
            raise SystemExit(f"REFUSED: {path} names {words[0]!r}, a path outside loadout/. Nothing was installed.")
        out.append((locate(words[0]), words[1:]))
    return out


def purpose(name: str) -> str:
    top = []
    for line in (place.loadout() / "stacks" / f"{name}.txt").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            break
        top.append(line.lstrip("#").strip())
    return " ".join(top)


# ------------------------------------------------------------------ a workspace's record

@dataclass
class Record:
    stacks: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)       # piece -> arguments, from `with` lines
    without: list = field(default_factory=list)

    @classmethod
    def read(cls, repo: Path) -> "Record":
        path, record = Path(repo) / RECORD, cls()
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        for at, line in enumerate(lines, 1):
            try:
                words = shlex.split(line, comments=True)
            except ValueError as error:
                raise SystemExit(f"REFUSED: {path} line {at} cannot be read ({error}): {line.strip()[:80]}")
            if words[:1] == ["with"] and words[1:]:
                record.extra[locate(words[1])] = words[2:]
            elif words[:1] == ["without"]:
                record.without += map(locate, words[1:])
            elif words:
                record.stacks.append(words[0])
        return record

    def write(self, repo: Path) -> None:
        path = Path(repo) / RECORD
        kept = [line for line in (path.read_text(encoding="utf-8").splitlines() if path.is_file() else [])
                if line.startswith("#") and not line.startswith(NOTED)]
        named = {piece for name in self.stacks for piece, _ in stack(name)}
        lines = [f"{NOTED} To apply them again: ghm apply <this folder>", *kept, *self.stacks,
                 *("with " + shlex.join([piece, *args]) for piece, args in self.extra.items() if args or piece not in named),
                 *("without " + piece for piece in self.without)]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ a lineup and its plan

@dataclass
class Row:
    piece: str
    args: list
    source: str            # "stack <name>", "added by --with" or "floor: under every stack"

    @property
    def tail(self) -> str:
        return self.piece.rsplit("/", 1)[-1]


def lineup(names: list, extra: dict | None = None, without: list | None = None) -> list[Row]:
    extra, without = extra or {}, without or []
    rows = [Row(piece, args + extra.get(piece, []), f"stack {name}") for name in names for piece, args in stack(name)]
    have = {row.piece for row in rows}
    rows += [Row(piece, args, "added by --with") for piece, args in extra.items() if piece not in have]
    have = {row.piece for row in rows}
    rows += [Row(piece, [], "floor: under every stack") for piece in FLOOR if names and piece not in have]
    out: list[Row] = []
    for row in rows:
        if row.piece not in without and (row.piece, row.args) not in [(o.piece, o.args) for o in out]:
            out.append(row)
    return out


def plan_lines(rows: list[Row], where: str) -> list[str]:
    out = []
    for at, row in enumerate(rows):
        head = f"{at + 1:3}  {row.piece}" + (" " + shlex.join(row.args) if row.args else "")
        out.append(head + ("" if row.source.startswith("stack ") else f"   ({row.source})"))
        out.append(textwrap.fill(describe(row.piece), 116, initial_indent=" " * 7, subsequent_indent=" " * 7))
        out += [f"       NEEDS {need} first, and nothing above installs it: it must already be in {where}"
                for need in prerequisites(row.piece) if not any(r.tail.startswith(need) for r in rows[:at])]
    return out
