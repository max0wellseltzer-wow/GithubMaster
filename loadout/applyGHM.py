"""Apply a stack: a named list of pieces, installed in order and recorded in the workspace.

    python <GithubMaster>/loadout/applyGHM.py                         # the guide: every start and stack, what to type
    python <GithubMaster>/loadout/applyGHM.py <repo> <stack> --plan   # what would be installed; installs nothing
    python <GithubMaster>/loadout/applyGHM.py <repo> <stack> [--with "<piece> <arguments>" ...] [--without <piece> ...]
    python <GithubMaster>/loadout/applyGHM.py <repo>                  # what it recorded, again: the update
    python <GithubMaster>/loadout/applyGHM.py <repo> --remove [--plan]   # takes GithubMaster's unedited hooks out
    python <GithubMaster>/loadout/applyGHM.py <repo> [<stack>] --install-tools   # first installs the programs its pieces run
    python <GithubMaster>/loadout/applyGHM.py --owner <name>          # what this PC's owner is called

A stack is stacks/<name>.txt. One piece per line, `<kind>/<thing>/<variant> [arguments]`; `#`
starts a comment, and the comment at the top says what the stack is for; `stack <name>` puts another stack's
pieces first. Each piece is installed by its own install.py, so a stack holds no logic. Installers only add
(briefs.base, gone 2026-12-24, alone moved other pieces' start hooks under its runner, and --undo puts them back),
so applying a stack twice changes nothing, and applying it again from a newer GithubMaster is how a workspace
is updated.

An apply writes down what it left in .claude/hooks (.claude/ghm-installed.json, after spec-kit's install manifest,
MIT). A hook script edited since then, and like no version GithubMaster has had, is put back and said (`EDITED`):
delete it and apply again to take GithubMaster's. One edited before there was a record is copied to .claude/ghm-was/
and updated. `--remove` deletes only the copies still as recorded, and the hook lines that run them; deny rules,
config/ files, skills and the git folder's hooks stay.

A workspace's own choices need no new stack file:
    --with "<piece> <arguments>"   gives a piece more arguments (a project's own test command, --no-graph), or
                                   adds a piece no stack there names; that one is installed after the others
    --without <piece>              leaves a piece out. It removes nothing that is already installed
A piece is named by its path or by its last part (`rtk.base`). Both choices are written under the stacks in
the workspace's config/stack.txt, as `with ...` and `without ...` lines, so the update repeats them; a later
--with brings back a piece left out. That file is the workspace's own and may be edited by hand.

The plan is printed before anything is installed, and --plan stops there. Under a piece it names what that
piece refuses to go without when nothing above it in the plan installs it. At a terminal, on a workspace with
nothing recorded and no stack named, it asks which stack, what to leave out, and for a yes. A session or a
script gets the guide and a refusal instead: nobody is there to answer.
A workspace wired by hand with only some of a piece's hooks is not a stack: applying one would add the rest.

Every stack gets the FLOOR pieces last (settings_merge.FLOOR: breath.ladder, save points at commit, push and merge;
doctor.base, which refreshes hook copies older than GithubMaster's at each start); --without leaves one out.

Before the first piece is installed, the programs the pieces run (rtk, graphify, Obsidian...) are looked for
(readyGHM.py). One that is missing is shown in a banner that moves for a moment at a terminal: what it stops
and the command that installs it. --install-tools runs those commands first. The workspace also gets
readyGHM's SessionStart hook, which shows the same banner at every session start until all is ready.

--owner sets, once for this PC, what its owner is called (settings_merge.owner). Hooks say that name to a
session, and the notes, templates and dashboards a piece writes carry it; with none set they say "the owner".
A workspace takes the name the next time a stack is applied to it. What was already written under an earlier
name (a dashboard's file name, a note's `waiting_on:` line) is not renamed.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import difflib
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

G = Path(__file__).resolve().parent        # loadout/
STACKS = G / "stacks"                      # where the stack files are
INSTALL_TIMEOUT = 1800                     # seconds one piece's installer may take (graphify.base maps a repo)
sys.dont_write_bytecode = True     # it loads other tools, and must leave no cache among the code, even when run without -B
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

RECORD = "config/stack.txt"
ME = f'python "{(G / "applyGHM.py").as_posix()}"'    # this tool where it is now, wherever GithubMaster is kept
NOTED = "# The stacks applied here."
NOTE = f"{NOTED} To apply them again: {ME} <this folder>"
MAP = G.parent / "workshop" / "maps" / "PIECES.md"
FLOOR = settings_merge.FLOOR                # under every stack, last; `--without <name>` leaves one out


def stacks_here() -> list[str]:
    return sorted(path.stem for path in STACKS.glob("*.txt"))


def how_many(count: int) -> str:
    return f"{count} piece{'' if count == 1 else 's'}"


def read_stack(name: str, inside: tuple = ()) -> list[tuple[str, list]]:
    """The pieces of a stack in order, each with its arguments. An included stack's pieces come first."""
    path = STACKS / (name + ".txt")
    if not re.fullmatch(r"[\w.+-]+", name) or not path.is_file() or name in inside:
        raise SystemExit(f"REFUSED: there is no stack named {name!r} in {STACKS}. The stacks: {', '.join(stacks_here())}.")
    out = []
    for words in (shlex.split(line, comments=True) for line in path.read_text(encoding="utf-8").splitlines()):
        if words:
            if words[0] != "stack" and (PureWindowsPath(words[0]).anchor or PurePosixPath(words[0]).is_absolute() or ".." in Path(words[0].replace("\\", "/")).parts):
                raise SystemExit(f"REFUSED: {path} names {words[0]!r}, a path outside loadout/. Nothing was installed.")
            out += read_stack(words[1], inside + (name,)) if words[0] == "stack" else [(where(words[0]), words[1:])]
    return out


