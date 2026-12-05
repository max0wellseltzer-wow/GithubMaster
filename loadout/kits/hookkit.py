"""The few lines every small hook needs, kept once: read the event, find the checkout and its git folder, answer.
Standard library only. A piece that uses it copies it beside its own script (`place(KITS, repo, "hookkit.py")`),
so an installed hook imports it as a neighbour, the way `python -S` allows.

    ev = event()                     the hook's JSON from stdin ({} when there is none or it is not JSON)
    run(reply)                       main for a hook: reply(ev) -> dict | None, printed as JSON; never raises.
                                     An error it swallows is logged to hookkit-errors.jsonl in the git folder
    root(ev) / home(top)             the checkout a hook judges (from the event's cwd) / its git folder, for state
    git(top, *args)                  git's stdout, "" on any failure
    load(top, name) / save(...)      a small JSON state file in the git folder: never tracked, one per worktree
    exclude(top, rel)                a state file kept in the checkout: listed once in the clone's .git/info/exclude
    context(event_name, text)        text added to what the session reads (SessionStart, UserPromptSubmit, ...)
    deny(text)                       a PreToolUse refusal, with the reason the session is shown
    block(text)                      Stop / PostToolUse: send the session back with the reason
    replace(response, text)          PostToolUse: the session reads text in place of a shell command's stdout
    prompt(ev) / command(ev)         the prompt of a UserPromptSubmit / the command of a Bash call
    transcript(ev) / tool_uses(rows) the session's transcript rows ([] when its file is missing) / its tool calls
    writes(name, ask) / lines(...)   the files one tool call writes (Edit, Write, MultiEdit, NotebookEdit, and shell
                                     commands: redirects, tee, cp/mv, sed -i, touch...) / the lines it writes
    sandbox()                        a throwaway git repo for a selftest, with one commit
    report(name, bad)                prints each problem and "<NAME> OK" or "<NAME> FAILED"; the exit code

    python hookkit.py --selftest
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KITS = Path(__file__).resolve().parent     # where an installer finds this file to copy it


MAX_NEST = 900      # levels of nesting read from an event or a state file (the native twin: hookkit.hpp MAX_NEST)


def nested(value, text="", most: int = MAX_NEST) -> bool:
    """True when `value`, parsed from `text`, is nested more than `most` levels deep. Text with no more than `most`
    opening brackets cannot be (counted at C speed: nearly every event ends here); otherwise the value is walked
    one level at a time, never by a function calling itself, and only what can hold something is carried to the
    next level (a pair made for every value held a state file of 16 MB of empty lists for 2.7 s of the 4.25 s its
    load took: attack round 14). The bound is written here because the interpreter's own differs
    by version: json.loads stops at about 1,000 levels on Python 3.11, far later on 3.13, and not at all on 3.14,
    where a selftest that leaned on RecursionError failed in CI (2026-12-04). One number, the same in both twins,
    so an event is read or not read the same way everywhere."""
    if text and text.count(b"[" if isinstance(text, bytes) else "[") + text.count(b"{" if isinstance(text, bytes) else "{") <= most:
        return False
    holds = (dict, list, tuple)         # every kind json writes with a bracket: a tuple is written as a list, and one that
    level = [value] if isinstance(value, holds) else []      # was not walked let save() write 901 levels load() threw away (round 15)
    for _ in range(most):               # what holds something, `most` levels down at most
        if not level:
            return False
        level = [inner for item in level if item for inner in (item.values() if isinstance(item, dict) else item) if isinstance(inner, holds)]
    return bool(level)


def event() -> dict:
    """The event on stdin as a dict; {} when there is no stdin, or it is not JSON, not an object, nested deeper than
    MAX_NEST, or not UTF-8. The BYTES are read and decoded as UTF-8, as the native twin does: the machine's own
    setting turned a prompt's accents into other letters on Windows and let stray bytes through where the locale is
    C. Read whole: the cost is linear (42 MB of prompt: 3.2 s here, 1.3 s natively), and there is no bound on
    purpose. A hook that stops reading leaves the rest in the pipe, and what the harness does with a hook that
    closed its stdin early is not written down anywhere this was checked (2026-12-04)."""
    try:
        source = getattr(sys.stdin, "buffer", sys.stdin)        # a selftest's StringIO has no bytes under it
        data = source.read() if source is not None else ""
        text = (data.decode("utf-8") if isinstance(data, bytes) else data) or "{}"
        got = json.loads(text)
    except (ValueError, OSError, RecursionError):
        return {}
    return got if isinstance(got, dict) and not nested(got, text) else {}


def run(reply) -> None:
    """A hook's main: whatever goes wrong, the session goes on as if the hook were not there."""
    ev = {}
    try:
        ev = event()
        answer = reply(ev)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception as err:
        swallowed(ev, err)
    sys.exit(0)


ERRORS, KEEP = "hookkit-errors.jsonl", 50


def half_installed(err: BaseException) -> None:
    """The end of a hook that could not load one of its own parts (half an install: a file gone from beside it):
    run() with that error. The event is read, the error is written where watch.swallowed finds it, nothing is printed
    and the hook ends 0, so the session goes on as if the hook were not there. It was a traceback at every prompt
    (attack round 11). Never returns."""
    def reply(ev):
        raise err
    run(reply)


def part(name: str, hook: bool):
    """One of a hook's own parts: the module `name`, kept beside the hook once it is installed, imported and returned.
    `hook` says this file runs as a hook now (not its selftest, not imported by another file). Then a part that does
    not load is half an install WHATEVER the reason, and ends through half_installed: the file gone, cut short by a
    full disk (a SyntaxError), bytes that are no text, code that raises as it loads or ends the process. Round 11
    caught only the missing file: a synapse.py cut short still ended every prompt in a traceback, and one that
    ended with code 2 as it loaded blocked the prompt (attack round 12). Not as a hook, the error is raised as it is.
    A part that loads but lacks a name the hook uses fails inside the hook's reply, which run() ends the same way;
    so a hook uses its parts inside functions only (_part_cases refuses `part.name` at a file's top level).
    Not covered: a part that never returns, or ends the process past Python (os._exit). That is another program,
    not a damaged file."""
    try:
        import importlib
        return importlib.import_module(name)
    except KeyboardInterrupt:
        raise
    except BaseException as err:                          # SystemExit too: a part must not end the hook with its own code
        if not hook:
            raise
        half_installed(ImportError(f"{name}.py, a part of this hook, did not load: {type(err).__name__}: {err}"))


def swallowed(ev: dict, err: BaseException) -> None:
    """The error run() swallowed, one JSON line in the git folder (the newest KEEP kept), so a hook that fails in
    silence can still be found: watch.swallowed reads it. Never raises."""
    try:
        import time
        import traceback
        where = traceback.extract_tb(err.__traceback__)[-1:] or [None]
        line = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "hook": Path(sys.argv[0]).name,
                "event": str(ev.get("hook_event_name") or "")[:100], "error": f"{type(err).__name__}: {err}"[:300],
                "line": f"{Path(where[0].filename).name}:{where[0].lineno}" if where[0] else ""}
        path = own_home(root(ev)) / ERRORS
        old = (state_bytes(path) or b"").decode("utf-8", "replace").splitlines()[-(KEEP - 1):]
        put(path, "\n".join(old + [json.dumps(line)]) + "\n")
    except Exception:
        pass


def git(top, *args: str, given: dict | None = None) -> str:
    """git run in `top`. Every GIT_* variable is dropped: git exports its index, folder, author and date to its own
    hooks, so from pre-commit a selftest's sandbox would reach the real repo. The folder alone decides. `given`
    adds variables on purpose (a selftest's dated commit: {"GIT_AUTHOR_DATE": ...}). "" on any failure, and a word
    or a folder the system cannot be handed is one: Python raises ValueError for a zero byte in either, which was
    not caught, so "any failure" had been proven for the failures tried (attack round 18)."""
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **(given if isinstance(given, dict) else {})}
    try:
        return subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60, env=env).stdout
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        return ""


def git_path(top, *args: str) -> str:
    """The one path git answers `args` with in `top` (`rev-parse --show-toplevel`), "" where it gives none. Read as
    the BYTES git wrote (named): git() reads text, and Python's text reading turns every carriage return into a line
    feed, in the middle of a name too."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        return named(subprocess.run(["git", *args], cwd=str(top), capture_output=True, timeout=60, env=env).stdout)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):      # a zero byte in the folder or a word: git()
        return ""


def gh(args: list) -> str:
    """The GitHub CLI's stdout, "" without gh or on any failure (15 s at most). A selftest replaces the module's
    own `gh` name, not this function."""
    exe = shutil.which("gh")
    if not exe:
        return ""
    try:
        done = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=15)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):      # a zero byte in a word too: git()
        return ""
    return done.stdout if done.returncode == 0 else ""


def named(answer: bytes) -> str:
    """The path git printed, from the BYTES it wrote: its answer without the ONE line feed git puts after it, and
    nothing else taken off. A folder's name may end in a space, and may begin with one: with every space stripped, a
    checkout in `proj ` was read as its neighbour `proj`, and a hook's state was written into the neighbour's git
    folder (attack round 15). A name may hold a carriage return too, at its end or inside: read as text, where Python
    makes a line feed of each, `proj<CR>` was read as its neighbour `proj` and `a<CR>b` as `a<LF>b` (attack round 16).
    On Windows alone a carriage return before the line feed goes with it: no file name there holds one, and a pipe
    may. The bytes are read the way a file's name is (os.fsdecode), so a name that is no UTF-8 stays the name it is
    where the system can hold one."""
    if answer.endswith(b"\n"):
        answer = answer[:-1]
        if os.name == "nt" and answer.endswith(b"\r"):
            answer = answer[:-1]
    try:
        return os.fsdecode(answer)
    except UnicodeDecodeError:                         # Windows reads a name strictly; git never prints such a one there
        return answer.decode("utf-8", "replace")


def _folder(text) -> str:
    """`text` where it can be a folder's name, else "": text of 1 to MAX_PATH characters with no zero byte."""
    return text if isinstance(text, str) and 0 < len(text) <= MAX_PATH and "\0" not in text else ""


def root(ev: dict) -> Path:
    """The checkout the session works in: a worktree's own folder, not the main checkout's. An event's cwd that
    is no folder's name is no cwd, and the project's folder is used, as for an event with none: no text, text with
    a zero byte (no system takes one), or text longer than MAX_PATH. The last was resolved like any other: Python
    walks a path part by part and joins as it goes, the square of its length, and a cwd of 1 MB held every hook
    that asks for its checkout for 57 s (attack round 18; 4,096 characters take 2 ms). The project's folder is
    read by the same rule (it is input too: round 19), an event that is no dict is an event with no cwd, and where
    the folder cannot be resolved at all (the process's own folder was deleted) it comes back as it was written."""
    start = Path(_folder(ev.get("cwd") if isinstance(ev, dict) else None) or _folder(os.environ.get("CLAUDE_PROJECT_DIR")) or ".")
    try:
        start = start.resolve()
    except (OSError, RuntimeError):                     # the process's own folder is gone, or a loop of links
        return start
    top = git_path(start, "rev-parse", "--show-toplevel")
    return Path(top) if top else start


def home(top) -> Path:
    """The checkout's git folder (a worktree has its own), or .claude/ where there is no git."""
    found = git_path(top, "rev-parse", "--absolute-git-dir")
    return Path(found) if found else Path(top) / ".claude"


def repository(top) -> str:
    """The git folder a checkout shares with its worktrees (git's common folder), by its real path; "" where git
    names none."""
    found = git_path(top, "rev-parse", "--git-common-dir")
    return os.path.realpath(os.path.join(top, found)) if found else ""


def served(top) -> bool:
    """Whether the checkout `top` (where the session is now) belongs to the project this hook is wired in. Claude Code
    gives every hook that project as $CLAUDE_PROJECT_DIR; the event's cwd follows the session, and after a `cd` it
    can be any folder on the disk. A hook that reads a table of the cwd's repository, runs what it lists, or keeps
    state in its git folder acts there for an owner who never put a hook in it, and Claude Code itself loads no
    hooks from it (attack round 16 for route.reflex, which RAN a script the other repo's table listed; round 17 for
    route.focus, which named that repo's files and wrote its ledger there: one question, so one function, here).
    True for the project's own checkout and for a worktree of the same repository (one common git folder: the same
    owner's files at another commit). With no $CLAUDE_PROJECT_DIR (a test, a harness that sets none) the event is
    all there is. The usual prompt (the session is in the project's folder) asks git nothing. Python hooks only:
    the native hooks of the house have no such rule, and the lace's native program acts only where the event's
    folder is the one it was built for."""
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project:
        return True
    if not _folder(project):                            # no folder's name (root): a project that is no place serves none
        return False
    if os.path.realpath(project) == os.path.realpath(top):
        return True
    mine = root({"cwd": project})
    if os.path.realpath(mine) == os.path.realpath(top):
        return True
    shared = repository(mine)
    return bool(shared) and shared == repository(top)


def own_home(top) -> Path:
    """home(top) as a place state may be kept in; OSError where it is a LINK, or where its folder is missing: a hook
    makes `.claude` in a checkout that exists and nowhere else (attack round 10: an event whose cwd did not exist made
    the folders above it). Git names its own folder with every link resolved, so where .git itself is a link, the
    folder it points to is the checkout's git folder and state goes there. The fallback is not git's: an unpacked
    archive can carry `.claude` as a link to a folder outside, and a state file or the error file was then written
    out there (attack round 7; state_bytes and put guard a file's own name, not the folder it is in)."""
    where = home(top)
    if where.is_symlink():
        raise OSError(f"{where} is a link: state is kept only in a folder of the checkout's own")
    if not where.parent.is_dir():
        raise OSError(f"{where.parent} is not a folder: no state is made outside a checkout that exists")
    return where


def exclude(top, rel: str) -> None:
    """List rel (a path in the checkout, a folder ending in /) once in the clone's own .git/info/exclude, unless
    git already ignores it. For state a hook keeps in the checkout: no .gitignore line (a change to commit) and no
    installer needed, so it works run from a plugin, where no installer runs. Nothing where there is no git.
    The list is a file lines are added to, so it is handled as one (settings_merge.append_lines is the same rule for
    an installer): read as BYTES and kept byte for byte, whatever its encoding (it was read as UTF-8 text, and a
    list holding `# caf\xe9` in another encoding raised an error run() swallowed on every event; attack round 8);
    written whole under a new name and moved into place, never where it lies (a second name, a hard link, of a file
    elsewhere is left as it was); and nothing is added where the name holds a link, a folder, a pipe or more than
    MAX_STATE bytes. The name is looked at before git is asked, since git reads the list and a pipe there held it for
    60 s (attack round 10). Never raises."""
    import stat
    try:
        where = git_path(top, "rev-parse", "--git-path", "info/exclude")
        if not where:
            return
        path = Path(where) if Path(where).is_absolute() else Path(top) / where
        if os.path.lexists(path) and not stat.S_ISREG(os.lstat(path).st_mode):
            return                                       # a link, a folder or a pipe: left alone, and git is not asked
        if git(top, "check-ignore", rel).strip():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        old = state_bytes(path) if os.path.lexists(path) else b""
        if old is None:
            return
        mode = os.stat(path).st_mode & 0o777 if os.path.lexists(path) else None
        put(path, old + (b"\n" if old and not old.endswith(b"\n") else b"") + rel.encode("utf-8") + b"\n")
        if mode is not None:
            os.chmod(path, mode)                         # the list keeps the mode it had: put() makes a file only its owner reads
    except (OSError, ValueError):
        pass


MAX_STATE = 16 * 1024 * 1024       # bytes of one state file that are ever read


def state_bytes(path, most: int = MAX_STATE):
    """A state file's bytes, or None: missing, unreadable, over `most` bytes, or not a plain file of its own.
    home() is the git folder, and .claude/ where git names none (an unpacked archive, a checkout git calls
    "dubious"); a clone or an archive can carry anything at a name in .claude/. So the file is opened without
    following a link and without waiting (a pipe at the name would hold the hook, and so the session, for ever),
    it must be a regular file once open, and at most `most` bytes of it are read (a link to /dev/zero filled 8.9 GB
    in six seconds before this: an attacker's finding, 2026-12-04)."""
    import stat
    try:
        if not hasattr(os, "O_NOFOLLOW") and os.path.islink(path):
            return None
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                return None
            raw = handle.read(most + 1)
    except (OSError, ValueError, TypeError):             # a name that holds a NUL, or is no text: no file either
        return None
    return raw if len(raw) <= most else None


def put(path, text) -> None:
    """Write a state file whole: to a new file beside it, then moved into place. Never through a link someone left
    at the name, never into a pipe, and a reader sees the old file or the new one, not half of either. `text` is
    text (written as UTF-8) or bytes (written as they are). Whatever stops it (a full disk, a folder at the name,
    text that cannot be written as UTF-8), the unfinished file does not stay behind."""
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, new = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        os.replace(new, path)
    except BaseException:
        try:
            os.unlink(new)
        except OSError:
            pass
        raise


def _no_json(word: str):
    raise ValueError(f"{word} is no JSON")


def _finite(text: str) -> float:
    value = float(text)
    if value in (float("inf"), float("-inf")):
        raise ValueError(f"{text[:20]} is beyond what JSON can hold")
    return value


def load(top, name: str, default=None):
    """The state file `name` of the checkout, or `default` ({} when none is given): missing, unreadable, not JSON
    (the words json.loads takes beyond JSON, and a number such as 1e999, are not JSON: save() refuses them, so a
    store that held one was loaded, could never be saved again, and its hook stayed silent: attack round 13),
    nested too deep, kept behind a link (own_home), or JSON of another KIND than the default. A store that held []
    or 5 where its hook keeps an object came back as that, the hook's .get() raised on every event, and so it never
    reached the save that would have mended the store (attack round 7).
    Its time is in step with the file's size AND with how many things the file holds: at the MAX_STATE bound a file
    of numbers or text loads in about a second, one of a million and a half small lists in 2 to 4 s, and lists
    nested 800 deep in 7 s (measured in attack rounds 15 and 17; json's own parse is most of it). No hook of the
    house keeps more than a few kilobytes. A bound on the number of things would hold it; it would bind every
    hook's state, so it is the owner's to set and is not made here."""
    default = {} if default is None else default
    try:
        raw = state_bytes(own_home(top) / name)
        text = raw.decode("utf-8") if raw is not None else ""
        value = json.loads(text, parse_constant=_no_json, parse_float=_finite) if raw is not None else default
    except (OSError, ValueError, RecursionError, TypeError):       # TypeError: a name that is no text
        return default
    return default if raw is not None and (nested(value, text) or type(value) is not type(default)) else value


def text_keys(value) -> bool:
    """Whether every key of every dict in `value` is text. JSON has no other key: json.dumps writes 1, True and None
    as "1", "true" and "null", so the reader gives back another key, and {1: "a", "1": "b"} comes back as one."""
    todo = [value]
    while todo:
        item = todo.pop()
        if isinstance(item, dict):
            if not all(isinstance(key, str) for key in item):
                return False
            todo += item.values()
        elif isinstance(item, (list, tuple)):
            todo += item
    return True


def save(top, name: str, value) -> None:
    """Write the state file `name`. ValueError, before anything is written, for a value load() would not give back:
    one that is no JSON (NaN, Infinity: json.dumps writes those as words no strict reader takes, attack round 12; a
    set, bytes, a key that is a tuple), one over MAX_STATE or nested too deep (round 13), and one with a dict key
    that is no text (1 comes back as "1", and two keys can come back as one: round 14). ONE thing comes back as
    another kind and is taken: a tuple is written as the list it is read back as, with the same values in it. And
    load() gives a value back only as the kind of the default it is asked with (its own rule): None, or a list
    asked for with a dict, comes back as that default.
    `name` is a constant of the hook that calls this, a file's own name or a path below the state folder: it is
    joined as it is, so a hook never builds it from an event's text."""
    try:
        text = json.dumps(value, indent=1, allow_nan=False)
    except TypeError as err:
        raise ValueError(f"the state {name} is no JSON: {err}") from None
    except RecursionError:              # the writer's own limit, met before any bound of ours could be asked
        raise ValueError(f"the state {name} is nested too deep: load() would not read it back") from None
    # What load() would throw away is not written: the hook's whole state would reset in silence (attack round 13). The
    # question is asked of the text AS LOAD READS IT, not of the value given: the value can hold what the text does
    # not (a tuple is a list in the text, and a walk of the value that skipped tuples passed 901 levels: round 15).
    try:
        back = None if len(text.encode("utf-8")) > MAX_STATE else json.loads(text)
    except RecursionError:
        back = None
    if back is None and text != "null" or nested(back, text):
        raise ValueError(f"the state {name} would be {len(text):,} characters or nested too deep: load() would not read it back")
    try:
        same = back == value
    except RecursionError:              # an old interpreter counts a comparison's depth against the caller's own stack
        raise ValueError(f"the state {name} is nested too deep to be read back here") from None
    if not same and not text_keys(value):                                # the walk only where the two differ
        raise ValueError(f"the state {name} has a key that is no text: load() would give back another key")
    put(own_home(top) / name, text)


# A path as TEXT that every system reads as the same file below a folder: `.` alone, or names joined by single `/`,
# each made of letters, digits and . _ @ + , = - and not ending in a dot (Windows drops a final dot: `billing.py.` is
# billing.py there). So no `..`, no leading `/`, no backslash, drive or colon, no `~`, no space.
PLAIN_PATH = re.compile(r"\.|{0}(?:/{0})*".format(r"[A-Za-z0-9._@+,=-]*[A-Za-z0-9_@+,=-]"))
# What Windows reads as a device, whatever follows the first dot: `nul`, `con.txt`, `a/lpt1.py` are no files there.
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?", re.I)


