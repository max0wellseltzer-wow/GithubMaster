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
    adds variables on purpose (a selftest's dated commit: {"GIT_AUTHOR_DATE": ...})."""
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **(given or {})}
    try:
        return subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60, env=env).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def git_path(top, *args: str) -> str:
    """The one path git answers `args` with in `top` (`rev-parse --show-toplevel`), "" where it gives none. Read as
    the BYTES git wrote (named): git() reads text, and Python's text reading turns every carriage return into a line
    feed, in the middle of a name too."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        return named(subprocess.run(["git", *args], cwd=str(top), capture_output=True, timeout=60, env=env).stdout)
    except (OSError, subprocess.SubprocessError):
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
    except (OSError, subprocess.TimeoutExpired):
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


def root(ev: dict) -> Path:
    """The checkout the session works in: a worktree's own folder, not the main checkout's."""
    start = Path(ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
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
_HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*['\"]?(\w+)['\"]?")     # never a here-string (<<<) (attack round 10)
_WORD_BREAK = " \t\r\n;&|()<>"                    # what may come before a # that starts a comment
# where a scan of a heredoc stops, by the innermost open construct (see heredocs)
_HEREDOC_STOPS = {"": re.compile(r"[\\'\"`$()<#\n]"), "(": re.compile(r"[\\'\"`$()<#\n]"),
                  '"': re.compile(r"[\\\"`$]"), "((": re.compile(r"[()'\"`\\]"), "a(": re.compile(r"[()'\"`\\]"),
                  "{": re.compile(r"[{}()'\"`\\]")}
_PLAIN_RUN = re.compile(r"[^ \t\r\n'\"\\]+")          # characters that go into a word as they are
_BLANKS = re.compile(r"[ \t\r\n]+")                   # what separates words, as shlex takes it
_IN_DOUBLE = re.compile(r"[\"\\]")                    # where a double-quoted run stops (attack round 10)
# A piece of a word (a quoted string, an escaped character, a run of plain characters) and, right after it, a redirect
# sign: the sign is an operator there too (`echo hi>out.txt` writes out.txt). Quoted text is taken whole, so a sign
# inside quotes is never met (attack round 11). Before that: a # where a word can start, and the rest of its line, is
# a comment (`cp a b  # keep it` copied to "it").
_GLUED = re.compile(r"""(?:(?<=\s)|^)#[^\n]*|('[^']*'|"(?:[^"\\]|\\.)*"|\\.|[^\s>&'"\\]+)(&?>)?""", re.S)
_REDIRECT = re.compile(r"[\d&]?>>?(&?)(.*)", re.S)     # > f, >> f, >f, 1>f, &>f, >&f: the sign and what is written after it
_TAKES_IN = re.compile(r"\d?<{1,3}(.*)", re.S)          # < f, <f, <<< word: read, not written, and never an argument
_NO_FILE = re.compile(r"\d+-?|-")                       # after >& : another output (2>&1) or a close, not a file
_NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}
_TAKES_LAST = {"cp", "mv", "install", "ln", "rsync"}
_ALL_PLAIN = {"touch": "drt", "tee": "", "truncate": "sr"}       # every plain argument is written; the options that take a value
# Where one command ends, read as the shell reads it: a comment, a quoted string ($'...' too) and an escaped
# character are taken whole, so a separator inside one is text; group 1 is a separator that stands outside them.
# A lone & ends a command too: `serve & touch x` (attack round 11).
_CUT = re.compile(r"""(?:(?<=[\s;&|()<>])|^)#[^\n]*|\$'(?:[^'\\]|\\.)*'|'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(\|\||&&|[;|\n]|(?<![>&])&(?![>&]))""", re.S)
_ASSIGNS = re.compile(r"[A-Za-z_]\w*\+?=.*", re.S)     # NAME=value in front of a command
# A wrapper runs the command written after it. The letters are its one-letter options that take a value.
_WRAPS = {"sudo": "ugpCDhRTUrt", "doas": "uC", "env": "uCS", "time": "fo", "nohup": "", "command": "", "builtin": "", "exec": "a",
          "nice": "n", "ionice": "cnpP", "stdbuf": "ioe", "timeout": "ks", "setsid": "", "xargs": "nIPLsdEa"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
MAX_SHELL_DEPTH = 3                                     # how deep `sh -c "sh -c ..."` is read
FED, FOUND, FETCHED = "(xargs)", "(find)", "(download)"   # a write whose names are made while the command runs
_PY_WRITES, _PY_OPEN, _PY_MODE = re.compile(r"\.write_(?:text|bytes)\("), re.compile(r"\bopen\("), re.compile(r",\s*['\"][wax]")


def py_writes(code: str) -> bool:
    """True when a Python one-liner writes a file: `.write_text(` or `.write_bytes(`, or an `open(` with a mode that
    starts w, a or x before its first `)`. One pass. It was one pattern, `open\\([^)]*,\\s*['"][wax]`, which began again
    from every `open(` that had no `)` after it: 280,000 characters of `open(x,` held every hook that reads a
    transcript for 22 s (attack round 9). Now each stretch from an `open(` to the next `)` is searched once: an
    `open(` inside a stretch already searched without a find can add nothing (its stretch ends at the same `)`)."""
    if _PY_WRITES.search(code):
        return True
    done = close = 0
    for found in _PY_OPEN.finditer(code):
        start = found.end()
        if start < done:
            continue
        if close != -1 and close < start:
            close = code.find(")", start)
        done = len(code) if close == -1 else close
        if _PY_MODE.search(code, start, done):
            return True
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
    the search goes on after it. The state after a body is the state before it (attack round 11: `echo "a <<EOF"`
    and a `# see <<EOF` hid the writes on the lines after them, which the shell runs).
    Anything the scan does not model (a backtick, `$'`, a `)` with nothing open, a quote inside `(( ))`) stops it:
    the rest of the text is returned as it is, so a body can be seen as text but never hidden. An operator with no
    closing line is no heredoc, and nothing after it is hidden (attack round 10). Each character is looked at once:
    the scan jumps between the characters that matter, and a body is read once (attack round 9: 20,000 heredocs in one
    transcript row held every hook that reads the transcript for 13 s)."""
    size = len(command)
    ends, last, start = [], {}, 0       # where each line ends, and where the last line that is each word starts
    for line in command.split("\n"):
        last[line.strip()] = start
        start += len(line) + 1
        ends.append(start - 1)          # the last line's entry is the end of the text: no newline after it
    kept, bodies, at, cursor, i = [], [], 0, 0, 0
    stack, pending = [""], None         # the open constructs, innermost last; the operator whose body comes next
    while i < size:
        top = stack[-1]
        found = _HEREDOC_STOPS[top].search(command, i)
        if found is None:
            break
        j, char, nxt = found.start(), found.group(), command[found.start() + 1:found.start() + 2]
        i = j + 1
        if char == "\\":                                    # an escape takes the next character as it is
            if top not in ("", "(", '"'):
                break
            i = j + 2
        elif char == "'":                                   # single quotes run to the next one, nothing escaped
            close = command.find("'", j + 1)
            if top not in ("", "(") or close < 0:
                break
            i = close + 1
        elif char == '"':
            if top == '"':
                stack.pop()
            elif top in ("", "("):
                stack.append('"')
            else:
                break
        elif char == "`" or (char == "$" and nxt == "'" and top != '"'):     # not modelled: stop
            break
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
            else:
                break
        elif char == "{":
            stack.append("{")
        elif char == "}":
            stack.pop()
        elif char == "#":                                   # a comment runs to the end of its line, when it starts a word
            if top in ("", "(") and (j == 0 or command[j - 1] in _WORD_BREAK):
                end = command.find("\n", j)
                i = size if end < 0 else end
        elif char == "<":
            if top not in ("", "(") or nxt != "<" or pending is not None or command[j + 2:j + 3] == "<" or \
                    (j and command[j - 1] == "<"):
                continue
            operator = _HEREDOC.match(command, j)
            if operator is None:
                continue
            while ends[cursor] < operator.end():            # the searches only move on, so the cursor does too
                cursor += 1
            quotes = operator.group(0)[2:]
            if last.get(operator.group(1), -1) <= ends[cursor] or quotes.count("'") % 2 or quotes.count('"') % 2:
                continue                                    # no line after it is the word alone, or a quote is open
            pending, i = (j, operator.end(), operator.group(1)), operator.end()
        elif char == "\n" and pending is not None:         # the operator's line is over: its body starts here
            op_start, op_stop, word = pending
            pending = None
            begin = j + 1
            if last.get(word, -1) < begin:
                continue
            close = begin
            while True:
                stop = command.find("\n", close)
                stop = size if stop < 0 else stop
                if command[close:stop].strip() == word:
                    break
                close = stop + 1
            kept.append(command[at:op_start] + command[op_stop:j] + "\n")
            bodies.append(command[begin:max(begin, close - 1)])
            at = i = min(size, stop + 1)
    kept.append(command[at:])
    return "".join(kept), bodies


def shell_words(text: str) -> list:
    """shlex.split(text, posix=True), in one pass: the same words, and ValueError exactly where shlex raises it. shlex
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
                parts.append(after if after in "\"\\" else "\\" + after)
                at += 2
        elif char == "\\":
            if at + 1 >= size:
                raise ValueError("No escaped character")
            parts.append(text[at + 1])
            at += 2
        else:
            run = _PLAIN_RUN.match(text, at).end()
            parts.append(text[at:run])
            at = run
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


def _values(args: list, short: str, long: str) -> list:
    """What an option of a command is given: `-o x`, `-ox`, `--output x` and `--output=x` give x."""
    out = []
    for n, word in enumerate(args):
        if word in ("-" + short, "--" + long):
            out += args[n + 1:n + 2]
        elif word.startswith("--" + long + "="):
            out.append(word[len(long) + 3:])
        elif word.startswith("-" + short) and not word.startswith("--"):
            out.append(word[2:])
    return out


def _plain(args: list, valued: str = "") -> list:
    """The arguments that are no option. After `--` every word is one (`touch -- -odd`); the word after a one-letter
    option listed in `valued` is that option's value (`truncate -s 0 f` names f, not 0)."""
    out, at = [], 0
    while at < len(args):
        word = args[at]
        if word == "--":
            out += args[at + 1:]
            break
        if word.startswith("-"):
            at += 2 if len(word) == 2 and word[1] in valued else 1
            continue
        out.append(word)
        at += 1
    return out


def _sed(args: list) -> list:
    """The files a sed command line changes: none unless it edits in place (-i, -i.bak, --in-place, --in-place=.bak,
    or an i in a cluster of one-letter options before any e or f: -Ei, -ni). The files are the plain arguments,
    less the first where the script is one of them; a script given with -e or -f (glued, apart, or as
    --expression= and --file=) is no plain argument, so then every plain argument is a file (`sed -i -es/a/b/ f`
    named nothing while the first plain argument was always taken for the script)."""
    in_place = scripted = False
    files, at = [], 0
    while at < len(args):
        word = args[at]
        at += 1
        if word == "--":
            files += args[at:]
            break
        if word.startswith("--"):
            name = word.split("=", 1)[0]
            in_place = in_place or name == "--in-place"
            if name in ("--expression", "--file"):
                scripted = True
                at += "=" not in word
        elif word.startswith("-") and len(word) > 1:
            for n, letter in enumerate(word[1:], 1):
                if letter == "i":                        # the rest of the word is the backup's suffix
                    in_place = True
                    break
                if letter in "efl":                      # the rest of the word, or the next word, is its value
                    scripted = scripted or letter != "l"
                    at += n == len(word) - 1
                    break
        else:
            files.append(word)
    return (files if scripted else files[1:]) if in_place else []


def _unwrap(words: list) -> tuple:
    """(the words of the command that is really run, whether xargs hands it more names): assignments in front
    (`A=1 touch x`) and the wrappers of _WRAPS (`sudo -u me env A=1 nohup touch x`) are taken off, each wrapper with
    its options and the value of those that take one."""
    at, fed = 0, False
    for _ in range(8):                                   # wrappers stack, a few deep at most
        while at < len(words) and _ASSIGNS.fullmatch(words[at]):
            at += 1
        name = words[at].replace("\\", "/").rsplit("/", 1)[-1] if at < len(words) else ""
        if name not in _WRAPS:
            break
        at, in_place = at + 1, False
        while at < len(words) and words[at].startswith("-") and words[at] != "-":
            word = words[at]
            in_place = in_place or (name == "xargs" and (word[:2] in ("-I", "-i") or word.startswith("--replace")))
            at += 1 if word == "--" or len(word) != 2 or word[1] not in _WRAPS[name] else 2
            if word == "--":
                break
        if name == "timeout":                            # its time comes before the command
            at += 1
        fed = fed or (name == "xargs" and not in_place)
    return words[at:], fed


def _wrote(words: list, text: str, depth: int) -> list:
    """The files one command writes by its own words (its redirects are read before, in shell_writes)."""
    words, fed = _unwrap(words)
    if not words:
        return []
    if fed:
        words = words + [FED]                            # xargs puts the names it is fed at the end
    name, args = words[0].replace("\\", "/").rsplit("/", 1)[-1], words[1:]
    plain = [w for w in args if not w.startswith("-")]
    if name in _SHELLS or name == "eval":
        script = " ".join(args) if name == "eval" else next(
            (args[n + 1] for n, w in enumerate(args[:-1]) if w.startswith("-") and not w.startswith("--") and "c" in w), None)
        return shell_writes(script, depth + 1) if script and depth < MAX_SHELL_DEPTH else []
    if name in _TAKES_LAST:
        into = _values(args, "t", "target-directory") if name != "rsync" else []      # rsync's -t takes nothing
        return into[:1] if into else plain[-1:] if len(plain) >= 2 else []
    if name in _ALL_PLAIN:
        return [w for w in _plain(args, _ALL_PLAIN[name]) if w not in _NOWHERE]
    if name == "sed":
        return _sed(args)
    if name == "perl" and any(w.startswith("-") and "i" in w for w in args):
        return plain[1:]
    if name == "dd":
        return [w[3:] for w in args if w.startswith("of=") and w[3:] not in _NOWHERE]
    if name == "sort":
        return [w for w in _values(args, "o", "output") if w and w not in _NOWHERE]
    if name in ("curl", "wget"):
        named = [w for w in _values(args, "O" if name == "wget" else "o", "output-document" if name == "wget" else "output") if w and w not in _NOWHERE | {"-"}]
        fetched = name == "wget" or any(w == "--remote-name" or (w.startswith("-") and not w.startswith("--") and "O" in w) for w in args)
        return named or ([FETCHED] if fetched and plain else [])
    if name == "tar":
        modes = "".join(w.lstrip("-") for n, w in enumerate(args) if (n == 0 or w.startswith("-")) and not w.startswith("--"))
        files = _values(args, "\0", "file") + [args[n + 1] for n, w in enumerate(args[:-1]) if (n == 0 or w.startswith("-")) and not w.startswith("--") and "f" in w]
        makes = any(c in modes for c in "cru") or any(w in ("--create", "--append", "--update") for w in args)
        return [w for w in files[:1] if makes and w != "-"]
    if name == "zip":
        return _plain(args)[:1]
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
    if re.fullmatch(r"python[\d.]*", name) and py_writes(text):
        return ["(python)"]
    return []


def shell_writes(command: str, depth: int = 0) -> list:
    """The files a shell command writes, as written in it (not resolved). This is a reader of commands as people and
    models write them, not a shell, and it reads a fixed list of forms:
    - a redirect, read where the shell reads one: after a word with no space between too (`echo hi>out.txt`,
      `a\\ >f`, `"a">f`), never inside quotes; a digit alone before it is its own (`2>err`). The sign and its target
      are not the command's arguments, wherever they stand: `cp a b > log` and `> log cp a b` write b and log;
      `>&f` writes f, `2>&1` writes nothing; what a `<` or a `<<<` takes is read, not written;
    - by the program's name: cp, mv, install, ln, rsync (the last argument, or the folder given with -t); touch, tee,
      truncate (every argument that is no option); sed and perl with -i (the files after the script); dd (of=);
      sort -o; curl -o and wget -O; tar that creates (its -f); zip (the archive); find (-fprint and its kin);
    - a Python one-liner that writes a file: "(python)", the name is not read;
    - a command behind an assignment or a wrapper (`A=1 touch x`, `sudo touch x`, env, time, nohup, command, exec,
      nice, timeout, stdbuf, xargs) and the text given to a shell (`sh -c '...'`, bash, zsh, dash, ksh, eval), read
      MAX_SHELL_DEPTH levels deep. Where a wrapper makes the names while it runs, the name is a mark: "(xargs)" for
      what xargs is fed, "(find)" for a find -exec that writes, "(download)" for a curl -O or a wget that names
      no file.
    Commands are cut apart as the shell cuts them (commands): at ; | || && a line end and a lone &, never inside
    quotes; a # where a word can start is a comment to the end of its line. (Round 11, found by running real bash
    beside this function: of about 2,340 files bash made from 2,000 made-up commands, 89 were not named before
    its rules and 43 after. Round 17: the cut was made before quoting was read, and no wrapper was known.)
    Not read, and so not named: any other program's writes (git, make, an unpacker, an editor, a PowerShell
    cmdlet such as Set-Content: only its redirects are read); a name the shell makes while it runs
    (`> $(date).txt`, a variable, a glob); a long option's value written as a word of its own after a wrapper
    (`sudo --user me touch x`); a quoted string that runs over a line and has a sign glued to its end; a > written
    as text right before a real sign (`\\> >f` is named ">f"); text built to hide a write. Among the forms it
    reads, where it cannot tell, it names more, not less."""
    body, _ = heredocs(command or "")
    found = []
    for segment in commands(body.replace(">|", ">")):
        if ">" in segment or "#" in segment:    # a space before each sign glued to a word (`2>` after a space keeps its
            segment = _GLUED.sub(lambda m: "" if m.group(1) is None else m.group(0) if not m.group(2) or (     # digit); a comment goes
                m.group(1).isdigit() and len(m.group(1)) == 1 and (m.start() == 0 or m.string[m.start() - 1].isspace()))
                else m.group(1) + " " + m.group(2), segment)
        try:
            words = shell_words(segment.strip())
        except ValueError:
            words = segment.split()
        if not words:
            continue
        own, takes = [], None           # the command's own words; what the next word is to the sign before it:
        for word in words:              # ">" its file, ">&" its file unless it is a number, "<" what it reads
            sign, reads = _REDIRECT.fullmatch(word), _TAKES_IN.fullmatch(word)
            if takes is not None or (sign and sign.group(2)):
                both, target = (takes == ">&", word) if takes is not None else (bool(sign.group(1)), sign.group(2))
                if takes != "<" and target not in _NOWHERE and not (both and _NO_FILE.fullmatch(target)):
                    found.append(target)
                takes = None
            elif sign:
                takes = ">" + sign.group(1)
            elif reads:
                takes = None if reads.group(1) else "<"
            else:
                own.append(word)
        found += _wrote(own, segment, depth)     # a sign and its file are no arguments, wherever they stand (`> log cp a b`)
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
                          ("cat <<-'A'\n\tx\n  A  \ny", ("cat \ny", ["\tx"])), ("a <<A\nA\nb", ("a \nb", [""])),
                          ("a <<A", ("a <<A", [])),                                     # no closing line: no heredoc (round 10)
                          ("a <<A\nnever closed\nmore", ("a <<A\nnever closed\nmore", [])),
                          ("a <<A b <<B\n1\nA\n2\nB\n", ("a  b <<B\n2\nB\n", ["1"])),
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
                          ('echo `date`\ncat <<E > x\nbody\nE', ('echo `date`\ncat <<E > x\nbody\nE', [])),  # not modelled
                          ("echo $'a' <<EOF\nmv x y\nEOF", ("echo $'a' <<EOF\nmv x y\nEOF", []))):
        got = heredocs(command)
        bad += [f"heredocs({command!r}) gave {got!r}, wanted {want!r}"] * (got != want)
    for code, want in (("open('f', 'w')", True), ('open(f,"a")', True), ("open(f,\t'x')", True), ("open(f, 'r')", False), ("open(f)", False), ("open(f), 'w'", False),
                       ("p.write_text(x)", True), ("p.write_bytes(x)", True), ("reopen(f, 'w')", False), ("open(a(b), 'w')", False), ("open(open(f, 'w'))", True),
                       ("open(f\n, 'w')", True), ("open(", False), ("open(f, 'w", True), ("", False), ("open(a) + open(b, 'a')", True)):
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
                          ("sed --in-place=.bak s/a/b/ f", ["f"]), ("sed -Ei s/a/b/ f", ["f"]), ("sed -ni.bak s/a/b/p f", ["f"]), ("sed -n -e s/i/x/p f", []),
                          ("sed -es/i/x/ f", []), ("sed -es/i/x/ g f", []), ("sed -i -es/a/b/ f", ["f"]), ("sed -i --expression=s/a/b/ f g", ["f", "g"]),
                          ("sed -i -e s/a/b/ -e s/c/d/ f g", ["f", "g"]), ("sed -i.safe s/a/b/ f", ["f"]), ("sed -f s.sed -i f", ["f"]), ("sed -fs.sed -i f", ["f"]),
                          ("sed -i --expression s/a/b/ f", ["f"]), ("sed -l 5 -i s/a/b/ f", ["f"]), ("sed -i -- s/a/b/ -f", ["-f"]), ("sed s/a/b/ f", []), ("sed -i", []),
                          ("sort -O in", []), ("sort --remote-name in", []), ("touch -- -odd", ["-odd"]), ("touch -d '2 days ago' x", ["x"]), ("touch -r ref x y", ["x", "y"]),
                          ("cp -t dest in.txt", ["dest"]), ("mv --target-directory=dest a b", ["dest"]), ("mv --target-directory dest a b", ["dest"]),
                          ("rsync -t a b", ["b"]), ("install -m 644 a b", ["b"]), ("find . -name a -exec cp {} out \\;", ["(find)"]),
                          ("find . -exec grep x {} +", []), ("find . -type f -fprint list.txt", ["list.txt"]), ("find . -exec touch {} \\; -exec rm {} +", ["(find)"]),
                          ("find . -exec", []), ("find . -exec sed -i s/a/b/ {} + -exec cp {} bak/ ';'", ["(find)", "(find)"])):
        bad += [f"shell_writes({command!r}) gave {shell_writes(command)!r}, wanted {want!r}"] * (shell_writes(command) != want)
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
                   ("shell_writes of python and 40,000 times open(x,", lambda: shell_writes("python " + "open(x," * 40_000)))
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