def meant_for(name: str) -> str:
    """What a stack is for: the comment at the top of its file."""
    top = []
    for line in (STACKS / (name + ".txt")).read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            break
        top.append(line.lstrip("#").strip())
    return " ".join(top)


def says(script: Path) -> str:
    """What a piece is: the first sentence of its script's docstring, the only documentation a piece has."""
    first = " ".join((ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or "").split("\n\n")[0].split())
    return first.split(". ")[0].rstrip(".") + "."


def needed(piece: str) -> list[str]:
    """The pieces `piece` refuses to go without, by their last parts, read from its installer's own refusal.
    A program an installer needs (rtk, graphify) is not a piece: the installer says that itself when it runs."""
    script = G / piece / "install.py"
    text = script.read_text(encoding="utf-8") if script.is_file() else ""
    found = re.findall(r"needs ([\w.+]+) installed first", text) + re.findall(r'needs=\("[^"]+",\s*"([\w.+]+)"\)', text)
    if not found:                       # most installers need nothing: skip listing every piece
        return []
    last = _last_parts(G)
    return [need for need in found if need in last]


_LAST: dict = {}


def _last_parts(root: Path) -> set:
    """The last part of every installable piece, worked out once per process for a given loadout folder."""
    if root not in _LAST:
        _LAST[root] = {name.rsplit("/", 1)[-1] for name in installable()}
    return _LAST[root]


def installable() -> list[str]:
    """Every piece an install.py installs, as its path under loadout/: `<kind>/<thing>/<thing>.<variant>`, with a
    group folder or none between (`kits/<group>/<thing>/...`). A piece's folder sits in the one named for its thing."""
    from settings_merge import _pieces  # one walk of loadout/ per process, shared with find_piece
    return sorted(folder.relative_to(G).as_posix() for folders in _pieces(G).values() for folder in folders
                  if folder.name.split(".")[0].split("+")[0] == folder.parent.name)


def where(piece: str) -> str:
    """A piece's path as it is now, from a path a stack or a workspace recorded before it moved (`kits/shrink/rtk/rtk.base`)
    or its name alone: settings_merge.find_piece, the one lookup. A piece no longer here is kept as written."""
    try:
        return settings_merge.find_piece(piece, G).relative_to(G).as_posix()
    except LookupError:
        return piece


def piece_named(word: str) -> str:
    """The piece someone typed: its path, or its last part when only one piece ends in it."""
    have = installable()
    hits = [piece for piece in have if word.replace("\\", "/").strip("/").rsplit("/", 1)[-1] == piece.rsplit("/", 1)[-1]]
    if len(hits) != 1:
        near = difflib.get_close_matches(word, have + [piece.rsplit("/", 1)[-1] for piece in have], 3, 0.5)
        raise SystemExit(f"REFUSED: {word!r} is not a piece." + (f" Did you mean {' or '.join(near)}?" if near else "")
                         + f" Every piece is listed in {MAP.as_posix()}.")
    return hits[0]


def chosen(repo: Path) -> tuple[list, dict, list]:
    """What a workspace recorded: its stacks, the pieces given arguments or added, the pieces left out."""
    record, stacks, extra, without = Path(repo) / RECORD, [], {}, []
    for at, line in enumerate(record.read_text(encoding="utf-8").splitlines() if record.is_file() else [], 1):
        try:
            words = shlex.split(line, comments=True)
        except ValueError as error:           # a quote opened and never closed, in a record edited by hand
            raise SystemExit(f"REFUSED: {record} line {at} cannot be read ({error}): {line.strip()[:80]}")
        if words[:1] == ["with"] and words[1:]:
            extra[where(words[1])] = words[2:]
        elif words[:1] == ["without"]:
            without += map(where, words[1:])
        elif words:
            stacks.append(words[0])
    return stacks, extra, without


def remember(repo: Path, stacks: list, extra: dict, without: list) -> None:
    """Write the record: the note, the stacks, then the workspace's own choices. A comment written in it stays."""
    record = Path(repo) / RECORD
    own = [line for line in (record.read_text(encoding="utf-8").splitlines() if record.is_file() else [])
           if line.startswith("#") and not line.startswith(NOTED)]    # an older note names this tool's old folder
    in_stacks = {piece for name in stacks for piece, _ in read_stack(name)}
    lines = [NOTE, *own, *stacks,
             *("with " + shlex.join([piece, *arguments]) for piece, arguments in extra.items()
               if arguments or piece not in in_stacks),               # a bare `with` of a stack's own piece says nothing
             *("without " + piece for piece in without)]
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def lineup(stacks: list, extra: dict, without: list) -> list[tuple[str, list, str]]:
    """The pieces to install, in order: (piece, its arguments, where it comes from). A piece left out is
    skipped, `with` arguments follow the stack's own, and a piece only `with` names comes last."""
    rows = [(piece, arguments + extra.get(piece, []), "stack " + name) for name in stacks for piece, arguments in read_stack(name)]
    rows += [(piece, arguments, "added by --with") for piece, arguments in extra.items() if piece not in {row[0] for row in rows}]
    rows += [(piece, [], "floor: under every stack") for piece in FLOOR if stacks and piece not in {row[0] for row in rows}]
    out = []
    for row in rows:
        if row[0] not in without and row[:2] not in [had[:2] for had in out]:      # in two stacks: installed once
            out.append(row)
    return out