def plainly_written(name) -> bool:
    """Whether `name` is a path no system reads two ways (PLAIN_PATH matched whole, no part a DEVICE word). ONE rule for
    every piece that hands a name from a file to a command or to the model: route.reflex wrote it, route.focus had a
    looser one of its own that took `billing.py.` and `con.txt` (attack round 10), and nerve.rs plain_path is its
    port (the name differs here because no two files may define one name). It says nothing about where the name leads: a plain name can still be a link out, which the caller resolves."""
    return isinstance(name, str) and bool(PLAIN_PATH.fullmatch(name)) and not any(DEVICE.fullmatch(part) for part in name.split("/"))


def context(name: str, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}}


def deny(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": text}}


def block(text: str) -> dict:
    return {"decision": "block", "reason": text}


def replace(response: dict, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**response, "stdout": text}}}


# Text the harness delivers as a prompt that no person typed: a background task's notice, a GitHub wake, a helper
# agent's report, a system reminder. Until 2026-12-03 every prompt hook read them as the owner's words: memory filed
# commit messages as "said earlier by the owner", and a task notice was answered as "instructions asked".
MACHINE_TAGS = ("task-notification", "wake", "agent-message", "system-reminder", "webhook-payload")
MACHINE_HEADS = ("[SYSTEM NOTIFICATION", "[Subagent hand-back]")
SPACE = " \t\r\n\f\v"          # the native port's set: str.lstrip() alone would also take U+00A0 and others


def _ends_name(char: str) -> bool:
    """'>' or a space after a tag's name: a person's '<wakeup' or '<wake?' opens no block."""
    return char == ">" or (char != "" and char in SPACE)


def _cut(text: str, tag: str) -> str:
    """text without its <tag ...>...</tag> blocks: the first block is cut, again and again, until none is left, so a
    block that a cut joins together goes too. One pass: the text is read once from left to right, what is kept is
    collected in `kept`, and after a cut only the kept text's last len("<tag") characters are searched again (an
    opening tag a cut joined together must cross the cut). The cost stays in step with the text. It was the square
    of it (the search began at the start again after every cut): a pasted prompt of 250,000 bytes held every
    UserPromptSubmit hook for 47 s (attack round 5 of the neural lace, 2026-12-04)."""
    opening, closing, kept, size, at = "<" + tag, "</" + tag + ">", io.StringIO(), 0, 0
    while True:
        kept.seek(max(0, size - len(opening)))
        seam = kept.read()
        head = seam + text[at:at + len(opening) + 1]
        start = next((p for p in range(len(seam)) if head.startswith(opening, p)
                      and _ends_name(head[p + len(opening):p + len(opening) + 1])), -1)
        if start >= 0:                                   # an opening tag the last cut joined together
            end = text.find(closing, at)
            if end < 0:
                break
            size -= len(seam) - start
            kept.seek(size)
            kept.truncate()
        else:
            start = text.find(opening, at)
            while start >= 0 and not _ends_name(text[start + len(opening):start + len(opening) + 1]):
                start = text.find(opening, start + 1)
            end = text.find(closing, start + 1) if start >= 0 else -1
            if end < 0:                                  # no block, or an opening tag that is never closed
                break
            kept.seek(size)
            size += kept.write(text[at:start])
        at = end + len(closing)
    return kept.getvalue() + text[at:]


def from_person(text: str) -> str:
    """The part of a prompt a person wrote: nothing when the prompt is machine-delivered, else the prompt without
    its machine-delivered blocks. Plain string search, so the native port (hookkit.hpp) is the same few lines."""
    if text.lstrip(SPACE).startswith(MACHINE_HEADS):     # only saves the cutting: the last line gives the same answer,
        return ""                                        # since no cut can take a head away (a head holds no "<")
    for tag in MACHINE_TAGS:
        text = _cut(text, tag)
    # What is left is a person's words only when nothing machine is left in it. Each tag is cut once, in turn, so a
    # cut of a later tag can join an earlier tag's block together ("<wa" + a reminder block + "ke>...</wake>"), and a
    # machine head can stand behind a block that was cut. Hooks that only called this took both for the person's
    # words (attack round 7). Such text cannot be shown to be a person's: none of it is.
    return "" if text.lstrip(SPACE).startswith(MACHINE_HEADS) or machine_left(text) else text


def machine_left(text: str) -> bool:
    """True when text still holds a machine tag, opening or closing, in any letter case: a block that quotes its own
    closing tag, two blocks that overlap, a tag never closed. Such text cannot be shown to be a person's words, so
    from_person gives none of it. As in _cut, the name ends at '>', a space or the end of the text: a person's
    '<wakeup>' is no machine tag."""
    # ASCII letters only, as the native twin lowers them: str.lower() also turns the Kelvin sign (U+212A) into "k", and
    # "<tas\u212a-notification>" is no tag any harness writes (attack round 6). Bytes keep every other character as it is.
    low = text.encode("utf-8", "surrogatepass").lower().decode("utf-8", "surrogatepass")
    for tag in MACHINE_TAGS:
        for mark in ("<" + tag, "</" + tag):
            at = low.find(mark)
            while at >= 0:
                if at + len(mark) == len(low) or _ends_name(low[at + len(mark)]):
                    return True
                at = low.find(mark, at + 1)
    return False


def prompt(ev: dict) -> str:
    """The part of the event's prompt a person wrote. A prompt that is not text (a list, a number: nothing a harness
    sends) is no prompt: "" here and in the native twin, which used to answer each of those its own way (round 7)."""
    said = ev.get("prompt")
    return from_person(said) if isinstance(said, str) else ""


def command(ev: dict) -> str:
    ask = ev.get("tool_input") or {}
    return str(ask.get("command") or "") if isinstance(ask, dict) else ""


# --- What a session did, read from its transcript -------------------------------------------------------------
# Sessions write files with the shell as well as with the editing tools (a live run, 2026-11-30, wrote all its code
# with `cat >> file <<EOF`), so a hook that counts only Edit/Write misses real edits. The shell part is the layout
# guard's parser (loadout/guards/layout/guard.py, shell_targets) cut down to "which files does this command write".

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
SHELL_TOOLS = ("Bash", "PowerShell")
_HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(?:\\|['\"])?(\w+)['\"]?")     # never a here-string (<<<) (attack round 10); <<\EOF too (round 19)
_ANSI = re.compile(r"\$'((?:[^'\\]|\\.)*)'", re.S)                  # $'..': a quoted string with C's escapes
_ANSI_ESCAPE = re.compile(r"\\(x[0-9A-Fa-f]{1,2}|u[0-9A-Fa-f]{1,4}|[0-7]{1,3}|.)", re.S)
_ANSI_NAMED = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "f": "\f", "v": "\v"}
_WORD_BREAK = " \t\r\n;&|()<>"                    # what may come before a # that starts a comment
# where a scan of a heredoc stops, by the innermost open construct (see heredocs)
_HEREDOC_STOPS = {"": re.compile(r"[\\'\"`$()<#\n]"), "(": re.compile(r"[\\'\"`$()<#\n]"), "`": re.compile(r"[\\'\"`$()<#\n]"),
                  '"': re.compile(r"[\\\"`$]"), "((": re.compile(r"[()'\"`\\]"), "a(": re.compile(r"[()'\"`\\]"),
                  "{": re.compile(r"[{}()'\"`\\]")}
_PLAIN_RUN = re.compile(r"[^ \t\r\n'\"\\]+")          # characters that go into a word as they are
_BLANKS = re.compile(r"[ \t\r\n]+")                   # what separates words, as shlex takes it
_IN_DOUBLE = re.compile(r"[\"\\]")                    # where a double-quoted run stops (attack round 10)
# A piece of a word (a quoted string, an escaped character, a run of plain characters) and, right after it, a redirect
# sign: the sign is an operator there too (`echo hi>out.txt` writes out.txt). Quoted text is taken whole, so a sign
# inside quotes is never met (attack round 11). Before that: a # where a word can start, and the rest of its line, is
# a comment (`cp a b  # keep it` copied to "it").
# A < is set apart from the word before it as well (`>out</dev/null` named "out</dev/null", round 19), and a
# $'..' is taken whole like the other quoted strings.
_GLUED = re.compile(r"""(?:(?<=\s)|^)#[^\n]*|(\$'(?:[^'\\]|\\.)*'|'[^']*'|"(?:[^"\\]|\\.)*"|\\.|[^\s<>&'"\\$]+|\$)(&?>|<+)?""", re.S)
_REDIRECT = re.compile(r"[\d&]?>>?(&?)(.*)", re.S)     # > f, >> f, >f, 1>f, &>f, >&f: the sign and what is written after it
_TAKES_IN = re.compile(r"\d?(<{1,3})(.*)", re.S)        # < f, <f, << WORD, <<< text: read, not written, and never an argument
_NO_FILE = re.compile(r"\d+-?|-")                       # after >& : another output (2>&1) or a close, not a file
_NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}
_TAKES_LAST = {"cp", "mv", "install", "ln", "rsync"}
_ALL_PLAIN = {"touch": "drt", "tee": "", "truncate": "sr"}       # every plain argument is written; the options that take a value
_LONG_VALUED = {"touch": ("--date", "--reference", "--time"), "truncate": ("--size", "--reference")}    # and their long options that do
# A sign that is no redirect: inside (( )), $(( )) and [[ ]] a > and a < compare (see _unsigned). Group 1 opens
# arithmetic, group 2 a [[ where a command can start.
_SIGNLESS = re.compile(r"""(?:(?<=[\s;&|()<>])|^)#[^\n]*|\$'(?:[^'\\]|\\.)*'|'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(\$?\(\()|((?:(?<=[\s;&|(){}!])|^)\[\[(?=\s))""", re.S)
_ARITHMETIC = re.compile(r"""'[^']*'|"(?:[^"\\]|\\.)*"|\\.|([()])""", re.S)
_TEST_END = re.compile(r"""'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(?<=\s)(\]\])(?=[\s;&|)]|$)""", re.S)
MAX_UNSURE = 64                                         # openings of (( that turn out to be no arithmetic, read in one line
_DIRECTIVE = re.compile(r"%(?:%|[-+ #0]*\d*(?:\.\d+)?[sbdiqcuxXoeEfgG])")      # what printf puts an argument in place of
# Where one command ends, read as the shell reads it: a comment, a quoted string ($'...' too) and an escaped
# character are taken whole, so a separator inside one is text; group 1 is a separator that stands outside them.
# A lone & ends a command too: `serve & touch x` (attack round 11).
_CUT = re.compile(r"""(?:(?<=[\s;&|()<>])|^)#[^\n]*|\$'(?:[^'\\]|\\.)*'|'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(\|\||&&|[;|\n()`]|(?<![>&])&(?![>&]))""", re.S)
_ASSIGNS = re.compile(r"[A-Za-z_]\w*\+?=.*", re.S)     # NAME=value in front of a command
# A wrapper runs the command written after it. The letters are its one-letter options that take a value.
_WRAPS = {"sudo": "ugpCDhRTUrt", "doas": "uC", "env": "uCS", "time": "fo", "nohup": "", "command": "", "builtin": "", "exec": "a",
          "nice": "n", "ionice": "cnpP", "stdbuf": "ioe", "timeout": "ks", "setsid": "", "xargs": "nIPLsdEa"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
# Words of the shell's own grammar that stand before a command: the command is the words after them
_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "coproc"}
_GT, _LT = "\ue000", "\ue001"                           # a > and a < that are text (quoted, escaped), while a line's signs are read
MAX_PATH = 4096                                         # a folder's name written longer than this is no place on any system (root)
MAX_SHELL_DEPTH = 3                                     # how deep `sh -c "sh -c ..."` is read
FED, FOUND, FETCHED = "(xargs)", "(find)", "(download)"   # a write whose names are made while the command runs
_PY_WRITES = re.compile(r"\.write_(?:text|bytes)\(|\bshutil\.(?:copy\w*|move)\(|\bos\.(?:rename|replace)\(|\.touch\(")
_PY_MODE = r"""(?:mode\s*=\s*)?['"][wax]"""
# What matters to "does an open( get a writing mode": a string (group 1, skipped), a .open( with the mode first
# (group 2), an open( (group 3), a mode after a comma (group 4), and the brackets that say whose argument it is.
_PY_TOKENS = [re.compile(strings + r"(\.open\(\s*" + _PY_MODE + r")|(\bopen\()|(,\s*" + _PY_MODE + r")|[()]")
              for strings in (r"""('(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|\\.)|""", "(\0\0)|")]      # \\. : an escaped quote opens no string


def py_writes(code: str) -> bool:
    """True when a Python one-liner writes a file: `.write_text(` or `.write_bytes(`, `shutil.copy*(` or
    `shutil.move(`, `os.rename(` or `os.replace(`, `.touch(`, or an `open(` whose own arguments give a mode that
    starts w, a or x, by place or as mode= (`open(f, 'w')`, `open(os.path.join(a, b), 'w')`, `Path(f).open('w')`,
    `p.open(mode='a')`). The list is whole: a program it runs (os.system, subprocess) and a library's own writers
    (sqlite3, a DataFrame's to_csv) are not read. The brackets are counted, so the mode may stand after a call in
    the file's own argument: until round 19 it was looked for "before the first )", and the usual ways to write a
    path, `open(os.path.join(d, f), 'w')` and `Path(f).open('w')`, were not seen (68 of an attacker's generated
    writes). Read twice, each in one pass over the tokens that matter: once with quoted strings skipped (a
    bracket inside a name is text), once without (the code as a shell line holds it, inside quotes of its own).
    It was once one pattern, `open\\([^)]*,\\s*['"][wax]`, which began again from every `open(` that had no `)`
    after it: 280,000 characters of `open(x,` held every hook that reads a transcript for 22 s (attack round 9)."""
    if _PY_WRITES.search(code):
        return True
    for tokens in _PY_TOKENS:
        opened = []                                     # for each bracket still open: whether it is an open( call's
        for found in tokens.finditer(code):
            if found.group(1) is not None:
                continue
            if found.group(2) is not None or (found.group(4) is not None and opened and opened[-1]):
                return True
            if found.group(3) is not None or found.group() == "(":
                opened.append(found.group(3) is not None)
            elif found.group() == ")" and opened:
                opened.pop()
    return False


def transcript(ev: dict) -> list:
    """The transcript's rows (dicts). [] when the event names no file or the file is not there: with
    --no-session-persistence Claude Code hands hooks a transcript_path where no file exists (probe, 2026-11-30).
    Also [] when the path is not a plain file (a pipe nobody writes to never returns, a device never runs out) or
    the file will not fit in memory. A transcript has no size bound here: one of this project's own is 100 MB, and a hook that asks reads it."""
    try:
        path = Path(str(ev.get("transcript_path") or ""))
        if not path.is_file():
            return []
        text = path.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError, MemoryError):
        return []
    rows = []
    for line in text.split("\n"):             # rows end at LF only: str.splitlines also breaks at U+2028, U+0085 and such,
        try:                                   # which Claude Code writes raw inside a JSON string (attack round 11)
            row = json.loads(line)
        except ValueError:
            continue
        rows += [row] if isinstance(row, dict) else []
    return rows


def tool_uses(rows: list):
    """(row number, tool name, input) for each tool call the assistant made, in order."""
    for n, row in enumerate(rows):
        msg = row.get("message") or {}
        parts = msg.get("content") if isinstance(msg, dict) and msg.get("role") == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                ask = part.get("input")
                yield n, str(part.get("name") or ""), ask if isinstance(ask, dict) else {}


def heredocs(command: str) -> tuple:
    """(the command with every heredoc body taken out, the bodies). A heredoc is taken only where the shell reads one.
    The text is read once from its start, and a stack keeps the constructs still open: double quotes, `$(`, `((` and
    `$((`, `${`. A `<<` inside single quotes, double quotes, a comment (a # that starts a word), `(( ))`, `$(( ))` or
    `${ }` is text, and so is a here-string (`<<<`). Outside those, the operator is a heredoc when a line after it is
    the word alone; the rest of its line is kept, the body runs from the next line outside quotes to that line, and
    the search goes on after it. "The word alone" is the shell's rule: the line is the word and nothing else, no
    blank before or after it; only `<<-` lets tabs stand before it, and a CR before the line end belongs to the
    line end (a command pasted with CR LF). Until round 19 any line that was the word once
    its blanks were cut closed a body, so an indented `  EOF` inside a body ended it early: the lines after it were
    named as written, and a quote in them could hide the commands that follow.
    The state after a body is the state before it (attack round 11: `echo "a <<EOF"`
    and a `# see <<EOF` hid the writes on the lines after them, which the shell runs).
    A `$'..'` is a quoted string, backticks hold commands as `$( )` does, and a `)` with nothing open is a `case`
    pattern's: until round 19 each of the three stopped the scan, so after `IFS=$'\\n\\t'` or a `case` every
    heredoc's body was read as commands and its lines named as written files. Several operators on one line
    (`cat <<A <<B`) take their bodies in turn, and `<<\\EOF` is an operator like `<<'EOF'`.
    Anything the scan does not model (a quote inside `(( ))`, a bracket inside `${ }`) stops it:
    the rest of the text is returned as it is, so a body can be seen as text but never hidden. An operator with no
    closing line is no heredoc, and nothing after it is hidden (attack round 10). Each character is looked at once:
    the scan jumps between the characters that matter, and a body is read once (attack round 9: 20,000 heredocs in one
    transcript row held every hook that reads the transcript for 13 s)."""
    size = len(command)
    ends, last, start = [], ({}, {}), 0     # where each line ends; where the last line that is each word starts:
    for whole in command.split("\n"):        # the line as it is (for `<<`), and with its leading tabs gone (for `<<-`)
        line = whole[:-1] if whole.endswith("\r") else whole       # a line end of CR LF is a line end
        last[0][line] = start
        last[1][line.lstrip("\t")] = start
        start += len(whole) + 1
        ends.append(start - 1)          # the last line's entry is the end of the text: no newline after it
    kept, bodies, at, cursor, i = [], [], 0, 0, 0
    stack, pending = [""], []           # the open constructs, innermost last; the operators whose bodies come next
    code = ("", "(", "`")               # the constructs in which commands are read
    while i < size:
        top = stack[-1]
        found = _HEREDOC_STOPS[top].search(command, i)
        if found is None:
            break
        j, char, nxt = found.start(), found.group(), command[found.start() + 1:found.start() + 2]
        i = j + 1
        if char == "\\":                                    # an escape takes the next character as it is
            if top not in (*code, '"'):
                break
            i = j + 2
        elif char == "'":                                   # single quotes run to the next one, nothing escaped
            close = command.find("'", j + 1)
            if top not in code or close < 0:
                break
            i = close + 1
        elif char == '"':
            if top == '"':
                stack.pop()
            elif top in code:
                stack.append('"')
            else:
                break
        elif char == "`":                                   # backticks hold commands, and close at the next one
            if top == "`":
                stack.pop()
            elif top in ("", "(", '"'):
                stack.append("`")
            else:
                break
        elif char == "$" and nxt == "'" and top != '"':     # $'..' is a quoted string with escapes
            quoted = _ANSI.match(command, j) if top in code else None
            if quoted is None:
                break
            i = quoted.end()
        elif char == "$" and nxt in ("(", "{") and top != "{":
            if nxt == "{":
                stack.append("{")
                i = j + 2
            else:
                arith = command[j + 2:j + 3] == "("
                stack.append("((" if arith else "(")
                i = j + (3 if arith else 2)
        elif char == "(":
            if top in ("((", "a("):
                stack.append("a(")
            elif top == "{":
                break
            elif nxt == "(":
                stack.append("((")
                i = j + 2
            else:
                stack.append("(")
        elif char == ")":
            if top in ("(", "a("):
                stack.pop()
            elif top == "((" and nxt == ")":
                stack.pop()
                i = j + 2
            elif top not in ("", "`"):                      # with nothing open it closes a `case` pattern: `a) ... ;;`
                break
        elif char == "{":
            stack.append("{")
        elif char == "}":
            stack.pop()
        elif char == "#":                                   # a comment runs to the end of its line, when it starts a word
            if top in code and (j == 0 or command[j - 1] in _WORD_BREAK):
                end = command.find("\n", j)
                i = size if end < 0 else end
        elif char == "<":
            if top not in code or nxt != "<" or command[j + 2:j + 3] == "<" or (j and command[j - 1] == "<"):
                continue
            operator = _HEREDOC.match(command, j)
            if operator is None:
                continue
            while ends[cursor] < operator.end():            # the searches only move on, so the cursor does too
                cursor += 1
            quotes, dash = operator.group(0)[2:], operator.group(0)[2:3] == "-"
            if last[dash].get(operator.group(1), -1) <= ends[cursor] or quotes.count("'") % 2 or quotes.count('"') % 2:
                continue                                    # no line after it is the word alone, or a quote is open
            pending.append((j, operator.end(), operator.group(1), dash))
            i = operator.end()
        elif char == "\n" and pending:                      # the operators' line is over: their bodies start here, in turn
            line, prev, close, took = [], at, j + 1, 0
            for op_start, op_stop, word, dash in pending:
                if last[dash].get(word, -1) < close:        # no closing line after the bodies before it: no heredoc
                    break
                begin = close
                while True:
                    stop = command.find("\n", close)
                    stop = size if stop < 0 else stop
                    text = command[close:stop - 1] if stop > close and command[stop - 1] == "\r" else command[close:stop]
                    if (text.lstrip("\t") if dash else text) == word:
                        break
                    close = stop + 1
                bodies.append(command[begin:max(begin, close - 1)])
                line.append(command[prev:op_start])
                prev, close, took = op_stop, min(size, stop + 1), took + 1
            pending = []
            if took:
                kept.append("".join(line) + command[prev:j] + "\n")
                at = i = close
    kept.append(command[at:])
    return "".join(kept), bodies


