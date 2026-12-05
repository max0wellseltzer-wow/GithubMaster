"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through the functions of this module.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries. A hook that is already wired is left field for field, and so is its group.

Every REFUSED message ends with ends(): "Nothing was written." only while this process has written or made
nothing through this module. Otherwise it names what was already written (attack round 11).

    merge(repo, hooks, deny, ask)  .claude/settings.json: hook groups, deny and ask rules. A `Bash(...)` rule is
                                   written for PowerShell and for `git -C <folder>` too. A group that runs the
                                   same script with other python flags has its command respelled where it
                                   stands and keeps every other field, so a newer installer run on an old
                                   workspace updates the hook and never doubles it. That re-run is the whole
                                   migrate step. Each hook it writes is given three times Claude Code's time
                                   limit (LIMIT).
    check(repo, commands)          config/checks.txt: commands that must pass before a session ends
                                   (checks/gate/gate.base runs them). The list is protected here: only
                                   an installer adds a line, and no session edits or removes one.
    unhook(repo, needle, matcher)  .claude/settings.json: a piece removes its own retired hook (the hooks that name
                                   `needle`, and no neighbour); with `matcher`, only the groups on that matcher (a missing
                                   matcher is "", as merge reads it; None means every group)
    piece(path)                    another piece's install.py, imported by path
    kit(piece, repo, script, hooks) a small kit's whole install: its script and kits/hookkit.py copied to
                                   .claude/hooks/, then each event's matcher -> hook running the script
    find_piece(name)               a piece's folder by its name (`rtk.base`), at any depth under loadout/; the old
                                   path form (`kits/shrink/rtk/rtk.base`) a stack.txt records is read by its last part
    allow_new(repo, patterns)      config/allowed-new.txt: where a kit's files may go, which
                                   every layout guard reads, so a kit's files are never strays
    ignore(repo, lines)            .gitignore
    mcp_server(repo, name, spec)   .mcp.json: one server, others kept
    start_hook(repo, program)      SessionStart: one of GithubMaster's own tools, by a path that holds on any PC
    plugins(repo, switches)        .claude/settings.json: enabledPlugins, a switch already set is kept
    env(repo, values)              .claude/settings.json: env, a variable already set is kept
    owner()                        what this PC's owner is called, for every message and note a piece writes.
                                   merge() also writes it into the workspace's settings as GHM_OWNER, where
                                   the hooks read it: a hook is copied byte for byte and holds no name
    name_owner(name)               sets that name for this PC (applyGHM.py --owner)
    repo_arg(args, doc)            an install.py's first argument as its repo; no argument, a flag (`--help`)
                                   or a path that is no folder is refused with the piece's usage lines, and
                                   nothing is written. unmade_repo(script) is the selftest case for it

    python settings_merge.py --selftest
    python settings_merge.py --limits <repo>    every hook already in a hand-wired workspace gets the limit
"""

from __future__ import annotations

import json
import os
import re
import stat
import sys
from pathlib import Path

SCHEMA = "https://json.schemastore.org/claude-code-settings.json"
CHECKS = "config/checks.txt"
PROTECTED = "config/do-not-edit.txt"
# python's own flags in front of the script: the letters that take nothing, and -X and -W with their value (glued or
# the next word). Not -c and not -m: they say WHAT runs, and `python -m guard` is no spelling of `python guard`
# (attack round 19: every letter was taken for a flag, and a flag with a value for none, so `python -X utf8 -B x.py`
# stayed beside the kit's line and the hook ran twice).
PYTHON_FLAGS = re.compile(r"^python(?:\s+-(?:[bBdEiIOPqRsSuvx]+|[XW]\s*[^\s-]\S*))*\s+")
# "<any folder>/x.py" -> x.py. Tried once for each run of characters that are no quote and no space, from the run's
# start (the lookbehind): without it the same run was tried again from each of its characters, and a hook command
# of 40,000 characters with no .py in it, which a settings file a clone carries can hold, kept every installer
# for 27 s (attack round 8). The matches are the same: a match that starts inside a run also starts at its start.
SCRIPT_FOLDER = re.compile(r"""["']?(?<![^"'\s])[^"'\s]*[\\/]([\w.+-]+\.py)["']?""")
SCRIPT_AT = re.compile(r"""["']?(?<![^"'\s])([^"'\s]*)[\\/][\w.+-]+\.py["']?""")        # the same word, for the folder it names (housed)
# What a hand leaves in a line it edits (tidy): quotes around text the shell reads the same without them (1, 2:
# letters, digits and . / : @ % + = , - and, in double quotes, the project's variable; wherever in the word the
# quotes stand), any other quoted string (3: kept as it is: a blank, or a sign the shell acts on outside quotes,
# `"a;b"`, `">out"`, `"*"`, `"$X"`, `'$HOME'`), a run of blanks (one space). Each alternative begins with another
# character or fails at once, so one pass. Until round 19 groups 1 and 2 took any text with no blank, and
# `python x.py "a;b"` was one spelling with `python x.py a;b`, which the shell runs as two commands.
# The project's variable in SINGLE quotes is the hook written wrong (bash hands python the name of the variable):
# read as the same hook, so that an install's line takes its place and does not run beside a broken one.
HAND_BLANKS = re.compile(r""""((?:[\w./:@%+=,-]|\$CLAUDE_PROJECT_DIR\b|\$\{CLAUDE_PROJECT_DIR\})*)"|'((?:[\w./:@%+=,-]|\$CLAUDE_PROJECT_DIR\b|\$\{CLAUDE_PROJECT_DIR\})*)'|("[^"]*"|'[^']*')|[ \t]+""")
LINE_ENDS = " \t\r\n"            # blanks and line ends: at either end of a hook's line they are no part of the command
# A hook's `timeout`, in seconds. Claude Code gives a command hook 600, and 30 on UserPromptSubmit
# (code.claude.com/docs/en/hooks, read 2026-11-17). Every hook an installer writes gets three times that;
# a timeout already written on a hook is kept. Running an installer again stamps a workspace made before this.
LIMIT, LIMITS = 1800, {"UserPromptSubmit": 90}
# One hook is allowed longer: cache.handoff's idle timer waits 50 minutes before it may speak, so it gets an hour
# (Max, 2026-11-24: "THe rule gets a exception for that hook."). Keyed by a part of the hook's command.
LONGER = {'idle_handoff.py" --wait': 3600}


def limit(event: str, hook: dict) -> int:
    """The time limit a hook gets: its own where LONGER names its command, else its event's, else LIMIT."""
    return next((seconds for part, seconds in LONGER.items() if part in hook.get("command", "")), LIMITS.get(event, LIMIT))


# What this PC's owner is called. One line in a file in the home folder, so it is the same for every clone and
# worktree of GithubMaster on the PC and is never committed with it. NOBODY is said where no name was given.
OWNER_FILE = Path.home() / ".claude" / "ghm-owner.txt"
NOBODY = "the owner"
NAME = re.compile(r"[^\W_][\w .-]{0,39}")      # it becomes a file name and a note header's value: no quote, no colon


def owner() -> str:
    """What this PC's owner is called: GHM_OWNER when the shell or the session sets it, else the line
    name_owner() wrote, else NOBODY. A name NAME does not allow is not used."""
    try:
        name = os.environ.get("GHM_OWNER") or ""
        if not name:
            with open(OWNER_FILE, "rb") as handle:           # a name is 40 characters at most: the rest is never read,
                name = handle.read(400).decode("utf-8")      # and bytes that are no text are no name (not a traceback
    except (OSError, ValueError):                            # half way through an install: attack round 6)
        name = ""
    name = name.strip()
    return name if NAME.fullmatch(name) else NOBODY


def name_owner(name: str) -> str:
    """Set what this PC's owner is called. A workspace takes the name the next time a piece is installed in it."""
    name = name.strip()
    if not NAME.fullmatch(name):
        raise SystemExit(f"REFUSED: {name!r} cannot be the owner's name. It starts with a letter or a digit and holds "
                         f"letters, digits, spaces, dots and hyphens, 40 at most: it becomes a file name and a note header. {ends()}")
    made(OWNER_FILE.parent)
    OWNER_FILE.write_text(name + "\n", encoding="utf-8", newline="\n")
    wrote(OWNER_FILE)
    return name


# Both are asked "is this one in it" at every write, so both are kept by key, in the order they came: as lists they
# cost a walk of everything written so far for every write, and shown() a walk of every repo for every path it named.
# An installer has one repo and a handful of files; this module's own selftest has hundreds of each, and four fifths
# of its minute and a half went here (measured 2026-12-05: it took twice as long again in a deeper temp folder).
WRITTEN: dict = {}      # what this process has written or made through this module, in order: ends() names it
ROOTS: dict = {}        # the repos this process was asked to write in, each with its turn: a path is named relative to the one it is in


def wrote(*paths: Path) -> None:
    """Record a file this process has written or changed (or a folder it has made), once each, so that a REFUSED
    message that comes after can name it (attack round 11: a place() that copied a file, then a merge() that refused,
    said "Nothing was written.")."""
    for path in paths:                    # one file is one entry, by whichever of its names it was written (a repo given once
        WRITTEN.setdefault(os.path.realpath(path), Path(os.path.abspath(path)))     # through a link and once by its real path
                                                                                # was named twice in one refusal: round 16)


def made(folder: Path) -> None:
    """mkdir -p, with each folder it makes recorded by wrote(): a folder left behind is a change a refusal must name."""
    folder = Path(folder)
    missing = [at for at in (folder, *folder.parents) if not at.exists()]
    folder.mkdir(parents=True, exist_ok=True)
    wrote(*reversed(missing))


def forget() -> None:
    """Start the record again. An installer run is one process, so nothing calls this in one; a selftest that runs
    several installs in one process calls it before each, so each case starts from nothing written."""
    WRITTEN.clear()
    ROOTS.clear()


def shown(path: Path) -> str:
    """`path` as a REFUSED message names it: relative to the repo it lies in when this process was given that repo,
    else the whole path."""
    path = Path(path)
    roots = [at for at in (path, *path.parents) if at in ROOTS]      # the repos it lies in; the one given last names it
    if roots:
        return path.relative_to(max(roots, key=ROOTS.get)).as_posix() or "."
    return path.as_posix()


def ends(said: str = "Nothing was written.") -> str:
    """The sentence that ends every REFUSED message (attack round 11). `said` (the default is "Nothing was written.")
    while this process has written or made nothing through this module, and otherwise what was written before the
    refusal: the first four paths, relative to their repo where they have one, then "and N more", and what to do:
    fix the cause and run again. It does not say to remove them: a file named here can be one a person had before
    (their settings.json, with a hook added). "Nothing was written." is never printed after a file was written."""
    if not WRITTEN:
        return said
    more = f" and {len(WRITTEN) - 4} more" if len(WRITTEN) > 4 else ""
    named = ", ".join(shown(path) for path in list(WRITTEN.values())[:4])
    return (f"Already written before this refusal: {named}{more}. The install is half done: fix the cause and run it "
            "again (it writes each file whole, so a second run finishes it).")


def stopped(kind, err, trace, then=sys.excepthook) -> None:
    """Python's own end of a program that stops on an error nobody caught, and then, when this process had written a
    file through this module, the same sentence a refusal ends with. An installer that failed half way on something
    it did not foresee (a full disk, a line that is no text) ended in a traceback that said nothing of the files it
    had already written (attack round 12). Nothing is added while nothing was written."""
    then(kind, err, trace)
    if WRITTEN:
        print("The install stopped on this error. " + ends(), file=sys.stderr)


sys.excepthook = stopped


def own_file(repo: Path, path: Path) -> Path:
    """`path`, a place inside `repo`, once it could be written as a file of the repo's own. A clone can carry any
    name as a link, a folder or a pipe. REFUSED, before anything is written, when a folder between the two is a
    link (an installer that followed it would write in someone else's folder: their own ~/.claude, for one) or is
    no folder at all, and when `path`, or the temporary name swap_in writes beside it, is a folder, a pipe or a
    device. A link at the file's own name passes: swap_in replaces it and never writes through it. A path with
    `..` in it is refused whole (round 7: allow_new(repo, ["../outside/x.py"]) added a line to a README outside)."""
    at = Path(repo)
    root = Path(os.path.abspath(repo))
    ROOTS.setdefault(root, len(ROOTS))                         # the repo a path is named relative to (shown)
    if ".." in Path(path).relative_to(repo).parts:      # relative_to compares names only: repo/../outside/x "is inside"
        raise SystemExit(f"REFUSED: {path} climbs out of the repo with `..`, and an installer writes only inside it. "
                         f"{ends()}")
    for part in Path(path).relative_to(repo).parts[:-1]:
        at = at / part
        if at.is_symlink():
            raise SystemExit(f"REFUSED: {at} is a link, and an installer writes only in the repo's own folders. "
                             f"{ends()}")
        if at.exists() and not at.is_dir():
            raise SystemExit(f"REFUSED: {at} is a file where an installer needs a folder. {ends()}")
    for name in (Path(path), Path(path).with_name(Path(path).name + ".tmp")):
        if not name.is_symlink() and name.exists() and not name.is_file():
            raise SystemExit(f"REFUSED: {name} is a folder (or a pipe or a device) where an installer writes a file. "
                             f"{ends()}")
    return Path(path)


MAX_TEXT = 16 * 1024 * 1024       # bytes of a file lines are added to: a list a person keeps is kilobytes
# A list has a size it is read at (MAX_TEXT) and room that is asked for BEFORE a first write, so no size is found out
# after one. Attack round 15: the refusal "these lines would make the list longer than is read back" was made inside
# append_lines, at the write; check() had by then written two lists and the settings, and a second run was refused at
# the same place for ever. Three amounts, each asked where nothing is written yet:
ROOM = MAX_TEXT // 16             # free in every list an installer names to ready(), before its first write
ROOM_CALL = MAX_TEXT // 32        # free in every list one function adds to (check, allow_new), before that function's first write
                                  # (a README's line is a courtesy: it asks for nothing, and is left out where it does not fit)
MAX_ADD = MAX_TEXT // 64          # bytes one call may add to a list: its lines, their line ends, and the blank line
                                  # a block is led by (oneline counts all of them)
# One call adds at most MAX_ADD and a few fixed lines, which is under ROOM_CALL, so a function that asked is never
# refused for size after its own first write. An installer that asked ready() is never refused for size after its
# first write while it adds at most ROOM - ROOM_CALL bytes to one list in all (two calls of the greatest size, or
# thousands of the size a person writes; the blank line was not counted, so two such calls were two bytes over and
# the third thing written was refused: attack round 16). A list left with less room than is asked for is REFUSED up front from then
# on, nothing written, and is still read: a person shortens it.


def ready(repo: Path, *paths: str, lines: tuple = (), room: int | None = None) -> dict:
    """Ask this BEFORE THE FIRST WRITE of an installer that writes more than one thing: the settings as they stand
    (sound), once every path it will write, given from the repo's root, could be written as a file of the repo's own
    (own_file), and once every file it will add lines to (`lines`: .gitignore, a list under config/) could have them
    added (addable: stricter, because the lines join what the file already holds) and has `room` bytes free (ROOM
    when not given: an installer's ask; a function that asks for itself gives ROOM_CALL). An installer that found the
    third of its files blocked after copying two left half an install (attack round 5 of the neural lace: a folder at
    .claude/settings.json, at .gitignore, at a hook's name; round 6: a .gitignore that is a link; round 15: a list
    with no room for the lines)."""
    repo = Path(repo)
    settings = sound(repo)
    for path in paths:
        own_file(repo, repo / path)
    for path in lines:
        addable(repo / path, repo, ROOM if room is None else room)
    return settings


def addable(path: Path, repo: Path | None = None, room: int = 0) -> bytes:
    """What a file that lines are added to holds now, as bytes (b"" when it is not there yet). REFUSED when it is a
    link (what a link points at is not the repo's file to add to), a folder, a pipe or a device, when the temporary
    name beside it is one of those, when it holds more than MAX_TEXT bytes or has fewer than `room` bytes free below
    that, and, where `repo` is given, when a folder between the two is a link or no folder (own_file). Never refused
    for WHAT the bytes are: a list saved in another encoding still gets its line (attack round 6: a .gitignore that
    was not UTF-8 ended an install in a traceback after its hook files were copied)."""
    path = Path(path)
    if repo is not None:
        own_file(Path(repo), path)
    if path.is_symlink():
        raise SystemExit(f"REFUSED: {path} is a link, and lines are added only to a file of the repo's own. "
                         f"{ends('Nothing was added to it.')}")
    for name in (path, path.with_name(path.name + ".tmp")):
        if not name.is_symlink() and name.exists() and not name.is_file():
            raise SystemExit(f"REFUSED: {name} is a folder (or a pipe or a device) where lines are added to a file. "
                             f"{ends('Nothing was added to it.')}")
    if not path.exists():
        return b""
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_TEXT + 1)
    except OSError as error:
        raise SystemExit(f"REFUSED: {path} cannot be read ({(str(error) or type(error).__name__)[:80]}). "
                         f"{ends('Nothing was added to it.')}")
    if len(data) > MAX_TEXT:
        raise SystemExit(f"REFUSED: {path} holds more than {MAX_TEXT:,} bytes, and no list lines are added to is that "
                         f"long. {ends('Nothing was added to it.')}")
    if len(data) > MAX_TEXT - room:
        raise SystemExit(f"REFUSED: {path} holds {len(data):,} bytes, and lines are added only to a list of "
                         f"{MAX_TEXT - room:,} at most (room is asked for before the first write, so no list is found "
                         f"full after one). {ends('Nothing was added to it.')}")
    return data