def plan(rows: list, where: str) -> list[str]:
    """What would be installed, as lines: each piece in order with its arguments, what its own docstring says
    it is, and the piece it refuses to go without when nothing above it installs that."""
    out = []
    for at, (piece, arguments, source) in enumerate(rows):
        out += [f"{at + 1:3}  {piece}{' ' + shlex.join(arguments) if arguments else ''}"
                + ("" if source.startswith("stack ") else f"   ({source})"),
                textwrap.fill(says(G / piece / "install.py"), 116, initial_indent=" " * 7, subsequent_indent=" " * 7)]
        out += [f"       NEEDS {need} first, and nothing above installs it: it must already be in {where}"
                for need in needed(piece) if not any(row[0].rsplit("/", 1)[-1].startswith(need) for row in rows[:at])]
    return out


def guide() -> list[str]:
    """Every start and every stack with what each says it is for, then what to type: enough to choose one
    without opening a file."""
    wrap = lambda text: textwrap.fill(text, 116, initial_indent=" " * 6, subsequent_indent=" " * 6)   # noqa: E731
    name = settings_merge.owner()
    out = ["GithubMaster sets up a folder for Claude sessions out of pieces. A stack is a named list of pieces.",
           f'Sessions and notes call the person this PC belongs to "{name}". '
           + ("To be called by name" if name == settings_merge.NOBODY else "To change that") + f": {ME} --owner <name>", "",
           "A NEW OR EMPTY FOLDER is made by a start:"]
    for script in sorted((G / "starts").glob("*/*/*.py")):
        out += [f'  python "{script.as_posix()}" <folder> --purpose "<one sentence>"', wrap(says(script))]
    out += ["", "A FOLDER THAT EXISTS gets a stack:"]
    for name in stacks_here():
        out += [f"  {name}   ({how_many(len(lineup([name], {}, [])))})", wrap(meant_for(name))]
    return out + ["", f"  see what a stack would install, installing nothing:  {ME} <folder> <stack> --plan",
                  f"  install it:                                          {ME} <folder> <stack>",
                  '  leave a piece out; add one, or give it arguments:    --without <piece>   --with "<piece> <arguments>"',
                  f"  bring the folder up to date, with the same choices:  {ME} <folder>",
                  f"Every piece, and what it refuses to go without: {MAP.as_posix()}"]


def choose(repo: Path, extra: dict, without: list, ask) -> tuple[str, list] | None:
    """The questions for a person at a terminal: which stack, which of its pieces to leave out, and a yes
    before anything is installed. Returns the stack and everything left out, or None when they stop."""
    name = ask("Which stack? Its name, or Enter to stop: ").strip()
    while name and name not in stacks_here():
        name = ask(f"{name!r} is not one of them. Which stack? Its name, or Enter to stop: ").strip()
    if not name:
        return None
    rows = lineup([name], extra, without)
    print("\n".join(plan(rows, repo.name)))
    numbers = re.findall(r"\d+", ask("Leave any out? Their numbers, or Enter for none: "))
    left = [rows[int(number) - 1][0] for number in numbers if 0 < int(number) <= len(rows)]
    if left:                       # shown again: a piece that now lacks what it needs says so before the yes
        rows = lineup([name], extra, without + left)
        print("\n".join(plan(rows, repo.name)))
    yes = ask(f"Install {how_many(len(rows))} in {repo}? y, or Enter to stop: ").strip().lower() in ("y", "yes")
    return (name, without + left) if yes else None


def run_installer(command: list[str], timeout: float | None = None) -> int:
    """Run one piece's installer in a process group of its own; past the time limit (or on Ctrl+C) the whole group
    is stopped, then subprocess.TimeoutExpired (or KeyboardInterrupt) is raised. Returns the exit code."""
    import warmrun      # a child forked from one warm interpreter where it can be: ~60 ms less a piece
    return warmrun.shared().run(command, env=settings_merge.unsigned(), stdin_null=True, new_session=True,
                                timeout=INSTALL_TIMEOUT if timeout is None else timeout).returncode


LEDGER = ".claude/ghm-installed.json"      # hook script name -> fingerprint of the copy an apply left
BACKUP = ".claude/ghm-was"                 # an edit there was no record of, as it was before an update wrote over it
SCRIPTS = (".py", ".sh", ".cmd", ".ps1", ".js")     # lists beside them (kept-local.txt, logs) are not GithubMaster's