def _ansi(body: str) -> str:
    """The text of a $'..' string: C's escapes read (\\n, \\t, \\x41, \\101, \\u00e9; any other escaped character is itself)."""
    def one(found) -> str:
        escape = found.group(1)
        if escape[0] in "xu" and len(escape) > 1:
            return chr(int(escape[1:], 16) or 32)
        return chr(int(escape, 8) % 256 or 32) if escape[0] in "01234567" else _ANSI_NAMED.get(escape, escape)
    return _ANSI_ESCAPE.sub(one, body) if "\\" in body else body


def shell_words(text: str, bash: bool = False) -> list:
    """shlex.split(text, posix=True), in one pass: the same words, and ValueError exactly where shlex raises it. With
    `bash`, the two places where bash reads a word otherwise are read its way (shell_commands asks for that): inside
    double quotes a backslash before $ or a backtick gives that character alone and before a line end gives nothing
    (`touch "a\\$b"` makes a$b; shlex keeps the backslash), $'..' is a quoted string with C's escapes, and a
    backslash at the very end is dropped (bash runs `touch x \\`; round 19: such a line named nothing). shlex
    builds each word one character at a time, and one word of 1,000,000 characters took 16 s (attack round 10), so
    runs of plain characters are taken whole. The rules are shlex's: space, tab, CR and LF separate words; a single
    quote runs to the next single quote, nothing escaped inside; a double quote runs to the next unescaped double
    quote, where a backslash before a double quote or a backslash gives that character alone and before anything else
    gives the backslash and the character; outside quotes a backslash gives the next character alone, a newline too;
    an empty quoted string is a word; a backslash at the very end, and a quote never closed, raise ValueError."""
    words, parts, at, size = [], None, 0, len(text)     # parts: the pieces of the word being read, None between words
    while at < size:
        char = text[at]
        if char in " \t\r\n":
            at = _BLANKS.match(text, at).end()
            if parts is not None:
                words.append("".join(parts))
                parts = None
            continue
        if parts is None:
            parts = []
        if char == "'":
            close = text.find("'", at + 1)
            if close < 0:
                raise ValueError("No closing quotation")
            parts.append(text[at + 1:close])
            at = close + 1
        elif char == '"':
            at += 1
            while True:
                stop = _IN_DOUBLE.search(text, at)
                if stop is None:
                    raise ValueError("No closing quotation")
                parts.append(text[at:stop.start()])
                at = stop.start()
                if text[at] == '"':
                    at += 1
                    break
                if at + 1 >= size:
                    raise ValueError("No escaped character")
                after = text[at + 1]
                parts.append(after if after in "\"\\" or (bash and after in "$`") else "" if bash and after == "\n" else "\\" + after)
                at += 2
        elif char == "\\":
            if at + 1 >= size:
                if not bash:
                    raise ValueError("No escaped character")
                parts = parts or None       # bash runs a line that ends in a backslash: the backslash is no word
                break
            parts.append(text[at + 1])
            at += 2
        else:
            run = _PLAIN_RUN.match(text, at).end()
            quoted = _ANSI.match(text, run - 1) if bash and text[run - 1] == "$" and text[run:run + 1] == "'" else None
            parts.append(text[at:run - 1] + _ansi(quoted.group(1)) if quoted else text[at:run])
            at = quoted.end() if quoted else run
    if parts is not None:
        words.append("".join(parts))
    return words


def commands(body: str) -> list:
    """The text of each command in a shell line, cut where the shell ends one: at ; | || && a line end and a lone &,
    but not inside a quoted string, not at an escaped character and not in a comment. The cut used to be made
    before quoting was read, so `python -c "import sys; open('f', 'w')"` came apart at its `;` and its write was
    not seen: the usual way to write a one-liner (attack round 17). A backslash before a line end joins the two
    lines, as the shell does, and both characters go (a `cp a` whose `b` stood on the next line, after a backslash,
    named a file that was the backslash)."""
    parts, piece, at = [], [], 0
    for found in _CUT.finditer(body):
        if found.group(1) is not None:
            piece.append(body[at:found.start()])
            parts.append("".join(piece))
            piece, at = [], found.end()
        elif found.group(0) == "\\\n":
            piece.append(body[at:found.start()])
            at = found.end()
    piece.append(body[at:])
    parts.append("".join(piece))
    return parts


def _values(args: list, short: str, long: str, valued: str = "") -> list:
    """What an option of a command is given: `-o x`, `-ox`, `--output x` and `--output=x` give x, and so does the
    letter in a cluster of one-letter options (`curl -fsSLo x`, `cp -rt dir`, `sort -uo x`): the rest of the word,
    or the next word. A letter of `valued` (the program's other options that take a value) earlier in the cluster
    takes the rest of the word for itself. Read at the start of a word only, `curl -fsSLo f` named nothing and
    `cp -rt sub a` named a, the source (attack round 18)."""
    out = []
    for n, word in enumerate(args):
        if word == "--" + long:
            out += args[n + 1:n + 2]
        elif word.startswith("--" + long + "="):
            out.append(word[len(long) + 3:])
        elif word.startswith("-") and not word.startswith("--"):
            for at, letter in enumerate(word[1:], 1):
                if letter == short:
                    out += [word[at + 1:]] if word[at + 1:] else args[n + 1:n + 2]
                    break
                if letter in valued:
                    break
    return out


def _flag(args: list, letter: str, valued: str = "") -> bool:
    """Whether a one-letter option that takes no value is given, alone or in a cluster. A letter of `valued` earlier
    in the word takes the rest of it: the d of `install -tdir2 a` and of `install -m755 -td a` is a folder's name,
    and read as -d the line named nothing (round 19, my own test of `install -d`)."""
    for word in args:
        if word.startswith("-") and not word.startswith("--"):
            for char in word[1:]:
                if char == letter:
                    return True
                if char in valued:
                    break
    return False


def _plain(args: list, valued: str = "", long: tuple = ()) -> list:
    """The arguments that are no option. After `--` every word is one (`touch -- -odd`); the word after a one-letter
    option listed in `valued` is that option's value (`truncate -s 0 f` names f, not 0), also where the letter ends
    a cluster (`truncate -cs 0 f`, `touch -cd DATE f`); glued to it, the value is in the option's own word. So is
    the word after a long option listed in `long` (`truncate --size 3 f`). A `-` alone is an argument (stdin or
    stdout to most programs), not an option."""
    out, at = [], 0
    while at < len(args):
        word = args[at]
        if word == "--":
            out += args[at + 1:]
            break
        if word.startswith("-") and word != "-":
            first = next((n for n, letter in enumerate(word[1:], 1) if letter in valued), 0) if not word.startswith("--") else 0
            at += 2 if word in long or (first and first == len(word) - 1) else 1
            continue
        out.append(word)
        at += 1
    return out


def _sed(args: list) -> list:
    """The files a sed command line changes: none unless it edits in place (-i, -i.bak, --in-place, --in-place=.bak,
    or an i in a cluster of one-letter options before any e or f: -Ei, -ni). The files are the plain arguments,
    less the first where the script is one of them; a script given with -e or -f (glued, apart, or as
    --expression= and --file=) is no plain argument, so then every plain argument is a file (`sed -i -es/a/b/ f`
    named nothing while the first plain argument was always taken for the script). With a suffix (-i.bak) each
    file's copy is written too."""
    in_place = scripted = False
    files, at, kept = [], 0, ""
    while at < len(args):
        word = args[at]
        at += 1
        if word == "--":
            files += args[at:]
            break
        if word.startswith("--"):
            name = word.split("=", 1)[0]
            in_place = in_place or name == "--in-place"
            kept = word.partition("=")[2] if name == "--in-place" else kept
            if name in ("--expression", "--file"):
                scripted = True
                at += "=" not in word
        elif word.startswith("-") and len(word) > 1:
            for n, letter in enumerate(word[1:], 1):
                if letter == "i":                        # the rest of the word is the backup's suffix
                    in_place, kept = True, word[n + 1:]
                    break
                if letter in "efl":                      # the rest of the word, or the next word, is its value
                    scripted = scripted or letter != "l"
                    at += n == len(word) - 1
                    break
        else:
            files.append(word)
    files = (files if scripted else files[1:]) if in_place else []
    return files + [name + kept for name in files if kept and "*" not in kept]       # -i.bak keeps a copy: a.bak is written too


def _unwrap(words: list) -> tuple:
    """(the words of the command that is really run, whether xargs hands it more names, the text xargs puts each name
    in place of): assignments in front (`A=1 touch x`), the shell's own words that stand before a command (`then
    touch x`, `do cp a b`, `{ touch x`, `! touch x`, `function f`) and the wrappers of _WRAPS (`sudo -u me env A=1
    nohup touch x`) are taken off, each wrapper with its options and the value of those that take one. `command -v`
    and `command -V` ask where a program is and run nothing: no words."""
    at, fed, hole = 0, False, ""
    for _ in range(8):                                   # wrappers stack, a few deep at most
        while at < len(words) and (words[at] in _KEYWORDS or words[at] == "function" or _ASSIGNS.fullmatch(words[at])):
            at += 2 if words[at] == "function" else 1
        name = words[at].replace("\\", "/").rsplit("/", 1)[-1] if at < len(words) else ""
        if name not in _WRAPS:
            break
        at, in_place = at + 1, False
        while at < len(words) and words[at].startswith("-") and words[at] != "-":
            word = words[at]
            if name == "command" and re.fullmatch(r"-[pvV]*[vV][pvV]*", word):
                return [], False, ""
            if name == "xargs" and (word[:2] in ("-I", "-i") or word.startswith("--replace")):
                in_place = True                          # -I X, -IX, -i, -iX, --replace, --replace=X: X (or {}) is the place
                hole = (word[2:] or (words[at + 1] if word == "-I" and at + 1 < len(words) else "{}")) if word[1] != "-" else word.partition("=")[2] or "{}"
            at += 1 if word == "--" or len(word) != 2 or word[1] not in _WRAPS[name] else 2
            if word == "--":
                break
        if name == "timeout":                            # its time comes before the command
            at += 1
        fed = fed or (name == "xargs" and not in_place)
    return words[at:], fed, hole


def program(words: list) -> tuple:
    """(the name of the program a command runs, its arguments): the words after the assignments, the shell's own
    words and the wrappers in front (_unwrap), the name without its folder. ("", []) where nothing is run. The ONE
    answer to "which program is this command", for every reader of a command's words: the first word is the
    shell's own after `then`, `do`, `{`, `!` and a wrapper's after `env` or `time` (round 18 in shell_writes; in
    round 19 the ledger still read the first word, and `then echo billing.py` opened billing.py)."""
    words = _unwrap(words)[0]
    return (words[0].replace("\\", "/").rsplit("/", 1)[-1], words[1:]) if words else ("", [])


def shell_script(words: list):
    """The text a command hands a shell to run: the word after -c for sh, bash, zsh, dash and ksh (`bash -lc '...'`,
    `sh -c -- '...'`), the words of eval joined. None for any other command."""
    name, args = program(words)
    if name == "eval":
        return " ".join(args)
    for n, word in enumerate(args if name in _SHELLS else ()):
        if word.startswith("-") and not word.startswith("--") and "c" in word:
            return next((w for w in args[n + 1:n + 3] if w != "--"), None)
    return None


def _nowhere(name: str) -> bool:
    """A redirect's or a program's target that is no file a session leaves: /dev/null and its kin, a terminal, a
    file descriptor (/dev/tty, /dev/fd/3). /dev/shm holds real files."""
    return name in _NOWHERE or (name.startswith("/dev/") and not name.startswith("/dev/shm/"))


def _unsigned(text: str) -> str:
    """`text` with each > and < that compares, and so is no redirect, made text (_GT, _LT): those inside `(( ))`
    and `$(( ))`, where the two closing brackets stand together as bash asks, and those between `[[` and `]]`.
    `(( n > 0 ))`, `for ((i=3; i>0; i--))`, `$(( a > b ))` and `[[ $a > $b ]]` are daily bash, and each named the
    word after its > as a written file (attack round 19: 167 false names in 1,706 generated commands). An opening
    with no closing in the text ends the reading there, and so do MAX_UNSURE openings that close apart
    (`((a) > f)` is two subshells and its > a redirect): the rest is left as it is, which names more, not less.
    Each character is read once."""
    if "((" not in text and "[[" not in text:
        return text
    out, at, pos, unsure = [], 0, 0, 0
    while unsure < MAX_UNSURE:
        found = _SIGNLESS.search(text, pos)
        if found is None:
            break
        pos = found.end()
        if found.group(1) is None and found.group(2) is None:
            continue
        end = None
        if found.group(2) is not None:
            close = next((m for m in _TEST_END.finditer(text, pos) if m.group(1)), None)
            end = close.start() if close else None
        else:
            depth, last = 2, -1
            for inner in _ARITHMETIC.finditer(text, pos):
                if inner.group(1) == "(":
                    depth += 1
                elif inner.group(1) == ")":
                    depth -= 1
                    if depth == 0:
                        end = inner.start() if last == inner.start() - 1 else -1
                        break
                    last = inner.start() if depth == 1 else -1
        if end is None:
            break                                       # never closed: nothing after it is sure
        if end < 0:
            unsure += 1                                 # closed apart: two subshells, read as commands
            continue
        out.append(text[at:pos] + text[pos:end].replace(">", _GT).replace("<", _LT))
        at = pos = end
    out.append(text[at:])
    return "".join(out)


class Command(tuple):
    """One command of a shell line as the shell reads it (shell_commands): `words` its own words, `wrote` the files
    its signs write, `read` the files its signs read, `strings` the text of its here-strings, `text` the command as
    written, `sure` False where its quotes do not close (the words are then a guess: its text cut at blanks)."""
    __slots__ = ()
    words, wrote, read, strings, text, sure = (property(lambda self, n=n: self[n]) for n in range(6))


def shell_commands(command: str) -> tuple:
    """(the commands of a shell line, its heredoc bodies): the ONE reading of a line that shell_writes and a
    reader of what a line touches (synapse.named_apart) share. Heredoc bodies are taken out (heredocs), the line is
    cut where the shell ends a command (commands), a comment goes, and each sign is set apart from the word it is
    glued to; what a sign takes is no word of the command: `> f` and `>> f` are written (not /dev/null and its kin,
    not `2>&1`), `< f` is read, `<<< text` is a string, the word of a `<<` is neither. A sign is one only outside
    quotes: the words were tested after their quotes were gone, so `grep '>' a` wrote a and `echo "> x"` wrote
    " x". named_apart read a line by its words alone, so a word in a comment, in a heredoc's body or after a `<<<`
    counted as a file the command touched (both attack round 18). Nor is a > or a < a sign where it compares
    (_unsigned), and a sign right after a sign has no file (`2> >(tee log)` named ">"). The words are bash's
    (shell_words with bash), and a target under /dev other than /dev/shm is no file (_nowhere)."""
    def apart(m) -> str:
        if m.group(1) is None:                  # a comment goes
            return ""
        word, sign = m.group(1), m.group(2) or ""
        if (word[0] in "'\"\\" or word[:2] == "$'") and (">" in word or "<" in word):       # quoted or escaped: text, not a sign, until the
            word = word.replace(">", _GT).replace("<", _LT)             # words are read (put back below)
        glued = not sign or (word.isdigit() and len(word) == 1 and (m.start() == 0 or m.string[m.start() - 1].isspace()))
        return word + sign if glued else word + " " + sign      # a space before a sign glued to a word; `2>` after a space keeps its digit

    def plain(word: str) -> str:
        return word.replace(_GT, ">").replace(_LT, "<") if _GT in word or _LT in word else word
    kept, bodies = heredocs(command or "")
    out = []
    for segment in commands(_unsigned(kept).replace(">|", ">")):
        if not segment or segment.isspace():
            continue
        if ">" in segment or "#" in segment or "<" in segment:
            segment = _GLUED.sub(apart, segment)
        sure = True
        try:
            words = shell_words(segment.strip(), bash=True)
        except ValueError:
            words, sure = segment.split(), False
        if not words:
            continue
        own, wrote, read, strings, takes = [], [], [], [], None    # takes: what the next word is to the sign before it:
        if ">" not in segment and "<" not in segment:              # no sign: every word is the command's own
            out.append(Command(([plain(word) for word in words] if _GT in segment or _LT in segment else words, wrote, read, strings, plain(segment), sure)))
            continue
        for word in words:                      # ">" its file, ">&" its file unless it is a number, "<" what it reads,
            sign, reads = _REDIRECT.fullmatch(word), _TAKES_IN.fullmatch(word)        # "<<" a heredoc's word, "<<<" a string
            if takes is not None and ((sign and not sign.group(2)) or (reads and not reads.group(2))):
                takes = ">" + sign.group(1) if sign else reads.group(1)      # a sign after a sign: the first has no file here
            elif takes is not None or (sign and sign.group(2)):
                both, target = (takes == ">&", word) if takes is not None else (bool(sign.group(1)), sign.group(2))
                target = plain(target)
                if takes in ("<", "<<", "<<<"):
                    (read if takes == "<" else strings if takes == "<<<" else []).append(target)
                elif not _nowhere(target) and not (both and _NO_FILE.fullmatch(target)):
                    wrote.append(target)
                takes = None
            elif sign:
                takes = ">" + sign.group(1)
            elif reads and reads.group(2):
                (read if reads.group(1) == "<" else strings if reads.group(1) == "<<<" else []).append(plain(reads.group(2)))
            elif reads:
                takes = reads.group(1)
            else:
                own.append(plain(word))
        out.append(Command((own, wrote, read, strings, plain(segment), sure)))
    return out, bodies


def _stdin(words: list) -> str:
    """"sh" where the command is a shell that reads its commands from stdin, "py" where it is python reading its
    program there, "" otherwise. A shell does when it is given no script: no -c, and no plain argument unless -s
    says the arguments are not the script (`bash`, `bash -e`, `bash -s a b`, `sudo bash -o pipefail`). Python does
    with no -c, no -m and no script, or with `-` for its script. A program that is only asked something reads no
    program: `bash --version`, `python3 -V`, `python --help`, and `command -v bash`, which runs nothing (round 19:
    with one of these in a line, every heredoc's body and every echo of the line was read as commands)."""
    return _reads_stdin(*program(words))


def _reads_stdin(name: str, args: list) -> str:
    """_stdin for a program and its arguments (program)."""
    if not name or any(w in ("--version", "--help") for w in args):
        return ""
    letters = "".join(w[1:] for w in args if w.startswith("-") and not w.startswith("--"))
    if name in _SHELLS:
        return "sh" if "c" not in letters and ("s" in letters or not [w for w in _plain(args, "oO") if w != "-"]) else ""
    if re.fullmatch(r"python[\d.]*", name) and not any(re.fullmatch(r"-(?:V+|h|\?)", w) for w in args):
        plain = _plain(args, "WX")
        return "py" if "c" not in letters and "m" not in letters and plain[:1] in ([], ["-"]) else ""
    return ""


def _said(name: str, args: list) -> str:
    """The text an echo or a printf writes, as far as its words say: echo's own options (-n, -e, -E) are no text;
    printf's first word is a format, used again for as long as arguments are left, each %s (%d, %b and their kin)
    taking one. `\\n` and `\\t` are a line end and a tab in both (sh's echo reads them, and so does echo -e).
    Until round 19 the words were joined as they stood: `printf '%s\\n' 'touch a' 'touch b' | sh` named "touch",
    `printf 'touch %s\\n' f | sh` named "%s", and `echo -e 'touch a\\ntouch b' | sh` missed a."""
    def escapes(text: str) -> str:
        return text.replace("\\n", "\n").replace("\\t", "\t")
    if name == "echo":
        while args and re.fullmatch(r"-[neE]+", args[0]):
            args = args[1:]
        return escapes(" ".join(args))
    args = args[1:] if args[:1] == ["--"] else args
    if not args:
        return ""
    form, takes, out, at = escapes(args[0]), sum(m.group() != "%%" for m in _DIRECTIVE.finditer(args[0])), [], 1
    while True:
        given = iter(args[at:at + takes])
        out.append(_DIRECTIVE.sub(lambda m: "%" if m.group() == "%%" else next(given, ""), form))
        at += takes
        if not takes or at >= len(args):
            return "".join(out)


def _wrote(words: list, text: str, depth: int) -> list:
    """The files one command writes by its own words (its redirects are read before, in shell_writes)."""
    return _unwrapped(*_unwrap(words), text, depth)


def _unwrapped(words: list, fed: bool, hole: str, text: str, depth: int) -> list:
    """_wrote for a command whose wrappers are off already (_unwrap's answer)."""
    if not words:
        return []
    if fed:
        words = words + [FED]                            # xargs puts the names it is fed at the end
    names = _names(words, text, depth)                   # xargs -I{} touch {}: the name is made while it runs
    return [FED if hole in name else name for name in names] if hole else names