def swap_in(target: Path, data: str | bytes) -> None:
    """Write `data` whole beside `target` under a name made new, then rename it over `target`: a session starting
    meanwhile never reads half a file, and a link a clone carries at `target` or at the temporary name is
    replaced, never written through (what it points at is not touched)."""
    made(target.parent)
    whole = target.with_name(target.name + ".tmp")
    if whole.is_symlink() or whole.exists():
        whole.unlink()
    handle_os = os.open(whole, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
    with (os.fdopen(handle_os, "wb") if isinstance(data, bytes) else os.fdopen(handle_os, "w", encoding="utf-8")) as handle:
        handle.write(data)
    os.replace(whole, target)
    wrote(target)


def on_disk(text: str, line_end: str = os.linesep) -> int:
    """The bytes `text` is once swap_in has written it: text is written the system's way, so on Windows every line
    end is two bytes. A bound on what is written is counted in what the reader then counts: bytes of the file
    (Windows CI, 2026-12-04: a bound counted in characters let 4,208 bytes be written at a bound of 4,096)."""
    return len(text.encode("utf-8")) + text.count("\n") * (len(line_end.encode("utf-8")) - 1)


def written(value, most: int, line_end: str = os.linesep) -> int:
    """on_disk() of the text an installer writes for `value` (indented, and its last line end), counted piece by
    piece as the encoder makes it and no further than the first piece past `most`. The text itself is never held:
    measured by writing it out, a settings file of 16 MB that was 5 million empty lists 60 levels deep became 480 MB
    of indent, and an install used 6 s and 1.7 GB of memory to say REFUSED, on a PC that has 3.9 GB (attack round
    18). The same encoder with the same indent makes the pieces, so below `most` the number is on_disk's own."""
    extra, total = len(line_end.encode("utf-8")) - 1, 1 + len(line_end.encode("utf-8")) - 1
    for piece in json.JSONEncoder(indent=2).iterencode(value):
        total += len(piece) + piece.count("\n") * extra          # ensure_ascii: a character is a byte
        if total > most:
            break
    return total


MAX_DEPTH = 64          # levels of nesting taken from a settings file: Claude Code's own settings go about six deep


def deeper(value, most: int = MAX_DEPTH) -> bool:
    """True when value is nested more than `most` levels. Walked with a list, not by calling itself: text nested a
    thousand deep parses, and then writing it back fails half way through an install."""
    todo = [(value, 1)]
    while todo:
        item, level = todo.pop()
        if level > most:
            return True
        if isinstance(item, (dict, list)):
            todo += [(inner, level + 1) for inner in (item.values() if isinstance(item, dict) else item)]
    return False


def shape(settings: dict) -> str:
    """"" when every part of the settings this module edits has the shape it is edited as, else the first part that
    does not. Settings can parse and still be no settings (`{"hooks": []}`): merge then failed with a traceback
    AFTER place had copied the hook files in, which left half an install (attack round 5 of the neural lace)."""
    if deeper(settings):
        return f"it is nested more than {MAX_DEPTH} levels deep"
    for key in ("hooks", "permissions", "env", "enabledPlugins"):
        if not isinstance(settings.get(key, {}), dict):
            return f"`{key}` is not an object"
    for kind in ("deny", "ask"):
        if not isinstance(settings.get("permissions", {}).get(kind, []), list):
            return f"`permissions.{kind}` is not a list"
    for event, groups in settings.get("hooks", {}).items():
        if not isinstance(groups, list):
            return f"`hooks.{event[:40]}` is not a list"
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks", []), list):
                return f"a group of `hooks.{event[:40]}` is not an object holding a list of hooks"
            if not all(isinstance(hook, dict) and isinstance(hook.get("command", ""), str) for hook in group.get("hooks", [])):
                return f"a hook of `hooks.{event[:40]}` is not an object whose command is text"
    return ""


def sound(repo: Path) -> dict:
    """The workspace's settings as they stand, {} when it has none. REFUSED when the file does not parse, is not
    an object, or holds a part this module edits in another shape than it is edited as (shape): place and merge
    ask this before they write, so a damaged settings file is never written over and never leaves half an
    install. REFUSED when it is a link: what a link points at is not the repo's to read into its own settings.
    Read as utf-8-sig, so a file PowerShell saved with a mark still parses."""
    return _sound(own_file(Path(repo), Path(repo) / ".claude" / "settings.json"), shape)


def strict_json(text: str):
    """json.loads, refused (ValueError) for what json.dumps could not write back as JSON: the infinity constants and the
    not-a-number one that json.loads takes beyond JSON, and a number too large for a float (1e999 is infinity). Such a
    file parsed, was written back as text that no strict reader takes, deny rules and all (attack round 10)."""
    def constant(word: str):
        raise ValueError(f"it holds {word}, which is not JSON")

    def number(digits: str) -> float:
        value = float(digits)
        if value in (float("inf"), float("-inf")):
            raise ValueError(f"it holds {digits[:20]}, a number too large for JSON")
        return value
    return json.loads(text, parse_constant=constant, parse_float=number)


def jsontext(target: Path, value) -> str:
    """The text an installer writes for `value` (json.dumps, indented), REFUSED when it would be no JSON: an infinite
    number, or the not-a-number one (allow_nan=False). Nothing is written for it, so a refused write leaves the file as
    it was (attack round 10)."""
    try:
        return json.dumps(value, indent=2, allow_nan=False) + "\n"
    except ValueError:
        raise SystemExit(f"REFUSED: {target} would hold a value JSON cannot write (an infinite number, or the not-a-number "
                         f"one). {ends()}")


def _sound(target: Path, wrong) -> dict:
    if target.is_symlink():
        raise SystemExit(f"REFUSED: {target} is a link, and settings are read only from a file of the repo's own. "
                         f"{ends()}")
    if target.exists() and not target.is_file():
        raise SystemExit(f"REFUSED: {target} is a folder (or a pipe or a device) where settings are a file. "
                         f"{ends()}")
    try:
        raw = bounded(target) if target.is_file() else b"{}"
        settings = strict_json(raw.decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError) as error:
        raise SystemExit(f"REFUSED: {target} does not parse ({(str(error) or type(error).__name__)[:80]}). Mend or "
                         f"remove it, then run this again. {ends()}")
    if not isinstance(settings, dict):
        raise SystemExit(f"REFUSED: {target} does not hold a JSON object. Mend or remove it, then run this again. "
                         f"{ends()}")
    if wrong(settings):
        raise SystemExit(f"REFUSED: in {target}, {wrong(settings)}. Mend or remove it, then run this again. "
                         f"{ends()}")
    # What is read must fit when it is written back, with room for what an install adds (a sixteenth of the bound,
    # 1 MiB; an install adds kilobytes). A file that has grown into that last sixteenth is refused HERE, by every
    # later install, with this reason and before anything is written: that is the bound doing its work, said truly.
    # save() writes with an indent, and a file written tight can grow many times over so: one of 15.9 MB was merged,
    # written back above the bound, and every later install then refused to read it (attack round 8). Asked here,
    # before the first write. A file under MAX_TEXT // 128 bytes cannot grow that far (an item of two bytes becomes
    # at most its line: MAX_DEPTH levels of indent, 130 bytes), so it is not written out to be measured.
    if len(raw) > MAX_TEXT // 128 and written(settings, MAX_TEXT - MAX_TEXT // 16) > MAX_TEXT - MAX_TEXT // 16:
        raise SystemExit(f"REFUSED: {target} would hold more than {MAX_TEXT - MAX_TEXT // 16:,} bytes written out as an "
                         f"installer writes it, which leaves no room to add to it. {ends()}")
    return settings


def bounded(path: Path, most: int | None = None) -> bytes:
    """The bytes of a settings file, MAX_TEXT of them at most; ValueError when it holds more. Read with no bound, an
    80 MB settings.json a clone carried took 12.7 s and 3.4 GB of memory to merge, on a PC that has 3.9 GB, and was
    written back as 280 MB (attack round 7). Claude Code's own settings are a few KB."""
    most = MAX_TEXT if most is None else most
    with open(path, "rb") as handle:
        data = handle.read(most + 1)
    if len(data) > most:
        raise ValueError(f"it holds more than {most:,} bytes, and no settings file is that long")
    return data


def save(target: Path, settings: dict) -> None:
    """Write the settings whole (swap_in). Refused when the `.claude` folder it is in is a link (own_file), and when
    what would be written is more than this module's own reader takes (MAX_TEXT): an installer never writes a file
    the next installer refuses to read."""
    if target.parent.name == ".claude":
        own_file(target.parent.parent, target)
    text = jsontext(target, settings)
    if on_disk(text) > MAX_TEXT:                         # counted as the reader counts: bytes of the file
        raise SystemExit(f"REFUSED: {target} would hold more than {MAX_TEXT:,} bytes, which is more than is read back. "
                         f"{ends('It was left as it is.')}")
    swap_in(target, text)


def matched(group: dict) -> str:
    """The group's matcher as Claude Code reads it: none, "" and "*" all mean every tool, so all three are "".
    A line already wired under "*" was wired again in a group with no matcher and ran twice on every prompt
    (attack round 12)."""
    held = group.get("matcher") or ""
    return "" if held == "*" else held


def tidy(command: str) -> str:
    """A hook's line as the readers below compare it. These are the forms read as ONE spelling of a line, and the
    list is whole:
    - blanks: none at either end, one space where a hand left several between two words (kept inside quotes);
    - line ends at either end, and one `;` at the end: after a line feed or a `;` the shell runs the same command;
      with CR LF bash hands the last word a CR and the hook is broken, which is the same hook written wrong, and
      an install's line takes its place;
    - quotes of either kind around a word OR A PART of it, where the shell reads the text the same without them
      (HAND_BLANKS: no blank and no sign the shell acts on): `"$CLAUDE_PROJECT_DIR"/x.py`,
      `$CLAUDE_PROJECT_DIR/"x.py"` and `"$CLAUDE_PROJECT_DIR/x.py"` are one word to the shell, in a project
      folder whose name holds no blank; `"a;b"`, `">out"`, `"*"` and `'$HOME'` keep their quotes;
    - python's own flags that take nothing, and -X and -W with their value; never -c or -m, which say what runs;
    - the folder the script is in, where it is one of the house's (script, same_file, housed).
    A line that starts with another word is another line: `python3 ...`, `py -3 ...` or `A=1 python ...` is a
    change of what runs, made by a person, which an install does not undo, so the kit's own line is added beside
    it. So is a line with any other character at its end (a no-break space is part of the last word to the shell).
    (Attack round 17 listed the blanks: a line a hand had touched, and an install doubled it. Round 18 the quotes
    around the variable alone, the usual shell habit, and the line ends: "quotes around the script" had been
    read as "around the whole word".)"""
    line = command.strip(LINE_ENDS)
    if line.endswith(";") and not line.endswith((";;", "\\;")):
        line = line[:-1].rstrip(LINE_ENDS)
    line = HAND_BLANKS.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2) if m.group(2) is not None else m.group(3) or " ", line)
    return PYTHON_FLAGS.sub("python ", line)


def script(group: dict) -> tuple:
    """What a hook group runs, without python's own flags or the folder the script is in: `python -B x.py --stop`,
    `python -S -B x.py --stop` and `python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --stop` are the same hook.
    No two hook files share a name (checkupGHM), so the name is the hook. A missing matcher, "" and "*" are the same
    (matched)."""
    return (matched(group),
            tuple(SCRIPT_FOLDER.sub(r"\1", tidy(hook.get("command", "")))
                  for hook in group.get("hooks", [])))


def same_file(held: dict, hook: dict) -> bool:
    """Whether two hook lines run the same file, spelled two ways: python's flags, quotes, and the checkout's folder
    written out or not (`python -B ".claude/hooks/x.py"` and `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"`).
    A script of the same name in another folder (tools/x.py) is not the same file."""
    def plain(item: dict) -> str:
        return tidy(item.get("command", "")).replace("${CLAUDE_PROJECT_DIR}/", "").replace("$CLAUDE_PROJECT_DIR/", "")      # tidy took the quotes that say nothing
    return plain(held) == plain(hook)


def housed(hook: dict) -> bool:
    """Whether every script the hook's line names is in a folder the house runs its hooks from: `.claude/hooks`
    (where an install copies a script; the checkout written out in any way, or not at all), a `loadout` tree (where
    GithubMaster runs its own pieces in place, and where an old line names them at another PC's path), or no folder
    at all (the oldest lines). A script in any other folder (tools/x.py, scripts/x.py) is a person's own, whatever its
    name, and so is one whose path climbs: a `..` after `loadout` leads out of it, so the text of such a path names
    one folder and the path is in another, and no path with a `..` is read as the house's."""
    for folder in SCRIPT_AT.findall(tidy(hook.get("command", ""))):
        parts = [part for part in re.split(r"[\\/]", folder) if part]
        if ".." in parts or ("loadout" not in parts and parts[-2:] != [".claude", "hooks"]):
            return False
    return True


def respells(old: dict, group: dict) -> bool:
    """True when the group `old` runs the same scripts as `group`, hook for hook, of the same types, under the same
    matcher (script, and the type of each hook), and each pair of lines is one hook spelled two ways: the same file
    (same_file), or the same script name in two of the house's own folders (housed). Such a group is not added
    beside `old`: an install respells it (refreshed). A hook of another type is another hook: a prompt hook is never
    replaced by a command hook, which would delete a hook a person wrote (attack round 11). And a script of the same
    name in a folder of a person's own is another hook: read by its name alone, a person's `python tools/a.py` that
    stood alone in its group was rewritten into the kit's line and lost, and a person's
    `python -B "$CLAUDE_PROJECT_DIR/scripts/a.py"` counted as the kit's hook already wired, so the kit's was never
    added and the install said it was done (attack round 16; three rounds before it had listed the rule as the
    house's own). ONE question for a hook alone in its group and for one beside others (merge asks it of each)."""
    def types(item: dict) -> list:
        return [hook.get("type", "command") for hook in item.get("hooks", [])]
    return script(old) == script(group) and types(old) == types(group) and all(
        same_file(held, hook) or (housed(held) and housed(hook)) for held, hook in zip(old.get("hooks", []), group.get("hooks", [])))


def runs(hook: dict, name: str) -> bool:
    """Whether the hook's line runs the house's script `name` (a file name, `guard.py`): a word of the line that is
    that file, in one of the house's folders (housed). Not a line that only holds those letters: asked by `in`, an
    unapply of a piece that ships `guard.py` removed a person's `python tools/guard.py` and `python my_guard.py`."""
    for word in re.findall(r"""[^"'\s]+""", tidy(hook.get("command", ""))):
        if re.split(r"[\\/]", word)[-1] == name and housed({"command": "python " + word}):
            return True
    return False


def refreshed(old: dict, group: dict, wired: list) -> dict:
    """The group `old` after an install of `group`, which respells it (respells). Every field `old` holds stays as
    it is: the group's own (a description, say) and each hook's (its time limit, async, statusMessage, a filter
    `if`). An install adds only the keys it sets that `old` lacks. The one change is a hook's command, where the
    install has a spelling of its own now (python flags, the folder, a kit's own line), and only for a hook that
    no group holds yet (`wired` false): the deliberate update the code makes, which keeps every other field
    (attack round 11)."""
    out = dict(old)
    for key, value in group.items():
        if key not in ("hooks", "matcher"):
            out.setdefault(key, value)
    hooks = []
    for held, new, done in zip(old.get("hooks", []), group.get("hooks", []), wired):
        hook = dict(held)
        if not done:
            hook["command"] = new.get("command", "")
        if "timeout" in new:
            hook.setdefault("timeout", new["timeout"])
        hooks.append(hook)
    out["hooks"] = hooks
    return out


def runs_where_it_lives(group: dict) -> bool:
    """A hook that runs its script where it lives in this repo, not from a copy in .claude/hooks/: GithubMaster
    runs its own pieces so (checkupGHM in_place). An install that would add the copy's hook beside it keeps this
    one, or the hook runs twice (lean-long applied to GithubMaster, 2026-11-24)."""
    commands = [hook.get("command", "") for hook in group.get("hooks", [])]
    return bool(commands) and all('"$CLAUDE_PROJECT_DIR/' in c and "/.claude/hooks/" not in c for c in commands)


def kept(old: dict, group: dict, hook: dict) -> bool:
    """Whether the group `old` already holds `hook` as the group `group` would add it: the same command, letter for
    letter, of the same type (a missing type is "command", as Claude Code reads it: attack round 10, an old
    {"type": "prompt", "command": X} hid a new command hook), under the same matcher (matched). A group that holds it beside
    other hooks is not added again, or the hook runs twice on every event. An OLD spelling of the line (other flags,
    another folder) beside other hooks is not this: merge respells that one hook where it stands."""
    return matched(old) == matched(group) and \
        any(had.get("command") == hook.get("command") and had.get("type", "command") == hook.get("type", "command")
            for had in old.get("hooks", []))


def forms(rules: list) -> list:
    """Claude Code matches a rule against the command as typed. So each `Bash(...)` rule is written for both
    shells, and each git rule also as `git -C <folder> ...`. Any other rule is returned as it is."""
    out = []
    for rule in rules:
        typed = rule[5:-1] if rule.startswith("Bash(") else ""
        spelled = [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else [])
        out += [f"{shell}({form})" for form in spelled for shell in ("Bash", "PowerShell")] if typed else [rule]
    return out


def merge(repo: Path, hooks: dict | None = None, deny: list | None = None, ask: list | None = None) -> dict:
    """Append each hook group, deny rule and ask rule that is not already present, a shell rule in every
    form (forms). Returns the new settings."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    settings.setdefault("$schema", SCHEMA)
    for kind, rules in (("deny", deny), ("ask", ask)):
        if rules:
            have = settings.setdefault("permissions", {}).setdefault(kind, [])
            have.extend(rule for rule in forms(rules) if rule not in have)
    for event, groups in (hooks or {}).items():
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            for hook in group.get("hooks", []):          # Max, 2026-11-17: three times the time a hook is allowed
                hook.setdefault("timeout", limit(event, hook))
            same = [i for i, old in enumerate(have) if respells(old, group)]
            wired = [any(kept(old, group, hook) for old in have) for hook in group.get("hooks", [])]
            for n, hook in enumerate(group.get("hooks", [])):
                # An old spelling of this hook that shares its group with another hook (a person's): the group is not
                # the same group, so the new line was added beside it and the script ran twice on every event (attack
                # round 12). That ONE hook is respelled where it stands; its neighbours and its own fields are kept.
                # Only where both lines are ONE hook (respells: the same file, or the same name in two of the house's
                # folders): a script of that name in another folder is a person's own, and it is left alone and the
                # working line is added, beside their other hooks or not.
                lone = {**group, "hooks": [hook]}
                spot = next(((old, at) for old in have for at, held in enumerate(old.get("hooks", []))
                             if respells({**old, "hooks": [held]}, lone)), None) if not (same or wired[n]) else None
                if spot:
                    old, at = spot
                    alone = {**old, "hooks": [old["hooks"][at]]}
                    if not runs_where_it_lives(alone) or runs_where_it_lives(lone):      # else it already runs where it lives
                        old["hooks"][at] = refreshed(alone, lone, [False])["hooks"][0]
                    wired[n] = True
            if all(wired):
                continue                                      # each hook is wired already: its group is left exactly as it stands (attack round 11)
            if not same and any(wired):
                # a group of two with one hook wired doubled that hook on every event (attack round 10): only the rest is added
                group = {**group, "hooks": [hook for hook, done in zip(group["hooks"], wired) if not done]}
            if same and runs_where_it_lives(have[same[0]]) and not runs_where_it_lives(group):
                continue                                      # it already runs where it lives: no copy beside it
            if same:
                # the group is respelled where it stands: a limit, a flag or a field a person added to it is kept (attack round 11)
                have[same[0]] = refreshed(have[same[0]], group, wired)
            else:
                have.append(group)
    if owner() != NOBODY:           # a hook says the owner's name, and reads it from the session's environment
        settings.setdefault("env", {})["GHM_OWNER"] = owner()
    made(target.parent)
    save(target, settings)
    return settings


def limits(repo: Path) -> int:
    """Give every hook already in the settings the time limit. For a workspace wired by hand, whose hooks
    no installer writes (`python settings_merge.py --limits <repo>`). Returns how many hooks got one."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    bare = [(event, hook) for event, groups in settings.get("hooks", {}).items() for group in groups
            for hook in group.get("hooks", []) if "timeout" not in hook]
    for event, hook in bare:
        hook["timeout"] = limit(event, hook)
    if bare:
        save(target, settings)
    return len(bare)


LOADOUT = Path(__file__).resolve().parent


PIECE_NAME = re.compile(r"[\w.+-]{1,120}")


def find_piece(name: str, root: Path = LOADOUT) -> Path:
    """`rtk.base` -> loadout/kits/<group>/rtk/rtk.base, found at any depth, so a piece can move to another folder.
    A path (`kits/shrink/rtk/rtk.base`, as old stacks and workspaces record it) is read by its last part.
    A name with a `+option` falls back to the piece without it. Names are unique: two hits are an error.
    Every name that is LOOKED UP is a piece's name, the fallback too: the test was once made on the name as given
    only, so `..+x` looked up `..` (and found a folder that is no piece), `.+x` looked up `.` (223 pieces) and `+x`
    looked up "" (a pattern pathlib refuses with another error than the callers catch; attack round 8)."""
    name = name.replace("\\", "/").rstrip("/").split("/")[-1]
    named = lambda text: bool(PIECE_NAME.fullmatch(text)) and bool(text.strip("."))     # noqa: E731
    if not named(name):                                          # "", "..", a NUL, a `*`: a name out of a stack file a clone
        raise LookupError(f"{name!r}: not a piece's name")       # carries is looked up as a NAME, never as a pattern
    for want in filter(named, dict.fromkeys([name, name.split("+")[0]])):
        hits = sorted(path.parent for path in root.rglob(f"{want}/install.py") if "__pycache__" not in path.parts)
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            raise LookupError(f"{name}: {len(hits)} pieces carry that name: " + ", ".join(h.relative_to(root).as_posix() for h in hits))
    raise LookupError(f"{name}: no piece of that name under {root}")