def scripts(repo: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in (repo / ".claude" / "hooks").glob("*")
            if path.suffix in SCRIPTS and path.is_file() and not path.is_symlink()}


def ledger(repo: Path) -> dict:
    try:
        held = json.loads((repo / LEDGER).read_text(encoding="utf-8"))
        return held if isinstance(held, dict) else {}
    except (OSError, ValueError):
        return {}


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def ghm_had(path: Path, data: bytes, history: bool = True) -> bool:
    """`data` is GithubMaster's copy of `path`, now or (with `history`, in a clone) at some commit: upstreamGHM's own
    test for "no local edit can be lost"."""
    import upstreamGHM as up          # here: it imports doctorGHM, which imports this file
    source = up.shipped(path)
    if not source or not source.is_file():
        return False
    return up.lf(data) == up.lf(source.read_bytes()) or history and up.lf(data) in map(
        up.lf, up.versions(up.GM, source.relative_to(up.GM).as_posix()))


def works(name: str, data: bytes) -> bool:
    """An edit worth keeping: not emptied, and a Python one still parses. `ghm fix` mends a broken hook by applying."""
    try:
        return bool(data.strip()) and (not name.endswith(".py") or bool(compile(data, name, "exec")))
    except (SyntaxError, ValueError):
        return False


@contextlib.contextmanager
def holding(repo: Path):
    """Around the installers: a hook script edited since an apply left it is put back, and what they left is recorded."""
    hooks, before, record = repo / ".claude" / "hooks", scripts(repo), ledger(repo)
    try:
        yield
    finally:
        after, edited, saved = scripts(repo), [], []
        for name, data in after.items():
            old = before.get(name)
            if old == data:                    # no installer rewrote it: recorded only if it is GithubMaster's own
                if name not in record and ghm_had(hooks / name, data, history=False):
                    record[name] = fingerprint(data)
                continue
            if old is not None and record.get(name) != fingerprint(old) and not ghm_had(hooks / name, old):
                if name in record and works(name, old):
                    settings_merge.swap_in(hooks / name, old)
                    edited.append(name)
                    continue
                settings_merge.swap_in(repo / BACKUP / name, old)
                saved.append(name)
            record[name] = fingerprint(data)
        if record:
            settings_merge.swap_in(repo / LEDGER, json.dumps(record, indent=1, sort_keys=True) + "\n")
        if edited:
            print(f"EDITED {', '.join(edited)}: changed since it was installed, so it was kept. GithubMaster's copy: delete "
                  "the file and apply again. Keep it for good: a line in .claude/hooks/kept-local.txt")
        if saved:
            print(f"UPDATED over a local change to {', '.join(saved)}: the old copy is in {BACKUP}/")


def remove(repo: Path, plan_only: bool) -> int:
    record = ledger(repo)
    if not record:
        raise SystemExit(f"REFUSED: {repo.as_posix()} has no {LEDGER}, so which files are GithubMaster's unedited copies "
                         "is not known. Apply once (`ghm apply`), then remove. Nothing was removed.")
    if (repo / ".claude" / "switchboard.json").is_file():
        raise SystemExit("REFUSED: this workspace runs its hooks through .claude/switchboard.json, which --remove does "
                         "not unwire. Nothing was removed.")
    here = scripts(repo)
    gone = {name for name, data in here.items() if record.get(name) == fingerprint(data)}
    edited = sorted(name for name in record if name in here and name not in gone)
    while True:                       # what stays keeps what it imports (an edited guard and hookkit.py)
        staying = b"\n".join(data for name, data in here.items() if name not in gone).decode("utf-8", "replace")
        needed_still = {name for name in gone if re.search(rf"^\s*(?:from|import)\s+{re.escape(name[:-3])}\b", staying, re.M)}
        if not needed_still:
            break
        gone -= needed_still
    names = "|".join([r"\w+GHM\.py(?=\\?\"? --start)", *map(re.escape, sorted(gone))])    # and GithubMaster's start tools
    runs = re.compile(rf"(?<![\w.+-])(?:{names})(?![\w.+-])")
    writes = {}
    for file in ("settings.json", "settings.local.json"):       # read all before anything is deleted
        path = repo / ".claude" / file
        if not path.is_file():
            continue
        try:
            settings = json.loads(path.read_text(encoding="utf-8-sig"))
            events = settings.get("hooks", {})
            for event, groups in list(events.items()):
                for group in groups:
                    group["hooks"] = [hook for hook in group.get("hooks", []) if not runs.search(str(hook.get("command", "")))]
                events[event] = [group for group in groups if group["hooks"]]
                if not events[event]:
                    del events[event]
        except (ValueError, AttributeError, TypeError, KeyError) as error:
            raise SystemExit(f"REFUSED: {path} cannot be read ({error}). Nothing was removed.")
        writes[path] = json.dumps(settings, indent=2) + "\n"
    listed = repo / ".claude" / "startpack.txt"
    if listed.is_file():
        writes[listed] = "".join(line for line in listed.read_text(encoding="utf-8").splitlines(True) if not runs.search(line))
    print(f"{'WOULD REMOVE' if plan_only else 'REMOVED'} {len(gone)} hook script(s): {', '.join(sorted(gone)) or 'none'}")
    if edited:
        print(f"KEPT, edited since install: {', '.join(edited)}")
    if plan_only:
        return 0
    for path, text in writes.items():       # unwired first: a hook line with no file fails at every event
        settings_merge.swap_in(path, text)
    for name in gone:
        (repo / ".claude" / "hooks" / name).unlink()
    (repo / LEDGER).unlink()
    print("Left in place: deny rules, config/ files, .claude/skills and the git folder's hooks.")
    return 0