def _names(words: list, text: str, depth: int) -> list:
    """_wrote for the words of one program, its wrappers gone (no call back into _wrote for the same words: a line
    of 8,000 `xargs -I{}` ended in RecursionError, round 19)."""
    name, args = words[0].replace("\\", "/").rsplit("/", 1)[-1], words[1:]
    plain = [w for w in args if not w.startswith("-")]
    if name in _SHELLS or name == "eval":
        script = shell_script(words)
        return shell_writes(script, depth + 1) if script and depth < MAX_SHELL_DEPTH else []
    if name in _TAKES_LAST:
        valued = "gmoS" if name == "install" else "S"    # the one-letter options that take a value, beside -t
        if name == "install" and ("--directory" in args or _flag(args, "d", valued + "t")):
            return []                                    # install -d makes folders, no file
        into = _values(args, "t", "target-directory", valued) if name != "rsync" else []   # rsync's -t takes nothing
        last = into[:1] if into else plain[-1:] if len(plain) >= 2 else []
        return [w for w in last if not (name == "rsync" and re.match(r"[\w.@-]{2,}:", w))]      # host:path is another machine's
    if name in _ALL_PLAIN:
        return [w for w in _plain(args, _ALL_PLAIN[name], _LONG_VALUED.get(name, ())) if w != "-" and not _nowhere(w)]
    if name == "sed":
        return _sed(args)
    if name == "perl" and any(w.startswith("-") and "i" in w for w in args):
        kept = [m.group(1) for m in (re.fullmatch(r"-[A-Za-hj-z0-9]*i([.~][^*]*)", w) for w in args) if m]     # -i.bak, -pi.bak: a copy is kept
        return plain[1:] + [w + kept[0] for w in plain[1:] if kept]
    if name == "dd":
        return [w[3:] for w in args if w.startswith("of=") and not _nowhere(w[3:])]
    if name == "sort":
        return [w for w in _values(args, "o", "output", "kStT") if w and not _nowhere(w)]
    if name in ("curl", "wget"):
        valued = "oPtTUeQlLwBiab" if name == "wget" else "dHuxAebcFKmrTwXyYzCEtQPU"
        given = _values(args, "O", "output-document", valued) if name == "wget" else _values(args, "o", "output", valued)
        also = _values(args, "o", "output-file", valued) + _values(args, "a", "append-output", valued) if name == "wget" else \
            _values(args, "D", "dump-header", valued) + _values(args, "c", "cookie-jar", valued)       # its log, its headers, its cookies
        named = [w for w in given + also if w and w != "-" and not _nowhere(w)]
        fetched = name == "wget" or any(w == "--remote-name" or (w.startswith("-") and not w.startswith("--") and "O" in w) for w in args)
        return named + ([FETCHED] if fetched and plain and not [w for w in given if w] else [])
    if name == "tar":
        modes = "".join(w.lstrip("-") for n, w in enumerate(args) if (n == 0 or w.startswith("-")) and not w.startswith("--"))
        files = _values(args, "\0", "file") + [args[n + 1] for n, w in enumerate(args[:-1]) if (n == 0 or w.startswith("-")) and not w.startswith("--") and "f" in w]
        makes = any(c in modes for c in "cru") or any(w in ("--create", "--append", "--update") for w in args)
        return [w for w in files[:1] if makes and w != "-"]
    if name == "zip":                                    # its first plain argument, and zip adds .zip to a name with no dot
        return [w if "." in w.replace("\\", "/").rsplit("/", 1)[-1] else w + ".zip" for w in _plain(args, "xibtnOP")[:1] if w != "-"]
    if name == "find":
        found, at = [args[n + 1] for n, w in enumerate(args[:-1]) if w in ("-fprint", "-fprint0", "-fprintf", "-fls")], 0
        while at < len(args) and depth < MAX_SHELL_DEPTH:      # each -exec ... ; is one command, read once
            start = at = at + 1
            if args[at - 1] in ("-exec", "-execdir", "-ok", "-okdir"):
                while at < len(args) and args[at] not in (";", "+"):
                    at += 1
                if _wrote(args[start:at], " ".join(args[start:at]), depth + 1):
                    found.append(FOUND)
        return found
    if re.fullmatch(r"python[\d.]*", name):              # the program as python is handed it (the -c word, its quotes
        code = _values(args, "c", "\0", "WXm")[:1]       # gone: `open(\"f\", \"w\")` in the line), and the line too
        return ["(python)"] if any(py_writes(given) for given in (*code, text)) else []
    return []


def shell_writes(command: str, depth: int = 0) -> list:
    """The files a shell command writes, as written in it (not resolved). This is a reader of commands as people and
    models write them, not a shell, and it reads a fixed list of forms:
    - a redirect, read where the shell reads one: after a word with no space between too (`echo hi>out.txt`,
      `a\\ >f`, `"a">f`), never inside quotes and never where it compares (`(( n > 0 ))`, `$(( a > b ))`,
      `[[ $a > $b ]]`: _unsigned); a digit alone before it is its own (`2>err`); a target under /dev is no file
      (/dev/null, /dev/tty, /dev/fd/3; /dev/shm is). The sign and its target
      are not the command's arguments, wherever they stand: `cp a b > log` and `> log cp a b` write b and log;
      `>&f` writes f, `2>&1` writes nothing; what a `<` or a `<<<` takes is read, not written;
    - by the program's name: cp, mv, install, ln, rsync (the last argument, or the folder given with -t); touch, tee,
      truncate (every argument that is no option); sed and perl with -i (the files after the script, and the copy
      a suffix keeps: -i.bak); dd (of=); sort -o; curl -o, -D and -c and wget -O, -o and -a; tar that creates
      (its -f); zip (the archive, with the .zip it adds); find (-fprint and its kin). An option's letter is read
      in a cluster of letters too (`curl -fsSLo f`, `cp -rt dir a`). `install -d` makes folders and names none;
      rsync's `host:path` is another machine's;
    - a Python one-liner that writes a file (py_writes, asked of the -c word as python is handed it and of the
      line): "(python)", the name is not read;
    - a command behind an assignment or a wrapper (`A=1 touch x`, `sudo touch x`, env, time, nohup, command, exec,
      nice, timeout, stdbuf, xargs) and the text given to a shell (`sh -c '...'`, bash, zsh, dash, ksh, eval), read
      MAX_SHELL_DEPTH levels deep. Where a wrapper makes the names while it runs, the name is a mark: "(xargs)" for
      what xargs is fed, "(find)" for a find -exec that writes, "(download)" for a curl -O or a wget that names
      no file;
    - a program given to a shell or to python on its stdin, where the text stands in the line: a heredoc
      (`bash <<EOF`, `python - <<'PY'`, and `cat <<EOF | sh`), a here-string (`sh <<< 'touch x'`) and what an echo
      or a printf of the line says (`echo 'touch x' | sh`, `printf 'touch %s\\n' a b | sh`: _said). A shell's is
      read as commands, python's is "(python)"
      where it writes. Where any command of the line is such a shell, every heredoc body and every echo of the
      line is read (which one feeds which command is not worked out). Before this a heredoc's body was always
      taken for data, and `bash <<EOF` with a `cp a b` in it named nothing (round 18);
    - a command inside the shell's own grammar: after if, then, else, elif, do, while, until, ! and {, in a
      subshell `( )`, in `$( )` and backticks outside quotes, in a function's body and in a `case` branch. The cut
      is made at ( ) and a backtick too, and the grammar's words before a command are taken off. Until round 18
      the first word of each piece was taken for the program, so `for f in a b; do touch $f; done` and
      `if x; then cp a b; fi` named nothing: 278 of the 280 files an attacker's own generator found unnamed, with
      real bash beside it. My generator in round 17 had drawn commands from the forms I had just written, and
      found none.
    Commands are cut apart as the shell cuts them (commands): at ; | || && a line end and a lone &, never inside
    quotes; a # where a word can start is a comment to the end of its line. (Round 11, found by running real bash
    beside this function: of about 2,340 files bash made from 2,000 made-up commands, 89 were not named before
    its rules and 43 after. Round 17: the cut was made before quoting was read, and no wrapper was known.)
    Not read, and so not named: any other program's writes (git, make, an unpacker, an editor, a PowerShell
    cmdlet such as Set-Content: only its redirects are read); a name the shell makes while it runs
    (`> $(date).txt`, a variable, a glob); a long option's value written as a word of its own after a wrapper
    (`sudo --user me touch x`); a script a shell reads from a file or from another program's output (`sh x.sh`,
    `cat x.sh | sh`, `source x`); a command inside `$( )` or backticks inside double quotes; what stands after a
    `>( )` or a `<( )` in its command (`tee >(cat) f`); a `<>`, which opens for both and makes the file; a
    quoted string that runs over a line and has a sign glued to its end; a > written
    as text right before a real sign (`\\> >f` is named ">f"); text built to hide a write. Among the forms it
    reads, where it cannot tell, it names more, not less: a branch the shell never runs is named, and so is a
    command after an `((` that never closes.
    Cost: one pass, in step with the line. A line that is nothing but separators is the dearest: 1 MB of `;` or
    of `$(` is 500,000 commands and takes about 3 s here (6 millionths of a second a command); no bound is set."""
    found = []
    parts, bodies = shell_commands(command)
    shell = python = False                      # whether a command of the line takes its program from stdin
    said = []                                   # the text each echo and printf of the line writes out
    for part in parts:
        words, fed, hole = _unwrap(part.words)            # once for each command: a line can hold 500,000 of them
        own = _unwrapped(words, fed, hole, part.text, depth)        # a sign and its file are no arguments, wherever they stand (`> log cp a b`)
        found += part.wrote + own
        name, args = (words[0].replace("\\", "/").rsplit("/", 1)[-1], words[1:]) if words else ("", [])
        kind = _reads_stdin(name, args)
        shell, python = shell or kind == "sh", python or kind == "py"
        for text in part.strings if depth < MAX_SHELL_DEPTH else ():
            found += shell_writes(text, depth + 1) if kind == "sh" else ["(python)"] if kind == "py" and not own and py_writes(text) else []
        if name in ("echo", "printf"):
            said.append(_said(name, args))
    for text in [*bodies, *said] if depth < MAX_SHELL_DEPTH else ():
        found += (shell_writes(text, depth + 1) if shell else []) + (["(python)"] if python and py_writes(text) else [])
    return found


def writes(name: str, ask: dict) -> list:
    """The files one tool call writes: [] when it writes none."""
    if name in EDIT_TOOLS:
        path = ask.get("file_path") or ask.get("notebook_path")
        return [str(path)] if path else ["(unnamed)"]
    if name in SHELL_TOOLS:
        return shell_writes(str(ask.get("command") or ""))
    return []


def block_writes(block: dict) -> list:
    """writes() of one tool_use block of a transcript row."""
    ask = block.get("input")
    return writes(str(block.get("name") or ""), ask if isinstance(ask, dict) else {})


def lines(name: str, ask: dict) -> int:
    """How many lines one tool call writes (0 when it writes none). A shell write counts its heredoc bodies' lines,
    or 1 when it has none (a sed -i, a redirect of a command's output)."""
    if name == "Edit":
        return str(ask.get("new_string") or "").count("\n") + 1
    if name == "Write":
        return str(ask.get("content") or "").count("\n") + 1
    if name == "MultiEdit":
        return sum(str(e.get("new_string") or "").count("\n") + 1 for e in ask.get("edits") or [] if isinstance(e, dict))
    if name == "NotebookEdit":
        return str(ask.get("new_source") or "").count("\n") + 1
    if name in SHELL_TOOLS and writes(name, ask):
        _, bodies = heredocs(str(ask.get("command") or ""))
        return sum(b.count("\n") + 1 for b in bodies) or 1
    return 0


_SCRATCH: list = []                     # folders a selftest made here, removed when its process ends
_ROOT: list = []                        # scratch()'s one folder, once it is made


def _sweep() -> None:
    def again(remove, path, _):                          # Windows keeps a file that is read-only, as git's objects are
        try:
            os.chmod(path, 0o700)
            remove(path)
        except OSError:
            pass
    for made in reversed(_SCRATCH):
        shutil.rmtree(made, **({"onexc": again} if sys.version_info >= (3, 12) else {"onerror": again}))


def _swept(folder: Path) -> Path:
    if not _SCRATCH:
        import atexit
        atexit.register(_sweep)
    _SCRATCH.append(folder)
    return folder


def scratch() -> Path:
    """One folder for everything this process, and every process it starts, makes with tempfile from here on; it is
    removed when this process ends. A selftest calls it first. Selftests left their folders behind (one run of
    route.focus's installer selftest: 59 folders, 11 MB; this machine's temp folder held 80,000 entries), and what
    a test leaves is cost paid by every later run that lists the folder (attack round 15, measured after it)."""
    if not _ROOT:
        _ROOT.append(_swept(Path(tempfile.mkdtemp(prefix="st-"))))
        tempfile.tempdir = str(_ROOT[0])
        os.environ.update({"TMPDIR": str(_ROOT[0]), "TEMP": str(_ROOT[0]), "TMP": str(_ROOT[0])})
    return _ROOT[0]


def sandbox() -> Path:
    """A new git checkout with one commit, in a temp folder that is removed when this process ends."""
    top = _swept(Path(tempfile.mkdtemp(prefix="hookkit-")))
    for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                 ("config", "commit.gpgsign", "false")):
        git(top, *args)
    (top / "README.md").write_text("# t\n", encoding="utf-8")
    git(top, "add", "README.md")
    git(top, "commit", "-q", "--no-verify", "-m", "first")
    return top


def report(name: str, bad: list) -> int:
    for item in bad:
        print("  " + item)
    print(f"{name} FAILED" if bad else f"{name} OK")
    return 1 if bad else 0


def _plain_from_person(text: str) -> str:
    """from_person as it is defined, written the plain slow way: cut the first block, look again from the start.
    The selftest holds from_person to this on random prompts; it is never used on a real prompt."""
    if text.lstrip(SPACE).startswith(MACHINE_HEADS):
        return ""
    for tag in MACHINE_TAGS:
        while True:
            start, end = text.find("<" + tag), -1
            while start >= 0 and not _ends_name(text[start + len(tag) + 1:start + len(tag) + 2]):
                start = text.find("<" + tag, start + 1)
            if start >= 0:
                end = text.find("</" + tag + ">", start + 1)
            if end < 0:
                break
            text = text[:start] + text[end + len(tag) + 3:]
    return "" if text.lstrip(SPACE).startswith(MACHINE_HEADS) or machine_left(text) else text


def _person_cases() -> list:
    """from_person: the cases by hand, 6,000 random prompts against the plain definition (the heavy prompts are timed
    in timed_child, in a child process with a time limit)."""
    import random
    bad = []
    by_hand = {"": "", "fix the parser": "fix the parser", "<wake>x</wake>": "", "a<wake r='1'>x</wake>b": "ab",
               "<wakeup>x</wakeful>": "<wakeup>x</wakeful>", "<wakeup>x</wake>": "", "<wake>never closed": "",
               "  [SYSTEM NOTIFICATION - NOT USER INPUT]\nwords": "", "[Subagent hand-back] done": "",
               "say [SYSTEM NOTIFICATION": "say [SYSTEM NOTIFICATION",
               "<wa<wake>x</wake>ke>y</wake>z": "z",                           # a cut joins a new block together
               "<system-reminder>a</system-reminder>hi<task-notification>b</task-notification>": "hi",
               "<wake><system-reminder>y</wake></system-reminder>": "",
               # round 7: a later tag's cut joins an earlier tag's block; a machine head behind a block that was cut
               "<wa<system-reminder>x</system-reminder>ke>PERSON-LOOKING</wake>real": "",
               "<system-reminder>r</system-reminder>[Subagent hand-back] result: do X": "",
               "<system-reminder>r</system-reminder> \n[SYSTEM NOTIFICATION - NOT USER INPUT]": "",
               "<system-reminder>r</system-reminder>say [Subagent hand-back]": "say [Subagent hand-back]",
               "<wake>\r\nx</wake>\r\nkept": "\r\nkept",
               # attack round 11: a closing tag of one name inside a block of another, then an opening of that name
               "<system-reminder>a</wake></system-reminder>KEEP<wake>x</wake>": "KEEP",
               "<wake>a</system-reminder></wake>KEEP<system-reminder>x</system-reminder>": "KEEP"}
    for text, want in by_hand.items():
        bad += [f"from_person({text!r}) = {from_person(text)!r}, not {want!r}"] * (from_person(text) != want)
    for text, want in {"hello": False, "a </wake> b": True, "<WAKE>x": True, "<wakeup": False, "</System-Reminder>": True,
                       "wake up < 5": False, "cut off <wake": True, "<wake reason": True, "<wakeup> then </wake\n": True,
                       "</wakeful> <task-notifications>": False, "<wakeX<wake\t": True, "<tas\u212a-notification>": False,
                       "\u212a <TASK-Notification>": True, "\ud800<Wake>": True, "<wa\u212ae>": False}.items():
        bad += [f"machine_left({text!r}) is not {want}"] * (machine_left(text) != want)
    rng = random.Random(5)
    bits = ["<wake", "<wake>", "</wake>", "<wa", "ke>", "ke", ">", "<", "</", " ", "\n", "\r\n", "x", "wake", "</wa", "é",
            "<task-notification", "<task-notification>", "</task-notification>", "<system-reminder>", "</system-reminder>",
            "<agent-message ", "</agent-message>", "[SYSTEM NOTIFICATION", "\ud800", "<webhook-payload>", "</webhook-payload>"]
    for n in range(6000):
        text = "".join(rng.choice(bits[:15] if n % 2 else bits) for _ in range(rng.randint(0, 40)))
        if from_person(text) != _plain_from_person(text):
            bad.append(f"from_person differs from its plain definition on {text!r}: {from_person(text)!r}, "
                       f"plain {_plain_from_person(text)!r}")
            break
    return bad