def piece(path: Path):
    """Import another piece's file by its path, so one installer can call another's install()."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(re.sub(r"\W", "_", path.parent.name + "_" + path.stem), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def start_hook(repo: Path, program: Path) -> str:
    """The SessionStart hook that runs one of GithubMaster's own tools (`<program> --start <workspace>`) on a
    workspace. The command names the tool where GithubMaster is kept on this PC; in GithubMaster's own settings
    it names it under $CLAUDE_PROJECT_DIR, so a clone on any PC or in the cloud runs it (the doctor's hook named
    C:/GithubMaster and ran nowhere else). A hook for the same tool at another path is rewritten where it
    stands, never moved: the order of a settings file is not changed. Returns the command."""
    repo, program = Path(repo).resolve(), Path(program).resolve()
    inside = program.is_relative_to(repo)
    place = "$CLAUDE_PROJECT_DIR/" + program.relative_to(repo).as_posix() if inside else program.as_posix()
    command = f'python -B "{place}" --start "$CLAUDE_PROJECT_DIR"'
    target = repo / ".claude" / "settings.json"
    settings = sound(repo)
    tail, stale = f'/{program.name}" --start "$CLAUDE_PROJECT_DIR"', 0
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            if hook.get("command", "").endswith(tail) and hook["command"] != command:
                hook["command"], stale = command, stale + 1
    if stale:
        save(target, settings)
    merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]})
    return command


def place(piece: Path, repo: Path, *names: str) -> Path:
    """Copy a piece's files to <repo>/.claude/hooks/, where a workspace keeps its hooks and its tools. Refused
    before anything is written: a repo that is no folder (a mistyped path is not made), a file the piece lacks,
    settings that do not parse (sound: the hook could not be wired after the copy), `.claude` or `.claude/hooks`
    that is a link, or a folder where one of the copies goes (own_file, asked for every name before the first is
    copied). A copy already there is replaced, and so is a link at its name (swap_in): what the link points at is
    not touched. A name is a file's own name: one with a folder part or a root would be written somewhere ready()
    was not asked about. Returns the first copy."""
    repo, missing = Path(repo).resolve(), [name for name in names if not (Path(piece) / name).is_file()]
    apart = [name for name in names if Path(name).name != name or name in (".", "..")]
    if apart:          # `dest / name` with a rooted name is that name, and one with a folder part goes below or beside hooks
        raise SystemExit(f"REFUSED: {', '.join(apart)} is not a file's own name (no folder, no root). {ends()}")
    if not repo.is_dir() or missing:
        raise SystemExit(f"REFUSED: {repo} is not a folder. {ends()}" if not repo.is_dir() else
                         f"REFUSED: {piece} lacks {', '.join(missing)}. {ends()}")
    dest = repo / ".claude" / "hooks"
    ready(repo, *(f".claude/hooks/{name}" for name in names))
    for name in names:
        swap_in(dest / name, (Path(piece) / name).read_bytes())
    return dest / names[0]


def kit(piece: Path, repo: Path, script: str, hooks: dict, args: str = "") -> Path:
    """Install a kit built on kits/hookkit.py: copy its script and hookkit beside it, then wire `hooks`
    ({event: matcher or ""}) to run the script. Returns the copied script."""
    ready(Path(repo).resolve(), f".claude/hooks/{script}", ".claude/hooks/hookkit.py")     # both, before either is copied
    lacking = [f"{folder} lacks {name}" for folder, name in ((Path(piece), script), (LOADOUT / "kits", "hookkit.py")) if not (folder / name).is_file()]
    if lacking:                          # both SOURCES too: with hookkit.py gone from loadout/kits the script was copied, and then the
        raise SystemExit(f"REFUSED: {'; '.join(lacking)}. {ends()}")     # refusal named it as written (attack round 14)
    copied = place(piece, repo, script)
    place(LOADOUT / "kits", repo, "hookkit.py")
    line = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"' + (f" {args}" if args else "")
    merge(Path(repo).resolve(), {name: [{**({"matcher": match} if match else {}),
                                        "hooks": [{"type": "command", "command": line}]}]
                                 for name, match in hooks.items()})
    return copied


def unhook(repo: Path, needle: str, matcher: str | None = None, script: bool = False) -> int:
    """Remove every hook whose command mentions `needle` (with `script`: every hook that RUNS the house's script of
    that file name, as runs() reads a line; a tool that takes a whole piece out names its scripts so): from each group that holds one, only those hooks go, and a
    group goes once no hook is left in it. For a piece retiring its OWN old hook when it is run on an older workspace;
    never for another piece's. A hook that does not mention the needle stays, even in the same group (attack round 10:
    a group holding this piece's hook and another person's lost both). An event goes when this call emptied it.
    Returns how many hooks were removed. A needle that is empty or only spaces is REFUSED (ValueError) before anything
    is read: "" is in every command, so it would remove every hook of every event (attack round 10).
    A piece whose hook kept its command and changed only its matcher names the old `matcher`: without it the
    hook it has now is removed too and added back at the end of the list, so a second install moves it.
    The needle must not be part of the line the piece wires NOW, nor of anything another hook could hold: every
    install would then remove those too and reset a limit someone tuned (route.nerve did, round 7; it now rewrites
    its own whole line where it stands). Name the old script, or the old line whole."""
    if not needle.strip():
        raise ValueError("unhook needs a needle: an empty one is in every command, and would remove every hook")
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    removed = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept_groups = []
        for group in groups:
            hooks = group.get("hooks", [])
            if matcher is not None and matched(group) != matched({"matcher": matcher}):     # a missing matcher is "", and so is "*" (as merge reads it)
                kept_groups.append(group)
                continue
            left = [hook for hook in hooks if not (runs(hook, needle) if script else needle in hook.get("command", ""))]
            removed += len(hooks) - len(left)
            if len(left) == len(hooks):
                kept_groups.append(group)                # nothing in it names the needle
            elif left:
                kept_groups.append({**group, "hooks": left})     # the hooks that do not name it stay in their group
        if kept_groups:
            settings["hooks"][event] = kept_groups
        elif groups:                                     # an event THIS call emptied goes; one that was already an empty
            del settings["hooks"][event]                 # list is someone's own key and stays (round 8: it went too)
    if removed:
        save(target, settings)
    return removed


def oneline(lines: list) -> None:
    """ValueError when a line holds a line feed or a carriage return. One line is one line: a line that holds one is
    never found among a file's lines again, so every install would add it again (attack round 10: two copies). Also
    when a line is not text that UTF-8 can write: check() had written three files when the write of such a line failed
    (attack round 12). Also when the lines of one call hold more than MAX_ADD bytes, each counted with its line end:
    the room a function asks for before its first write is enough only for a call of a known size (attack round 15).
    Asked before the first write of every function that adds lines."""
    size = 1                              # the blank line that leads a block
    for line in lines:
        if "\n" in line or "\r" in line:
            raise ValueError(f"a line cannot hold a line feed or a carriage return, so it cannot be found again: {line[:60]!r}")
        if "\x00" in line:                # no program that reads these lists takes one: a shell ends its text there
            raise ValueError(f"a line cannot hold a NUL: {line[:60]!r}")
        try:
            line.encode("utf-8")
        except UnicodeEncodeError:       # a lone surrogate: a file name given on a command line that is not UTF-8 arrives as one
            raise ValueError(f"a line must be text that can be written as UTF-8: {line[:60]!r}") from None
        size += len(line.encode("utf-8")) + 1
    if size > MAX_ADD:
        raise ValueError(f"the lines of one call hold {size:,} bytes, and one call adds {MAX_ADD:,} at most")


def append_lines(path: Path, lines: list, header: str = "", repo: Path | None = None) -> list:
    """Append each line not already in the file. Returns the lines added. REFUSED as addable says (a link, a folder,
    a pipe, more than MAX_TEXT bytes; with `repo`, also a link among the folders on the way: without it only the
    file's own name is looked at, so every caller that has the repo gives it). A line holding a line feed or a carriage
    return is refused by oneline (ValueError), before anything is written. The file is written whole under a
    new name and renamed into place (swap_in), never appended to where it lies, and never longer than MAX_TEXT (REFUSED
    then: the next call could not read it back). That refusal is made at this function's one write, so it comes
    after nothing of its own; a function that writes more than one thing asks for room first (ROOM_CALL above) and
    never meets it. A `.gitignore` that is a second name
    (a hard link) of a file outside the repo is left as it was outside, and nobody reads half a list. What the file
    held is kept byte for byte, whatever its encoding; the lines added are UTF-8."""
    oneline([*lines, *([header] if header else [])])
    data = addable(path, repo)
    # Lines end at "\n" and nowhere else, as git reads a .gitignore (a "\r" before it is not part of the line). Python's
    # splitlines() also cuts at a form feed, U+2028 and six more: a file ending in a form feed got the new line joined
    # to its last one, and a line that only CONTAINED the wanted text after one of those counted as already there; git
    # then ignored neither (attack round 7).
    have = data.split(b"\n")
    if have[-1] == b"":
        have.pop()                                       # the file ends with a line end, or is empty
    have = [line[:-1] if line.endswith(b"\r") else line for line in have]
    held = set(have)                                     # asked once per line given: a list made the cost lines x lines
    missing = list(dict.fromkeys(line for line in lines if line.encode("utf-8") not in held))     # once each: a line given
                                                         # twice in one call was written twice (round 8)
    if missing:
        block = ([header] if header and header.encode("utf-8") not in held else []) + missing
        lead = "\n" if data and (not data.endswith(b"\n") or have[-1]) else ""      # a blank line before the block, and never
                                                                                    # a line joined to a last one left open
        whole = data + (lead + "\n".join(block) + "\n").encode("utf-8")
        if len(whole) > MAX_TEXT:        # what addable refuses to read is not written: a list of exactly MAX_TEXT bytes took
            raise SystemExit(f"REFUSED: {path} would hold more than {MAX_TEXT:,} bytes with these lines, which is more "   # one more
                             f"than is read back. {ends('Nothing was added to it.')}")       # line, and every call after it was refused (attack round 14)
        swap_in(Path(path), whole)
    return missing


def name_in_readme(repo: Path, path: str, by: str = "") -> bool:
    """A folder's README lists what is in it: the house rule a session is told to rely on. So a piece that
    puts a file or folder somewhere says so in that folder's README, in one added line. Nothing is written
    when the folder has no README, the name is already in it, or the name starts with a dot."""
    return names_in_readmes(repo, [path], by) == 1


def names_in_readmes(repo: Path, paths: list, by: str = "") -> int:
    """name_in_readme for each of `paths`, in their order; returns how many lines were added. Each README is read
    once and written once for all the names it gains (in blocks of MAX_ADD bytes at most): read and written again for
    every name, 4,000 names of one folder took 6.5 s and twice as many four times that (attack round 16)."""
    wanted: dict = {}
    for path in paths:
        folder = path.endswith(("/", "/*"))
        rel = Path(path[:-1] if path.endswith("*") else path)
        name = rel.name
        if name and not name.startswith(".") and "*" not in name:
            wanted.setdefault(Path(repo) / rel.parent / "README.md", []).append((name, folder))
    added = 0
    for readme, names in wanted.items():
        if not readme.is_file():
            continue
        try:                                  # a README that is a link, or lies behind one, or is no file of the repo's
            held = bytearray(addable(readme, repo))               # own, or has no room for the line (attack round 15: one
        except (SystemExit, ValueError):                          # ten bytes under the bound stopped check() after three
            continue                                              # files were written): the line is a courtesy, and it
        lines, size, blocks = [], 1, []                           # never stops an install half way
        for name, folder in names:
            if name.encode("utf-8", "replace") in held:           # in the README already, or in a line this call adds to it
                continue
            line = f"- `{name}{'/' if folder else ''}`: added by {by or 'a piece'}; that piece's docstring in GithubMaster says what it is."
            cost = len(line.encode("utf-8", "replace")) + 1
            if size + cost > MAX_ADD and lines:
                blocks.append(lines)
                lines, size = [], 1
            lines.append(line)
            size += cost
            held += b"\n" + line.encode("utf-8", "replace")
        for block in [*blocks, lines] if lines else blocks:
            try:
                added += len(append_lines(readme, block, repo=repo))
            except (SystemExit, ValueError):
                break
    return added


def allow_new(repo: Path, patterns: list, by: str = "") -> list:
    header = "# added by " + by if by else ""
    oneline([*patterns, *([header] if header else [])])          # asked before the README lines below are written (attack round 10), and with the
                                          # header as it will be written: the bound on a call's bytes is the same one then
    addable(Path(repo) / "config" / "allowed-new.txt", repo, ROOM_CALL)      # asked before the README lines below are written
    names_in_readmes(repo, patterns, by)  # what a piece registers as its own, the folder's README names
    return append_lines(Path(repo) / "config" / "allowed-new.txt", patterns, header, repo)


def check(repo: Path, commands: list, by: str = "") -> list:
    """Add commands to the check list, creating and protecting it. Returns the commands added."""
    repo = Path(repo)
    header = "# added by " + by if by else ""
    oneline([*commands, *([header] if header else [])])                 # a command with a line break is refused before anything is written; the
                                                 # header as it will be written, so the last write below asks nothing new
    ready(repo, lines=(CHECKS, PROTECTED), room=ROOM_CALL)       # both lists, with room for this call's lines, and the settings: before the first of the three is written
    append_lines(repo / CHECKS, ["# One command per line, run from the repo root. Each must exit 0 before a session ends.",
                                 "# Only an installer adds a line. Sessions cannot edit this file."], repo=repo)
    append_lines(repo / PROTECTED, [CHECKS], repo=repo)
    merge(repo, deny=[f"Edit({CHECKS})", f"Write({CHECKS})"])
    name_in_readme(repo, CHECKS, by or "checks/gate/gate.base")
    return append_lines(repo / CHECKS, commands, header, repo)


def ignore(repo: Path, lines: list, by: str = "") -> list:
    return append_lines(Path(repo) / ".gitignore", lines, "# added by " + by if by else "", repo)


def mcp_server(repo: Path, name: str, spec: dict) -> None:
    """Name one MCP server in the repo's .mcp.json: the other servers are kept, one of the SAME name is replaced by
    `spec` whole (what a person tuned in it is lost: the installer owns that name). REFUSED, with nothing written, when that file is a link, does not
    parse, holds `mcpServers` as anything but an object, or is a folder (the same rules as the settings)."""
    config = mcp_sound(repo)
    config.setdefault("mcpServers", {})[name] = spec
    swap_in(Path(repo) / ".mcp.json", jsontext(Path(repo) / ".mcp.json", config))


def mcp_sound(repo: Path) -> dict:
    """The repo's .mcp.json as it stands, {} when it has none; REFUSED as mcp_server says. An installer that names
    a server after it has written something else asks this before its first write (beside ready)."""
    return _sound(own_file(Path(repo), Path(repo) / ".mcp.json"),
                  lambda held: "" if isinstance(held.get("mcpServers", {}), dict) and not deeper(held)
                  else "`mcpServers` is not an object, or the file is nested too deep")


def plugins(repo: Path, switches: dict) -> dict:
    """Set enabledPlugins entries the repo's settings do not have yet. One already there is kept."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("enabledPlugins", {})
    for name, on in switches.items():
        have.setdefault(name, on)
    made(target.parent)
    save(target, settings)
    return have


def env(repo: Path, values: dict, replace: bool = False) -> dict:
    """Set environment variables for the workspace's sessions that its settings do not set yet.
    replace=True is for a variable the installer owns and must keep true (where GithubMaster is)."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("env", {})
    for name, value in values.items():
        have[name] = value if replace else have.get(name, value)
    made(target.parent)
    save(target, settings)
    return have


LAYER = re.compile(r"[a-z]+")


def layer(repo: Path, role: str) -> dict | None:
    """A layer's file, `.claude/layers/<role>.json`: what its owner published, or None when there is none or it cannot be
    read. The layer contract (ticket 19): a role a stack fills at most once; only its owner writes the file, any piece
    may read it. A role name that is not plain lowercase letters is refused."""
    if not LAYER.fullmatch(role):
        raise ValueError(f"a layer is named by plain lowercase letters, not {role!r}")
    path = Path(repo) / ".claude" / "layers" / f"{role}.json"
    try:
        own_file(Path(repo), path)                       # a folder on the way that is a link is refused, as for the settings
        if not stat.S_ISREG(os.lstat(path).st_mode):     # a link (to a device that never ends, say), a folder, a pipe
            return None
        data = json.loads(bounded(path).decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError, SystemExit):      # SystemExit: own_file's refusal (attack round 10)
        return None
    return data if isinstance(data, dict) and not deeper(data) else None


def repo_arg(args: list, doc: str | None) -> Path:
    """The repo an install.py was given: its first argument. Refused before anything is written: no argument, an
    empty one (pathlib reads "" as the folder the command runs in: a variable that was never set would install
    there), a flag (`--help` is not a folder to make) or a path that is no folder. The piece's own usage lines (the
    indented `python ...` lines of its docstring) are printed instead."""
    try:
        if args and args[0].strip() and not args[0].startswith("-") and Path(args[0]).is_dir():
            return Path(args[0])
    except (OSError, ValueError):         # a name no system takes (5,000 letters, a NUL): not a folder
        pass
    usage = [line.strip() for line in (doc or "").splitlines() if line.startswith("    python ")]
    raise SystemExit(f"REFUSED: {repr(args[0]) + ' is not a folder' if args else 'no repo was given'}. {ends()}\n"
                     "usage: " + "\n       ".join(usage))


def unmade_repo(script: Path) -> list:
    """For an install.py's selftest: what went wrong when it was run with no repo, with an empty one, with a flag and
    with a path that is no folder, each from an empty folder. A refused run exits 1, prints its usage and leaves no folder behind."""
    import subprocess
    import tempfile

    bad = []
    for args in ([], [""], ["--help"], ["no/such"]):
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run([sys.executable, "-B", str(script), *args], cwd=empty, capture_output=True,
                                  encoding="utf-8", errors="replace")
            left, run = sorted(path.name for path in Path(empty).iterdir()), f"`install.py {' '.join(args)}`".replace(" `", "`")
            bad += [f"{run} was not refused (exit {done.returncode})"] * (done.returncode != 1 or "REFUSED" not in done.stderr)
            bad += [f"{run} printed no usage line"] * ("usage: python " not in done.stderr)
            bad += [f"{run} left {', '.join(left)} behind"] * bool(left)
    return bad


def wrong_kinds(install, fresh) -> list:
    """For an installer's selftest: what went wrong when each place the installer writes held the wrong KIND of thing.
    `fresh()` gives a new empty repo each call, `install(repo)` installs into it. One clean install finds the places
    (every file that is new or changed afterwards). Then, one fresh repo each: at that place a folder holding a file,
    a pipe (where the system has pipes), a link to a file outside the repo, a second name (hard link) of a file
    outside, and bytes that are no text; a folder at the temporary name beside it; and, where each folder on the way
    is needed, a file and a link to a folder outside. Each run must install, or refuse (SystemExit starting REFUSED)
    with the repo exactly as it was, and either way with everything OUTSIDE the repo exactly as it was. A traceback, a
    refusal after something was written, or a byte changed outside is a fault. The places come from the installer's
    own run, so a file it learns to write later is covered without a new case. A kind this system will not make (a
    link without the right to make one) is NOT TRIED, and a line on stderr says so. Round 7 added: a link to nowhere;
    a link, a link to nowhere, a second name and a pipe at the temporary name; and the repo is compared with where its
    links point and with its folders, so a link turned to point elsewhere or an empty folder a refused install left
    behind is a change too."""
    import tempfile

    def tree(repo: Path) -> dict:
        """Every name under repo (not .git): a file's bytes, where a link points, or that it is a folder or something else."""
        def held(path: Path) -> bytes:
            if path.is_symlink():
                return b"<link to> " + os.fsencode(os.readlink(path))
            return path.read_bytes() if path.is_file() else b"<folder>" if path.is_dir() else b"<not a file>"
        return {path.relative_to(repo).as_posix(): held(path) for path in sorted(repo.rglob("*")) if ".git" not in path.relative_to(repo).parts[:1]}
    repo = fresh()
    before = tree(repo)
    install(repo)
    places = sorted(name for name, data in tree(repo).items() if before.get(name) != data and data != b"<folder>")
    folders = sorted({Path(name).parents[n].as_posix() for name in places for n in range(len(Path(name).parents) - 1)})
    cases = [(name, kind) for kind in ("a folder", "a link", "a link to nowhere", "a second name", "bytes that are no text") for name in places]
    cases += [(name + ".tmp", kind) for kind in ("a folder", "a link", "a link to nowhere", "a second name") for name in places]
    cases += [(name + ".tmp", "a pipe") for name in places] if hasattr(os, "mkfifo") else []
    cases += [(name, kind) for kind in ("a file", "a link to a folder") for name in folders]
    cases += [(name, "a pipe") for name in places] if hasattr(os, "mkfifo") else []
    bad = [] if places else ["a clean install wrote nothing: there was nothing to try"]
    untried = set()
    for name, kind in cases:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as outside:
            out = Path(outside)
            (out / "theirs.txt").write_bytes(b"precious")
            (out / "folder").mkdir()
            repo = fresh()
            at = repo / name
            at.parent.mkdir(parents=True, exist_ok=True)
            try:
                if kind == "a folder":
                    at.mkdir()
                    (at / "kept.txt").write_text("precious", encoding="utf-8")
                elif kind == "a file":
                    at.write_text("precious", encoding="utf-8")
                elif kind == "a link":
                    at.symlink_to(out / "theirs.txt")
                elif kind == "a link to nowhere":
                    at.symlink_to(out / "nothing-here.txt")
                elif kind == "a second name":
                    os.link(out / "theirs.txt", at)
                elif kind == "a link to a folder":
                    at.symlink_to(out / "folder", target_is_directory=True)
                elif kind == "bytes that are no text":
                    at.write_bytes(b"\xff\xfe\x80 precious\n")
                else:
                    os.mkfifo(at)
            except (OSError, NotImplementedError):
                untried.add(kind)
                continue
            was, theirs = tree(repo), tree(out)
            try:
                install(repo)
                heard = ""
            except SystemExit as stop:
                heard = str(stop) or "it stopped and said nothing"
            except Exception as error:                     # noqa: BLE001 - any traceback at all is the fault this looks for
                heard = f"{type(error).__name__}: {error}"
            if tree(out) != theirs:
                bad.append(f"{kind} at {name}: the install changed {sorted(n for n in set(theirs) | set(tree(out)) if theirs.get(n) != tree(out).get(n))[:3]} OUTSIDE the repo")
            if heard and (not heard.startswith("REFUSED") or tree(repo) != was):
                changed = sorted(n for n in set(was) | set(tree(repo)) if was.get(n) != tree(repo).get(n))
                bad.append(f"{kind} at {name}: {heard[:110]!r}" + (f", and it had already written {changed[:4]}" if changed else ""))
    for kind in sorted(untried):
        print(f"wrong_kinds: NOT TRIED here: {kind} (this system would not make one)", file=sys.stderr)
    return bad