def held_lock(repo: Path):
    return open(Path(tempfile.gettempdir()) / ("ghm-apply-" + hashlib.sha1(str(repo).encode()).hexdigest()), "a")


def windows_lock(lock, msvcrt=None, tries: int = 60) -> None:
    """msvcrt.locking gives up with OSError after ten seconds: ask again, then say who is in the way."""
    if msvcrt is None:
        import msvcrt
    for _ in range(tries):
        lock.seek(0)
        try:
            return msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        except OSError:
            pass
    raise SystemExit("REFUSED: another `ghm apply` has held this folder for 10 minutes; nothing was changed")


def main(argv: list | None = None, ask=None) -> int:
    """`ask` is how a person is asked (input, at a terminal). False: nobody is there to answer."""
    ap = argparse.ArgumentParser(description="Apply a stack to a workspace. With no folder: the guide.")
    ap.add_argument("repo", type=Path, nargs="?")
    ap.add_argument("stack", nargs="*", help="one or more, in order (`ghm fit` and `ghm go` may name several)")
    ap.add_argument("--with", dest="extra", action="append", default=[], metavar='"<piece> <arguments>"')
    ap.add_argument("--without", action="append", default=[], metavar="<piece>")
    ap.add_argument("--plan", action="store_true", help="print what would be installed, and install nothing")
    ap.add_argument("--install-tools", action="store_true", help="first install the programs the pieces run (readyGHM.py)")
    ap.add_argument("--remove", action="store_true", help="take GithubMaster's unedited hook copies out again")
    ap.add_argument("--owner", metavar="<name>", help="what this PC's owner is called in messages and notes")
    a = ap.parse_args(argv)
    if a.owner:
        print(f'On this PC the owner is now called "{settings_merge.name_owner(a.owner)}". A workspace takes the name '
              "the next time a stack is applied to it.")
    if a.repo is None:
        if not a.owner:
            print("\n".join(guide()))
        return 0
    repo = a.repo.resolve()
    if not repo.is_dir():       # until 2026-12-26 a mistyped path was made, filled with a stack and tracked
        raise SystemExit(f"REFUSED: {repo.as_posix()} is not a folder, so nothing was installed. "
                         "A new one: ghm new seed <folder> --purpose \"<one sentence>\"")
    try:       # two applies at once on one repo would each write the record from what they read: one stack lost
        import fcntl
        lock = held_lock(repo)
        fcntl.flock(lock, fcntl.LOCK_EX)
    except ImportError:         # Windows has no fcntl: one byte of the same file, locked with msvcrt
        lock = held_lock(repo)
        windows_lock(lock)
    if a.remove:
        return remove(repo, a.plan)
    for name in ("settings.json", "settings.local.json"):       # one that does not parse is refused here, not by a traceback mid-install
        try:
            held = json.loads((repo / ".claude" / name).read_text(encoding="utf-8-sig")) if (repo / ".claude" / name).is_file() else {}
        except ValueError as error:
            raise SystemExit(f"REFUSED: {repo / '.claude' / name} is not valid JSON ({error}); comments and trailing commas are not JSON. Nothing was installed.")
        if not isinstance(held, dict):
            raise SystemExit(f"REFUSED: {repo / '.claude' / name} is not a JSON object. Nothing was installed.")
        if held.get("disableAllHooks") and not a.plan:
            print(f"WARNING: {name} sets disableAllHooks: no hook installed here will run.")
    recorded, had_extra, had_without = chosen(repo)
    given = {piece_named(words[0]): words[1:] for words in map(shlex.split, a.extra) if words}
    extra = {**had_extra, **{piece: arguments for piece, arguments in given.items() if arguments or piece not in had_extra}}
    # a bare --with brings a piece back with the arguments it had; to drop those, edit the record
    without = list(dict.fromkeys([piece for piece in had_without if piece not in given] + [piece_named(word) for word in a.without]))
    stacks, shown = a.stack or recorded, False
    if not stacks:
        print("\n".join(guide()) + "\n")
        ask = input if ask is None and sys.stdin and sys.stdin.isatty() else ask
        try:
            picked = choose(repo, extra, without, ask) if ask else None
        except EOFError:               # input is closed: Windows calls NUL a terminal, and nobody is at it
            picked = None
        if not picked:
            raise SystemExit(f"REFUSED: {repo} has no stack in {RECORD}, so name one of the stacks above. Nothing was installed.")
        stacks, without, shown = [picked[0]], picked[1], True
    rows = lineup(stacks, extra, without)
    if not shown:
        print(f"{repo}: stack {', '.join(stacks)}, {how_many(len(rows))}, in this order\n" + "\n".join(plan(rows, repo.name)))
    if without:
        print("     left out: " + ", ".join(without))
    import readyGHM as ready         # here, not at the top: it imports this file
    gaps = ready.missing([row[0] for row in rows])
    if gaps and a.install_tools and not a.plan:
        print("\n".join(ready.install(gaps)))
        gaps = ready.missing([row[0] for row in rows])
    ready.shout(gaps, repo.as_posix())
    if a.plan:
        print("PLAN ONLY: nothing was installed. The same command without --plan installs these.")
        return 0
    settings_merge.start_hook(repo, ready.G / "readyGHM.py")
    waits = {}              # piece -> the program it cannot be installed without: said at the end, and the rest goes on
    if (repo / RECORD).is_file():
        remember(repo, recorded, had_extra, had_without)    # one note, and a true one, even if a piece stops below
    with holding(repo), settings_merge.keeping(repo):      # keeping is the inner one: it restores its names first
        for at, (piece, arguments, _) in enumerate(rows):
            sys.stdout.flush()            # the plan above prints before the installer's own lines, piped or not (Windows)
            try:                          # no installer asks anything: one that reads stdin, or never ends, stops here
                code = run_installer([sys.executable, "-B", str(G / piece / "install.py"), str(repo), *arguments])
            except subprocess.TimeoutExpired:
                remember(repo, list(dict.fromkeys(recorded + stacks)), extra, without)
                raise SystemExit(f"STOPPED at {piece}: still running after {INSTALL_TIMEOUT} seconds, so it was stopped with "
                                 f"every program it started. {at} of {how_many(len(rows))} installed. Run its install.py "
                                 "yourself to see what it waits for.") from None
            lacks = [name for name in ready.missing([piece])] if code else []
            if lacks:                     # until 2026-12-26 one missing program left the other pieces of the stack out too
                waits[piece.rsplit("/", 1)[-1]] = lacks[0]
                continue
            if code:
                remember(repo, list(dict.fromkeys(recorded + stacks)), extra, without)    # so the doctor names what is missing
                raise SystemExit(f"STOPPED at {piece}: {at} of {how_many(len(rows))} installed. Fix what it says and run "
                                 "this again; nothing is installed twice.")
    remember(repo, list(dict.fromkeys(recorded + stacks)), extra, without)
    settings_merge.name_in_readme(repo, RECORD, "applyGHM.py")
    if waits:
        typed = f'"{repo.as_posix()}"' if " " in repo.as_posix() else repo.as_posix()
        print("".join(f"WAITS {piece}: it needs {program}, which is not installed\n" for piece, program in waits.items())
              + f"then: ghm ready {typed} --install-tools, and ghm apply {typed}")
    print("STACK OK " + ", ".join(stacks) + (f", less {how_many(len(waits))} that {'wait' if len(waits) > 1 else 'waits'} for a program" if waits else ""))
    return 0