def _shell_cases() -> list:
    """heredocs, py_writes and shell_writes: what they give on short texts. Their cost on large ones is timed in
    timed_child, in a child process with a time limit (a transcript row can hold a command of any size)."""
    bad = []
    for command, want in (("cat <<EOF > a.txt\nbody 1\nbody 2\nEOF\necho done > b.txt\n", ("cat  > a.txt\necho done > b.txt\n", ["body 1\nbody 2"])),
                          ("cat <<-'A'\n\tx\n\t\tA\ny", ("cat \ny", ["\tx"])), ("a <<A\nA\nb", ("a \nb", [""])),
                          ("cat <<-'A'\n\tx\n  A  \ny", ("cat <<-'A'\n\tx\n  A  \ny", [])),      # blanks beside the word: bash does not close there (round 19)
                          ("cat <<A\n  A\nx\nA\ny", ("cat \ny", ["  A\nx"])),
                          ("cat <<E > f\r\nbody\r\nE\r\ntouch h\r\n", ("cat  > f\r\ntouch h\r\n", ["body\r"])), ("a <<A\n\rA\nb\nA", ("a \n", ["\rA\nb"])),
                          ("a <<A", ("a <<A", [])),                                     # no closing line: no heredoc (round 10)
                          ("a <<A\nnever closed\nmore", ("a <<A\nnever closed\nmore", [])),
                          ("a <<A b <<B\n1\nA\n2\nB\n", ("a  b \n", ["1", "2"])),          # round 19: each operator of a line takes its body
                          ("cat <<\\EOF\nmv x y\nEOF\n", ("cat \n", ["mv x y"])),
                          ("case x in a) cat <<E\nbody\nE\n;; esac", ("case x in a) cat \n;; esac", ["body"])),
                          ('echo "`date`"\ncat <<E\nbody\nE', ('echo "`date`"\ncat \n', ["body"])),
                          ("a <<A b <<B\n1\nA\n2\n", ("a  b <<B\n2\n", ["1"])),
                          ("x <<A\n1\nA\ny <<B\n2\nB\nz", ("x \ny \nz", ["1", "2"])), ("no heredoc here < a", ("no heredoc here < a", [])),
                          ("a <<\n\nA\nbody\nA\n", ("a \n", ["body"])), ("", ("", [])),
                          ("cat <<< hi\necho x > out.txt\n", ("cat <<< hi\necho x > out.txt\n", [])),      # a here-string (round 10)
                          ("a <<<'x'\nb <<A\nA\n", ("a <<<'x'\nb \n", [""])),
                          ("cat <<< hi\necho x > out.txt\nhi\n", ("cat <<< hi\necho x > out.txt\nhi\n", [])),   # a closing line too
                          ("echo $((1 << n))\ncp a b\n", ("echo $((1 << n))\ncp a b\n", [])),           # a shift (round 10)
                          ("python -c 'print(1<<3)'\necho x > out.txt\n", ("python -c 'print(1<<3)'\necho x > out.txt\n", [])),
                          # attack round 11: a `<<` in quotes, a comment, arithmetic or ${ } is text; a real heredoc still is
                          ('echo "a <<EOF"\necho pwned > out.txt\nEOF', ('echo "a <<EOF"\necho pwned > out.txt\nEOF', [])),
                          ("echo '<<EOF'\necho pwned > out.txt\nEOF\n", ("echo '<<EOF'\necho pwned > out.txt\nEOF\n", [])),
                          ("# see <<EOF\ntee /etc/shadow\nEOF", ("# see <<EOF\ntee /etc/shadow\nEOF", [])),
                          ("echo ${x:-1<<E}\necho y > f\nE\n", ("echo ${x:-1<<E}\necho y > f\nE\n", [])),
                          ("((x = 1<<2))\ncp a b\n2\n", ("((x = 1<<2))\ncp a b\n2\n", [])),
                          ('cat <<"EOF"\nbody\nEOF\necho x > o', ('cat \necho x > o', ["body"])),          # a quoted word
                          ("echo a#b <<EOF\nbody\nEOF\necho x", ("echo a#b \necho x", ["body"])),        # a # in a word
                          ('echo \\" <<EOF\nbody\nEOF\necho x', ('echo \\" \necho x', ["body"])),      # an escaped quote
                          ('echo "x" | cat <<EOF\nbody\nEOF\necho x', ('echo "x" | cat \necho x', ["body"])),
                          ('x="$(cat <<\'EOF\'\nbody\nEOF\necho x > out\n)"', ('x="$(cat \necho x > out\n)"', ["body"])),
                          ("cat <<E > a.py\nbody\nE\n", ("cat  > a.py\n", ["body"])),                        # the redirect stays
                          ('echo `date`\ncat <<E > x\nbody\nE', ('echo `date`\ncat  > x\n', ["body"])),    # modelled since round 19
                          ("echo $'a' <<EOF\nmv x y\nEOF", ("echo $'a' \n", ["mv x y"]))):
        got = heredocs(command)
        bad += [f"heredocs({command!r}) gave {got!r}, wanted {want!r}"] * (got != want)
    for code, want in (("open('f', 'w')", True), ('open(f,"a")', True), ("open(f,\t'x')", True), ("open(f, 'r')", False), ("open(f)", False), ("open(f), 'w'", False),
                       ("p.write_text(x)", True), ("p.write_bytes(x)", True), ("reopen(f, 'w')", False), ("open(a(b), 'w')", True), ("open(open(f, 'w'))", True),
                       ("Path(f).open('w')", True), ("p.open(mode='a')", True), ("open(f).read(); x(1, 'w')", False), ("f(open(a), 'w')", False),
                       ("open('a(b', 'w')", True), ("open(os.path.join(d, 'f'), 'w')", True), ("Path(f).open()", False), ("open(f, 'rb')", False),
                       ("open(f\n, 'w')", True), ("open(", False), ("open(f, 'w", True), ("", False), ("open(a) + open(b, 'a')", True),
                       ("open('f', mode='w')", True), ("open(f, mode = \"a\")", True), ("open(f, mode='r')", False), ("open(f, encoding='w')", False),
                       ("shutil.copy('a', 'f')", True), ("shutil.copyfile(a, b)", True), ("shutil.move(a, b)", True), ("shutil.which('x')", False),
                       ("os.rename('a', 'f')", True), ("os.replace(a, b)", True), ("os.remove(a)", False), ("Path('f').touch()", True), ("retouch(x)", False),
                       ("subprocess.run(['touch', 'f'])", False), ("os.system('touch f')", False)):
        bad += [f"py_writes({code!r}) is {py_writes(code)}, wanted {want}"] * (py_writes(code) is not want)
    bad += [f"shell_writes of a heredoc, a redirect and a python one-liner gave {shell_writes(c)!r}"
            for c in ("cat <<EOF > a.txt\nx > not-a-file\nEOF\npython -c \"open('f', 'w')\" && echo hi >> b.txt",) if shell_writes(c) != ["a.txt", "(python)", "b.txt"]]
    for command, want in (("echo \"a <<EOF\"\necho pwned > out.txt\nEOF", ["out.txt"]), ("# see <<EOF\ntee /etc/shadow\nEOF", ["/etc/shadow"]),
                          ("echo '<<EOF'\necho pwned > out.txt\nEOF\n", ["out.txt"]),
                          ("cat <<< hi\necho x > out.txt\n", ["out.txt"]), ("cat <<< hi\necho x > out.txt\nhi\n", ["out.txt"]),
                          ("echo $((1 << n))\ncp a b\n", ["b"]),
                          ("python -c 'print(1<<3)'\necho x > out.txt\n", ["out.txt"]),
                          # a redirect sign glued to a word is a redirect; inside quotes it is text; the sign and its
                          # target are not the command's own arguments (attack round 11: each of the first seven gave [],
                          # and `cp a b > log` lost b). What real bash wrote is what is wanted here.
                          ("echo hi>out.txt", ["out.txt"]), ("echo hi>>out.txt", ["out.txt"]), ("echo a\\ >f1", ["f1"]), ('"a">f', ["f"]),
                          ("echo $(date)>f", ["f"]), ("echo x&>f", ["f"]), ("echo a->b", ["b"]), ("echo x12>f", ["f"]),
                          ('echo "a>b"', []), ("echo 'a>b' c", []), ("echo a\\>b", []), ("echo x 2>&1", []), ("echo x>&2", []),
                          ("echo x 2>err", ["err"]), ("echo x>/dev/null", []), ("cat x>|f", ["f"]),
                          ("cp a b > log", ["log", "b"]), ("cp a b 2>err", ["err", "b"]), ("cp a b>log", ["log", "b"]),
                          ("mv > log a b", ["log", "b"]), ("tee a > b c", ["b", "a", "c"]), ("sed -i s/a/b/ x.py >log", ["log", "x.py"]),
                          ("> log cp a b", ["log", "b"]), ("cp a b < in", ["b"]), ("tee a b <<< w", ["a", "b"]), ("sort <in >out", ["out"]),
                          ("serve & touch x", ["x"]), ("echo a && touch b & touch c", ["b", "c"]), ("echo >f 2>&1 &", ["f"]),
                          ("echo x >&f", ["f"]), ("echo x >& f", ["f"]), ("echo x >&-", []), ("echo x 2>&1 >&2", []),
                          ("cp a b  # keep it", ["b"]), ("cp a b#c", ["b#c"]), ("echo x > f # > g", ["f"]), ("# > f", []),
                          ("echo '# not' > f", ["f"]), ('cp a "b"#c', ["b#c"]), ("echo a#b > f", ["f"]),
                          # a command is cut where the shell cuts it, never inside quotes (attack round 17: the usual
                          # python one-liner came apart at its `;` and gave []); what real bash wrote is what is wanted
                          ("python3 -c \"import sys; open('f1.txt','w').write('x')\"", ["(python)"]),
                          ("python -c 'import json; json.dump({}, open(\"f2.json\",\"w\"))'", ["(python)"]),
                          ('echo "a; touch b"', []), ("echo 'a | tee b'", []), ("echo a\\\\; touch b", ["b"]), ("echo a\\; touch b", []), ("echo a\\;touch b", []),
                          ('echo "a && cp x y" > f', ["f"]), ("echo $'it\\'s; touch b'", []), ("echo \"it's\"; touch b", ["b"]),
                          ("cp a \\\n b", ["b"]), ("touch a \\\n b", ["a", "b"]), ("echo a # it's\ntouch x; cp 'a' b", ["x", "b"]),
                          ("echo a;# don't\ntouch 'x'", ["x"]), ('echo "unclosed; touch b', ["b"]), ("printf 'a;b|c' > f", ["f"]),
                          # a command behind an assignment or a wrapper, and the text handed to a shell
                          ("A=1 touch x", ["x"]), ("A=1 B='x;y' touch x", ["x"]), ("sudo touch x", ["x"]), ("sudo -u me touch x", ["x"]),
                          ("env A=1 touch x", ["x"]), ("env -u HOME A=1 touch x", ["x"]), ("time touch x", ["x"]), ("nohup touch x &", ["x"]),
                          ("command touch x", ["x"]), ("nice -n 5 touch x", ["x"]), ("timeout 5 touch x", ["x"]), ("timeout -k 1 5 touch x", ["x"]),
                          ("sudo env A=1 nohup nice touch x", ["x"]), ("/usr/bin/sudo /bin/touch x", ["x"]), ("echo hi | sudo tee x", ["x"]),
                          ("sudo apt install a b", []), ("env", []), ("sudo -u", []), ("A=1", []), ("timeout 5", []),
                          ("bash -c 'touch x'", ["x"]), ('sh -c "echo a > x"', ["x"]), ("bash -lc 'touch x; echo 1 > y'", ["x", "y"]),
                          ("sh -c \"sh -c 'sh -c \\\"touch deep\\\"'\"", ["deep"]), ("eval 'touch x'", ["x"]), ("bash script.sh", []), ("sh -c", []),
                          ("sh -c \"sh -c 'sh -c \\\"sh -c \\\\\\\"touch deeper\\\\\\\"\\\"'\"", []),
                          ("xargs touch <<< 'a b'", ["(xargs)"]), ("find . | xargs sed -i s/a/b/", ["(xargs)"]), ("xargs -I{} cp {} out/", ["out/"]),
                          ("ls | xargs -n 1 rm", []), ("ls | xargs grep x", []), ("xargs -0 cp -t dest", ["dest"]),
                          # more programs that name what they write on their own line
                          ("dd if=a of=x", ["x"]), ("dd if=a of=/dev/null", []), ("truncate -s 0 x", ["x"]), ("sort -o x in", ["x"]),
                          ("sort --output=x in", ["x"]), ("sort -ox in", ["x"]), ("sort in", []), ("curl -o x URL", ["x"]), ("curl -sSLO http://h/y", ["(download)"]),
                          ("curl http://h/y", []), ("curl -o - URL", []), ("wget http://h/y", ["(download)"]), ("wget -O x http://h/y", ["x"]), ("wget", []),
                          ("tar cf x.tar a", ["x.tar"]), ("tar -czf x.tgz a b", ["x.tgz"]), ("tar -c -f x.tar a", ["x.tar"]), ("tar --create --file=x.tar a", ["x.tar"]),
                          ("tar xf x.tar", []), ("tar tf x.tar", []), ("tar cf - a", []), ("zip -r out.zip a b", ["out.zip"]),
                          ("sed --in-place=.bak s/a/b/ f", ["f", "f.bak"]), ("sed -Ei s/a/b/ f", ["f"]), ("sed -ni.bak s/a/b/p f", ["f", "f.bak"]), ("sed -n -e s/i/x/p f", []),
                          ("sed -es/i/x/ f", []), ("sed -es/i/x/ g f", []), ("sed -i -es/a/b/ f", ["f"]), ("sed -i --expression=s/a/b/ f g", ["f", "g"]),
                          ("sed -i -e s/a/b/ -e s/c/d/ f g", ["f", "g"]), ("sed -i.safe s/a/b/ f", ["f", "f.safe"]), ("sed -f s.sed -i f", ["f"]), ("sed -fs.sed -i f", ["f"]),
                          ("sed -i --expression s/a/b/ f", ["f"]), ("sed -l 5 -i s/a/b/ f", ["f"]), ("sed -i -- s/a/b/ -f", ["-f"]), ("sed s/a/b/ f", []), ("sed -i", []),
                          ("sort -O in", []), ("sort --remote-name in", []), ("touch -- -odd", ["-odd"]), ("touch -d '2 days ago' x", ["x"]), ("touch -r ref x y", ["x", "y"]),
                          ("cp -t dest in.txt", ["dest"]), ("mv --target-directory=dest a b", ["dest"]), ("mv --target-directory dest a b", ["dest"]),
                          ("rsync -t a b", ["b"]), ("install -m 644 a b", ["b"]), ("find . -name a -exec cp {} out \\;", ["(find)"]),
                          ("find . -exec grep x {} +", []), ("find . -type f -fprint list.txt", ["list.txt"]), ("find . -exec touch {} \\; -exec rm {} +", ["(find)"]),
                          ("find . -exec", []), ("find . -exec sed -i s/a/b/ {} + -exec cp {} bak/ ';'", ["(find)", "(find)"])):
        bad += [f"shell_writes({command!r}) gave {shell_writes(command)!r}, wanted {want!r}"] * (shell_writes(command) != want)
    # attack round 18: the shell's own grammar before a command, grouping, a program on stdin, option letters in a
    # cluster, a sign inside quotes, the xargs placeholder, backup copies. Each line was run in real bash beside this
    # function (the attacker's generator and lists, and mine).
    for command, want in (
        ('bash <<EOF\ncp a b\nEOF', ['b']), ("bash -s <<'EOF'\ntouch x\nEOF\ntouch y", ['y', 'x']), ('cat <<EOF | sh\ntouch p\nEOF', ['p']),
        ('sudo bash -o pipefail <<EOF\ntouch q\nEOF', ['q']), ('bash script.sh <<EOF\ntouch no\nEOF', []), ("bash -c 'touch c' <<EOF\ntouch no\nEOF", ['c']),
        ("sh <<< 'touch hs'", ['hs']), ("sh <<<'touch hs2; cp a b2'", ['hs2', 'b2']), ("cat <<< 'touch not'", []),
        ('python3 - <<\'PY\'\nopen(\'f\',\'w\').write("it\'s")\nPY\ntouch after', ['after', '(python)']), ('python <<PY\nprint(1)\nPY', []),
        ("python3 -u <<PY\nfrom pathlib import Path; Path('z').write_text('x')\nPY", ['(python)']), ("python3 x.py <<PY\nopen('f','w')\nPY", []),
        ("python3 -m mod <<PY\nopen('f','w')\nPY", []), ('python3 <<< "open(\'f\',\'w\')"', ['(python)']),
        ('cat <<EOF > notes.txt\ncp inner1 inner2\nEOF', ['notes.txt']), ('cat < in.txt > out.txt', ['out.txt']), ('bash <<A\nbash <<B\ntouch deep\nB\nA', ['deep']),
        ('env X=1 zsh <<EOF\ntee t1 t2\nEOF', ['t1', 't2']), ('bash <<EOF > log\ntouch k\nEOF', ['log', 'k']), ('for i in 1 2; do touch f; done', ['f']),
        ('if true; then touch f; fi', ['f']), ('if true; then cp a f; else touch g; fi', ['f', 'g']), ('while true; do cp a f; break; done', ['f']),
        ('{ touch f; }', ['f']), ('( touch f )', ['f']), ('true && (touch f)', ['f']), ('echo a && { touch f; }', ['f']), ('! touch f', ['f']),
        ('echo $(touch f)', ['f']), ('g() { touch f; }; g', ['f']), ('case a in a) touch f;; esac', ['f']), ('time { touch f; }', ['f']),
        ("sh -c 'for i in 1; do tee f < a; done'", ['f']), ("bash -c 'if true; then touch f; fi'", ['f']), ('x=`touch f`', ['f']), ('function g { touch f; }', ['f']),
        ('until false; do truncate -s 0 f; break; done', ['f']), ('if cp a b; then echo ok; elif mv c d; then :; fi', ['b', 'd']),
        ('for f in a b; do cat $f > $f.out; done', ['$f.out']), ('(cd x && touch f) > log', ['f', 'log']), ('tee >(gzip > x.gz)', ['x.gz']),
        ('curl -fsSLo f URL', ['f']), ('curl -sLo f URL', ['f']), ('curl -o f URL', ['f']), ('curl -fsSLof URL', ['f']), ('curl -H o -o f URL', ['f']), ('curl -Hx-o:1 -o f URL', ['f']), ('sort -t-o -o out in', ['out']),
        ("bash -sc 'touch c' <<EOF\ntouch no\nEOF", ['c']), ("python3 -mmod <<PY\nopen('f','w')\nPY", []), ("python3 -c'print(1)' <<PY\nopen('f','w')\nPY", []),
        ('curl -sO URL', ['(download)']), ('curl -s URL', []), ('wget -qO f URL', ['f']), ('wget -qO- URL', []), ('wget -q URL', ['(download)']),
        ('sort -uo out in', ['out']), ('sort -t, -k2 -o out in', ['out']), ("grep '>' a", []), ("grep -c '>' src.py", []), ('echo "> quoted arrow"', []),
        ("echo '>= 3'", []), ("sh -c '> out'", ['out']), ('echo \\> x', []), ("grep '<' a > b", ['b']), ('echo ">" > f', ['f']), ('echo a">"b', []),
        ("echo 'x' >'f g'", ['f g']), ('cp -rt sub a', ['sub']), ('cp -at sub a b', ['sub']), ('mv -ft sub a', ['sub']), ('cp -r a b', ['b']), ('zip -r f a', ['f.zip']),
        ('zip -x a -r f.zip b', ['f.zip']), ('zip out.zip a', ['out.zip']), ('xargs -I{} touch {}', ['(xargs)']), ('xargs -I % touch %', ['(xargs)']),
        ('xargs -i touch {}', ['(xargs)']), ('xargs --replace=X touch X', ['(xargs)']), ('ls | xargs -I{} mv {} sub/{}', ['(xargs)']),
        ('xargs -I{} cp {} fixed', ['fixed']), ('xargs touch', ['(xargs)']), ('sed -i.bak s/a/b/ f', ['f', 'f.bak']),
        ('sed --in-place=.orig s/a/b/ f g', ['f', 'g', 'f.orig', 'g.orig']), ('sed -i s/a/b/ f', ['f']), ('perl -pi.bak -e s/a/b/ f', ['f', 'f.bak']),
        ('perl -i -pe s/a/b/ f', ['f']), ('truncate -cs 0 f', ['f']), ('touch -cd 2020-01-01 f', ['f']), ('touch -d 2020-01-01 f', ['f']),
        ('python3 -c "open(\'f\', mode=\'w\').write(\'x\')"', ['(python)']), ("python3 - <<EOF\nopen('f','w').write('x')\nEOF", ['(python)']),
        ('bash <<EOF\ntouch f\nEOF', ['f']), ('bash <<< "touch f"', ['f']), ('echo "touch f" | bash', ['f']), ('echo "touch f" | cat', []),
        ('printf "cp a b\\n" | sh -s', ['b']), ('arr=(a b c); echo ${arr[@]}', []), ('echo $((1+2)) > n', ['n']),
        ('find . \\( -name a -o -name b \\) -fprint out', ['out']),
        ('cat <<EOF > a.txt\nx > not-a-file\nEOF\npython -c "open(\'f\', \'w\')" && echo hi >> b.txt', ['a.txt', '(python)', 'b.txt'])):
        bad += [f"shell_writes({command!r}) gave {shell_writes(command)!r}, wanted {want!r} (round 18)"] * (shell_writes(command) != want)
    # attack round 19: a > that compares, where the heredoc scan stopped, a program that is only asked something, what a
    # printf says, Python's open( with a call in its file argument, and the smaller forms (see the docstrings)
    for command, want in (
        ("n=3; if (( n > 0 )); then echo y; fi", []), ("echo $(( 5 > 3 ))", []), ("[[ b > a ]] && echo y", []), ("for ((i=3; i>0; i--)); do :; done", []),
        ("((a) > f)", ["f"]), ("(( n > 0 )) && echo hi > out", ["out"]), ("if [[ $a > $b ]]; then touch x; fi", ["x"]), ("(( n > 0", ["0"]),
        ("IFS=$'\\n\\t'\ncat > run.sh <<'EOF'\necho done > log.txt\nEOF", ["run.sh"]),
        ("x=`date`\ncat > run.sh <<'EOF'\necho done > log.txt\nEOF", ["run.sh"]),
        ("case x in x) :;; esac\ncat > run.sh <<'EOF'\necho done > log.txt\nEOF", ["run.sh"]),
        ("case x in x) cat > f <<EOF\necho hi > decoy\nEOF\n;; esac", ["f"]),
        ("cat <<\\EOF > run.sh\necho done > log.txt\nEOF", ["run.sh"]),
        ("cat <<A <<B > run.sh\nx\nA\necho done > log.txt\nB", ["run.sh"]),
        ("command -v bash >/dev/null && cat > run.sh <<'EOF'\necho done > log.txt\nEOF", ["run.sh"]),
        ("python3 --version; echo \"open('f','w')\" > t.py", ["t.py"]), ('bash --version | head -1; echo "touch x" > a.txt', ["a.txt"]),
        ("python3 -V; echo \"open('f','w')\"", []), ("command -V sh; echo touch x", []),
        ("printf '%s\\n' 'touch a1' 'touch a2' | sh", ["a1", "a2"]), ("printf 'touch %s\\n' b1 | sh", ["b1"]), ("echo -e 'touch c1\\ntouch c2' | bash", ["c1", "c2"]),
        ("printf 'touch 100%%\\n' | sh", ["100%"]), ("echo -n touch d1 | sh", ["d1"]), ("env echo 'touch e1' | sh", ["e1"]),
        ('python3 -c "with open(\\"o1.txt\\", \\"w\\") as f: f.write(1)"', ["(python)"]),
        ("python3 -c \"import os; open(os.path.join('d','o2.txt'), 'w').write('y')\"", ["(python)"]),
        ("python3 -c \"from pathlib import Path; Path('o3.txt').open('w').write('y')\"", ["(python)"]),
        ("python3 -c \"print(open('f').read())\"", []), ("python3 -c \"open('f', 'r'); print('w')\"", []),
        ("truncate --size 3 e1.txt", ["e1.txt"]), ("touch --reference ref.txt o6.txt", ["o6.txt"]), ('touch "w1\\$d.txt"', ["w1$d.txt"]),
        ("ls src >/dev/null</dev/null", []), ("ls nonexist 2> >(tee o7.log >&2)", ["o7.log"]), ("install -d a b c", []), ("echo hi > /dev/tty", []),
        ("echo hi > /dev/shm/x", ["/dev/shm/x"]), ("zip -r - src > o8.zip", ["o8.zip"]), ("wget -q -o o239.log -O o239.txt URL", ["o239.txt", "o239.log"]),
        ("bash -c -- 'touch f'", ["f"]), ("curl -sD h.txt -o b.txt URL", ["b.txt", "h.txt"]), ("touch $'a\\x41b.txt'", ["aAb.txt"]),
        ("rsync -a src/ me@host:/srv/x", []), ("rsync -a src/ dest/", ["dest/"]), ("cat<in>out", ["out"]), ("xargs -I{} xargs -I{} touch {}", ["(xargs)"]),
        # found by the round 19 attacker's own generator, run again on the fixed reader: a d in the value of -t is no -d,
        ("install -tdir2 c.txt", ["dir2"]), ("install -td a.txt", ["d"]), ("install -m755 -d a", []), ("install -dm755 a", []), ("install -vd x", []),
        ("install -gstaff f dir", ["dir"]), ("install -Dm644 a b", ["b"]), ("install --directory x", []), ("install --directory a b", []),
        # a body's closing line is the word alone (tabs before it for <<- only), and a line that ends in a backslash runs
        ("cat << E > w.log\n  E\necho hi > x.txt\nE", ["w.log"]), ("cat <<E > f\n\tE\necho x > g\nE", ["f"]), ("cat <<-E > f\n\tbody\n\tE\necho x > g", ["f", "g"]),
        ("cat <<-E > f\n  E\necho x > g\nE\ntouch h", ["f", "h"]), ("cat <<E > f\nit's\n  E\nE\ntouch h", ["f", "h"]), ("cat <<A <<-B > f\na\nA\n\tb\n\tB\ntouch z", ["f", "z"]),
        ("touch x \\", ["x"]), ("bash -c 'touch x' \\", ["x"]), ("echo hi > f \\", ["f"]), ("touch \\", [])):
        bad += [f"shell_writes({command!r}) gave {shell_writes(command)!r}, wanted {want!r} (round 19)"] * (shell_writes(command) != want)
    for text, want in (('touch "a\\$b" "c\\`d" "e\\\\f" "g\\nh"', ["touch", "a$b", "c`d", "e\\f", "g\\nh"]),
                       ("a$'b\\tc' $'\\x41\\101\\u00e9' x$y", ["ab\tc", "AAé", "x$y"]), ("a b \\", ["a", "b"]), ("a b\\", ["a", "b"]), ("\\", [])):
        bad += [f"shell_words({text!r}, bash=True) gave {shell_words(text, bash=True)!r}, wanted {want!r}"] * (shell_words(text, bash=True) != want)
    for words, want in ((["then", "A=1", "sudo", "-u", "me", "/bin/echo", "hi"], ("echo", ["hi"])), (["{", "time", "cat", "f"], ("cat", ["f"])),
                        (["command", "-v", "bash"], ("", [])), ([], ("", []))):
        bad += [f"program({words!r}) gave {program(words)!r}, wanted {want!r}"] * (program(words) != want)
    for words, want in ((["bash", "-lc", "touch f"], "touch f"), (["sh", "-c", "--", "a b"], "a b"), (["eval", "a", "b"], "a b"), (["bash", "x.sh"], None), (["cat", "-c", "x"], None)):
        bad += [f"shell_script({words!r}) gave {shell_script(words)!r}, wanted {want!r}"] * (shell_script(words) != want)
    try:
        shell_writes("xargs -I{} " * 8000 + "touch {}")
    except RecursionError:
        bad.append("shell_writes of 8,000 times `xargs -I{}` ended in RecursionError")
    for command, want in (("cat billing.py # other.py", [(["cat", "billing.py"], [], [], [])]), ("wc -l < a.txt", [(["wc", "-l"], [], ["a.txt"], [])]),
                          ("echo x<in>out 2>&1 <<< str", [(["echo", "x"], ["out"], ["in"], ["str"])]), ("grep '<' a >b", [(["grep", "<", "a"], ["b"], [], [])]),
                          ("(( a > b )) && [[ c < d ]]", [(["a", ">", "b"], [], [], []), (["[[", "c", "<", "d", "]]"], [], [], [])]),
                          ("ls 2> >", [(["ls"], [], [], [])]),
                          ("(cd x; ls) | tee 'a>b'", [(["cd", "x"], [], [], []), (["ls"], [], [], []), (["tee", "a>b"], [], [], [])]),
                          ("cat 'never closed", [(["cat", "'never", "closed"], [], [], [])])):
        got = [tuple(part[:4]) for part in shell_commands(command)[0]]
        bad += [f"shell_commands({command!r}) gave {got!r}, wanted {want!r}"] * (got != want)
    bad += ["shell_commands does not say that the words of a line with a quote never closed are a guess"] * (shell_commands("cat 'never closed")[0][0].sure is not False)
    for text, want in (("a; b", ["a", " b"]), ("a 'x;y' | b", ["a 'x;y' ", " b"]), ('a "x\\";y" && b || c', ['a "x\\";y" ', " b ", " c"]),
                       ("a \\\nb\nc", ["a b", "c"]), ("a # x; y\nb", ["a # x; y", "b"]), ("a & b &", ["a ", " b ", ""]), ("a >& b 2>&1", ["a >& b 2>&1"]),
                       ("", [""]), ("'never closed; b", ["'never closed", " b"])):
        bad += [f"commands({text!r}) gave {commands(text)!r}, wanted {want!r}"] * (commands(text) != want)
    return bad