def selftest() -> int:
    import tempfile

    global OWNER_FILE
    problems = []
    var = "$" + "CLAUDE_PROJECT_DIR"      # for spellings under test that are no hook lines (checkup reads a whole
                                         # `python ...` text with the variable in it as one, and wants its -B)
    os.environ.pop("GHM_OWNER", None)                  # this PC's own name stays out of the test
    with tempfile.TemporaryDirectory() as tmp:
        OWNER_FILE, repo = Path(tmp) / "home" / "owner.txt", Path(tmp) / "repo"
        nameless = merge(repo, deny=["Read(.env)"]).get("env")
        name_owner("Ada Lovelace")
        named = merge(repo, deny=["Read(.env)"]).get("env")
        if owner() != "Ada Lovelace" or nameless is not None or named != {"GHM_OWNER": "Ada Lovelace"}:
            problems.append(f"the owner's name was not kept, or not written where hooks read it: {nameless}, {named}")
        os.environ["GHM_OWNER"] = "Zed"
        if owner() != "Zed":
            problems.append("GHM_OWNER did not win over the name on file")
        os.environ["GHM_OWNER"] = 'a "quoted": name'
        try:
            name_owner('a "quoted": name')
            problems.append("a name a note header cannot hold was taken")
        except SystemExit:
            if owner() != NOBODY:
                problems.append("a name a note header cannot hold was used")
        os.environ.pop("GHM_OWNER")
        OWNER_FILE = Path(tmp) / "home" / "nobody.txt"      # no name for the cases below: they count every key
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        if layer(repo, "price") is not None:
            problems.append("a missing layer file was read as something")
        (repo / ".claude" / "layers").mkdir(parents=True)
        (repo / ".claude" / "layers" / "price.json").write_text('{"next_turn_usd_cold": 0.5}\n', encoding="utf-8")
        (repo / ".claude" / "layers" / "bad.json").write_text("not json", encoding="utf-8")
        (repo / ".claude" / "layers" / "list.json").write_text("[1, 2]", encoding="utf-8")
        if layer(repo, "price") != {"next_turn_usd_cold": 0.5}:
            problems.append("layer did not read a published layer file")
        if layer(repo, "bad") is not None or layer(repo, "list") is not None:
            problems.append("layer read a file that is not a JSON object as a layer")
        for name in ("../price", "Price", "price2", ""):
            try:
                layer(repo, name)
                problems.append(f"layer accepted the role name {name!r}")
            except ValueError:
                pass
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        plugins(repo, {"a@m": False, "b@m": False})
        merge(repo, deny=["Read(.env)"])
        if plugins(repo, {"a@m": True, "c@m": False}) != {"a@m": False, "b@m": False, "c@m": False}:
            problems.append("plugins changed a switch already set, or dropped one")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "env": {"X": "1"}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a"}]}]}}), encoding="utf-8")
        b = {"hooks": [{"type": "command", "command": "b"}]}
        merge(repo, {"Stop": [b], "SessionStart": [b]}, ["Read(.env)", "Bash(rm -rf*)"])
        merge(repo, ask=["Bash(git commit*)"])
        out = merge(repo, {"Stop": [b]}, ["Bash(rm -rf*)"], ["Bash(git commit*)", "Bash(git push*)"])
        commit = ["Bash(git commit*)", "PowerShell(git commit*)", "Bash(git -C * commit*)", "PowerShell(git -C * commit*)"]
        if out["permissions"]["ask"] != commit + [rule.replace("commit", "push") for rule in commit]:
            problems.append("ask is not the union in order, in every form: " + str(out["permissions"]["ask"]))
        if out.get("model") != "opus" or out.get("env") != {"X": "1"}:
            problems.append("a key it was not given changed")
        if env(repo, {"X": "2", "Y": "3"}) != {"X": "1", "Y": "3"}:
            problems.append("env changed a variable already set, or did not add a new one")
        if out["permissions"]["allow"] != ["Bash(ls)"]:
            problems.append("permissions.allow changed")
        if out["permissions"]["deny"] != ["Read(.env)", "Bash(rm -rf*)", "PowerShell(rm -rf*)"]:
            problems.append("deny is not the union in order: " + str(out["permissions"]["deny"]))
        if [g["hooks"][0]["command"] for g in out["hooks"]["Stop"]] != ["a", "b"]:
            problems.append("an existing Stop hook was dropped, or a group was added twice")
        if out["hooks"]["SessionStart"] != [b]:
            problems.append("a new event was not added")
        if b["hooks"][0].get("timeout") != LIMIT or "timeout" in out["hooks"]["Stop"][0]["hooks"][0]:
            problems.append("a hook it wrote has no time limit, or one it did not write was given one")
        old, new = ({"matcher": "Bash", "hooks": [{"type": "command", "command": f"python {flags}x.py --stop"}]}
                    for flags in ("-B ", "-S -B "))
        merge(repo, {"PreToolUse": [old, b]})
        if merge(repo, {"PreToolUse": [new]})["hooks"]["PreToolUse"] != [new, b]:
            problems.append("a hook given new python flags was doubled or moved")
        check(repo, ["python t.py"], "kit")
        check(repo, ["python t.py", "python u.py"], "kit")
        listed = [line for line in (repo / CHECKS).read_text(encoding="utf-8").splitlines() if line[:1] not in "#"]
        if listed != ["python t.py", "python u.py"] or CHECKS not in (repo / PROTECTED).read_text(encoding="utf-8"):
            problems.append("check did not add each command once, or left the list unprotected: " + str(listed))
        (repo / ".gitignore").write_text("x/\n", encoding="utf-8")
        ignore(repo, ["y/", "x/"], "kit")
        ignore(repo, ["y/"], "kit")
        if (repo / ".gitignore").read_text(encoding="utf-8").splitlines() != ["x/", "", "# added by kit", "y/"]:
            problems.append("ignore did not append once: " + repr((repo / ".gitignore").read_text()))
        allow_new(repo, [".obsidian/*"])
        allow_new(repo, [".obsidian/*"])
        if (repo / "config/allowed-new.txt").read_text(encoding="utf-8") != ".obsidian/*\n":
            problems.append("allow_new did not add exactly once")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "o"}}}), encoding="utf-8")
        mcp_server(repo, "graphify", {"command": "g"})
        servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
        if set(servers) != {"other", "graphify"}:
            problems.append("mcp_server dropped another server")
        old, new, other = ({"matcher": m, "hooks": [{"type": "command", "command": c}]}
                           for m, c in (("Bash", "python x_y.py"), ("Bash|PowerShell", "python x_y.py"), ("Read", "python z.py")))
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [old, new, other]}}), encoding="utf-8")
        gone = unhook(repo, "x_y.py", "Bash")
        left = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        if gone != 1 or left != [new, other]:
            problems.append("unhook with a matcher did not remove exactly the group on that matcher, in place")
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"Stop": [], "PostToolUse": [old], "PreToolUse": [other]}}), encoding="utf-8")
        gone = unhook(repo, "x_y.py")                    # the event it empties goes; an event that was already empty is not its own
        left = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        if gone != 1 or left != {"Stop": [], "PreToolUse": [other]}:
            problems.append(f"unhook removed an event it did not empty, or kept the one it did: {sorted(left)}")
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [old, new, other]}}), encoding="utf-8")
        unhook(repo, "x_y.py", "Bash")
        if unhook(repo, "x_y.py") != 1 or unhook(repo, "z.py") != 1 or json.loads(
                (repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]:
            problems.append("unhook without a matcher did not remove every group that names the script")
        live = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/k/k.base/k_hook.py" --go'}]}
        copy = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/k_hook.py" --go'}]}
        old_place = {"hooks": [{"type": "command", "command": 'python -B "C:/GithubMaster/loadout/kits/k/k.base/k_hook.py" --go'}]}
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [live]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [live["hooks"][0]["command"]]:
            problems.append("a hook that runs where it lives got its .claude/hooks copy beside it, or was replaced by it")
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [old_place]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [copy["hooks"][0]["command"]]:
            problems.append("a hook at another PC's path was not replaced in place by the copy's hook")
        doc, absent = "What it does.\n\n    python install.py <repo>\n    python install.py --selftest\n\nMore.\n", Path(tmp) / "no" / "such"
        if repo_arg([str(repo), "--help"], doc) != repo:
            problems.append("repo_arg did not return a repo that is a folder")
        for args in ([], ["--help"], ["--selftest", str(repo)], [str(absent)]):
            try:
                repo_arg(args, doc)
                problems.append(f"repo_arg took {args} as a repo")
            except SystemExit as stop:
                if not str(stop).startswith("REFUSED: ") or "usage: python install.py <repo>\n       python install.py --selftest" not in str(stop):
                    problems.append(f"repo_arg refused {args} without the usage lines: {stop}")
        if absent.parent.exists():
            problems.append("repo_arg made a folder for a path it refused")
    with tempfile.TemporaryDirectory() as tmp:          # what a clone can carry: links, and settings that do not parse
        kits = LOADOUT / "kits"

        def world(name: str, *folders: str) -> tuple:
            repo, out = Path(tmp) / name / "repo", Path(tmp) / name / "out"
            for folder in (repo, out) + tuple(repo / f for f in folders):
                folder.mkdir(parents=True)
            (out / "victim").write_text("precious", encoding="utf-8")
            return repo, out

        def said(act) -> str:
            try:
                act()
            except SystemExit as stop:
                return str(stop)
            return ""

        def untouched(out: Path) -> bool:
            return sorted(p.name for p in out.rglob("*")) == ["victim"] and (out / "victim").read_text(encoding="utf-8") == "precious"
        try:
            os.symlink("nowhere", Path(tmp) / "probe")
            links = True
        except OSError:                                # an account that may not make links (Windows without the right)
            links = False
        if links:
            repo, out = world("file", ".claude/hooks")
            for name in ("hooks/hookkit.py", "hooks/hookkit.py.tmp", "settings.json.tmp"):
                os.symlink(out / "victim", repo / ".claude" / name)
            os.symlink(out / "victim", repo / ".mcp.json.tmp")
            copy = place(kits, repo, "hookkit.py")
            merge(repo, deny=["Read(.env)"])
            mcp_server(repo, "s", {"command": "x"})
            if not untouched(out) or copy.is_symlink() or copy.read_bytes() != (kits / "hookkit.py").read_bytes() \
                    or (repo / ".claude/settings.json").is_symlink() or "Read(.env)" not in (repo / ".claude/settings.json").read_text(encoding="utf-8"):
                problems.append("a link at a file's name, or at its temporary name, was written through and not replaced")
            for link in (".gitignore", "config/checks.txt", ".claude/settings.json"):
                repo, out = world("at " + link.replace("/", " "), "config", ".claude")
                (out / "victim").write_text("{}", encoding="utf-8")
                os.symlink(out / "victim", repo / link)
                heard = said({".gitignore": lambda: ignore(repo, ["x"]), "config/checks.txt": lambda: append_lines(repo / link, ["x"]),
                              ".claude/settings.json": lambda: merge(repo, deny=["Read(.env)"])}[link])
                if not heard.startswith("REFUSED") or (out / "victim").read_text(encoding="utf-8") != "{}" or not (repo / link).is_symlink():
                    problems.append(f"a link at {link} was read or written through: {heard!r}")
            for link, inner in ((".claude", ()), (".claude/hooks", (".claude",))):
                for act in ("place", "merge", "kit"):
                    repo, out = world(f"{act} {link.replace('/', ' ')}", *inner)
                    os.symlink(out, repo / link, target_is_directory=True)
                    heard = said({"place": lambda: place(kits, repo, "hookkit.py"), "merge": lambda: merge(repo, deny=["Read(.env)"]),
                                  "kit": lambda: kit(kits, repo, "hookkit.py", {"Stop": ""})}[act])
                    if not untouched(out) or not (heard.startswith("REFUSED") or (act, link) == ("merge", ".claude/hooks")):
                        problems.append(f"{act} followed the link at {link} out of the repo: {heard!r}")
        repo, out = world("plain")                     # no .claude yet; a stale temporary file from a run that died
        (repo / ".gitignore.tmp").write_text("stale", encoding="utf-8")
        swap_in(repo / ".gitignore", "a\n")
        copy, added, again = place(kits, repo, "hookkit.py"), ignore(repo, ["b", "a"]), ignore(repo, ["b"])
        if copy.read_bytes() != (kits / "hookkit.py").read_bytes() or (added, again) != (["b"], []) \
                or (repo / ".gitignore").read_text(encoding="utf-8").split() != ["a", "b"] or (repo / ".gitignore.tmp").exists():
            problems.append(f"a first copy into a repo with no .claude, or an append, went wrong: added {added}, then {again}")
        lacks, nowhere = said(lambda: place(kits, repo, "no_such_file.py")), said(lambda: place(kits, Path(tmp) / "no" / "repo", "hookkit.py"))
        if "lacks no_such_file.py" not in lacks or "is not a folder" not in nowhere or (Path(tmp) / "no").exists():
            problems.append(f"place did not say what was missing, or made a mistyped repo: {lacks!r}, {nowhere!r}")
        if links:
            os.symlink(Path(tmp) / "gone", repo / ".mcp.json.tmp")         # a link that points nowhere, at the temporary name
            mcp_server(repo, "s", {"command": "x"})
            if (Path(tmp) / "gone").exists() or (repo / ".mcp.json.tmp").is_symlink() or "mcpServers" not in (repo / ".mcp.json").read_text(encoding="utf-8"):
                problems.append("a link to nowhere at the temporary name was written through, or stopped the write")
        for text in ("{bad", "[1]", '"text"'):
            repo, out = world("damaged " + text[:2].strip('"{['), ".claude")
            (repo / ".claude/settings.json").write_text(text, encoding="utf-8")
            for act in (lambda: kit(kits, repo, "hookkit.py", {"Stop": ""}), lambda: place(kits, repo, "hookkit.py"),
                        lambda: merge(repo, deny=["Read(.env)"])):
                heard = said(act)
                left = sorted(str(p.relative_to(repo).as_posix()) for p in repo.rglob("*") if p.is_file())
                if not heard.startswith("REFUSED") or left != [".claude/settings.json"] \
                        or (repo / ".claude/settings.json").read_text(encoding="utf-8") != text:
                    problems.append(f"settings holding {text!r} were not refused before the first write: {heard!r}, files {left}")
        # settings that parse and are no settings: each part of a full file is put in every wrong shape in turn, and
        # each act must either do its work or refuse with nothing written. Never a traceback, never half an install.
        full = {"model": "opus", "env": {"X": "1"}, "enabledPlugins": {"p@m": True}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"], "ask": []},
                "hooks": {"Stop": [{"matcher": "", "hooks": [{"type": "command", "command": "python -B x.py", "timeout": 5}]}],
                          "SessionStart": [{"hooks": [{"type": "command", "command": 'python -B "/old/tool.py" --start "$CLAUDE_PROJECT_DIR"'}]}]}}

        def paths(value, at=()):
            yield at
            for key, inner in (value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()):
                yield from paths(inner, at + (key,))

        def swapped(value, at, new):
            if not at:
                return new
            copy = dict(value) if isinstance(value, dict) else list(value)
            copy[at[0]] = swapped(value[at[0]], at[1:], new)
            return copy
        deep = []
        for _ in range(MAX_DEPTH):                     # a list nested MAX_DEPTH levels: one level more than is taken as a value
            deep = [deep]
        acts = {"kit": lambda r: kit(kits, r, "hookkit.py", {"Stop": ""}), "merge": lambda r: merge(r, {"Stop": [{"hooks": [{"type": "command", "command": "python -B x.py"}]}]}, deny=["Read(.env)"], ask=["Bash(git push*)"]),
                "limits": limits, "plugins": lambda r: plugins(r, {"q@m": True}), "env": lambda r: env(r, {"Y": "2"}),
                "start_hook": lambda r: start_hook(r, r / "tool.py"), "unhook": lambda r: unhook(r, "x.py")}
        tried = refusals = 0
        for at in list(paths(full))[1:]:
            for wrong in (5, "x", [], {}, None, [5], [[]], {"a": 5}, True, deep):
                text = json.dumps(swapped(full, at, wrong))
                for label, act in acts.items():
                    repo, out = world(f"shape {tried}", ".claude")
                    (repo / ".claude/settings.json").write_text(text, encoding="utf-8")
                    tried += 1
                    try:
                        act(repo)
                        continue
                    except SystemExit as stop:
                        heard = str(stop)
                    except Exception as error:         # noqa: BLE001 - any traceback at all is the fault this looks for
                        heard = f"{type(error).__name__}: {error}"
                    refusals += 1
                    left = sorted(str(p.relative_to(repo).as_posix()) for p in repo.rglob("*") if p.is_file())
                    if not heard.startswith("REFUSED") or left != [".claude/settings.json"] or (repo / ".claude/settings.json").read_text(encoding="utf-8") != text:
                        problems.append(f"{label} on settings with {'.'.join(map(str, at))} = {str(wrong)[:20]}: {heard[:120]!r}, files {left}")
        if not 100 < refusals < tried or len(problems) > 12:
            problems[12:] = [f"wrong shapes: {tried} tried, {refusals} refused"]
        if deeper(deep[0]) or not deeper(deep) or shape({"model": deep[0][0]}) or not shape({"model": deep[0]}):
            problems.append(f"the depth limit is not {MAX_DEPTH} levels")
        lists = lambda count: json.loads("[" * count + "]" * count)      # noqa: E731   the number itself, both sides, written out
        if deeper(lists(64)) or not deeper(lists(65)) or MAX_DEPTH != 64:                # (round 8: 6400 passed every case above)
            problems.append("the depth limit is not 64 levels: 64 nested lists are taken and 65 are refused")
        repo, out = world("depth written out", ".claude")
        for count, taken in ((63, True), (64, False), (100, False)):      # {"model": <63 lists>} is 64 levels deep with the object itself
            (repo / ".claude/settings.json").write_text('{"model": ' + "[" * count + "]" * count + "}", encoding="utf-8")
            heard = said(lambda: merge(repo, deny=["Read(.env)"]))
            if heard.startswith("REFUSED") == taken:
                problems.append(f"settings holding {count} nested lists: {heard[:60]!r}, wanted {'a merge' if taken else 'REFUSED'}")
        repo, out = world("deep", ".claude")
        for name in (".claude/settings.json", ".mcp.json"):
            (repo / name).write_text("[" * 100_000, encoding="utf-8")
        heard = [said(lambda: kit(kits, repo, "hookkit.py", {"Stop": ""})), said(lambda: mcp_server(repo, "s", {"command": "x"}))]
        (repo / ".mcp.json").write_text('{"mcpServers": []}', encoding="utf-8")
        heard.append(said(lambda: mcp_server(repo, "s", {"command": "x"})))
        if not all(h.startswith("REFUSED") for h in heard) or (repo / ".claude/hooks").exists() or (repo / ".mcp.json").read_text(encoding="utf-8") != '{"mcpServers": []}':
            problems.append(f"settings or .mcp.json nested 100,000 deep, or mcpServers as a list, were not refused whole: {[h[:60] for h in heard]}")
        count = [0]

        def fresh() -> Path:
            count[0] += 1
            return world(f"kind {count[0]}")[0]
        found = wrong_kinds(lambda r: (ready(r, ".claude/hooks/hookkit.py", lines=(".gitignore",)), mcp_sound(r), kit(kits, r, "hookkit.py", {"Stop": ""}),
                                       ignore(r, ["x"]), mcp_server(r, "s", {"command": "x"})), fresh)
        problems += [f"the kit installer, a wrong kind of thing where it writes: {line}" for line in found[:6]]

        def careless(r: Path) -> None:                 # an installer that copies first and asks afterwards: the sweep must name it
            (r / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
            if not (r / ".claude" / "hooks" / "first.py").exists():        # (writing to a pipe would wait for a reader for ever)
                (r / ".claude" / "hooks" / "first.py").write_text("x", encoding="utf-8")
            merge(r, deny=["Read(.env)"])
        found = wrong_kinds(careless, fresh)
        if not any("settings.json" in line and "had already written" in line for line in found):
            problems.append(f"wrong_kinds did not name an installer that writes before it asks: {found[:3]}")
        # round 7: what the harness itself must catch. An installer that writes where things lie, asks nothing and reads
        # text as text is named for each kind; without these cases the kinds could be dropped from the harness unseen.
        def sloppy(r: Path) -> None:
            (r / "sub").mkdir(exist_ok=True)                               # a file there: a traceback; a link: written outside
            made = os.open(r / "sub" / "x.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NONBLOCK", 0), 0o666)
            os.write(made, b"x")                                          # (never a plain open: a pipe there would wait for ever)
            os.close(made)
            os.replace(r / "sub" / "x.txt", r / "sub" / "y.txt")
            beside = os.open(r / "sub" / "y.txt.tmp", os.O_WRONLY | os.O_CREAT | getattr(os, "O_NONBLOCK", 0), 0o666)   # a temporary name
            os.write(beside, b"y")                                        # opened as it lies: a link there is written through
            os.close(beside)
            os.replace(r / "sub" / "y.txt.tmp", r / "sub" / "y.txt")
            had = os.open(r / ".gitignore", os.O_RDONLY | os.O_CREAT | getattr(os, "O_NONBLOCK", 0), 0o666)
            try:
                os.read(had, 4096).decode("utf-8")                         # bytes that are no text: a traceback
            finally:
                os.close(had)
            out_ = os.open(r / ".gitignore", os.O_WRONLY | os.O_APPEND | getattr(os, "O_NONBLOCK", 0))    # a pipe: no reader, OSError
            try:
                os.write(out_, b"x\n")                                     # a link or a second name: written outside
            finally:
                os.close(out_)
        found = wrong_kinds(sloppy, fresh)
        wanted = [("a folder", ".gitignore", ""), ("bytes that are no text", ".gitignore", "UnicodeDecodeError"), ("a file", "sub", "")]
        wanted += [("a second name", ".gitignore", "OUTSIDE")] if hasattr(os, "link") else []
        wanted += [(kind, name, "OUTSIDE") for kind, name in (("a link", ".gitignore"), ("a link to nowhere", ".gitignore"), ("a link to a folder", "sub"))] if links else []
        wanted += [("a pipe", ".gitignore", ""), ("a pipe", "sub/y.txt.tmp", "")] if hasattr(os, "mkfifo") else []
        wanted += [("a folder", "sub/y.txt.tmp", "")] + ([("a second name", "sub/y.txt.tmp", "OUTSIDE")] if hasattr(os, "link") else [])
        wanted += [("a link", "sub/y.txt.tmp", "OUTSIDE"), ("a link to nowhere", "sub/y.txt.tmp", "OUTSIDE")] if links else []
        missed = [f"{kind} at {name}" for kind, name, word in wanted if not any(line.startswith(f"{kind} at {name}:") and word in line for line in found)]
        if missed:
            problems.append(f"wrong_kinds did not name a sloppy installer for: {missed}; it said {found[:4]}")
        def untidy(r: Path) -> None:                   # refuses, but only after it made a folder or turned a link elsewhere
            (r / "made").mkdir(exist_ok=True)
            if (r / ".gitignore").is_symlink():
                os.unlink(r / ".gitignore")
                os.symlink(r / "elsewhere", r / ".gitignore")
                raise SystemExit("REFUSED: .gitignore is a link")
            if (r / ".gitignore").is_dir():
                raise SystemExit("REFUSED: .gitignore is a folder")
            wrote = os.open(r / ".gitignore", os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NONBLOCK", 0), 0o666)   # never waits on a pipe
            os.write(wrote, b"x\n")
            os.close(wrote)
        found = wrong_kinds(untidy, fresh)
        wanted = [("a folder", ".gitignore", "['made']")] + ([("a link", ".gitignore", "'.gitignore'")] if links else [])
        missed = [f"{kind} at {name}" for kind, name, word in wanted
                  if not any(line.startswith(f"{kind} at {name}:") and "had already written" in line and word in line for line in found)]
        if missed:
            problems.append(f"wrong_kinds did not see what a refusing installer left behind (an empty folder, a link turned elsewhere): {missed}; it said {found[:4]}")
        # a half install by the house's own two builders: both ask about every place before the first is written
        repo, out = world("r7 kit half", ".claude/hooks/hookkit.py")
        own_piece = Path(tmp) / "r7 a piece"              # a kit whose script is NOT hookkit.py: the script must not be copied
        own_piece.mkdir()                                 # before the folder where hookkit.py goes is found
        (own_piece / "h.py").write_text("", encoding="utf-8")
        heard = said(lambda: kit(own_piece, repo, "h.py", {"Stop": ""}))
        left = sorted(x.name for x in (repo / ".claude" / "hooks").iterdir())
        if not heard.startswith("REFUSED") or left != ["hookkit.py"] or (repo / ".claude" / "settings.json").exists():
            problems.append(f"kit() with a folder where hookkit.py goes: {heard[:70]!r}, and .claude/hooks holds {left}")
        for wrong in (PROTECTED, CHECKS):
            repo, out = world(f"r7 check half {wrong}", wrong)
            heard = said(lambda: check(repo, ["python -B x.py"], by="me"))
            left = sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*") if x.is_file())
            if not heard.startswith("REFUSED") or left:
                problems.append(f"check() with a folder at {wrong}: {heard[:70]!r}, and it had written {left}")
        repo, out = world("r7 check whole")
        check(repo, ["python -B x.py"], by="me")
        rules = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        if f"Edit({CHECKS})" not in rules or f"Write({CHECKS})" not in rules or CHECKS not in (repo / PROTECTED).read_text(encoding="utf-8"):
            problems.append(f"check() did not protect its list from edits: {rules}")
        repo, out = world("r7 allow half", "config/allowed-new.txt", "docs")
        (repo / "docs" / "README.md").write_text("# docs\n", encoding="utf-8")
        heard = said(lambda: allow_new(repo, ["docs/new.md"], by="me"))
        if not heard.startswith("REFUSED") or (repo / "docs" / "README.md").read_text(encoding="utf-8") != "# docs\n":
            problems.append(f"allow_new() with a folder where its list goes wrote a README line first: {heard[:70]!r}")
        repo, out = world("r7 readme twice", "docs")
        (repo / "docs" / "README.md").write_text("# docs\n", encoding="utf-8")
        first, held = name_in_readme(repo, "docs/new.md", "me"), (repo / "docs" / "README.md").read_bytes()
        again = name_in_readme(repo, "docs/new.md", "me")
        if first is not True or again is not False or (repo / "docs" / "README.md").read_bytes() != held or b"`new.md`" not in held:
            problems.append(f"a name was not written into its folder's README once: first {first}, again {again}")
        outside = said(lambda: allow_new(repo, ["../out/x.py"], by="me"))     # a pattern that climbs out: no README outside gets a line
        (out / "README.md").write_text("precious\n", encoding="utf-8")
        allow_new(repo, ["../out/y.py"], by="me")
        if (out / "README.md").read_text(encoding="utf-8") != "precious\n" or outside:
            problems.append(f"allow_new() with a pattern that climbs out of the repo changed a README outside, or stopped: {outside[:60]!r}")
        heard = said(lambda: own_file(repo, repo / "docs" / ".." / ".." / "out" / "x.txt"))
        if not heard.startswith("REFUSED"):
            problems.append("own_file took a path that climbs out of the repo with `..`")
        repo, out = world("r7 tmp alone")
        (repo / "list.txt.tmp").mkdir()
        if not said(lambda: addable(repo / "list.txt")).startswith("REFUSED"):      # with no repo named, addable asks by itself
            problems.append("addable, given no repo, took a list whose temporary name is a folder")
        repo, out = world("r7 settings folder", ".claude/settings.json")
        heard = said(lambda: sound(repo))
        if not heard.startswith("REFUSED") or "folder" not in heard:
            problems.append(f"settings that are a folder were not refused as one: {heard[:70]!r}")
        repo, out = world("r7 mcp deep")
        (repo / ".mcp.json").write_text('{"mcpServers": {"s": ' + "[" * (MAX_DEPTH + 2) + "]" * (MAX_DEPTH + 2) + "}}", encoding="utf-8")
        if not said(lambda: mcp_server(repo, "t", {"command": "x"})).startswith("REFUSED"):
            problems.append(".mcp.json nested deeper than the limit was taken")
        repo, out = world("r7 big settings", ".claude")
        (repo / ".claude" / "settings.json").write_text('{"x": "' + "a" * 64 + '"}', encoding="utf-8")
        try:
            small = [bounded(repo / ".claude" / "settings.json", 73), None]      # the file is 73 bytes: read at a bound of 73,
            bounded(repo / ".claude" / "settings.json", 72)                      # refused at 72
        except ValueError as error:
            small[1] = str(error)
        if len(small[0]) != 73 or not small[1] or "72" not in small[1] or MAX_TEXT != 16 * 1024 * 1024:
            problems.append(f"the bound on a settings file does not hold at its edge: {len(small[0])} bytes read, then {small[1]!r}")
        globals()["MAX_TEXT"], kept_bound = 4096, MAX_TEXT      # what an installer writes, its own reader takes: at every size
        try:                                                    # near the bound, merge refuses (file untouched) or the result reads
            verdicts = set()
            for count in range(0, 700, 7):
                tight = json.dumps({"permissions": {"deny": [f"R({n})" for n in range(count)]}}, separators=(",", ":"))
                (repo / ".claude" / "settings.json").write_text(tight, encoding="utf-8")
                heard = said(lambda: kit(kits, repo, "hookkit.py", {"Stop": ""}))      # a hook file is placed, then the settings merged
                verdicts.add(heard.startswith("REFUSED"))
                left = sorted(str(p.relative_to(repo).as_posix()) for p in repo.rglob("*") if p.is_file())
                if heard.startswith("REFUSED") and ((repo / ".claude" / "settings.json").read_text(encoding="utf-8") != tight or left != [".claude/settings.json"]):
                    problems.append(f"an install refused over a settings file of {count} deny rules changed it, or had already written: {left}")
                (repo / ".claude" / "hooks" / "hookkit.py").unlink(missing_ok=True)      # each size starts with nothing placed
                again = said(lambda: sound(repo))            # read back: taken, or refused for the one true reason that it is
                if not heard.startswith("REFUSED") and (     # full (no room to add), never as a file that "does not parse"
                        (again.startswith("REFUSED") and "leaves no room to add" not in again) or (repo / ".claude" / "settings.json").stat().st_size > 4096):
                    problems.append(f"an install wrote a settings file of {count} deny rules that its own reader refuses "
                                    f"({(repo / '.claude' / 'settings.json').stat().st_size:,} bytes at a bound of 4,096): {again[:90]!r}")
            if verdicts != {True, False}:
                problems.append(f"the sizes tried did not cross the bound: refused {sorted(verdicts)}")
            for text, line_end, want in (("a\nb\n", "\n", 4), ("a\nb\n", "\r\n", 6), ("", "\r\n", 0), ("\u00e9\n", "\r\n", 4), ("ab", "\r\n", 2)):
                if on_disk(text, line_end) != want:
                    problems.append(f"on_disk({text!r}, {line_end!r}) is {on_disk(text, line_end)}, not the {want} bytes that are written")
            probe = repo / ".claude" / "probe.txt"                # and the count is what swap_in really writes, on this system
            swap_in(probe, "one\ntwo\n\u00e9\n")
            if probe.stat().st_size != on_disk("one\ntwo\n\u00e9\n"):
                problems.append(f"swap_in wrote {probe.stat().st_size} bytes where on_disk counts {on_disk('one' + chr(10) + 'two' + chr(10) + chr(233) + chr(10))}")
            probe.unlink()
            (repo / ".claude" / "settings.json").write_text('{"x": "' + "a" * 64 + '"}', encoding="utf-8")
            if not said(lambda: save(repo / ".claude" / "settings.json", {"x": "a" * 5000})).startswith("REFUSED") or \
                    (repo / ".claude" / "settings.json").read_text(encoding="utf-8") != '{"x": "' + "a" * 64 + '"}':
                problems.append("save() wrote more than the reader's bound, or changed the file it refused to write")
            # At a bound of 4,096 the read-time room rule is for files over 32 bytes (MAX_TEXT // 128). This one is 331 bytes
            # tight (a list 62 deep: 63 levels of 64) and 21,097 written with an indent, over 3,840 (MAX_TEXT - MAX_TEXT // 16):
            # refused before the hook file is copied, or an install is half done.
            grown = '{"a":' + "[" * 62 + "0," * 100 + "0" + "]" * 62 + "}"
            (repo / ".claude" / "settings.json").write_text(grown, encoding="utf-8")
            (repo / ".claude" / "hooks" / "hookkit.py").unlink(missing_ok=True)
            heard = said(lambda: kit(kits, repo, "hookkit.py", {"Stop": ""}))
            left = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
            if not heard.startswith("REFUSED") or "leaves no room to add" not in heard or left != [".claude/settings.json"] or \
                    (repo / ".claude" / "settings.json").read_text(encoding="utf-8") != grown:
                problems.append(f"a tight file that grows past the bound once indented was not refused whole before a write: {heard[:70]!r}, {left}")
        finally:
            globals()["MAX_TEXT"] = kept_bound
        globals()["MAX_TEXT"], kept_bound = 60, MAX_TEXT
        try:
            heard = [said(lambda: sound(repo)), said(lambda: merge(repo, deny=["Read(.env)"]))]
            (repo / ".mcp.json").write_text('{"mcpServers": {"s": {"command": "' + "a" * 64 + '"}}}', encoding="utf-8")
            heard.append(said(lambda: mcp_server(repo, "t", {"command": "x"})))
            (repo / ".claude" / "layers").mkdir()
            (repo / ".claude" / "layers" / "price.json").write_text('{"x": "' + "a" * 64 + '"}', encoding="utf-8")
            heard.append("REFUSED" if layer(repo, "price") is None else "read")
        finally:
            globals()["MAX_TEXT"] = kept_bound
        if not all(h.startswith("REFUSED") for h in heard) or layer(repo, "price") != {"x": "a" * 64}:
            problems.append(f"a settings file, .mcp.json or layer file over the bound was read: {[h[:40] for h in heard]}")
        r9, _ = world("r9 mark", ".claude")
        (r9 / ".claude" / "settings.json").write_bytes(b'\xef\xbb\xbf{"env":{"A":"1"}}')
        if sound(r9) != {"env": {"A": "1"}} or env(r9, {"B": "2"}) != {"A": "1", "B": "2"}:
            problems.append("a settings file saved with a byte order mark was not read")
        r9, _ = world("r9 mark install", ".claude")
        (r9 / ".claude" / "settings.json").write_bytes(b'\xef\xbb\xbf{"env":{"A":"1"}}')
        kit(kits, r9, "hookkit.py", {"Stop": ""})
        if merge(r9)["env"] != {"A": "1"} or len(sound(r9)["hooks"]["Stop"]) != 1:
            problems.append("an install over a settings file with a byte order mark lost its env or did not wire the hook")
        line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/hookkit.py"'
        echo = {"type": "command", "command": "echo hi"}
        for name, mine in (("beside another hook", {"hooks": [{"type": "command", "command": line, "timeout": 7}, echo]}),
                           ("under an empty matcher", {"matcher": "", "hooks": [{"type": "command", "command": line}]})):
            r9, _ = world("r9 kept " + name, ".claude")
            (r9 / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [mine]}}), encoding="utf-8")
            for _ in range(2):
                kit(kits, r9, "hookkit.py", {"Stop": ""})
            if sound(r9)["hooks"]["Stop"] != [mine]:
                problems.append(f"the kit's line {name} was added again, or its group was changed: {sound(r9)['hooks']['Stop']}")
        r9, _ = world("r9 old spelling", ".claude")
        (r9 / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [
            {"hooks": [{"type": "command", "command": "python -B tools/hookkit.py"}, echo]}]}}), encoding="utf-8")
        kit(kits, r9, "hookkit.py", {"Stop": ""})
        if [h["command"] for g in sound(r9)["hooks"]["Stop"] for h in g["hooks"]] != ["python -B tools/hookkit.py", "echo hi", line]:
            problems.append("an old spelling of the line beside another hook stopped the working line from being added")
        # ... and an old spelling of the SAME file beside a person's hook is respelled where it stands: the new line was
        # added beside it and the script ran twice on every event (attack round 12). Its fields and its neighbour stay.
        r9, _ = world("r9 old spelling of the same file", ".claude")
        (r9 / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [
            {"hooks": [echo, {"type": "command", "command": 'python -B ".claude/hooks/hookkit.py"', "timeout": 7, "async": True}]}]}}), encoding="utf-8")
        for _ in range(2):
            kit(kits, r9, "hookkit.py", {"Stop": ""})
        if sound(r9)["hooks"]["Stop"] != [{"hooks": [echo, {"type": "command", "command": line, "timeout": 7, "async": True}]}]:
            problems.append(f"an old spelling of the same file beside another hook was not respelled where it stands: {sound(r9)['hooks']['Stop']}")
        # ... and a line wired under "*" is wired: none, "" and "*" are one matcher (attack round 12: it ran twice on every prompt)
        r9, _ = world("r9 star matcher", ".claude")
        star = {"matcher": "*", "hooks": [{"type": "command", "command": line, "timeout": 3}]}
        (r9 / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [star]}}), encoding="utf-8")
        kit(kits, r9, "hookkit.py", {"Stop": ""})
        if sound(r9)["hooks"]["Stop"] != [star]:
            problems.append(f"a line wired under the matcher \"*\" was added again, or its group was changed: {sound(r9)['hooks']['Stop']}")
        if unhook(r9, "hookkit.py", "") != 1 or sound(r9).get("hooks", {}).get("Stop"):
            problems.append('unhook(..., "") did not take the group wired under "*"')
        r9, _ = world("r9 other matcher", ".claude")
        edit = {"matcher": "Edit", "hooks": [{"type": "command", "command": line}]}
        (r9 / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [edit]}}), encoding="utf-8")
        kit(kits, r9, "hookkit.py", {"PreToolUse": "Bash"})
        if [g.get("matcher") for g in sound(r9)["hooks"]["PreToolUse"]] != ["Edit", "Bash"]:
            problems.append("a kit with matcher Bash was not added beside a group with matcher Edit holding the same script")
        (repo / ".claude" / "layers" / "deep.json").write_text('{"x": ' + "[" * (MAX_DEPTH + 2) + "]" * (MAX_DEPTH + 2) + "}", encoding="utf-8")
        if layer(repo, "deep") is not None:
            problems.append("a layer file nested deeper than the limit was read")
        if links:                                         # a layer file is read only when it is a file of its own, and never waited for
            os.symlink(repo / ".claude" / "layers" / "price.json", repo / ".claude" / "layers" / "linked.json")
            if layer(repo, "linked") is not None:
                problems.append("a layer file that is a link was read")
        if hasattr(os, "mkfifo"):
            os.mkfifo(repo / ".claude" / "layers" / "pipe.json")
            if layer(repo, "pipe") is not None:
                problems.append("a pipe at a layer file's name was read")
        repo, out = world("r7 tuned", ".claude")
        group = {"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"', "timeout": 200}]}
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [group]}}), encoding="utf-8")
        merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"'}]}]})
        now = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
        if len(now) != 1 or now[0]["hooks"][0].get("timeout") != 200 or "-S" not in now[0]["hooks"][0]["command"]:
            problems.append(f"a hook written again lost the time limit someone tuned, or was doubled: {now}")
        if limit("UserPromptSubmit", {"command": "x"}) != 90 or limit("Stop", {"command": "x"}) != LIMITS.get("Stop", LIMIT):
            problems.append("the time limit for a prompt hook is not 90 s (three times Claude Code's 30)")
        for args, cwd_has in (([""], None), (["  "], None), (["-x"], "-x"), (["a" * 5000], None), (["nul\x00"], None)):
            was = os.getcwd()
            os.chdir(world(f"r7 arg {len(args[0])} {bool(cwd_has)}")[0])
            try:
                if cwd_has:
                    Path(cwd_has).mkdir()
                heard = said(lambda: repo_arg(args, None))
            except Exception as error:                     # noqa: BLE001 - a traceback is the fault looked for
                heard = f"{type(error).__name__}"
            finally:
                os.chdir(was)
            if not heard.startswith("REFUSED"):
                problems.append(f"repo_arg({args[0][:12]!r}...) was not refused in one line: {heard[:60]!r}")
        # attack round 11: a name is looked up as a NAME, never as a pattern: a glob character is no name, whichever it is
        for name in ("", "/", "..", ".", "\x00", "*", "kits/*", "a b", "+x", "+", "x/+y", "..+x", ".+x", "...+x", "+rtk.base", "..+rtk.base",
                     "rtk.bas?", "rtk.bas[e]", "rtk.ba*", "?tk.base", "[r]tk.base"):
            try:
                find_piece(name)
                problems.append(f"find_piece({name!r}) found a piece")
            except LookupError:
                pass
            except Exception as error:                     # noqa: BLE001
                problems.append(f"find_piece({name!r}) raised {type(error).__name__}, not LookupError")
        if find_piece("kits/shrink/rtk/rtk.base").name != "rtk.base" or find_piece("gate.base\\").name != "gate.base":
            problems.append("find_piece no longer reads a path by its last part")
        if find_piece("rtk.base+no-such-option").name != "rtk.base":
            problems.append("find_piece no longer falls back to the piece without its +option")
        import time                                      # no pattern here costs more than its input: each one, on 20,000
        for label, pattern in sorted((k, v) for k, v in globals().items() if isinstance(v, re.Pattern)):     # characters of
            for piece_ in ("a", "/", "a/", "a.", " ", "\\", '"', '"a/', "python ", " -B", "x.py/", ".", "-", "a/ ", "\n", "'", "' ", "'a/", "\t", '" '):     # one piece repeated
                began, text = time.process_time(), piece_ * (20_000 // len(piece_))
                pattern.sub("", text)
                pattern.fullmatch(text)
                if time.process_time() - began > 1:
                    problems.append(f"the pattern {label} took {time.process_time() - began:.1f} s on 20,000 characters of {piece_!r} repeated")
                    break
        for one, two in (('python -B x.py --stop', 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --stop'), ("python a\\b\\x.py", "python x.py"),
                         ("sh -c 'cd /a && python /a/x.py:9'", "sh -c 'cd /a && python x.py:9'"),
                         ("python /a/x.pyc", "python /a/x.pyc"), ('python "/a/x.py" "/b/y.py"', "python x.py y.py"), ("python ab/x.py.py", "python x.py.py")):
            if script({"hooks": [{"type": "command", "command": one}]}) != script({"hooks": [{"type": "command", "command": two}]}):
                problems.append(f"script() no longer reads {one!r} as {two!r}")
        repo, out = world("r7 lines")                        # a list's lines end at "\n" and nowhere else, as git reads them
        for held, add, want in ((b"build/\n\x0c", "secret.txt", b"build/\n\x0c\n# added by me\nsecret.txt\n"),
                                (b"secret.txt\x0cfoo\n", "secret.txt", b"secret.txt\x0cfoo\n\n# added by me\nsecret.txt\n"),
                                (b"a\xe2\x80\xa8secret.txt\n", "secret.txt", b"a\xe2\x80\xa8secret.txt\n\n# added by me\nsecret.txt\n"),
                                (b"abc\r\n\r", "x/", b"abc\r\n\r\n# added by me\nx/\n"), (b"secret.txt\r\n", "secret.txt", b"secret.txt\r\n"),
                                (b"a\n\n", "b", b"a\n\n# added by me\nb\n"), (b"a", "b", b"a\n# added by me\nb\n"), (b"", "b", b"# added by me\nb\n")):
            (repo / ".gitignore").write_bytes(held)
            ignore(repo, [add], by="me")
            if (repo / ".gitignore").read_bytes() != want:
                problems.append(f"a line added to a list holding {held!r} left {(repo / '.gitignore').read_bytes()!r}, wanted {want!r}")
        if links:
            repo, out = world("r7 swap race")                 # the temporary name is made new (O_EXCL): were a link put back at it between
            os.symlink(out / "victim", repo / "f.txt.tmp")    # the unlink and the open, the write fails; it never goes through
            kept_unlink = Path.unlink
            Path.unlink = lambda self, missing_ok=False: None
            try:
                swap_in(repo / "f.txt", "new")
                heard = "written"
            except OSError as error:
                heard = type(error).__name__
            finally:
                Path.unlink = kept_unlink
            if heard != "FileExistsError" or (out / "victim").read_text(encoding="utf-8") != "precious":
                problems.append(f"swap_in wrote through a link at its temporary name when the unlink did nothing: {heard}")
            repo, out = world("r7 save link")
            os.symlink(out, repo / ".claude")
            if not said(lambda: save(repo / ".claude" / "settings.json", {})).startswith("REFUSED") or (out / "settings.json").exists():
                problems.append("save() wrote settings through a `.claude` that is a link")
        repo, out = world("r7 start", "tools", ".claude")
        (repo / "tools" / "doctorGHM.py").write_text("", encoding="utf-8")
        older = 'python -B "C:/elsewhere/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"'
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": "python -B first.py"}]}, {"hooks": [{"type": "command", "command": older}]}]}}), encoding="utf-8")
        command = start_hook(repo, repo / "tools" / "doctorGHM.py")
        now = [h["command"] for g in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"] for h in g["hooks"]]
        if now != ["python -B first.py", command] or "$CLAUDE_PROJECT_DIR/tools/doctorGHM.py" not in command:
            problems.append(f"a start hook at another path was not rewritten where it stood: {now}")
        if links:
            repo, out = world("mcp link")
            (out / "victim").write_text("{}", encoding="utf-8")
            os.symlink(out / "victim", repo / ".mcp.json")
            heard = said(lambda: mcp_server(repo, "s", {"command": "x"}))
            if not heard.startswith("REFUSED") or (out / "victim").read_text(encoding="utf-8") != "{}" or not (repo / ".mcp.json").is_symlink():
                problems.append(f"a link at .mcp.json was read or written through: {heard!r}")
        # A file lines are added to (attack round 6): its bytes are kept whatever they are, it is never appended to
        # where it lies, a link among the folders on the way is refused before the first write, a README that is
        # not the repo's own stops nothing, and the owner's file may hold anything.
        repo, out = world("lines")
        (repo / ".gitignore").write_bytes(b"\xff\xfe caf\xe9/\r\nx/")
        added = ignore(repo, ["x/", "y/"], "kit")
        if added != ["y/"] or (repo / ".gitignore").read_bytes() != b"\xff\xfe caf\xe9/\r\nx/\n# added by kit\ny/\n":
            problems.append(f"lines were not added to a list that is not UTF-8, byte for byte: {added} {(repo / '.gitignore').read_bytes()!r}")
        if ignore(repo, ["y/"], "kit") or (repo / ".gitignore.tmp").exists():
            problems.append("a line already in a list that is not UTF-8 was added again, or the temporary name was left")
        (out / "theirs").write_bytes(b"a/\n")
        (repo / "second").unlink(missing_ok=True)
        try:
            os.link(out / "theirs", repo / "second")
            if append_lines(repo / "second", ["b/", "b/", "a/", "b/"]) != ["b/"]:
                problems.append("a line given twice in one call was added twice")
            if (out / "theirs").read_bytes() != b"a/\n" or (repo / "second").read_bytes() != b"a/\n\nb/\n":
                problems.append("a line added to a second name (hard link) of a file outside changed the file outside")
        except OSError:
            print("settings_merge: NOT TRIED here: a second name (hard link) of a file outside", file=sys.stderr)
        with open(repo / "long.txt", "wb") as handle:
            handle.truncate(MAX_TEXT + 1)
        heard = said(lambda: append_lines(repo / "long.txt", ["x"]))
        with open(repo / "long.txt", "wb") as handle:
            handle.truncate(MAX_TEXT)
        full = said(lambda: append_lines(repo / "long.txt", ["x"]))      # it would be written longer than it is read back
        kept = (repo / "long.txt").stat().st_size
        with open(repo / "long.txt", "wb") as handle:
            handle.truncate(MAX_TEXT - 3)                # room for a line end, x and a line end: exactly MAX_TEXT afterwards
        if not heard.startswith("REFUSED") or not full.startswith("REFUSED") or kept != MAX_TEXT or append_lines(repo / "long.txt", ["x"]) != ["x"] \
                or (repo / "long.txt").stat().st_size != MAX_TEXT or said(lambda: append_lines(repo / "long.txt", ["x"])) != "":
            problems.append(f"the bound on a list lines are added to is not exactly MAX_TEXT, read and written: {heard[:80]!r} {full[:80]!r}")
        if links:
            repo, out = world("lines link")
            os.symlink(out, repo / "config", target_is_directory=True)
            heard = [said(lambda: check(repo, ["python t.py"], "kit")), said(lambda: allow_new(repo, ["a/*"], "kit")),
                     said(lambda: append_lines(repo / "config" / "list.txt", ["x"], repo=repo))]
            if not all(h.startswith("REFUSED") for h in heard) or not untouched(out) or (repo / ".claude").exists():
                problems.append(f"a list behind a link (config -> outside) was written, or something was written first: {heard} {sorted(x.name for x in out.iterdir())}")
            repo, out = world("readme link", "config")
            (out / "theirs.md").write_text("theirs\n", encoding="utf-8")
            os.symlink(out / "theirs.md", repo / "config" / "README.md")
            heard = said(lambda: (check(repo, ["python t.py"], "kit"), allow_new(repo, ["config/new.txt"], "kit")))
            if heard or (out / "theirs.md").read_text(encoding="utf-8") != "theirs\n" or "python t.py" not in (repo / CHECKS).read_text(encoding="utf-8"):
                problems.append(f"a README that is a link stopped check() or allow_new(), or was written through: {heard!r}")
        repo, out = world("readme bytes", "config")
        (repo / "config" / "README.md").write_bytes(b"# caf\xe9\n")
        heard = said(lambda: check(repo, ["python t.py"], "kit"))
        if heard or not (repo / "config" / "README.md").read_bytes().startswith(b"# caf\xe9\n\n- `checks.txt`"):
            problems.append(f"a README that is not UTF-8 stopped check(), or lost its bytes: {heard!r}")
        kept, env_name = globals()["OWNER_FILE"], os.environ.pop("GHM_OWNER", None)
        try:
            globals()["OWNER_FILE"] = out / "owner.txt"
            names = []
            for data in (b"Ada\n", b"\xff\xfe\x80\n", b"Ada" + b" " * 500 + b"\xff"):
                (out / "owner.txt").write_bytes(data)
                names.append(owner())
            if names != ["Ada", NOBODY, "Ada"]:
                problems.append(f"the owner's file: a name, bytes that are no text, a name with rubbish far behind it gave {names}")
        except ValueError as error:
            problems.append(f"the owner's file ended in a traceback: {error}")
        finally:
            globals()["OWNER_FILE"] = kept
            if env_name is not None:
                os.environ["GHM_OWNER"] = env_name
    with tempfile.TemporaryDirectory() as tmp:          # attack round 10: a case for each fix, each one fails without its fix
        root = Path(tmp)

        def make(name: str) -> Path:
            folder = root / name
            (folder / ".claude").mkdir(parents=True)
            return folder

        def hooklist(repo: Path, event: str = "Stop") -> list:
            return [[h["command"] for h in g["hooks"]] for g in sound(repo).get("hooks", {}).get(event, [])]

        def refusal(act) -> str:
            try:
                act()
            except SystemExit as stop:
                return str(stop)
            return ""

        # 19: a group of two where one hook is wired adds only the other; both wired adds nothing; neither wired adds the group
        repo = make("wired")
        a, b, c, d = ({"type": "command", "command": f"python -B {name}.py"} for name in "abcd")
        merge(repo, {"Stop": [{"hooks": [a]}]})
        merge(repo, {"Stop": [{"hooks": [a, b]}]})
        if hooklist(repo) != [["python -B a.py"], ["python -B b.py"]]:
            problems.append(f"a group of two with one hook wired gave that hook a second copy: {hooklist(repo)}")
        merge(repo, {"Stop": [{"hooks": [a, b]}]})
        if hooklist(repo) != [["python -B a.py"], ["python -B b.py"]]:
            problems.append(f"a group whose hooks are all wired added something: {hooklist(repo)}")
        merge(repo, {"Stop": [{"hooks": [c, d]}]})
        if hooklist(repo) != [["python -B a.py"], ["python -B b.py"], ["python -B c.py", "python -B d.py"]]:
            problems.append(f"a group with no hook wired was not added whole: {hooklist(repo)}")
        merge(repo, {"Stop": [{"matcher": "Bash", "hooks": [a]}]})   # the same command under another matcher is a hook of its own
        groups = sound(repo)["hooks"]["Stop"]
        if len(groups) != 4 or groups[3].get("matcher") != "Bash" or groups[3]["hooks"][0]["command"] != "python -B a.py":
            problems.append(f"the same command under another matcher was not added: {[g.get('matcher') for g in groups]}")

        # 22: the type is part of what makes a hook wired; a missing type is "command"
        repo = make("kind")
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "prompt", "command": "python -B k.py"}, {"type": "command", "command": "echo hi"}]}]}}), encoding="utf-8")
        merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": "python -B k.py"}]}]})
        if hooklist(repo) != [["python -B k.py", "echo hi"], ["python -B k.py"]]:
            problems.append(f"a prompt-type hook with the same command hid a command hook: {hooklist(repo)}")
        repo = make("kind missing")
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"command": "python -B m.py"}, {"type": "command", "command": "echo hi"}]}]}}), encoding="utf-8")
        merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": "python -B m.py"}]}]})
        if hooklist(repo) != [["python -B m.py", "echo hi"]]:
            problems.append(f"a hook with no type was not taken as a command hook: {hooklist(repo)}")

        # 21 and 31: unhook removes only the hooks that name the needle, and refuses an empty needle before it reads anything
        repo = make("unhook")
        mine = {"type": "command", "command": "python -B mine.py needle"}
        theirs = {"type": "command", "command": "python -B other_person.py"}
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [mine, theirs]}]}}), encoding="utf-8")
        gone = unhook(repo, "needle")
        if gone != 1 or hooklist(repo) != [["python -B other_person.py"]]:
            problems.append(f"unhook removed a hook that does not name its needle, or kept the one that does: {gone}, {hooklist(repo)}")
        before = (repo / ".claude" / "settings.json").read_bytes()
        for bad in ("", "   ", "\t"):
            try:
                unhook(repo, bad)
                problems.append(f"unhook took the needle {bad!r}")
            except ValueError:
                pass
        if (repo / ".claude" / "settings.json").read_bytes() != before:
            problems.append("unhook refused an empty needle but changed the settings anyway")
        corrupt = make("unhook corrupt")
        (corrupt / ".claude" / "settings.json").write_text("{bad", encoding="utf-8")
        try:
            unhook(corrupt, "")
            problems.append("unhook took an empty needle on settings that do not parse")
        except ValueError:
            pass
        except SystemExit:
            problems.append("unhook read the settings before it refused an empty needle")

        # 24: one line is one line: a line break is refused before anything is written, by every function that adds lines
        repo = make("lines")
        for bad in (["a\nb"], ["c\r"], ["d\n"], ["caf\udce9.log"], ["ok", "bad \ud800 cmd"]):     # and a line that UTF-8 cannot write: check() had
            for act in (lambda: ignore(repo, bad), lambda: check(repo, bad, "kit"), lambda: allow_new(repo, bad, "kit"),      # written three files by then (attack round 12)
                        *([lambda: check(repo, ["ok"], "t\ud800")] if bad == ["d\n"] else [])):
                try:
                    act()
                    problems.append(f"a line with a line break was added: {bad!r}")
                except ValueError:
                    pass
        if [p for p in repo.rglob("*") if p != repo / ".claude"]:
            problems.append(f"a line with a line break was refused after something was written: {sorted(repo.rglob('*'))}")
        # ... and allow_new asks before it writes a GOOD pattern's README line: with one good pattern ahead of a bad one the
        # README had gained a line when the bad one was refused, and no case saw it (attack round 13). A NUL is refused too.
        repo = make("lines readme")
        (repo / "config").mkdir()
        (repo / "config" / "README.md").write_text("# config\n", encoding="utf-8")
        for bad in (["config/ok.py", "bad\nx.py"], ["config/ok.py", "bad\x00x.py"]):
            try:
                allow_new(repo, bad, "me")
                problems.append(f"allow_new took {bad!r}")
            except ValueError:
                pass
        if (repo / "config" / "README.md").read_text(encoding="utf-8") != "# config\n" or (repo / "config" / "allowed-new.txt").exists():
            problems.append(f"allow_new wrote before it refused a bad pattern: {(repo / 'config' / 'README.md').read_text(encoding='utf-8')!r}")

        # 24b: room is asked for before the first write, so no list is found full after one (attack round 15: the size
        # refusal was made at the write, inside append_lines; check() had written two lists and the settings by then, and
        # a second run stopped at the same place). The three amounts fit inside one another, and the reader's bound is exact.
        if not (0 < MAX_ADD + 1024 <= ROOM_CALL <= ROOM // 2 and ROOM < MAX_TEXT):
            problems.append(f"the room amounts do not fit: one call {MAX_ADD}, a function {ROOM_CALL}, an installer {ROOM}")

        def sized(path: Path, size: int) -> Path:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as handle:
                handle.truncate(size)
            return path

        def tree(folder: Path) -> dict:
            return {str(q.relative_to(folder)): q.stat().st_size for q in sorted(folder.rglob("*")) if q.is_file()}
        repo = make("room")
        at = sized(repo / "list.txt", MAX_TEXT)
        if len(addable(at)) != MAX_TEXT or not refusal(lambda: addable(sized(at, MAX_TEXT + 1))).startswith("REFUSED"):
            problems.append("addable does not read a list of exactly MAX_TEXT bytes, or reads a longer one cut short")
        if len(addable(sized(at, MAX_TEXT - ROOM), None, ROOM)) != MAX_TEXT - ROOM \
                or not refusal(lambda: addable(sized(at, MAX_TEXT - ROOM + 1), None, ROOM)).startswith("REFUSED"):
            problems.append("addable with room is not exact at MAX_TEXT - room")
        sized(repo / ".gitignore", MAX_TEXT - ROOM + 1)
        heard = refusal(lambda: ready(repo, "a.py", lines=(".gitignore",)))
        sized(repo / ".gitignore", MAX_TEXT - ROOM)
        if not heard.startswith("REFUSED") or "room" not in heard or refusal(lambda: ready(repo, "a.py", lines=(".gitignore",))):
            problems.append(f"ready() does not ask every list for an installer's room: {heard[:90]!r}")
        # the attackers' forms. A README ten bytes under the bound: the line in it is a courtesy, the install is whole.
        repo = make("room readme")
        sized(repo / "config" / "README.md", MAX_TEXT - 10)
        heard = refusal(lambda: check(repo, ["python t.py"], "kit"))
        if heard or (repo / "config" / "README.md").stat().st_size != MAX_TEXT - 10 or b"python t.py\n" not in (repo / CHECKS).read_bytes() \
                or CHECKS.encode() not in (repo / PROTECTED).read_bytes() or f"Edit({CHECKS})" not in json.dumps(sound(repo)):
            problems.append(f"a README with no room for its line stopped check(), or was written: {heard[:90]!r} {tree(repo)}")
        # A list with no room: refused before the first of the three is written, whichever of the two it is, at the byte.
        for name, full in ((PROTECTED, MAX_TEXT - 5), (CHECKS, MAX_TEXT - ROOM_CALL + 1), (PROTECTED, MAX_TEXT - ROOM_CALL + 1)):
            repo = make(f"room {name[-8:]} {full}")
            sized(repo / name, full)
            before = tree(repo)
            heard = refusal(lambda: check(repo, ["python t.py"], "kit"))
            if not heard.startswith("REFUSED") or tree(repo) != before:
                problems.append(f"check() with {name} of {full:,} bytes wrote before it refused: {heard[:90]!r} {tree(repo)}")
            sized(repo / name, MAX_TEXT - ROOM_CALL)            # one byte fewer than refused: taken, and whole
            if refusal(lambda: check(repo, ["python t.py"], "kit")) or not (repo / CHECKS).read_bytes().endswith(b"# added by kit\npython t.py\n") \
                    or not (repo / PROTECTED).read_bytes().endswith(CHECKS.encode() + b"\n"):
                problems.append(f"check() with {name} of exactly the room asked for was not whole: {tree(repo)}")
        # The greatest call a function takes, onto lists with exactly the room asked for: every write of it fits. One
        # byte more is refused before anything is written, and the bytes counted are the lines AS WRITTEN (the header
        # holds eleven bytes more than the name given: asked for with the name alone, the last write was the one refused).
        by = "k" * 40
        greatest = "c" * (MAX_ADD - 1 - len("# added by " + by) - 1 - 1)       # the blank line, the header and its line end, the line's own
        repo = make("room greatest")
        sized(repo / CHECKS, MAX_TEXT - ROOM_CALL)
        sized(repo / PROTECTED, MAX_TEXT - ROOM_CALL)
        if refusal(lambda: check(repo, [greatest], by)) or not (repo / CHECKS).read_bytes().endswith(greatest.encode() + b"\n") \
                or (repo / CHECKS).stat().st_size > MAX_TEXT:
            problems.append(f"the greatest call check() takes did not fit the room it asks for: {tree(repo)}")
        repo = make("room one more")
        before = tree(repo)
        try:
            check(repo, [greatest + "c"], by)
            problems.append("check() took a call of more than MAX_ADD bytes")
        except ValueError:
            pass
        try:
            allow_new(repo, ["config/" + greatest[7:] + "c"], by)
            problems.append("allow_new took a call of more than MAX_ADD bytes")
        except ValueError:
            pass
        if tree(repo) != before:
            problems.append(f"a call of more than MAX_ADD bytes was refused after something was written: {tree(repo)}")
        # allow_new: a second README with no room is skipped, the first has its line, the list has both patterns.
        repo = make("room two readmes")
        (repo / "a").mkdir()
        (repo / "a" / "README.md").write_text("# a\n", encoding="utf-8")
        sized(repo / "b" / "README.md", MAX_TEXT - 10)
        heard = refusal(lambda: allow_new(repo, ["a/one.py", "b/two.py"], "kit"))
        if heard or b"`one.py`" not in (repo / "a" / "README.md").read_bytes() or (repo / "b" / "README.md").stat().st_size != MAX_TEXT - 10 \
                or (repo / "config" / "allowed-new.txt").read_bytes() != b"# added by kit\na/one.py\nb/two.py\n":
            problems.append(f"allow_new with a second README that has no room: {heard[:90]!r} {tree(repo)}")
        sized(repo / "config" / "allowed-new.txt", MAX_TEXT - ROOM_CALL + 1)
        (repo / "a" / "README.md").write_bytes(b"# a\n")           # bytes: written as text, Windows put a carriage return in it and
                                                                   # the comparison below was wrong there (CI, the second time for this kind)
        heard = refusal(lambda: allow_new(repo, ["a/three.py"], "kit"))
        if not heard.startswith("REFUSED") or (repo / "a" / "README.md").read_bytes() != b"# a\n":
            problems.append(f"allow_new wrote a README line before it found its list without room: {heard[:90]!r}")

        # 24c (attack round 16): the blank line a block is led by is counted, so the sentence above the amounts holds
        # to the byte: an installer that asked ready() adds two calls of the greatest size to a list that had exactly
        # the room asked for, and the function that comes after them is not refused. (Two bytes over, it was.)
        repo = make("room two greatest")
        sized(repo / CHECKS, MAX_TEXT - ROOM)
        ready(repo, lines=(CHECKS,))
        for mark in "de":
            append_lines(repo / CHECKS, [mark * (MAX_ADD - 2)], repo=repo)
        heard = refusal(lambda: check(repo, ["python t.py"], "kit"))
        if (repo / CHECKS).stat().st_size < MAX_TEXT - ROOM_CALL or heard or not (repo / CHECKS).read_bytes().endswith(b"python t.py\n"):
            problems.append(f"two calls of the greatest size after ready(), then check(): {heard[:90]!r} {tree(repo)}")
        try:
            append_lines(repo / "one.txt", ["f" * (MAX_ADD - 1)])
            problems.append("a call that adds MAX_ADD + 1 bytes with its blank line was taken")
        except ValueError:
            pass
        # 24d (attack round 16): one file written through two names (a repo given once through a link, once by its
        # real path) is ONE entry of the record, so a refusal names it once.
        repo = make("room real")
        try:
            (root / "room link").symlink_to(repo, target_is_directory=True)
            forget()
            ignore(repo, ["a.txt"], "kit")
            ignore(root / "room link", ["b.txt"], "kit")
            if len(WRITTEN) != 1 or ends().count(".gitignore") != 1:
                problems.append(f"one file written through two names is in the record {len(WRITTEN)} times: {ends()[:120]}")
        except OSError:
            print("settings_merge: NOT RUN here: a repo given through a link (no links on this system)", file=sys.stderr)
        forget()
        # 24e (attack round 16): the README lines of one call cost one read and one write of each README, not one per
        # name: 4,000 names of one folder took 6.5 s. And the lines are the ones name_in_readme adds one by one.
        repo = make("room many names")
        (repo / "config").mkdir()
        (repo / "config" / "README.md").write_text("# config\n\n- `file000007.py`: mine\n", encoding="utf-8")
        many = [f"config/file{n:06}.py" for n in range(4_000)] + ["config/file000003.py", "config/sub/", "config/.hidden", "config/*", "config/000001.py"]
        began = time.process_time()
        allow_new(repo, many, "kit")
        took = time.process_time() - began
        held = (repo / "config" / "README.md").read_text(encoding="utf-8")
        if took > 2.0 or held.count("added by kit") != 4_000 or "`file000007.py`: added" in held or held.count("`file000003.py`") != 1 \
                or "- `sub/`: added by kit" not in held or "hidden" in held or "`000001.py`" in held:       # the last name is in a line this call added
            problems.append(f"allow_new with 4,004 patterns of one folder: {took:.2f} s, {held.count('added by kit')} README lines")
        one = make("room one name")
        (one / "config").mkdir()
        (one / "config" / "README.md").write_text("# config\n", encoding="utf-8")
        if not name_in_readme(one, "config/x.py", "kit") or name_in_readme(one, "config/x.py", "kit") or name_in_readme(one, "nowhere/x.py", "kit") \
                or (one / "config" / "README.md").read_text(encoding="utf-8").count("`x.py`") != 1:
            problems.append("name_in_readme no longer adds one name once, and says whether it did")

        # 44 (attack round 16): ONE hook is one FILE, or one script name in two of the house's own folders. A script of
        # that name in a folder of a person's own is another hook, alone in its group as much as beside others: it
        # was rewritten into the kit's line (the person's hook lost), or counted as the kit's hook already wired (the
        # kit's hook never added, and the install said it was done).
        kits_line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a.py"'
        echo44 = {"type": "command", "command": "echo hi"}

        def after(held: list, new: str) -> list:
            repo = make(f"identity {len(list(root.iterdir()))}")
            (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": held}]}}), encoding="utf-8")
            for _ in range(2):                           # a second install changes nothing more
                merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": new}]}]})
            return [(h["command"], h.get("timeout")) for g in sound(repo)["hooks"]["Stop"] for h in g["hooks"]]
        for theirs, tail in (("python tools/a.py", ""), ("python scripts/a.py --fast", " --fast"), ('python -B "$CLAUDE_PROJECT_DIR/scripts/a.py"', ""),
                             ('python "C:/Users/me/tools/a.py"', ""), ("python -B ./a.py", ""), ("python hooks/a.py", ""), ("python .claude/a.py", ""),
                             ("python my.claude/hooks/a.py", ""), ("python loadouts/a.py", ""), ("python -B loadout/../tools/a.py", ""),
                             ("python .claude/hooks/../../tools/a.py", "")):
            for beside in ([], [echo44]):
                got = after([{"type": "command", "command": theirs, "timeout": 7}, *beside], kits_line + tail)
                want = [(theirs, 7), *[("echo hi", None)] * len(beside), (kits_line + tail, limit("Stop", {}))]
                if got != want:
                    problems.append(f"a person's hook {theirs!r} ({'beside another' if beside else 'alone in its group'}) and the kit's a.py: {got}")
        in_place = 'python -B "$CLAUDE_PROJECT_DIR/loadout/kits/k/k.base/a.py"'
        for old44, stays in (("python -B a.py", False), ("python -B .claude/hooks/a.py", False), ('python -B "D:/work/proj/.claude/hooks/a.py"', False),
                             ('python -B "C:/GithubMaster/loadout/kits/k/k.base/a.py"', False), ("python C:\\GithubMaster\\loadout\\a.py", False), (in_place, True),
                             # a line a hand has touched: blanks at the ends or doubled, single quotes (attack round 17: each was doubled)
                             (" python -B .claude/hooks/a.py", False), ("python -B .claude/hooks/a.py ", False), ("python  -B   .claude/hooks/a.py", False),
                             ("python\t-B .claude/hooks/a.py", False), ("python -B '.claude/hooks/a.py'", False),
                             ("python -S -B '$CLAUDE_PROJECT_DIR/.claude/hooks/a.py'", False),
                             # quotes around a PART of the word, a line end or one ; at the end (attack round 18: each was doubled)
                             ('python -B "$CLAUDE_PROJECT_DIR"/.claude/hooks/a.py', False), ('python -B $CLAUDE_PROJECT_DIR/.claude/hooks/"a.py"', False),
                             ("python -B '$CLAUDE_PROJECT_DIR'/.claude/hooks/a.py", False), ('python -B "$CLAUDE_PROJECT_DIR"/".claude"/hooks/\'a.py\'', False),
                             (kits_line + "\n", False), (kits_line + "\r\n", False), ("\n" + kits_line, False), (kits_line + ";", False), (kits_line + " ; ", False),
                             ('"python" -B .claude/hooks/a.py', False),
                             # python's flags that take a value (attack round 19: each was doubled)
                             (f'python -X utf8 -B "{var}/.claude/hooks/a.py"', False), ("python -W ignore -B .claude/hooks/a.py", False),
                             ("python -Xutf8 -B .claude/hooks/a.py", False), ('python -B "${CLAUDE_PROJECT_DIR}"/.claude/hooks/a.py', False)):
            for beside in ([], [echo44]):
                got = after([{"type": "command", "command": old44, "timeout": 7}, *beside], kits_line)
                want = [(old44 if stays else kits_line, 7), *[("echo hi", None)] * len(beside)]
                if got != want:
                    problems.append(f"the house's own hook spelled {old44!r} ({'beside another' if beside else 'alone'}) and an install of a.py: {got}")
        for old44, tail in (("python -B .claude/hooks/a.py   --hook", " --hook"), ("  python -B  .claude/hooks/a.py --hook  ", " --hook")):
            got = after([{"type": "command", "command": old44, "timeout": 7}], kits_line + tail)
            if got != [(kits_line + tail, 7)]:
                problems.append(f"the house's own hook spelled {old44!r}, blanks before its argument, and an install: {got}")
        for theirs in (f'python -c "{var}/.claude/hooks/a.py"', "python -m .claude/hooks/a.py", 'python -B .claude/hooks/a.py "a;b"',        # round 19
                       "python -B .claude/hooks/a.py '$HOME'",
                       "python3 -B .claude/hooks/a.py", "py -3 .claude/hooks/a.py", "A=1 python -B .claude/hooks/a.py", 'python -B ".claude/hooks/a.py  "',
                       "python -B .claude/hooks/a.py --hook", kits_line + "\u00a0", kits_line + ";;", kits_line + "; echo done", kits_line + "\necho done",
                       'python -B ".claude/hooks/a.py" ""x'):
            got = after([{"type": "command", "command": theirs, "timeout": 7}], kits_line)       # another interpreter, a variable, another
            if got != [(theirs, 7), (kits_line, limit("Stop", {}))]:                               # argument: a person's change stays
                problems.append(f"a line a person changed ({theirs!r}) and an install of a.py: {got}")
        for one, two, want in (("python 'tools/a.py'", 'python "tools/a.py"', True), ("python -B tools/a.py", " python  tools/a.py ", True),
                               ("python 'tools/a.py'", "python tools/b.py", False), ("python 'a  b.py'", "python 'a b.py'", False),
                               ('python tools/a.py "a;b"', "python tools/a.py a;b", False), ("python tools/a.py '$HOME'", "python tools/a.py $HOME", False),      # round 19
                               ('python "${CLAUDE_PROJECT_DIR}/tools/a.py"', "python tools/a.py", True)):
            if same_file({"command": one}, {"command": two}) is not want:
                problems.append(f"same_file({one!r}, {two!r}) is not {want}")
        for line, want in ((" python  -S -B\tx.py  --stop ", "python x.py --stop"), ('python "a  b.py"   c', 'python "a  b.py" c'), ("python   -B", "python -B"),
                           ("echo  'a   b'  c", "echo 'a   b' c"), ("", ""), ("   ", ""), ('python "never closed   x', 'python "never closed x'),
                           (f'python "{var}"/h/\'a.py\' "--x"', f"python {var}/h/a.py --x"), ("python a.py\r\n", "python a.py"), ("\n python a.py ; \n", "python a.py"),
                           # round 19: quotes stay where the shell would read the text otherwise without them
                           ('python x.py "a;b"', 'python x.py "a;b"'), ('python x.py ">out" "*" "$X" \'$HOME\' "#" "{a,b}"', 'python x.py ">out" "*" "$X" \'$HOME\' "#" "{a,b}"'),
                           ('python "${CLAUDE_PROJECT_DIR}"/a.py', "python ${CLAUDE_PROJECT_DIR}/a.py"), (f'python "{var}X"/a.py', f'python "{var}X"/a.py'),
                           ("python -X utf8 -B -W ignore x.py", "python x.py"), ("python -Xutf8 -Wignore x.py", "python x.py"), ("python -m guard", "python -m guard"),
                           ("python -c x", "python -c x"), ("python -B -c x", "python -c x"), ("python -X -B x.py", "python -X -B x.py"),
                           ("python a.py;;", "python a.py;;"), ("python a.py \\;", "python a.py \\;"), (";", ""), ("python 'a'\"b\"c", "python abc"),
                           ("python \"a'b\" 'c\"d'", "python \"a'b\" 'c\"d'"), ("python a.py\u00a0", "python a.py\u00a0"), ("python a\nb", "python a\nb")):
            if tidy(line) != want:
                problems.append(f"tidy({line!r}) gave {tidy(line)!r}, wanted {want!r}")
        for line, name, want in (("python tools/guard.py", "guard.py", False), ("python '.claude/hooks/guard.py'", "guard.py", True), ("python my_guard.py", "guard.py", False), ("python -B guard.py", "guard.py", True),
                                 ('python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/guard.py" --stop', "guard.py", True), ("echo guard.py", "guard.py", True),
                                 ('python -B "$CLAUDE_PROJECT_DIR/loadout/guards/g/guard.py"', "guard.py", True), ("python .claude/hooks/guard.pyc", "guard.py", False),
                                 ("python a.py guard.py", "guard.py", True), ("python tools/a.py", "a.py", False), ("", "a.py", False),
                                 ("python .claude/hooks/guard.py;", "guard.py", True), ('python -B "$CLAUDE_PROJECT_DIR"/.claude/hooks/"guard.py"\n', "guard.py", True),
                                 ("python loadout/../tools/guard.py", "guard.py", False)):
            if runs({"command": line}, name) != want:
                problems.append(f"runs({line!r}, {name!r}) is not {want}")
        repo = make("identity unhook")
        mine44 = [{"type": "command", "command": c} for c in ("python tools/guard.py", "python my_guard.py", kits_line.replace("a.py", "guard.py"), "python -B guard.py")]
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": mine44[:3]}, {"hooks": mine44[3:]}]}}), encoding="utf-8")
        if unhook(repo, "guard.py", script=True) != 2 or hooklist(repo) != [["python tools/guard.py", "python my_guard.py"]]:
            problems.append(f"unhook(script=True) did not remove exactly the hooks that run the house's script: {hooklist(repo)}")

        # 46 (attack round 18): the size a settings file would have written out is counted, never built. written() is
        # on_disk() of the installer's own text below its bound, and past the bound it stops: no text 30 times the file.
        for value in ({}, [], {"a": [1, 2, {"b": "x\ny\u00e9", "c": []}], "d": 1.5, "e": None, "f": {}, "g": True}, [[[]]], "s", {"k": [{}] * 50}):
            for line_end in ("\n", "\r\n"):
                if written(value, 10 ** 9, line_end) != on_disk(json.dumps(value, indent=2) + "\n", line_end):
                    problems.append(f"written() of {str(value)[:40]} with a line end of {len(line_end)} is not on_disk() of the text an installer writes")
        heap: list = [[] for _ in range(100_000)]
        for _ in range(59):
            heap = [heap]
        import tracemalloc
        tracemalloc.start()
        counted = written({"x": heap}, 1_000_000)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        if not 1_000_000 < counted < 1_001_000 or peak > 2_000_000:       # the text itself would be 12.6 MB
            problems.append(f"written() past its bound counted {counted:,} bytes and held {peak:,} bytes: it builds what it measures")
        repo = make("counted not built")                 # and the reader of a settings file asks written(), not the text
        (repo / ".claude" / "settings.json").write_text(json.dumps({"x": heap}), encoding="utf-8")
        tracemalloc.start()
        sound(repo)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        if peak > 24_000_000:                            # 17 MB is measured (the parsed lists and the walk for depth); the text built is 32 MB
            problems.append(f"reading a settings file of 100,000 lists 60 deep held {peak:,} bytes: the text is built to be measured")

        # 28: what json.loads takes and json.dumps cannot write back is refused at read time, before any write, and never written
        bad_numbers = ['{"x": 1e999}', '{"x": Infinity}', '{"x": -Infinity}', '{"x": ' + "Na" + "N" + '}']
        for n, text in enumerate(bad_numbers):
            for label, act in (("merge", lambda r: merge(r, deny=["Read(.env)"])),
                               ("kit", lambda r: kit(LOADOUT / "kits", r, "hookkit.py", {"Stop": ""})),
                               ("mcp_server", lambda r: mcp_server(r, "s", {"command": "x"}))):
                repo = make(f"json {n} {label}")
                (repo / ".claude" / "settings.json").write_text(text, encoding="utf-8")
                (repo / ".mcp.json").write_text(text, encoding="utf-8")
                heard = refusal(lambda: act(repo))
                left = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
                if not heard.startswith("REFUSED") or left != [".claude/settings.json", ".mcp.json"] \
                        or (repo / ".claude" / "settings.json").read_text(encoding="utf-8") != text:
                    problems.append(f"{label} on settings holding {text!r} was not refused before a write: {heard[:70]!r}, files {left}")
        repo = make("json save")
        target = repo / ".claude" / "settings.json"
        for value in ({"x": float("inf")}, {"x": float("-inf")}, {"x": float("Na" + "N")}):
            heard = refusal(lambda: save(target, value))
            if not heard.startswith("REFUSED") or target.exists():
                problems.append(f"save() wrote {value} as text that is no JSON, or did not refuse it: {heard[:70]!r}")

        # 29: a layer read through a folder that is a link to the outside is refused, as settings are
        if links:
            outside = root / "outside"
            outside.mkdir()
            (outside / "x.json").write_text('{"secret": 1}', encoding="utf-8")
            repo = make("layer link")
            os.symlink(outside, repo / ".claude" / "layers", target_is_directory=True)
            if layer(repo, "x") is not None:
                problems.append("layer() read a file through a layers folder that is a link to the outside")

        # 30: the --limits entry point refuses a missing or flag-like repo in the usage words, with no traceback
        import subprocess
        here = str(Path(__file__).resolve())
        for args, good in ((["--limits"], False), (["--limits", str(root / "no" / "such")], False), (["--limits", str(make("cli"))], True)):
            try:
                done = subprocess.run([sys.executable, "-I", "-B", here, *args], cwd=tmp, capture_output=True,
                                      encoding="utf-8", errors="replace", timeout=60)
            except subprocess.TimeoutExpired:
                problems.append(f"settings_merge.py {args} did not return in 60 s")
                continue
            if "Traceback" in done.stderr or (good and (done.returncode != 0 or "time limit given to 0 hooks" not in done.stdout)) \
                    or (not good and (done.returncode == 0 or "REFUSED" not in done.stderr or "usage: python" not in done.stderr)):
                problems.append(f"settings_merge.py {args}: exit {done.returncode}, {done.stderr[-120:]!r}, {done.stdout[-60:]!r}")

        # 34 (a): a header the file already holds is not written again
        held = root / "header.txt"
        held.write_bytes(b"# added by me\nx\n")
        if append_lines(held, ["y"], "# added by me") != ["y"] or held.read_bytes() != b"# added by me\nx\n\ny\n":
            problems.append(f"a header the file already holds was written again: {held.read_bytes()!r}")

        # 34 (b): the settings reader goes through bounded(): a file over the bound is refused by it, and the read is its
        repo = make("bounded")
        (repo / ".claude" / "settings.json").write_text('{"x": "' + "a" * 4000 + '"}', encoding="utf-8")
        reads, real_bounded, kept_max = [], bounded, MAX_TEXT

        def counting(path: Path, most: int | None = None) -> bytes:
            reads.append(most)
            return real_bounded(path, most)
        globals()["bounded"], globals()["MAX_TEXT"] = counting, 60
        try:
            heard = refusal(lambda: sound(repo))
        finally:
            globals()["bounded"], globals()["MAX_TEXT"] = real_bounded, kept_max
        if reads != [None] or not heard.startswith("REFUSED") or "60" not in heard:
            problems.append(f"the settings reader did not read through bounded(): reads {reads}, {heard[:70]!r}")

        # 34 (c): a hook that already carries its own time limit keeps it
        repo = make("timeout kept")
        merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": "python -B own.py", "timeout": 42}]}]})
        if sound(repo)["hooks"]["Stop"][0]["hooks"][0].get("timeout") != 42:
            problems.append("a hook with its own timeout was given the installer's time limit instead")
    # attack round 11: a hook already wired is left field for field, a group that runs the same script is respelled where it
    # stands, a missing matcher is "", a refusal says what it wrote before it, unhook reads "" as no matcher, and the time
    # respelling takes stays linear. Each case fails with the code that was there before the fix (see the scratch copy).
    def group_of(command: str, matcher: str | None = None) -> dict:
        return {**({"matcher": matcher} if matcher is not None else {}), "hooks": [{"type": "command", "command": command}]}

    def settings_at(repo: Path) -> dict:
        return json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def write_settings(repo: Path, value) -> None:
        (repo / ".claude").mkdir(parents=True, exist_ok=True)
        (repo / ".claude" / "settings.json").write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp11:
        root11 = Path(tmp11)

        def late_repo(name: str) -> Path:                   # not make(): the folder it builds in is gone by now, and it made that
            (root11 / name / ".claude").mkdir(parents=True)          # folder anew and left it behind on every run
            return root11 / name
        forget()
        # 37a: the attacker's case: a person adds fields to a wired hook and its group; the same group merged again changes nothing
        repo = root11 / "wired"
        merge(repo, {"PreToolUse": [group_of("python -B x.py", "Bash")]})
        data = settings_at(repo)
        data["hooks"]["PreToolUse"][0]["description"] = "mine"
        data["hooks"]["PreToolUse"][0]["hooks"][0].update({"async": True, "statusMessage": "mine", "if": "Bash(git *)"})
        write_settings(repo, data)
        merge(repo, {"PreToolUse": [group_of("python -B x.py", "Bash")]})
        if settings_at(repo)["hooks"]["PreToolUse"] != data["hooks"]["PreToolUse"]:
            problems.append(f"a wired hook and its group were changed by the same merge again: {settings_at(repo)['hooks']['PreToolUse']}")

        # 37b: a respelling (other python flags) keeps every field a person set on the hook and on its group; only the command changes
        repo = root11 / "respell"
        write_settings(repo, {"hooks": {"Stop": [{"description": "mine", "hooks": [
            {"type": "command", "command": "python -B x.py", "timeout": 42, "async": True, "statusMessage": "mine"}]}]}})
        merge(repo, {"Stop": [group_of("python -S -B x.py")]})
        want = [{"description": "mine", "hooks": [{"type": "command", "command": "python -S -B x.py", "timeout": 42, "async": True, "statusMessage": "mine"}]}]
        if settings_at(repo)["hooks"]["Stop"] != want:
            problems.append(f"a respelled group lost a field a person set, or did not take the new spelling: {settings_at(repo)['hooks']['Stop']}")

        # 37c: a prompt hook with a command hook's command is a hook of its own: the command hook is added, the prompt hook is not replaced
        repo = root11 / "kind"
        write_settings(repo, {"hooks": {"Stop": [{"hooks": [{"type": "prompt", "prompt": "hi", "command": "python -B p.py"}]}]}})
        merge(repo, {"Stop": [group_of("python -B p.py")]})
        held = settings_at(repo)["hooks"]["Stop"]
        if [h.get("type", "command") for g in held for h in g["hooks"]] != ["prompt", "command"] or held[0]["hooks"][0].get("prompt") != "hi":
            problems.append(f"a prompt hook was replaced by a command hook of the same command: {held}")

        # 37d: a group with no matcher key and one with matcher "" are the same group: the respelling keeps the field it has
        repo = root11 / "matcher"
        write_settings(repo, {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python -B m.py", "async": True}]}]}})
        merge(repo, {"Stop": [{"matcher": "", "hooks": [{"type": "command", "command": "python -S -B m.py"}]}]})
        held = settings_at(repo)["hooks"]["Stop"]
        if len(held) != 1 or "matcher" in held[0] or held[0]["hooks"][0].get("async") is not True \
                or held[0]["hooks"][0]["command"] != "python -S -B m.py":
            problems.append(f"no matcher and matcher \"\" were taken as two groups, or a field was lost: {held}")

        # 38a: a first-call refusal says "Nothing was written." exactly, and nothing about a file
        forget()
        repo = root11 / "first"
        write_settings(repo, "{bad")
        heard = refusal(lambda: merge(repo, deny=["Read(.env)"]))
        if not heard.endswith("Nothing was written.") or "Already written" in heard:
            problems.append(f"a refusal on the first call did not end with the sentence: {heard[-70:]!r}")

        # 38b: a refusal after place() copied a file names that file, and does not say "Nothing was written."
        forget()
        repo = root11 / "placed"
        repo.mkdir()
        place(LOADOUT / "kits", repo, "hookkit.py")
        write_settings(repo, "{bad")
        heard = refusal(lambda: merge(repo, deny=["Read(.env)"]))
        if not heard.startswith("REFUSED") or ".claude/hooks/hookkit.py" not in heard or "Nothing was written." in heard \
                or "Already written before this refusal:" not in heard:
            problems.append(f"a refusal after place() did not name the copied file: {heard[-110:]!r}")

        # 38b2: kit() asks for both SOURCES before either copy: a loadout whose kits folder lacks hookkit.py leaves nothing
        forget()
        repo, piece, kept_loadout = root11 / "kitted", root11 / "kitpiece", LOADOUT
        repo.mkdir()
        piece.mkdir()
        (piece / "foo.py").write_text("x", encoding="utf-8")
        (root11 / "bare" / "kits").mkdir(parents=True)
        globals()["LOADOUT"] = root11 / "bare"
        try:
            heard = refusal(lambda: kit(piece, repo, "foo.py", {"UserPromptSubmit": ""}))
        finally:
            globals()["LOADOUT"] = kept_loadout
        if not heard.startswith("REFUSED") or "lacks hookkit.py" not in heard or not heard.endswith("Nothing was written.") or (repo / ".claude" / "hooks" / "foo.py").exists():
            problems.append(f"kit() copied its script before it knew hookkit.py was there: {heard[-110:]!r}")
        heard = refusal(lambda: kit(piece, repo, "bar.py", {"UserPromptSubmit": ""}))
        if not heard.startswith("REFUSED") or "lacks bar.py" not in heard or (repo / ".claude" / "hooks" / "hookkit.py").exists():
            problems.append(f"kit() did not refuse a script its piece lacks before any copy: {heard[-110:]!r}")

        # 38c: more than four written: the first four are named, then "and N more"
        forget()
        repo, piece = root11 / "many", root11 / "piece"
        repo.mkdir()
        piece.mkdir()
        names = [f"f{n}.py" for n in range(5)]
        for name in names:
            (piece / name).write_text("x", encoding="utf-8")
        place(piece, repo, *names)
        write_settings(repo, "{bad")
        heard = refusal(lambda: merge(repo, deny=["Read(.env)"]))
        if "and 3 more" not in heard or ".claude/hooks/f1.py" not in heard or "f4.py" in heard:
            problems.append(f"five files written before a refusal were not named as four and 'and 3 more': {heard[-150:]!r}")

        # 38d: a folder a refused merge made is written too, and is named (it is left behind as it was before this round)
        forget()
        repo = root11 / "made"
        repo.mkdir()
        kept_max = MAX_TEXT
        globals()["MAX_TEXT"] = 60
        try:
            heard = refusal(lambda: merge(repo, deny=["Read(.env)"]))
        finally:
            globals()["MAX_TEXT"] = kept_max
        if not heard.startswith("REFUSED") or "Already written before this refusal: .claude." not in heard:
            problems.append(f"a folder made before a refused save was not named: {heard[-110:]!r}")

        # 38e: the sentence for a list of lines is its own, and says nothing was written only while nothing was
        forget()
        repo = root11 / "list"
        repo.mkdir()
        (repo / ".gitignore").mkdir()
        heard = refusal(lambda: addable(repo / ".gitignore"))        # with no repo named: addable's own refusal
        if not heard.endswith("Nothing was added to it.") or "Nothing was written" in heard:
            problems.append(f"a refused list said the wrong sentence: {heard[-60:]!r}")
        forget()

        # 39: unhook with "" takes the groups with no matcher (a missing matcher is "") and not the others
        repo = root11 / "unhook blank"
        write_settings(repo, {"hooks": {"PostToolUse": [group_of("python -B x_y.py"), group_of("python -B x_y.py", "Bash")]}})
        gone = unhook(repo, "x_y.py", "")
        if gone != 1 or [g.get("matcher") for g in settings_at(repo)["hooks"]["PostToolUse"]] != ["Bash"]:
            problems.append(f'unhook(..., "") did not remove only the group with no matcher: removed {gone}')

        # 40: the respelling reads each command once: 400,000 characters of each worst shape take under 0.3 s, and not 8 times 100,000's time
        import time
        worst = {}
        for n in (100_000, 400_000):
            for text in ("a/", "/", "x.py/", '"a '):
                chunk = (text * (n // len(text) + 1))[:n]
                old, new = group_of("python -B " + chunk), group_of("python -S -B " + chunk)
                began = time.process_time()
                respells(old, new)
                worst[n] = max(worst.get(n, 0.0), time.process_time() - began)
        if worst[400_000] > 2 or (worst[400_000] > 0.3 and worst[400_000] > 8 * max(worst[100_000], 0.005)):     # 0.3 s alone failed at 0.301 s beside another job (round 19)
            problems.append(f"respells took {worst[400_000]:.3f} s on 400,000 characters, {worst[100_000]:.3f} s on 100,000")
        forget()
        # 41: the record of what was written is asked at every write, and shown() at every refusal: their cost is in step
        # with what they hold. Kept as lists, 4,000 writes in 2,000 repos took most of a minute; this selftest, which
        # makes hundreds of repos, took 79 s where it now takes 5 (and 160 s in a temp folder nine levels deep).
        began = time.process_time()
        for n in range(2_000):
            own_file(root11 / f"r{n}", root11 / f"r{n}" / "x.py")
        for n in range(4_000):
            wrote(root11 / f"r{n % 2_000}" / f"f{n}.py")
        names = [shown(root11 / f"r{n}" / "deep" / "x.py") for n in range(2_000)]
        took = time.process_time() - began
        own_file(root11, root11 / "r7" / "x.py")         # a repo that holds another, given later: the one given last names the path
        if took > 2.0 or len(WRITTEN) != 4_000 or set(names) != {"deep/x.py"} or shown(root11 / "r7" / "deep" / "x.py") != "r7/deep/x.py" \
                or shown(root11 / "r7") != "r7" or shown(root11) != "." or shown(Path(os.path.abspath(os.sep)) / "elsewhere") != (Path(os.path.abspath(os.sep)) / "elsewhere").as_posix():
            problems.append(f"the record of what was written: {took:.2f} s for 4,000 writes in 2,000 repos, {len(WRITTEN)} kept, names {sorted(set(names))[:3]}")
        forget()
        # round 12. place() takes a file's own name: one with a folder part or a root is refused with nothing written
        repo = late_repo("apart")
        (root11 / "abs.py").write_text("x = 1\n", encoding="utf-8")
        for piece, name in ((LOADOUT / "kits" / "find", "../hookkit.py"), (LOADOUT, "kits/hookkit.py"), (root11, str(root11.resolve() / "abs.py")), (LOADOUT / "kits", "..")):
            # each name IS a file of the piece (but for ".."), so only this rule refuses it: without it ../hookkit.py lands in .claude/
            if "own name" not in said(lambda: place(piece, repo, name)) or list(repo.rglob("*")) != [repo / ".claude"]:
                problems.append(f"place() took the name {name!r}, or wrote before it refused: {sorted(repo.rglob('*'))}")
        # ... and an installer that stops on an error nobody caught says what it had written (it said nothing of it)
        import subprocess
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import settings_merge as m; from pathlib import Path\n"
                "if sys.argv[3] == 'after': m.place(Path(sys.argv[1]) / 'kits', Path(sys.argv[2]), 'hookkit.py')\n"
                "raise RuntimeError('the disk is full')\n")
        for when in ("after", "before"):
            repo = late_repo("stopped " + when)
            done = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(LOADOUT), str(repo), when], capture_output=True, text=True, timeout=120)
            told = "Already written" in done.stderr and "hookkit.py" in done.stderr.split("Already written")[-1]
            if done.returncode != 1 or "RuntimeError: the disk is full" not in done.stderr or told != (when == "after"):
                problems.append(f"a stop on an error {when} the first write ended {done.returncode} and said {done.stderr[-200:]!r}")
        forget()
    if root.exists() or root11.exists():                 # a selftest leaves nothing: the next run of anything lists what it left
        problems.append(f"the selftest left a folder behind: {[str(q) for q in (root, root11) if q.exists()]}")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--limits" in sys.argv:                           # the repo is the argument after it, checked as every entry point checks (attack round 10)
        print(f"time limit given to {limits(repo_arg(sys.argv[sys.argv.index('--limits') + 1:], __doc__))} hooks")
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