def selftest() -> int:
    """A plan writes nothing. A person's answers install what they chose and no more. The choices are recorded
    and the update repeats them. A later --with brings back a piece left out. A misspelt piece is refused
    with the name it is near. With nobody to answer and no stack named, nothing is applied."""
    import contextlib
    import io
    import tempfile

    problems, said = [], io.StringIO()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, contextlib.redirect_stdout(said):
        repo = Path(tmp) / "repo"
        repo.mkdir()
        settings_merge.OWNER_FILE = Path(tmp) / "home" / "owner.txt"      # this PC's own name stays out of the test
        os.environ.pop("GHM_OWNER", None)
        from types import SimpleNamespace
        asked = []                                          # Windows' lock, with a stand-in that gives up twice
        def locking(*args) -> None:
            asked.append(args)
            if len(asked) < 3:
                raise OSError("held")
        stand_in = SimpleNamespace(locking=locking, LK_LOCK=1)
        with held_lock(repo) as lock:
            windows_lock(lock, stand_in)
            try:
                windows_lock(lock, stand_in, tries=0)
                problems.append("a lock never got was taken as held")
            except SystemExit:
                pass
        if len(asked) != 3:
            problems.append(f"the Windows lock was not asked again until got: {len(asked)}")
        main(["--owner", "Zed"])
        if settings_merge.owner() != "Zed" or "Zed" not in "\n".join(guide()):
            problems.append("--owner did not set the name, or the guide does not say it")
        os.environ["GHM_OWNER"] = "Zed"       # an installer is its own program and reads this PC's file: hand it the name
        main([str(repo), "lean", "--plan"])
        if any(repo.iterdir()) or "kits/limit/deny/deny.base" not in said.getvalue():
            problems.append("--plan wrote into the workspace, or did not name the pieces")
        try:                               # `ghm go` and `ghm fit`'s apply line name every stack that fits, in one call
            main([str(repo), "lean", "quality", "--plan"])
            if "stack lean, quality," not in said.getvalue():
                problems.append("two stacks in one call: the plan does not name both")
        except SystemExit:
            problems.append("two stacks in one call were refused, so `ghm go` fails on a folder that fits two")
        try:
            main([str(repo)], ask=False)
            problems.append("with nobody to answer and no stack named, something was applied")
        except SystemExit:
            pass
        answers = iter(["laen", "lean", "2, 3", "y"])      # a misspelt stack is asked again, not taken as a stop
        main([str(repo)], ask=lambda _: next(answers))
        left, rtk = ["kits/shrink/rtk/rtk.base", "kits/limit/plugins/plugins.lean"], repo / ".claude" / "hooks" / "rtk_guard.py"
        if not (repo / ".claude" / "settings.json").is_file() or rtk.exists():
            problems.append("the answers `lean`, leave out 2 and 3, yes did not install deny.base alone")
        if chosen(repo) != (["lean"], {}, left):
            problems.append(f"the choice was not recorded: {chosen(repo)}")
        if '"GHM_OWNER": "Zed"' not in (repo / ".claude" / "settings.json").read_text(encoding="utf-8"):
            problems.append("the workspace's settings were not given the owner's name, where its hooks read it")
        main([str(repo), "--with", "templates.base --dest notes/kept"])      # an update, and a piece lean does not name
        main([str(repo)])
        if not any((repo / "notes" / "kept").glob("*.md")) or rtk.exists():
            problems.append("the update did not repeat the choices: a piece added is missing, or one left out arrived")
        if chosen(repo) != (["lean"], {"kits/remember/templates/templates.base": ["--dest", "notes/kept"]}, left):
            problems.append(f"an added piece and its arguments were not recorded: {chosen(repo)}")
        main([str(repo), "--without", "kits\\templates\\templates.base"])     # a path typed the Windows way
        main([str(repo), "--with", "templates.base"])
        if chosen(repo) != (["lean"], {"kits/remember/templates/templates.base": ["--dest", "notes/kept"]}, left):
            problems.append(f"a piece left out and brought back lost its arguments, or stayed out: {chosen(repo)}")
        said.seek(0)
        said.truncate()
        main([str(repo), "--with", "rtk.base", "--plan"])
        if "kits/shrink/rtk/rtk.base" not in said.getvalue().split("left out")[0] or chosen(repo)[2] != left:
            problems.append("--with did not bring back a piece left out, or --plan changed the record")
        (repo / RECORD).write_text('lean\nwith "kits/shrink/rtk/rtk.base\n', encoding="utf-8")
        try:
            main([str(repo), "--plan"])
            problems.append("a record line with an unclosed quote was read")
        except SystemExit as refusal:
            if "line 2" not in str(refusal):
                problems.append("a record line that cannot be read was refused without saying which line")
        try:
            piece_named("rtk.bse")
            problems.append("a misspelt piece was taken")
        except SystemExit as refusal:
            if "rtk.base" not in str(refusal):
                problems.append("a misspelt piece was refused without the name it is near")
        # an installer past its time is stopped with what it started (a graph build it ran kept going, 2026-12-11)
        mark = Path(tmp) / "grandchild.pid"
        child = ("import subprocess, sys, time\n"
                 "kid = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
                 f"open({str(mark)!r}, 'w').write(str(kid.pid))\n"
                 "time.sleep(120)\n")
        started = time.time()
        try:
            run_installer([sys.executable, "-c", child], timeout=1.5)
            problems.append("an installer past its time limit was not stopped")
        except subprocess.TimeoutExpired:
            pass
        if time.time() - started > 60:
            problems.append("stopping an installer past its time took over a minute")
        try:
            pid = int(mark.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pid = 0
            problems.append("the test installer never started its own program")
        import warmrun
        if pid and warmrun.running(pid):
            problems.append("a program the installer started kept running after the installer was stopped")
        if run_installer([sys.executable, "-c", "raise SystemExit(3)"]) != 3:
            problems.append("an installer's exit code was not returned")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, contextlib.redirect_stdout(said):
        out, bad = Path(tmp) / "out", Path(tmp) / "bad"
        for name, held in (("settings.json", "// c\n{}"), ("settings.local.json", ""), ("settings.json", "[1]")):
            (bad / ".claude").mkdir(parents=True, exist_ok=True)
            (bad / ".claude" / name).write_text(held, encoding="utf-8")
            try:
                main([str(bad), "safe"])
                problems.append(f"a {name} holding {held!r} was installed over")
            except SystemExit as refusal:
                if "REFUSED" not in str(refusal) or (bad / "config").exists():
                    problems.append(f"{name} holding {held!r} was not refused cleanly, or something was written")
            (bad / ".claude" / name).unlink()
        (bad / ".claude" / "settings.json").write_text("{}", encoding="utf-8")        # must-pass: valid, even BOM + CRLF
        (bad / ".claude" / "settings.local.json").write_text('\ufeff{"disableAllHooks": true}\r\n', encoding="utf-8")
        said.seek(0), said.truncate()
        main([str(bad), "safe", "--plan"]), main([str(bad), "safe"])
        if "STACK OK" not in said.getvalue() or "WARNING: settings.local.json sets disableAllHooks" not in said.getvalue():
            problems.append("a BOM + CRLF local file was refused, or disableAllHooks went unsaid")
        hooks = bad / ".claude" / "hooks"
        mine, theirs = [path for path in sorted(hooks.glob("*.py")) if path.name != "hookkit.py"][:2]
        for path in (mine, theirs):
            path.write_text("# the owner's\n", encoding="utf-8")
        (hooks / "kept-local.txt").write_text(f"# mine\n{mine.name} 000000000000 plain words\n", encoding="utf-8")
        said.seek(0), said.truncate()
        main([str(bad)])
        if mine.read_text(encoding="utf-8") != "# the owner's\n" or f"KEPT {mine.name}: " not in said.getvalue():
            problems.append("a hook copy kept-local.txt names was written over, or kept without a word")
        if theirs.read_text(encoding="utf-8") != "# the owner's\n" or theirs.name not in said.getvalue().partition("EDITED ")[2]:
            problems.append("a hook copy edited since its install was written over, or kept without a word")
        theirs.unlink()
        main([str(bad)])
        if theirs.stat().st_size < 99:
            problems.append("an edited copy that was deleted was not installed again")
        for broken in ("", "def (\n"):                # `ghm fix` mends a broken hook by applying: never held back
            theirs.write_text(broken, encoding="utf-8")
            main([str(bad)])
            if theirs.stat().st_size < 99:
                problems.append(f"a hook script holding {broken!r} was kept as if it were an edit")
        (bad / LEDGER).unlink()                       # a workspace installed before the record: back up, then update
        theirs.write_text("# older edit\n", encoding="utf-8")
        said.seek(0), said.truncate()
        main([str(bad)])
        if theirs.stat().st_size < 99 or (bad / BACKUP / theirs.name).read_text(encoding="utf-8") != "# older edit\n":
            problems.append("an edit with no record of it was lost, or held back the update")
        theirs.write_text("import hookkit  # kept through remove\n", encoding="utf-8")
        own = hooks / "the_workspaces_own.py"
        own.write_text("pass\n", encoding="utf-8")
        ran = (bad / ".claude" / "settings.json").read_text(encoding="utf-8")
        main([str(bad), "--remove", "--plan"])
        if (bad / ".claude" / "settings.json").read_text(encoding="utf-8") != ran or not mine.is_file():
            problems.append("--remove --plan changed something")
        main([str(bad), "--remove"])
        after = (bad / ".claude" / "settings.json").read_text(encoding="utf-8")
        left = sorted(path.name for path in hooks.glob("*.py"))
        gone = [name for name in re.findall(r"([\w.+-]+\.py)", after) if not (hooks / name).is_file()]
        if not {mine.name, theirs.name, own.name, "hookkit.py"} <= set(left) or len(left) > 8 or gone:
            problems.append(f"--remove took an edited or the workspace's own file, left GithubMaster's, or left a hook "
                            f"that runs a removed file: {left} {gone}")
        out.mkdir(), (Path(tmp) / "link").mkdir()
        try:
            (Path(tmp) / "link" / ".claude").symlink_to(out)
        except OSError:
            print("applyGHM selftest: NOT RUN here: an install through a .claude link (this account cannot make links: Windows without Developer Mode)")
        else:
            try:
                main([str(Path(tmp) / "link"), "safe"])
                problems.append("an install went through a .claude link out of the repo")
            except SystemExit:
                if any(out.iterdir()):
                    problems.append("an install wrote through a .claude link out of the repo")
        for line in ("/etc", "\\\\etc", "C:/x", "C:\\x", "C:x", "../../x", "kits/../../x"):   # rooted as Windows reads it, on every OS
            (STACKS / "zz-selftest.txt").write_text(line + "\n", encoding="utf-8")
            try:
                read_stack("zz-selftest")
                problems.append(f"a stack line {line!r} outside loadout/ was read")
            except SystemExit:
                pass
            finally:
                (STACKS / "zz-selftest.txt").unlink()
        (STACKS / "zz-selftest.txt").write_text("budget.lean --one two\n", encoding="utf-8")
        try:
            if [arguments for _, arguments in read_stack("zz-selftest")] != [["--one", "two"]]:
                problems.append("a stack line's arguments did not all reach its piece")
        finally:
            (STACKS / "zz-selftest.txt").unlink()
        said.seek(0), said.truncate()
        if "WARNING" in (main([str(out), "safe", "--plan"]), said.getvalue())[1]:
            problems.append("a workspace whose hooks are on was told they are off")
        said.seek(0), said.truncate()
        main(["--owner", "Zed"])
        if guide()[0] in said.getvalue() or "called \"Zed\"" not in said.getvalue():
            problems.append(f"--owner alone printed the guide too: {said.getvalue()[:80]}")
        answers = iter(["lean", "0 1 999", "y"])
        first = lineup(["lean"], {}, [])[0][0]
        if choose(out, {}, [], lambda _: next(answers)) != ("lean", [first]):
            problems.append("of the numbers 0, 1 and 999 not only the first piece was left out")
        lost = Path(tmp) / "no-such-folder"
        try:
            main([str(lost), "safe"])
            problems.append("a stack was applied to a folder that is not there")
        except SystemExit as refusal:
            if "is not a folder" not in str(refusal) or lost.exists():
                problems.append(f"a folder that is not there was made, or refused unclearly: {refusal}")
        for name in ("../x", "/etc/x"):
            try:
                read_stack(name)
                problems.append(f"a stack named {name!r} was read")
            except SystemExit:
                pass
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("APPLY " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    settings_merge.own_repo()          # started from a hook: the folder given is the repo, not the one git lent the hook.
    sys.exit(selftest() if "--selftest" in sys.argv else main())   # Only here: a caller of main() keeps its own environment