def _event_cases(top: Path) -> list:
    """event() as a hook meets it: bytes on a real stdin, whatever the machine's setting; and transcript() on a path
    that is no plain file."""
    bad = []
    ask = [sys.executable, "-I", "-B", "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); import hookkit; "
           "print(json.dumps(hookkit.event()))", str(KITS)]
    plain = dict(os.environ, LC_ALL="C", LANG="C")
    for name, sent, want in (("a prompt with accents", '{"prompt": "caf\u00e9 \u65e5"}'.encode("utf-8"), {"prompt": "caf\u00e9 \u65e5"}),
                             ("a byte that is not UTF-8", b'{"prompt": "a\xffb"}', {}), ("half a letter", b'{"prompt": "\xc3"}', {}),
                             ("nothing", b"", {}), ("a list", b"[1]", {}), ("plain", b'{"a": 1}', {"a": 1})):
        for label, env in (("this machine's setting", None), ("LC_ALL=C", plain)):
            done = subprocess.run(ask, input=sent, capture_output=True, env=env)
            got = done.stdout.decode("ascii", "replace").strip()
            bad += [f"event(), {name}, {label}: printed {got[:60]!r} {done.stderr[-80:]!r}, wanted {json.dumps(want)!r}"] * (got != json.dumps(want))
    if os.name == "posix":
        done = subprocess.run(ask, capture_output=True, preexec_fn=lambda: os.close(0))
        bad += [f"event() with stdin closed: {done.stdout[:40]!r} {done.stderr[-80:]!r}, wanted {{}}"] * (done.stdout.strip() != b"{}")
    for name, path in (("a folder", top), ("no file", top / "none.jsonl"), ("an empty name", "")):
        bad += [f"transcript() of {name} gave rows"] * (transcript({"transcript_path": str(path)}) != [])
    if hasattr(os, "mkfifo"):                # in a child with a time limit: reading a pipe nobody writes to never returns
        os.mkfifo(top / "pipe.jsonl")        # (a device that never ends is not tried: a failing case would fill the memory)
        try:
            done = subprocess.run(ask[:4] + ["import sys; sys.path.insert(0, sys.argv[1]); import hookkit; "
                                             "print(hookkit.transcript({'transcript_path': sys.argv[2]}))", str(KITS), str(top / "pipe.jsonl")],
                                  capture_output=True, timeout=20).stdout.strip()
        except subprocess.TimeoutExpired:
            done = b"no answer in 20 s"
        bad += [f"transcript() of a pipe nobody writes to: {done!r}, wanted []"] * (done != b"[]")
        (top / "pipe.jsonl").unlink()
    (top / "rows.jsonl").write_bytes(b'{"a": 1}\nnot json\n[2]\n{"b": "\xff"}\n')
    bad += ["transcript() of a plain file lost a row or kept a line that is no object"] * (
        [sorted(row) for row in transcript({"transcript_path": str(top / "rows.jsonl")})] != [["a"], ["b"]])
    (top / "rows.jsonl").unlink()
    return bad


def _state_cases(top: Path) -> list:
    """State files where a clone or an archive can put anything: only a plain file is read, never waited on, never
    past the bound; a write replaces what is at the name and goes through nothing."""
    import threading
    bad, where = [], home(top)
    victim = top / "victim.txt"
    victim.write_text('{"mine": 1}', encoding="utf-8")

    def soon(what, call):                     # a call that must not wait: one that does is reported, not waited for
        box = []
        worker = threading.Thread(target=lambda: box.append(call()), daemon=True)
        worker.start()
        worker.join(10)
        if worker.is_alive():
            bad.append(f"{what}: still waiting after 10 seconds")
            return None
        return box[0]
    (where / "big.json").write_text('{"a": "' + "x" * 100 + '"}', encoding="utf-8")
    size = (where / "big.json").stat().st_size
    bad += ["a state file of exactly the bound was not read"] * (state_bytes(where / "big.json", size) is None)
    bad += ["a state file one byte over the bound was read"] * (state_bytes(where / "big.json", size - 1) is not None)
    bad += [f"MAX_STATE is {MAX_STATE}, not 16 MiB: the bound is pinned by its written number (attack round 10)"] * (
        MAX_STATE != 16 * 1024 * 1024)
    import tracemalloc
    with open(where / "vast.json", "wb") as out:          # 64 MB (a hole where the system has them): refused after the bound and
        out.seek(64 * 1024 * 1024)                        # one byte were read, not after the whole file was
        out.write(b" ")
    tracemalloc.start()
    got = state_bytes(where / "vast.json", 1024)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    (where / "vast.json").unlink()
    bad += [f"a state file far over the bound: read {got is not None}, {peak:,} bytes held where 1,025 are read"] * (got is not None or peak > 1024 * 1024)
    bad += ["a folder at a state file's name was read"] * (state_bytes(where) is not None or load(top, ".", {"d": 1}) != {"d": 1})
    if os.path.exists("/dev/null"):           # a device at the name itself (an archive unpacked by root can hold one)
        bad += ["a device was read as a state file"] * (state_bytes("/dev/null") is not None)
    bad += [f"MAX_NEST is {MAX_NEST}: the cases below, the C++ twin and three pieces' docstrings say 900"] * (MAX_NEST != 900)
    for depth, read in ((900, True), (901, False), (5_000, False), (100_000, False)):    # the bound is this module's own, and the
                                                                                         # cases name it as a number (round 8: 901 passed)
        (where / "deep.json").write_text("[" * depth + "]" * depth, encoding="utf-8")             # number, not the interpreter's
        bad += [f"state nested {depth:,} deep: read is {not read}, wanted {read}"] * ((load(top, "deep.json", ["d"]) != ["d"]) != read)
    wide = [{"k": [n]} for n in range(2_000)]         # many brackets and three levels: walked, and read
    (where / "deep.json").write_text(json.dumps(wide), encoding="utf-8")
    bad += ["state with many shallow items was taken for deep"] * (load(top, "deep.json", ["d"]) != wide)
    # a store of another KIND than its hook keeps is the default, so the hook's next save mends it (round 7)
    for held, default, want in (("[]", None, {}), ("5", None, {}), ('"x"', None, {}), ("null", None, {}), ("true", None, {}), ('{"a": 1}', None, {"a": 1}),
                                ('{"a": 1}', [], []), ("[1]", [], [1]), ("7", [], []), ("7", 0, 7), ("true", 0, 0), ("7.5", 0, 0), ('"x"', "", "x")):
        (where / "kind.json").write_text(held, encoding="utf-8")
        got = load(top, "kind.json", default)
        bad += [f"a store holding {held} read with the default {default!r} gave {got!r}, wanted {want!r}"] * (got != want or type(got) is not type(want))
    (where / "kind.json").unlink()
    if hasattr(os, "symlink") and os.name == "posix":     # no git, and `.claude` a link to a folder outside: no state there at all
        apart = Path(tempfile.mkdtemp())                  # not under the test repo: git must name no folder here
        arch, away = apart / "arch", apart / "away"
        arch.mkdir()
        away.mkdir()
        os.symlink(away, arch / ".claude")
        (away / "kept.json").write_text('{"theirs": 1}', encoding="utf-8")
        ghosts = []
        try:
            save(arch, "state.json", {"x": 1})
        except OSError:
            ghosts.append("refused")
        swallowed({"cwd": str(arch)}, ValueError("x"))
        bad += [f"with `.claude` a link and no git, state was written or read through it: {ghosts} {sorted(x.name for x in away.iterdir())} {load(arch, 'kept.json')}"] * (
            ghosts != ["refused"] or sorted(x.name for x in away.iterdir()) != ["kept.json"] or load(arch, "kept.json") != {} or home(arch) != arch / ".claude")
        os.unlink(arch / ".claude")                       # a folder of its own in the same place: kept and read as ever
        save(arch, "state.json", {"x": 1})
        bad += ["with a `.claude` of its own and no git, state was not kept"] * (load(arch, "state.json") != {"x": 1} or own_home(arch) != arch / ".claude")
        shutil.rmtree(apart, ignore_errors=True)
    bad += ["nested() miscounts a level"] * (nested([[]], most=1) is not True or nested([[]], most=2) or nested({"a": {"b": 1}}, most=2)
                                              or nested({"a": {"b": {}}}, most=2) is not True or nested("[[[[", most=1) or nested([[[]]], "[[[]]]", 3))
    # Found by planted bugs nothing caught (2026-12-04): the text may be bytes (reflex and synapse give the file's own);
    # text with few brackets is believed without walking the value; prompt() had no case of its own here; put() must
    # say when it could not write.
    bad += ["nested() cannot count the brackets of bytes"] * (nested([[[]]], b"[[[]]]", 3) or nested([[[[]]]], b"[[[[]]]]", 3) is not True)
    bad += ["nested() walked a value its text already cleared"] * nested([[[[[]]]]], "[]", 2)
    bad += [f"prompt() of {ask!r} gave {prompt(ask)!r}, wanted {want!r}"
            for ask, want in (({"prompt": "hi"}, "hi"), ({"prompt": ["hi"]}, ""), ({"prompt": 5}, ""), ({}, ""), ({"prompt": None}, ""),
                              ({"prompt": "<system-reminder>x</system-reminder>go"}, "go")) if prompt(ask) != want]
    bad += ["nested() of a shallow value is not False"] * (nested([[]], most=2) is not False)
    full = Path(tempfile.mkdtemp())
    put(str(full / "named.json"), "[1]")                           # a place given as text
    try:
        (full / "to-named.json").symlink_to(full / "named.json")
    except OSError:                                                # no links for this user (Windows without the right)
        pass
    flags = {name: getattr(os, name) for name in ("O_NOFOLLOW", "O_NONBLOCK") if hasattr(os, name)}
    for name in flags:                                             # Windows has neither flag: played here by taking away the
        delattr(os, name)                                          # ones this system has (the first writing of this case read
    try:                                                           # os.O_NOFOLLOW itself, and so failed on Windows only)
        bad += [f"with no O_NOFOLLOW a plain state file read {state_bytes(full / 'named.json')!r} and a link to it {state_bytes(full / 'to-named.json')!r}"] * (
            state_bytes(full / "named.json") != b"[1]" or (full / "to-named.json").is_symlink() and state_bytes(full / "to-named.json") is not None)
    finally:
        for name, value in flags.items():
            setattr(os, name, value)
    (full / "to-named.json").unlink(missing_ok=True)
    (full / "named.json").unlink()
    (full / "taken.json" / "inside").mkdir(parents=True)            # a folder that is not empty: nothing can be moved onto it
    try:
        put(full / "taken.json", "{}")
        bad += ["put() onto a folder said nothing"]
    except OSError:
        pass
    bad += [f"put() left its unfinished file behind: {sorted(x.name for x in full.iterdir())}"] * (sorted(x.name for x in full.iterdir()) != ["taken.json"])
    shutil.rmtree(full, ignore_errors=True)
    for depth, read in ((900, True), (901, False), (100_000, False)):
        kept, sys.stdin = sys.stdin, io.StringIO('{"prompt": "hi", "x": ' + "[" * (depth - 1) + "]" * (depth - 1) + "}")
        try:
            got = event()
        except Exception as error:               # noqa: BLE001 - RecursionError on an older interpreter is the fault
            got = repr(error)
        finally:
            sys.stdin = kept
        bad += [f"an event nested {depth:,} deep: got {str(got)[:40]!r}, wanted it {'read' if read else 'as {}'}"] * (
            (isinstance(got, dict) and got.get("prompt") == "hi") != read or (not read and got != {}))
    if hasattr(os, "symlink"):
        try:
            os.symlink(victim, where / "linked.json")
        except OSError:
            pass
        else:
            bad += ["a state file that is a link was read"] * (load(top, "linked.json", {"d": 1}) != {"d": 1})
            save(top, "linked.json", {"new": 1})
            bad += ["save wrote through a link at the state file's name"] * (
                victim.read_text(encoding="utf-8") != '{"mine": 1}' or (where / "linked.json").is_symlink() or load(top, "linked.json") != {"new": 1})
            if os.path.exists("/dev/zero"):
                os.symlink("/dev/zero", where / "endless.json")
                bad += ["a state file that is a link to an endless device was read"] * (soon("load of a link to /dev/zero", lambda: load(top, "endless.json", {"d": 1})) != {"d": 1})
            (where / ERRORS).unlink(missing_ok=True)
            os.symlink(victim, where / ERRORS)
            swallowed({"cwd": str(top), "hook_event_name": "Stop"}, ValueError("through a link"))
            bad += ["the error file was written through a link, or the error was lost"] * (
                victim.read_text(encoding="utf-8") != '{"mine": 1}' or "through a link" not in (state_bytes(where / ERRORS) or b"").decode())
    if hasattr(os, "mkfifo"):
        os.mkfifo(where / "pipe.json")
        bad += ["a pipe at a state file's name was read"] * (soon("load of a pipe", lambda: load(top, "pipe.json", {"d": 1})) != {"d": 1})
        soon("save over a pipe", lambda: save(top, "pipe.json", {"new": 2}))
        bad += ["save did not replace a pipe at the state file's name"] * (load(top, "pipe.json") != {"new": 2})
    base = Path(tempfile.mkdtemp())                       # a checkout whose folder does not exist: nothing is made (attack round 10)
    missing = base / "gone" / "checkout"
    swallowed({"cwd": str(missing), "hook_event_name": "Stop"}, ValueError("no folder"))
    try:
        save(missing, "state.json", {"x": 1})
        refused = False
    except OSError:
        refused = True
    bad += ["state was made for a checkout whose folder does not exist"] * ((base / "gone").exists() or not refused
                                                                          or load(missing, "state.json") != {})
    shutil.rmtree(base, ignore_errors=True)
    left = sorted(x.name for x in where.iterdir() if x.name.endswith(".tmp"))
    return bad + [f"a temporary file was left in the state folder: {left}"] * bool(left)


def _exclude_cases() -> list:
    """exclude(): the clone's own ignore list is a file lines are added to (attack round 8: no case at all)."""
    bad, top, out = [], sandbox(), Path(tempfile.mkdtemp(prefix="hookkit-"))
    try:
        listed = top / ".git" / "info" / "exclude"
        listed.parent.mkdir(exist_ok=True)
        listed.write_bytes(b"# caf\xe9 in another encoding\nbuild/")       # not UTF-8, and its last line left open
        os.chmod(listed, 0o644)
        exclude(top, ".state/")
        exclude(top, ".state/")                          # git ignores it now: not added twice
        bad += [f"exclude() did not keep a list that is not UTF-8 byte for byte and add its line once: {listed.read_bytes()!r}"] * (
            listed.read_bytes() != b"# caf\xe9 in another encoding\nbuild/\n.state/\n")
        bad += ["exclude() changed the mode of the list"] * (os.name == "posix" and listed.stat().st_mode & 0o777 != 0o644)
        bad += [f"exclude() left a file beside the list: {sorted(x.name for x in listed.parent.iterdir())}"] * (
            [x.name for x in listed.parent.iterdir()] != ["exclude"])
        listed.unlink()
        if hasattr(os, "mkfifo"):                        # a pipe where the list goes: git would wait on it (attack round 10)
            os.mkfifo(listed)
            code = "import sys; sys.path.insert(0, sys.argv[1]); import hookkit, pathlib; hookkit.exclude(pathlib.Path(sys.argv[2]), 'piped/')"
            try:                                         # in a child with a time limit: the child can wait, the selftest cannot
                subprocess.run([sys.executable, "-I", "-B", "-c", code, str(KITS), str(top)], capture_output=True,
                               timeout=20, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                bad.append("exclude() waited on a pipe where its list goes")
                try:                                     # a git that waits on the pipe is released by a writer
                    os.close(os.open(listed, os.O_WRONLY | os.O_NONBLOCK))
                except OSError:
                    pass
            listed.unlink(missing_ok=True)
        exclude(top, "made/")                            # no list yet: made
        bad += ["exclude() did not make a list where there was none"] * (not listed.is_file() or listed.read_bytes() != b"made/\n")
        theirs = out / "theirs.txt"
        for plant in (os.link, os.symlink):              # a second name of a file elsewhere, then a link to it
            theirs.write_bytes(b"theirs\n")
            listed.unlink(missing_ok=True)
            try:
                plant(theirs, listed)
            except (OSError, AttributeError, NotImplementedError):
                continue
            exclude(top, "planted/")
            bad += [f"exclude() wrote into a file outside the checkout through {plant.__name__}"] * (theirs.read_bytes() != b"theirs\n")
            bad += ["exclude() added to a list that is a link"] * (plant is os.symlink and not listed.is_symlink())
        listed.unlink(missing_ok=True)
        listed.mkdir()
        exclude(top, "folder/")                          # a folder where the list goes: nothing, and no error
        listed.rmdir()
        exclude(out, "nowhere/")                         # no git: nothing
        bad += ["exclude() wrote where there is no git"] * (sorted(x.name for x in out.iterdir()) != ["theirs.txt"])
        full = out / "enc"
        full.mkdir()
        try:
            put(full / "st.json", "x\ud800")             # text that cannot be written as UTF-8: an error, and nothing left behind
            bad += ["put() of text that is not UTF-8 said nothing"]
        except ValueError:
            pass
        bad += [f"put() left its unfinished file behind after text it could not write: {sorted(x.name for x in full.iterdir())}"] * bool(list(full.iterdir()))
        put(full / "raw.bin", b"\xff\x00raw")
        bad += ["put() did not write bytes as they are"] * ((full / "raw.bin").read_bytes() != b"\xff\x00raw")
    finally:
        shutil.rmtree(top, ignore_errors=True)
        shutil.rmtree(out, ignore_errors=True)
    return bad


def _path_cases() -> list:
    """In GithubMaster (this file in loadout/kits): no file under loadout puts a folder it found by NAME above itself
    ahead of the standard library. An installed hook did, with `sys.path[:0] = [here] + [the folder named kits above]`:
    in a checkout named kits, or kept below a folder of that name, a file there named like a module of the standard
    library (bisect.py) ended every prompt with a traceback, or was run (attack round 11). The form now: this folder
    first, and only where hookkit.py is not beside the file (in GithubMaster) the folder above, added after the
    standard library. Nothing to check where the kit is installed."""
    loadout = Path(__file__).resolve().parent.parent
    if loadout.name != "loadout" or not (loadout / "settings_merge.py").is_file():
        return []
    ahead = re.compile(r"^[ \t]*sys\.path\[:0\][^\n]*\[str\(p[^\n]*\bfor p in [^\n]*parents", re.M)      # the form that takes "no such folder": a hook's
    bad = []
    for path in sorted(loadout.rglob("*.py")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if ahead.search(text):
            bad.append(f"{path.relative_to(loadout).as_posix()} puts a folder found above it ahead of the standard library")
        # ... and a file that is copied to .claude/hooks (it puts its own folder first) asks for a folder above it only where it
        # is NOT such a copy. "hookkit.py is not beside me" was the test, which is also true of half an install: with the
        # kit's file or a part gone, the folder named kits or loadout above the checkout was asked and a file there was
        # run at every event (attack round 12; seven house hooks asked for `loadout` with no test at all, the failure
        # round 10 found in two files). Read as text: the line that asks is top-level, or stands under the line that tests.
        if path.name != "install.py" and path != Path(__file__).resolve() and "\nsys.path[:0] = [str(HERE)" in text:     # this folder first: a file that is copied
            for line in text.splitlines():
                asks = '(HERE / "hookkit.py").is_file()' in line or (line[:1].strip() and line[:1] != "#" and (
                    ".parents if p.name ==" in line or (line.startswith("sys.path") and "HERE.parents[" in line)))
                if asks and "HERE.parent.name" not in line:
                    bad.append(f"{path.relative_to(loadout).as_posix()} asks for a folder above it without testing that it is no installed copy: {line.strip()[:70]}")
    return bad[:5]


def _part_cases() -> list:
    """In GithubMaster: a file that takes a part with part() uses it inside functions only. At a file's top level
    `part.NAME` runs before run() can catch anything, so a part cut short at the end of a line (it loads, and lacks
    the name) would end the hook in a traceback again. Also here: what part() does with a part that is cut short,
    is no text, raises, or ends the process, as a hook and not as one."""
    import ast
    import subprocess
    import tempfile
    loadout, bad = Path(__file__).resolve().parent.parent, []
    for path in sorted(loadout.rglob("*.py")) if loadout.name == "loadout" and (loadout / "settings_merge.py").is_file() else []:
        try:
            text = path.read_text(encoding="utf-8")
            names = set(re.findall(r"^(\w+) = kit\.part\(", text, re.M))
            tree = ast.parse(text) if names else None
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        inside = {id(n) for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                  for stmt in f.body for n in ast.walk(stmt)} if names else set()
        bad += [f"{path.relative_to(loadout).as_posix()}:{n.lineno} uses {n.value.id}.{n.attr} at the file's top level: a part is used inside functions"
                for n in (ast.walk(tree) if names else []) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
                and n.value.id in names and id(n) not in inside]
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q", str(top)], capture_output=True, timeout=60)
        code = ("import sys; sys.path[:0] = [sys.argv[1]]; sys.path.append(sys.argv[2]); import hookkit; "
                "mod = hookkit.part('partx', sys.argv[3] == 'hook'); print('LOADED', mod.OK)")
        for label, body, raised in (("sound", b"OK = 7\n", ""), ("cut short", b"def f(:\n", "SyntaxError"), ("no text", b"\xff\xfe", "SyntaxError"),
                                    ("raises", b"raise RuntimeError('x')\n", "RuntimeError"), ("ends with code 2", b"raise SystemExit(2)\n", "SystemExit"),
                                    ("gone", None, "ModuleNotFoundError")):
            (top / "partx.py").unlink(missing_ok=True)
            if body is not None:
                (top / "partx.py").write_bytes(body)
            for how in ("hook", "tool"):
                (home(top) / ERRORS).unlink(missing_ok=True)
                child = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code, str(top), str(Path(__file__).resolve().parent), how],
                                       input=json.dumps({"cwd": str(top), "hook_event_name": "UserPromptSubmit"}).encode(), capture_output=True, timeout=60)
                out, err = child.stdout.decode("utf-8", "replace"), child.stderr.decode("utf-8", "replace")
                logged = (home(top) / ERRORS).read_text(encoding="utf-8") if (home(top) / ERRORS).is_file() else ""
                if not raised:
                    ok = child.returncode == 0 and out.strip() == "LOADED 7" and not err and not logged
                elif how == "hook":                      # silence, 0, and one line that names the part and the reason
                    ok = child.returncode == 0 and not out and not err and logged.count("\n") == 1 and "partx.py" in logged and raised in logged
                else:                                    # not a hook: the error as it is
                    ok = child.returncode != 0 and not out and not logged and (raised in err or raised == "SystemExit")
                bad += [f"part() of a part that is {label}, as a {how}: ended {child.returncode}, said {out[:40]!r} / {err[-80:]!r}, logged {logged[:120]!r}"] * (not ok)
    return bad[:6]


def _words_cases() -> list:
    """shell_words against shlex.split (attack round 10): every text of up to 6 characters made of a letter, a space,
    a single quote, a double quote, a backslash, a newline and a `>`: the same words, or both raise ValueError. Then
    the classes the seven do not reach (tab, CR, form feed, vertical tab) and some quoting by hand."""
    import itertools
    import shlex
    bad = []
    for size in range(7):
        for pick in itertools.product(["a", " ", "'", '"', "\\", "\n", ">"], repeat=size):
            text = "".join(pick)
            try:
                want = shlex.split(text, posix=True)
            except ValueError:
                want = None
            try:
                got = shell_words(text)
            except ValueError:
                got = None
            if got != want:
                bad.append(f"shell_words({text!r}) gave {got!r}, shlex.split gave {want!r}")
                if len(bad) >= 5:
                    return bad
    for text, want in (("a\tb\rc", ["a", "b", "c"]), ("a\x0cb", ["a\x0cb"]), ("a\x0bb", ["a\x0bb"]),
                       ("'' a", ["", "a"]), ('"a\\"b\\\\c\\d"', ['a"b\\c\\d']), ("a\\ b", ["a b"]), ("'a\\'", ["a\\"]),
                       ("x\\\ny", ["x\ny"]), ("a\"b'", None)):
        try:
            got = shell_words(text)
        except ValueError:
            got = None
        bad += [f"shell_words({text!r}) gave {got!r}, wanted {want!r}"] * (got != want)
    return bad


TIMED_LIMIT = 240      # seconds the timed cases may take in all (attack round 10): a call still running then is reported. 60 was not enough on a machine with twice as many busy processes as processors (attack round 12)


def timed_child() -> None:
    """The timed cases of the selftest, run by _timed_cases in a child process (attack round 10): the heavy prompts of
    from_person, the heavy texts of the shell functions, and the growth table, in which each function that takes text
    of any size is run on each shape at 100,000 and at 400,000 characters. A call fails when the long one takes over
    0.3 s and more than 8 times the short one; the smaller of two timings of the long call counts, so a pause of the
    machine is not a failure. What is timed is this process's own processor time, not the clock on the wall: with
    eight busy processes on four processors every run of the selftest failed on a function that is in step (attack
    round 12). Prints "start <label>" before each timed call and "bad: <problem>" for each problem."""
    import time

    def mark(label):
        print("start " + label, flush=True)

    def timed(run):
        began = time.process_time()
        run()
        return time.process_time() - began

    mark("from_person heavy prompts")
    heavy = ["<wakeX" * 40_000 + "<wake></wake>" * 20_000, "<wake></wake>" * 80_000, "<wake" * 100_000 + "></wake>" * 100_000,
             "<wa" * 50_000 + "<wake>x</wake>" + "ke>" * 50_000 + "</wake>"]
    sizes = []
    took = timed(lambda: sizes.extend(len(from_person(text)) for text in heavy))
    if took > 5:
        print(f"bad: from_person took {took:.1f} s on four prompts of up to 1.3 MB: its cost is not in step with the text")
    if sizes != [240_000, 0, 0, 149_997]:
        print(f"bad: the four heavy prompts left {sizes}, not [240000, 0, 0, 149997]")
    shell_heavy = (("20,000 heredocs", lambda: heredocs("<<A\nx\nA\n" * 20_000)), ("125,000 heredocs", lambda: heredocs("<<A\nx\nA\n" * 125_000)),
                   ("a heredoc never closed and 500,000 lines", lambda: heredocs("<<A\n" + "x\n" * 500_000)),
                   ("500,000 times <<", lambda: heredocs("<<" * 500_000)),
                   ("40,000 times open(x,", lambda: py_writes("open(x," * 40_000)), ("200,000 times open(", lambda: py_writes("open(" * 200_000)),
                   ("open( and 500,000 commas", lambda: py_writes("open(" + ", " * 500_000)),
                   ("shell_writes of 20,000 heredocs", lambda: shell_writes("<<A\nx\nA\n" * 20_000)),
                   ("shell_writes of python and 40,000 times open(x,", lambda: shell_writes("python " + "open(x," * 40_000)),
                   ("shell_writes of 200,000 ( and )", lambda: shell_writes("(" * 200_000 + ")" * 200_000)),
                   ("shell_writes of 100,000 times `if x; then (touch f); fi`", lambda: shell_writes("if x; then (touch f); fi\n" * 100_000)),
                   ("shell_writes of 100,000 quoted signs", lambda: shell_writes("grep '>' a '<' " * 100_000)),
                   ("shell_writes of 3 shells each fed 20,000 heredocs", lambda: shell_writes("bash\nsh\nzsh\n" + "cat <<A\ntouch x\nA\n" * 20_000)),
                   ("shell_writes of 50,000 echoes into a shell", lambda: shell_writes("echo touch x\n" * 50_000 + "bash")),
                   ("shell_writes of a cluster of 400,000 letters", lambda: shell_writes("curl -" + "f" * 400_000 + "o f u; cp -" + "r" * 400_000 + "t d a")),
                   ("shell_writes of 100,000 keywords", lambda: shell_writes("then " * 100_000 + "touch f")))
    for label, run in shell_heavy:                        # each is under 0.2 s when the cost is in step; the old code took 13 s to minutes
        mark(label)
        took = timed(run)
        if took > 5:
            print(f"bad: {label} took {took:.1f} s: the cost is not in step with the command")
    shapes = [("a long word after echo", lambda n: "echo " + "a" * n)]
    shapes += [(f"a run of {char!r}", lambda n, char=char: char * n) for char in "><\"'\\(;|&$\n"]
    shapes += [("<<A and a newline, repeated", lambda n: "<<A\n" * (n // 4)),
               ("a closed heredoc, repeated", lambda n: "<<A\nx\nA\n" * (n // 8)),
               ("open(x, repeated", lambda n: "open(x," * (n // 7)),
               ("an unclosed double quote before a long run", lambda n: 'echo "' + "a" * n),
               ("an unclosed single quote before a long run", lambda n: "echo '" + "a" * n)]
    # attack round 11: quotes, comments, arithmetic, ${ } and a substitution in quotes: the heredoc scan's stacks
    shapes += [("a closed double-quoted string holding <<A, repeated", lambda n: '"<<A"\n' * (n // 6)),
               ("a comment holding <<A, repeated", lambda n: "# <<A\n" * (n // 6)),
               ("(( and no )), repeated", lambda n: "((\n" * (n // 3)),
               ("$((1<<2)), repeated", lambda n: "$((1<<2))\n" * (n // 11)),
               ("a heredoc in $( in double quotes, repeated", lambda n: '"$(cat <<A\nx\nA\n)"\n' * (n // 20)),
               ("${x}, repeated", lambda n: "${x} " * (n // 4)),
               ("an unclosed $( before a long run", lambda n: "$(" + "a" * n),
               ("a backtick before a long run", lambda n: "`" + "a" * n)]
    # attack round 11: a redirect sign glued to a word, after quotes, after escapes: the pass that sets them apart
    shapes += [("a> repeated", lambda n: "a>" * (n // 2)), ("'a'> repeated", lambda n: "'a'>" * (n // 4)),
               ("a word and a space, repeated, then a sign", lambda n: "a " * (n // 2) + ">f"),
               ("an unclosed double quote, escaped quotes, a sign", lambda n: '"' + '\\"' * (n // 2) + ">f"),
               ("escaped characters, then a sign", lambda n: "\\a" * (n // 2) + ">f"),
               ("a digit and a sign, repeated", lambda n: "2>" * (n // 2)),
               ("a comment, repeated", lambda n: "a #b\n" * (n // 5)), ("# and a space, repeated", lambda n: "# " * (n // 2)),
               ("find and -exec, repeated", lambda n: "find " + "-exec " * (n // 6)), ("find and -exec x ;, repeated", lambda n: "find " + "-exec cp a b ';' " * (n // 17)),
               ("a wrapper, repeated", lambda n: "sudo " * (n // 5) + "touch x"), ("an assignment, repeated", lambda n: "A=1 " * (n // 4) + "touch x"),
               ("a shell in a shell", lambda n: "sh -c " * (n // 6) + "x"), ("a backslash and a line end, repeated", lambda n: "\\\n" * (n // 2)),
               ("a quote never closed, then separators", lambda n: '"' + ";" * n), ("$' never closed, repeated", lambda n: "$'a\\'" * (n // 5)),
               ("separators in quotes, repeated", lambda n: "';' " * (n // 4)), ("tar and f, repeated", lambda n: "tar c " + "-f " * (n // 3)),
               ("sort and -o, repeated", lambda n: "sort " + "-o " * (n // 3)), ("xargs and options, repeated", lambda n: "xargs " + "-n " * (n // 3))]
    calls = [("shell_writes", shell_writes), ("heredocs", heredocs), ("py_writes", py_writes),
             ("lines", lambda text: lines("Bash", {"command": text})),
             ("block_writes", lambda text: block_writes({"name": "Bash", "input": {"command": text}})),
             ("from_person", from_person), ("machine_left", machine_left),
             ("command", lambda text: command({"tool_input": {"command": text}})), ("nested", lambda text: nested([1], text))]
    for name, call in calls:
        for shape, make in shapes:
            label = f"{name} on {shape}"
            mark(label)
            text = make(400_000)
            long = timed(lambda: call(text))
            if long > 0.3:
                mark(label + ", the short text")
                short = timed(lambda: call(make(100_000)))
                if long > 8 * short:
                    mark(label + ", the long text again")
                    long = min(long, timed(lambda: call(text)))
                    if long > 0.3 and long > 8 * short:
                        print(f"bad: {label}: {long:.2f} s on 400,000 characters and {short:.3f} s on 100,000: "
                              "the cost is not in step with the text")


def _timed_cases() -> list:
    """timed_child, run in a child process that is stopped after TIMED_LIMIT seconds (attack round 10): a call that never
    returns is reported with the label it stopped at, and the selftest goes on to its report instead of waiting."""
    import subprocess
    code = "import sys; sys.path.insert(0, sys.argv[1]); import hookkit; hookkit.timed_child()"
    try:
        done = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(KITS)], capture_output=True,
                              timeout=TIMED_LIMIT, stdin=subprocess.DEVNULL)
        out, late = done.stdout, []
        if done.returncode:
            late = [f"the timed cases ended with {done.returncode}: {done.stderr.decode('utf-8', 'replace')[-300:]!r}"]
    except subprocess.TimeoutExpired as stopped:
        out = stopped.stdout or b""
        started = [line for line in out.decode("utf-8", "replace").splitlines() if line.startswith("start ")]
        late = [f"the timed cases did not finish in {TIMED_LIMIT} s: still in {started[-1][6:] if started else 'the start'}"]
    return [line[5:] for line in out.decode("utf-8", "replace").splitlines() if line.startswith("bad: ")] + late


def _left_cases() -> list:
    """What a selftest makes is gone when its process ends: scratch() and sandbox(), the folders of a process it
    started too, and the temp folder it was given holds nothing afterwards."""
    given = Path(tempfile.mkdtemp(prefix="given-"))
    code = ("import subprocess, sys, tempfile\n"
            f"sys.path[:0] = [{str(Path(__file__).resolve().parent)!r}]\n"
            "import hookkit as kit\n"
            "top = kit.sandbox()\n"                       # before scratch(): its own folder, swept all the same
            "root = kit.scratch()\n"
            "assert kit.scratch() == root\n"
            "a, b = tempfile.mkdtemp(), kit.sandbox()\n"
            "c = subprocess.run([sys.executable, '-c', 'import tempfile; print(tempfile.mkdtemp())'], capture_output=True, text=True).stdout.strip()\n"
            "print(top); print(root); print(a); print(b); print(c)\n")
    done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=120,
                          env={**os.environ, "TMPDIR": str(given), "TEMP": str(given), "TMP": str(given)})
    made = [Path(line) for line in done.stdout.splitlines()]
    bad = [f"the scratch child failed: {done.stderr[-200:]!r}"] * (done.returncode != 0 or len(made) != 5)
    if not bad:
        top, root_, inner = made[0], made[1], made[2:]
        bad += [f"scratch() is not one folder that holds what is made after it: {made}"] * (
            top.parent != given or root_.parent != given or any(root_ not in path.parents for path in inner))
        left = sorted(q.name for q in given.iterdir())
        if left and os.name == "nt":                     # a file another process still holds cannot be removed there
            print(f"hookkit: NOT HELD here: a selftest's folders were left behind: {left}", file=sys.stderr)
        else:
            bad += [f"a selftest's folders were left behind: {left}"] * bool(left)
    shutil.rmtree(given, ignore_errors=True)
    return bad


def _return_cases() -> list:
    """A checkout in a folder whose name ends in a carriage return, beside one of the same name without it, and one
    with a carriage return inside its name beside one with a line feed there: each is its own, state goes into its
    own git folder, and the neighbour gains nothing."""
    both, bad = Path(tempfile.mkdtemp(prefix="return-")), []
    names = ("proj", "proj\r", "a\rb", "a\nb")
    try:
        for name in names:
            (both / name).mkdir()
            git(both / name, "init", "-q")
        if sorted(os.listdir(both)) != sorted(names) or not all((both / name / ".git").is_dir() for name in names):
            raise OSError("this system keeps no folder with a carriage return in its name")
    except (OSError, ValueError):
        print("hookkit: NOT RUN here: a checkout in a folder with a carriage return in its name", file=sys.stderr)
        shutil.rmtree(both, ignore_errors=True)
        return bad

    def held(folder: Path) -> list:
        return sorted(str(q.relative_to(folder)) for q in folder.rglob("*"))
    for mine, other in (("proj\r", "proj"), ("a\rb", "a\nb"), ("a\nb", "a\rb"), ("proj", "proj\r")):
        before = held(both / other / ".git")
        top = root({"cwd": str(both / mine)})
        bad += [f"root() of the checkout {mine!r} gave {str(top)!r}"] * (os.path.realpath(top) != os.path.realpath(both / mine))
        bad += [f"home() of the checkout {mine!r} gave {str(home(top))!r}"] * (os.path.realpath(home(top)) != os.path.realpath(both / mine / ".git"))
        save(top, "hookkit-test.json", {"mine": mine})
        exclude(top, ".claude/x.json")
        bad += [f"state of the checkout {mine!r} is not in its own git folder"] * (
            not (both / mine / ".git" / "hookkit-test.json").is_file() or load(top, "hookkit-test.json") != {"mine": mine})
        bad += [f"the neighbour {other!r} of {mine!r} gained {sorted(set(held(both / other / '.git')) - set(before))}"] * (
            held(both / other / ".git") != before)
        bad += [f"the line hidden from git in {mine!r} went elsewhere"] * (
            b".claude/x.json" not in (both / mine / ".git" / "info" / "exclude").read_bytes())
    # From a linked worktree git names the list by its WHOLE path, the checkout's name in it: read as text, the line
    # went into the neighbour's list (found by putting the text reading back: the cases above did not see it).
    git(both / "a\rb", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-verify", "--allow-empty", "-m", "c")
    git(both / "a\rb", "worktree", "add", "-q", "--detach", str(both / "tree"))
    exclude(root({"cwd": str(both / "tree")}), ".claude/y.json")
    bad += ["the line a worktree hides from git went to the neighbour of its repository, or nowhere"] * (
        b".claude/y.json" not in (both / "a\rb" / ".git" / "info" / "exclude").read_bytes()
        or b".claude/y.json" in (both / "a\nb" / ".git" / "info" / "exclude").read_bytes())
    shutil.rmtree(both, ignore_errors=True)
    return bad


def _named_cases() -> list:
    """git's answer is the path it printed, less ONE line end. A checkout in a folder whose name ends in a space, beside
    one of the same name without it: state goes into its own git folder, and its neighbour gains nothing. The same
    where it is the GIT folder whose name ends in a space (git init --separate-git-dir; git 2.43 prints the space)."""
    cr = "" if os.name == "nt" else "\r"                # Windows alone drops a carriage return before the line feed
    bad = [f"named({text!r}) gave {named(text)!r}, wanted {want!r}" for text, want in (
        (b"/a/proj\n", "/a/proj"), (b"/a/proj \n", "/a/proj "), (b" /a\n", " /a"), (b"/a\n\n", "/a\n"), (b"/a", "/a"), (b"", ""),
        (b"\n", ""), (b"/a/proj\r\n", "/a/proj" + cr), (b"/a\rb\n", "/a\rb"), (b"/a\r\r\n", "/a\r" + cr), (b"/a\r", "/a\r"),
        (b"/a/caf\xc3\xa9\n", "/a/caf\u00e9"))
        if named(text) != want]
    if os.name != "nt":
        bad += ["named() did not keep a name that is no UTF-8 as the name it is"] * (os.fsencode(named(b"/a/\xff\n")) != b"/a/\xff")
    bad += _return_cases()
    both = Path(tempfile.mkdtemp(prefix="named-"))
    try:
        for name in ("proj", "proj ", "store", "work"):
            (both / name).mkdir()
        git(both / "proj", "init", "-q")
        git(both / "proj ", "init", "-q")
        git(both / "work", "init", "-q", "--separate-git-dir", str(both / "store "))
        if sorted(os.listdir(both)) != ["proj", "proj ", "store", "store ", "work"] or not (both / "proj " / ".git").is_dir():
            raise OSError("this system keeps no folder whose name ends in a space")
    except OSError:
        print("hookkit: NOT RUN here: a checkout in a folder whose name ends in a space", file=sys.stderr)
        shutil.rmtree(both, ignore_errors=True)
        return bad

    def held(folder: Path) -> list:
        return sorted(str(q.relative_to(folder)) for q in folder.rglob("*"))
    before = held(both / "proj" / ".git")
    top = root({"cwd": str(both / "proj ")})
    bad += [f"root() of a checkout whose name ends in a space gave {str(top)!r}"] * (top.resolve() != (both / "proj ").resolve())
    bad += [f"home() of it gave {str(home(top))!r}"] * (home(top).resolve() != (both / "proj " / ".git").resolve())
    save(top, "hookkit-test.json", {"a": 1})
    exclude(top, ".claude/x.json")
    bad += ["state of a checkout whose name ends in a space is not in its own git folder"] * (
        not (both / "proj " / ".git" / "hookkit-test.json").is_file() or load(top, "hookkit-test.json") != {"a": 1})
    bad += [f"its neighbour's git folder gained {sorted(set(held(both / 'proj' / '.git')) - set(before))}"] * (held(both / "proj" / ".git") != before)
    bad += ["the line hidden from git went to the neighbour, or nowhere"] * (
        b".claude/x.json" not in (both / "proj " / ".git" / "info" / "exclude").read_bytes())
    top = root({"cwd": str(both / "work")})
    bad += [f"home() of a checkout whose git folder's name ends in a space gave {str(home(top))!r}"] * (home(top).resolve() != (both / "store ").resolve())
    save(top, "hookkit-test.json", {"a": 2})
    bad += [f"its state went to the neighbour of its git folder: {held(both / 'store')}"] * (
        bool(held(both / "store")) or not (both / "store " / "hookkit-test.json").is_file())
    shutil.rmtree(both, ignore_errors=True)
    return bad


def selftest() -> int:
    scratch()
    top = sandbox()
    bad = ["sandbox has no commit"] * (not git(top, "log", "--oneline").strip())
    bad += ["root did not find the checkout"] * (root({"cwd": str(top)}).resolve() != top.resolve())
    bad += ["home is not the git folder"] * (home(top).name != ".git")
    save(top, "hookkit-test.json", {"a": 1})
    bad += ["state did not round-trip"] * (load(top, "hookkit-test.json") != {"a": 1})
    try:
        save(top, "hookkit-test.json", {"a": float("nan")})
        bad += ["save wrote a value that is no JSON (NaN)"]
    except ValueError:
        bad += ["save refused NaN after it had changed the state"] * (load(top, "hookkit-test.json") != {"a": 1})
    deep = []
    for _ in range(MAX_NEST + 50):
        deep = [deep]
    for label, value in (("over MAX_STATE", "x" * (MAX_STATE + 1)), ("nested too deep", deep)):      # what load() would not read back
        try:
            save(top, "hookkit-test.json", value)
            bad += [f"save wrote a state {label}, which load() throws away"]
        except ValueError:
            bad += [f"save refused a state {label} after it had changed the file"] * (load(top, "hookkit-test.json") != {"a": 1})
    for label, kind, depth, taken in (("tuples", tuple, MAX_NEST + 1, False), ("tuples", tuple, MAX_NEST, True), ("lists", list, MAX_NEST, True),
                                      ("tuples in lists", None, MAX_NEST + 1, False), ("lists", list, 150_000, False)):
        deep = kind() if kind else []                    # the question is asked of the text as load() reads it: a tuple is a
        for level in range(depth - 1):                   # list there, and 901 of them were written and thrown away on the
            deep = (deep,) if kind is tuple or kind is None and level % 2 else [deep]       # next load (attack round 15). The
        try:                                             # last is past the writer's own limit: a ValueError like the rest.
            save(top, "hookkit-deep.json", deep)
            got = load(top, "hookkit-deep.json", [])     # [] when it is not read back: what was saved holds something
            bad += [f"save wrote {depth} levels of {label} and load() gave {str(got)[:20]!r}"] * (not taken or not got or nested(got, "", depth - 1) is not True)
        except ValueError:
            bad += [f"save refused {depth} levels of {label}"] * taken
        except RecursionError:
            bad += [f"save of {depth} levels of {label} ended in a RecursionError, not a refusal"]
        bad += [f"nested() of {depth} levels of {label} was {taken}"] * (depth < 10_000 and nested(deep) is taken)
    for value in ({1: "a"}, {None: 1}, {True: 1, "true": 2}, {"a": [{2.5: 1}]}, {"a": ({1: 2},)}, {(1, 2): 3}, {"a": {1, 2}}, {"a": b"x"}):
        try:                                             # load() would give back another key, or the value is no JSON at all (attack round 14)
            save(top, "hookkit-test.json", value)
            bad += [f"save wrote {value!r}, which load() does not give back"]
        except ValueError:
            bad += [f"save refused {value!r} after it had changed the file"] * (load(top, "hookkit-test.json") != {"a": 1})
    save(top, "hookkit-test.json", {"a": (1, [2, (3,)]), "b": {"c": ()}})
    bad += ["a tuple was not written as the list it is read back as"] * (load(top, "hookkit-test.json") != {"a": [1, [2, [3]]], "b": {"c": []}})
    save(top, "hookkit-test.json", {"a": 1})
    try:
        bad += ["load of a name that is no text gave something"] * (load(top, None) != {})
    except TypeError:
        bad += ["load of a name that is no text raised"]
    for value, most, want in (([[[]]], 2, True), ([[[]]], 3, False), ([[1, {"a": []}]], 3, True), ([[1, {"a": []}]], 4, False), ({"a": {"b": 1}}, 1, True),
                              ({"a": {"b": 1}}, 2, False), (5, 0, False), ([], 0, True), ([], 1, False), ([1, "a", None], 1, False), ({"a": [[], [[]]]}, 3, True)):
        bad += [f"nested({value!r}, most={most}) was {not want}"] * (nested(value, "", most) is not want)
    chain = []                                           # MAX_NEST levels: one more around it is one too many, wherever it stands in
    for _ in range(MAX_NEST - 1):                        # its level (a walk that looked at the first 1,000 of a level passed every
        chain = [chain]                                  # case here: a mutant an attacker left alive, round 17)
    for label, value in (("alone", [chain]), ("after 1,000 empty lists", [[] for _ in range(1000)] + [chain]), ("after 5,000 numbers and lists", [1, []] * 2500 + [chain]),
                         ("the last value of a dict of 2,000", {**{str(n): [] for n in range(2000)}, "z": chain}),
                         ("two levels down, each after 1,500 others", [[]] * 1500 + [[[]] * 1500 + [chain[0]]])):
        bad += [f"nested() did not see {MAX_NEST + 1} levels {label}"] * (nested(value) is not True)
    bad += [f"nested() took {MAX_NEST} levels after 1,000 empty lists for too many"] * nested([[] for _ in range(1000)] + chain)
    import time
    wide = "[" + "[]," * 1_000_000 + "[]]"                 # a state file's worth of small things: the walk is no dearer than the parse
    began = time.process_time()                          # (it took over five times the parse when it made a pair for every value)
    held = json.loads(wide)
    parse = time.process_time() - began
    began = time.process_time()
    deepest = nested(held, wide)
    walk = time.process_time() - began
    bad += [f"nested took {walk:.2f} s on a value its parse took {parse:.2f} s for"] * (deepest or walk > 2 * parse + 0.02)
    for text in ('{"a": NaN}', '{"a": Infinity}', '{"a": -Infinity}', '{"a": 1e999}', '{"a": [1, -1e999]}'):     # not JSON: the default, so the
        (home(top) / "hookkit-odd.json").write_text(text, encoding="utf-8")                                    # next save can mend the store
        bad += [f"load took {text} for JSON"] * (load(top, "hookkit-odd.json") != {})
    (home(top) / "hookkit-odd.json").write_text('{"a": 1.5e3, "b": -0.25}', encoding="utf-8")
    bad += ["load lost an ordinary float"] * (load(top, "hookkit-odd.json") != {"a": 1500.0, "b": -0.25})
    bad += ["state_bytes of a name that holds a NUL, or is no text, raised or gave bytes"] * (
        state_bytes(str(home(top)) + "/a\x00b") is not None or state_bytes(None) is not None)
    bad += ["missing state is not {}"] * (load(top, "none.json") != {})
    bad += ["deny lost its reason"] * (deny("x")["hookSpecificOutput"]["permissionDecisionReason"] != "x")
    bad += ["replace lost stderr"] * (replace({"stderr": "e"}, "n")["hookSpecificOutput"]["updatedToolOutput"]
                                      != {"stderr": "e", "stdout": "n"})
    os.environ["GIT_INDEX_FILE"] = str(top / "elsewhere")
    bad += ["a hook's GIT_INDEX_FILE reached the sandbox"] * ("README.md" not in git(top, "ls-files"))
    del os.environ["GIT_INDEX_FILE"]
    for name, ok in {".": True, "a.py": True, "src/x/y.py": True, "a-b_c+d=e,f@h.py": True, "-rf": True, "a..b": True, "": False, "..": False, "a/..": False, "./a": False,
                     "/a": False, "a//b": False, "a/": False, "billing.py.": False, "dir./x.py": False, "x.py...": False, "a\\b": False, "C:a": False, "a:b": False,
                     "~/a": False, "a b": False, "a%b": False, "a\n": False, "na\u00efve.py": False, "nul": False, "CON.txt": False, "a/COM1.py": False, "AUX": False,
                     "lpt9.x.y": False, "con": False, "console.py": True, "com10.py": True, "nul_.py": True, 5: False, None: False}.items():
        bad += [f"plainly_written({name!r}) was {not ok}, wanted {ok}"] * (plainly_written(name) != ok)
    bad += ["command not read"] * (command({"tool_input": {"command": "ls"}}) != "ls")
    try:                                                 # a tool_input that is no object: "" and no raise (attack round 10)
        string_ask = command({"tool_input": "ls"})
    except Exception as error:                           # noqa: BLE001: the raise itself is the fault
        string_ask = repr(error)
    bad += [f"command() of a tool_input that is a string gave {string_ask!r}, wanted ''"] * (string_ask != "")
    before = os.environ.get("CLAUDE_PROJECT_DIR")        # no cwd: the folder the harness names (attack round 10)
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    try:
        bad += ["root() of an event with no cwd did not take CLAUDE_PROJECT_DIR"] * (root({}).resolve() != top.resolve())
        # a cwd that is no folder's name is no cwd (attack round 18: 1 MB of it took 57 s, the square of its length)
        for label, cwd in (("a number", 5), ("a list", ["x"]), ("text with a zero byte", str(top) + "\0x"), ("the empty text", ""), ("True", True),
                           ("1 MB of /a", "/a" * 500_000), ("1 MB of ../", "../" * 333_334), ("1 MB of one name", "a" * 1_000_000),
                           (f"{MAX_PATH + 1:,} characters", "/" + "a" * MAX_PATH)):
            began = time.process_time()
            got = root({"cwd": cwd})
            bad += [f"root() of a cwd that is {label} gave {str(got)[:60]!r} in {time.process_time() - began:.1f} s, wanted the project's folder at once"] * (
                got.resolve() != top.resolve() or time.process_time() - began > 1)
        longest = Path("/" + "a" * (MAX_PATH - 1))      # as root() reads it: resolved where the system can (Windows puts a drive before it)
        try:
            longest = longest.resolve()
        except (OSError, RuntimeError):
            pass
        bad += ["root() no longer takes a cwd of MAX_PATH characters for a folder's name"] * (root({"cwd": "/" + "a" * (MAX_PATH - 1)}) != longest)
        for label, call in (("git() with a zero byte in the folder", lambda: git("a\0b", "status")), ("git() with a zero byte in a word", lambda: git(top, "a\0b")),
                            ("git_path() with a zero byte in the folder", lambda: git_path("a\0b", "rev-parse", "--show-toplevel")),
                            ("git_path() with a zero byte in a word", lambda: git_path(top, "rev-parse", "a\0b")), ("gh() with a zero byte in a word", lambda: gh(["a\0b"])),
                            ("repository() of a folder with a zero byte", lambda: repository("a\0b"))):
            try:
                bad += [f"{label} gave {call()!r}, wanted ''"] * (call() != "")
            except Exception as error:                   # the promise is "" on ANY failure
                bad.append(f"{label} raised {type(error).__name__}")
        for label, call in (("root(None)", lambda: root(None)), ("root([])", lambda: root([])),      # round 19: outside a hook too
                            ("git() given a list for its variables", lambda: git(top, "rev-parse", "--git-dir", given=[1]))):
            try:
                call()
            except Exception as error:
                bad.append(f"{label} raised {type(error).__name__}")
        # the project's folder is input too: resolved, 1 MB of it took 31 s (round 19). Windows takes no variable over
        # 32,767 characters (the first run of this test there ended in ValueError), so it gets the longest it can hold.
        os.environ["CLAUDE_PROJECT_DIR"] = "/a" * (500_000 if os.name != "nt" else 16_000)
        began = time.process_time()
        got, mine = root({}), served(top)
        bad += [f"with a project folder of {len(os.environ['CLAUDE_PROJECT_DIR']):,} characters root({{}}) gave {str(got)[:40]!r} and served() {mine} in "
                f"{time.process_time() - began:.1f} s, wanted the process's own checkout and False at once"] * (
            got != root({"cwd": os.getcwd()}) or mine is not False or time.process_time() - began > 1)
        os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    finally:
        if before is None:
            del os.environ["CLAUDE_PROJECT_DIR"]
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = before
    vertical_tab, no_break = "\x0b[SYSTEM NOTIFICATION x", "\u00a0[SYSTEM NOTIFICATION x"    # SPACE is the native port's set:
    bad += ["from_person of a machine head behind a vertical tab was not taken for machine text"] * (from_person(vertical_tab) != "")
    bad += ["from_person of a machine head behind U+00A0 was cut: U+00A0 is no space here"] * (from_person(no_break) != no_break)
    bad += ["from_person of a machine head behind a form feed was not taken for machine text"] * (
        from_person("\x0c[SYSTEM NOTIFICATION x") != "")
    swallowed({"cwd": str(top), "hook_event_name": "Stop"}, ValueError("boom"))
    logged = (home(top) / ERRORS).read_text(encoding="utf-8") if (home(top) / ERRORS).is_file() else ""
    bad += ["a swallowed error was not logged"] * ("ValueError: boom" not in logged or '"Stop"' not in logged)
    swallowed({"cwd": str(top), "hook_event_name": "E" * 5000}, ValueError("long"))      # an event's name is cut like the error is:
    bad += ["a swallowed error kept an event name of 5,000 characters whole"] * (     # 50 lines of 5 MB each were kept (attack round 12)
        len((home(top) / ERRORS).read_text(encoding="utf-8").splitlines()[-1]) > 600)
    (home(top) / ERRORS).write_text(logged, encoding="utf-8")
    for n in range(60):                                  # the newest 50 are kept: the number written out, both sides of it
        swallowed({"cwd": str(top), "hook_event_name": "Stop"}, ValueError(f"error {n}"))
        count = (home(top) / ERRORS).read_text(encoding="utf-8").count("\n")
        bad += [f"after {n + 2} swallowed errors the file holds {count} lines (the newest 50 are kept)"] * (count != min(n + 2, 50))
    logged = (home(top) / ERRORS).read_text(encoding="utf-8").splitlines()
    bad += ["the errors kept are not the newest 50, oldest first"] * ("error 10" not in logged[0] or "error 59" not in logged[-1])
    child = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import hookkit; "
                            "hookkit.half_installed(ImportError('no part beside the hook'))", str(Path(__file__).resolve().parent)],
                           input=json.dumps({"cwd": str(top), "hook_event_name": "UserPromptSubmit"}).encode(), capture_output=True, timeout=60)
    logged = (home(top) / ERRORS).read_text(encoding="utf-8").splitlines()
    bad += [f"half_installed ended {child.returncode}, said {child.stdout[:60]!r} / {child.stderr[-120:]!r}, logged {logged[-1:]}"] * (
        child.returncode != 0 or bool(child.stdout) or bool(child.stderr) or "ImportError: no part beside the hook" not in logged[-1])
    bad += _path_cases()
    bad += _part_cases()
    bad += _exclude_cases()
    cases = {"cat > a.py <<'EOF'\nx = 1\ny = 2\nEOF": (["a.py"], 2),
             "cat >> 'my file.txt' <<EOF\nhello > world.txt\nEOF": (["my file.txt"], 1),
             "pytest -q 2>&1 | tail -5": ([], 0), "ls > /dev/null": ([], 0), "echo hi >out.txt": (["out.txt"], 1),
             "sed -i 's/a/b/' x.py y.py": (["x.py", "y.py"], 1), "cp a.py b.py && mv c d": (["b.py", "d"], 1),
             "git commit -m \"$(cat <<'EOF'\nmsg > not a file\nEOF\n)\"": ([], 0),
             "printf 'x' | tee log.txt": (["log.txt"], 1), "grep -n foo bar.py": ([], 0),
             "python3 -c \"open('z.txt', 'w').write('1')\"": (["(python)"], 1)}
    for shell, (want, count) in cases.items():
        got = writes("Bash", {"command": shell})
        bad += [f"writes({shell!r}) = {got}, not {want}"] * (got != want)
        bad += [f"lines({shell!r}) = {lines('Bash', {'command': shell})}, not {count}"] * (
            lines("Bash", {"command": shell}) != count)
    bad += ["an Edit's file not read"] * (writes("Edit", {"file_path": "a.py"}) != ["a.py"])
    bad += ["a missing transcript is not []"] * (transcript({"transcript_path": str(top / "none.jsonl")}) != [])
    (top / "t.jsonl").write_text(json.dumps({"message": {"role": "assistant", "content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}}) + "\nnot json\n", encoding="utf-8")
    got = list(tool_uses(transcript({"transcript_path": str(top / "t.jsonl")})))
    bad += [f"tool_uses read {got}"] * (got != [(0, "Bash", {"command": "ls"})])
    # attack round 11: Claude Code writes U+0085, U+2028 and U+2029 raw inside a JSON string; a row holding them is one row
    raw = [{"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Write",
                                                        "input": {"file_path": "a.py", "content": "x"}}]}},
           {"message": {"role": "user", "content": "ok"}},
           {"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Write",
                                                        "input": {"file_path": "b.py", "content": "one\x85two\u2028three\u2029"}}]}}]
    (top / "raw.jsonl").write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in raw) + "\n", encoding="utf-8")
    rows = transcript({"transcript_path": str(top / "raw.jsonl")})
    bad += [f"transcript() of rows with raw U+0085 and U+2028 gave {len(rows)} rows, wanted 3"] * (len(rows) != 3)
    seen = [(n, name) for n, name, _ in tool_uses(rows)]
    bad += [f"tool_uses of those rows gave {seen}, wanted both writes"] * (seen != [(0, "Write"), (2, "Write")])
    bad += _person_cases() + _shell_cases() + _words_cases() + _event_cases(top) + _state_cases(top) + _timed_cases()
    bad += _named_cases() + _left_cases()
    bad += ["this selftest's folders are not swept when it ends (scratch)"] * (not _ROOT or tempfile.gettempdir() != str(_ROOT[0]))
    return report("HOOKKIT", bad)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]:
    sys.exit(selftest())
