"""route.reflex: A UserPromptSubmit hook that answers an exact read-only phrase with a command's output and blocks the prompt, so no model request is made.

    UserPromptSubmit hook:  python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/reflex.py" --hook      (the line install.py wires;
                            a line wired by hand in another spelling is not its own and is left beside it)
    python reflex.py --selftest

What it does. Two reflexes, both on UserPromptSubmit, both answered with {"decision": "block", "reason": ...}.
Per the hooks reference as quoted in workshop/vaults/wayfinder/neural-lace/02-reflex.md, a blocked prompt's reason is
"Shown to the user" and "Not added to context": the prompt never reaches the model. (The reference itself is not in
this folder; the live run below is what settles it.)

  1. Phrase reflex. .claude/reflexes.json (tracked, the owner edits it) is a list of
     {"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "..."}. A prompt fires a row when
     the WHOLE prompt equals one `say` phrase after lowercasing, trimming, collapsing spaces and dropping ONE final
     `?` `.` or `!` and then ONE final `please` ("Status, please." fires; "status??" and "status;" go to the model).
     Never a substring, never a regex: "status of the tests?" goes to the model. `run` is an
     argv list, run without a shell in the repo root, 20 s timeout, output cut to 4,000 characters (head and tail
     kept). Only an allowlist of commands may run (an allowlist of SHAPES, not a sandbox; see "Limit" below): git
     status / git diff --stat / git log / git branch / git stash list / git shortlog with safe flags (git branch and
     git stash list take no names; git log's dates are three fixed --since values; shortlog never shows addresses), ls with flags and
     paths inside the repo (plain names joined by `/`, never `..`, a drive or a backslash; and still inside as the
     system resolves them, links first), and python -B (exactly that flag) <a .py inside the repo>
     with exactly one of --selftest, --help, list, catalog, frontier. Any other row is refused at load with one line
     on stderr (at most 5 such lines a prompt, each cut to 300 characters, then one line with the count of the rest)
     and the prompt goes to the model untouched. The table is read only when what is opened there is a regular file of
     at most 64 KB (a repo can carry a link to a device there; a link to a file is followed, see table_bytes); its first 200 rows are read; a row has at most 20 phrases of at
     most 200 characters and a `run` of at most 20 words and 400 characters. The command is boxed: no stdin, none of
     the session's GIT_* variables, every git transport switched off (a partial clone would otherwise fetch),
     stopped past 1,000,000 bytes of output or 20 s, and its whole process group is killed when it is stopped or
     when it ends and leaves something running, so the wait never passes 20 s plus a second. (A listed script that
     starts a child in a new session takes it out of that group: the answer says so while that child holds the
     command's output, the only way it can be seen from here. Listing a script is trust in it.)
     A git row answers only where git has a repository: outside one, `git diff --stat a b` compares any two files
     it is given, links followed, so there the answer is one fixed line and git is not run.
     A table answers only in the project the hook is wired in: Claude Code names that project to every hook
     ($CLAUDE_PROJECT_DIR) and names the folder the session is in now in the event (cwd). After a `cd` into another
     repository the two differ, and that repository's table is not the owner's: there the hook is silent, toll and
     all (hookkit.served). A worktree of the project's own repository is the project.
     A phrase that answers Claude goes to the model: when Claude's last words hold a question near their end ("today or
     tomorrow?") and no tool ran after them, no row answers (`shortcuts` still does).
     A prompt starting with `claude:` always goes to the model:
     neither the phrase reflex nor the idle toll touches it (and it leaves the toll marker as it was).
     `shortcuts` (also `reflexes`, `what shortcuts are there`; SHORTCUTS) is answered by this file, not a row: the list
     of every phrase the table answers and its command, nothing run. A row that holds one of those phrases wins.
     The answer ends with: [lace reflex: answered by code, 0 model tokens. Start with "claude:" to send it to the model.]
  2. Idle toll. When the transcript's LAST assistant line (main chain, not a sidechain) is over 60 minutes old and its
     message.usage shows a prompt
     (input + cache creation + cache read tokens) over 150,000, the prompt is blocked ONCE, with a note that the cache
     has likely expired, the next request rewrites about that many tokens at the write price, and /compact or /clear
     first is cheaper. The last assistant line is the newest word on the session: with no usage it means no toll, and
     when its time or usage cannot be read (a count that is not a whole number from 0 to 10**12 is unreadable) it
     also means no toll; an older row never stands in for it. A prompt that
     starts with `/` (/compact, /clear: the remedy) is never tolled. A marker in the git folder names the transcript
     and the assistant line the toll was shown for: while that line is still the session's last one, every later
     prompt of that transcript goes through. Each session has a marker of its own (lace-idle-toll-<sum of its
     transcript's path>.json, marker_name), so a second session in the checkout neither spends the first one's
     marker nor is let through by it. A marker its session has moved past is cleared by that session's next prompt;
     a marker more than a day old is cleared when ANY session of the checkout is next tolled. That is a rule about
     time and nothing else: a session its owner left for good (a /clear starts a new transcript) and one the owner
     has not answered yet look the same from here, both still at the row they were tolled for. So "once" has one
     stated exception: a session resumed more than a day after its toll, with another session tolled in between, is
     told once more (attack round 8 read the old wording, "a session that never came back", as a promise it was not).
     A line near the end that cannot be read as JSON and could be an assistant line (it holds the
     word assistant or a backslash) means no toll: an older line never stands in for it.
     Text no person typed is never blocked: the hook reads the prompt as hookkit.prompt gives it (without the task
     notices, wakes, helper reports and reminder blocks the harness delivers as prompts), and when nothing a person
     typed is left, or what is left still holds a machine tag (a notice that quotes its own closing tag, a tag
     never closed: hookkit.prompt gives nothing for it), neither reflex acts and no marker or ledger line is written. A notice that arrived after an hour's
     wait would otherwise be blocked, and a machine cannot send it again (found 2026-12-04, before any session ran it).
     Known gap: when the rows after the last assistant line are bigger than 256 KB (a huge paste), no row is found
     and there is no toll. Only a regular file is read (a pipe or a device is no transcript). A phrase reflex that answers does not touch the marker. Only the last 256 KB of the transcript is read.

Limit: the allowlist checks the SHAPE of a row (git/ls flags, a .py path inside the repo, one fixed argument). It does
not make a listed .py script read-only: `python -B tool.py list` runs that script as written, so it can write. A row
that names a script is the owner's trust in that script (the table is tracked and owner-edited). The git, ls rows write
nothing in the checkout and reach no remote. The selftest pins this limit (a listed script that writes does run).

Every fire appends one JSON line {at, reflex, bytes} to lace-ledger.jsonl in the git folder (never through a link
left there: then the line is dropped); audiologistGHM counts them by phrase. State is per worktree, never tracked. A hook error is swallowed by hookkit and the prompt goes to the model.

Why: a prompt that code can answer in full should not cost a model request (start context plus a turn). The idle toll
is from the spec, which cites ticket 10 of first-whole-preset (294 idle returns = 10.4% of all cost on the owner's
transcripts; the builder of this file did not read that ticket).

Cost every session: 0 bytes at start (no SessionStart output). One hook process per prompt, standard library only,
a table read and one transcript tail read; a matching prompt adds one read-only command (20 s at most).
Measured: not on the bench. One live check, 2026-12-04, cloud container, Claude Code 2.1.336, two twin throwaway repos,
`claude -p "<phrase>" --output-format json`: with this hook installed, "status", "which branch" and "Recent commits?"
each came back with num_turns 0, every usage field 0, duration_api_ms 0, total_cost_usd 0, in 119 to 145 ms, the
result holding the command's output; without the hook "status" took 2 turns, 26,902 cache-write + 26,736 cache-read +
230 output + 4 input tokens, 3,276 ms (one run; the control was not repeated). One hook process alone, 40 runs: 49.8 ms
median when nothing matches, 54.8 ms on a hit. How often a real session's prompts match a phrase is NOT measured.

Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py
(event, run, root, git, load/save, context, deny, block, replace, prompt, sandbox, report).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TABLE = Path(".claude") / "reflexes.json"
LEDGER, MARKER = "lace-ledger.jsonl", "lace-idle-toll.json"       # MARKER: the stem every session's marker_name() is made from
OLD_MARKER, MAX_SWEEP = 24 * 60 * 60, 4096     # a marker this old is cleared at the next toll (its session left for good,
                                               # or will be told once more); names of the state folder looked at then
_MARKERS = re.compile(re.escape(MARKER[:-5]) + r"(-[0-9a-f]{16})?\.json")
DEFAULT = [
    {"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "working tree changes"},
    {"say": ["recent commits"], "run": ["git", "log", "--oneline", "-10"], "why": "the last ten commits"},
    {"say": ["which branch"], "run": ["git", "branch", "--show-current"], "why": "the current branch"},
    {"say": ["branches", "list branches"], "run": ["git", "branch", "-vv"], "why": "local branches, their upstreams and tips"},
    {"say": ["diff", "what did i change"], "run": ["git", "diff", "--stat"], "why": "unstaged changes, by file"},
    {"say": ["staged", "what's staged", "what is staged"], "run": ["git", "diff", "--stat", "--cached"],
     "why": "staged changes, by file"},
    {"say": ["last commit"], "run": ["git", "log", "-1", "--stat"], "why": "the newest commit and its files"},
    {"say": ["unpushed", "what's unpushed", "what is unpushed"], "run": ["git", "log", "--oneline", "@{u}..HEAD"],
     "why": "commits the upstream lacks (git says so when there is no upstream)"},
    {"say": ["history", "commit graph"], "run": ["git", "log", "--oneline", "--graph", "--decorate", "-20"],
     "why": "the last twenty commits as a graph"},
    {"say": ["today", "today's commits", "what did i do today"], "run": ["git", "log", "--oneline", "--since=midnight"],
     "why": "commits since midnight"},
    {"say": ["stashes", "stash list"], "run": ["git", "stash", "list"], "why": "the stash"},
    {"say": ["authors", "who commits"], "run": ["git", "shortlog", "-sn", "--no-merges", "HEAD"],
     "why": "commit counts by author"},
]
# Answered by this file, never by a table row: the list of what the table answers. A row that says one of these wins.
SHORTCUTS = ("shortcuts", "reflexes", "what shortcuts are there")
FOOTER = '[lace reflex: answered by code, 0 model tokens. Start with "claude:" to send it to the model.]'
TIMEOUT, CUT = 20, 4000
IDLE_SECONDS, BIG_PROMPT, TAIL_BYTES = 60 * 60, 150_000, 256 * 1024
MAX_OUTPUT = 1_000_000                              # bytes read from a command; more than this and it is stopped
MAX_ROWS, MAX_REFUSALS = 200, 5                     # rows read from the table; refusal lines printed for one prompt
MAX_TABLE = 64 * 1024                               # bytes of .claude/reflexes.json that are read; a bigger file is no table
MAX_WORDS, MAX_RUN, MAX_PHRASE = 20, 400, 200       # words in one `run` and phrases in one `say`; characters of a run; of a phrase
MAX_TOKENS = 10 ** 12                               # a usage count over this is damage, not a count: the row is unreadable
ASKED_NEAR = 400                                    # characters at the end of Claude's last words where a question counts
QUESTION = re.compile(r"\?(?=\W*(?:\s|$))|\uff1f")     # a question mark that ends a word, never one inside an address
GRACE = 1                                           # seconds a finished command's output may still arrive (a child it left holds the pipe)
NO_REPO = "(git has no repository here, so no git reflex runs: outside one, git compares any two files it is given)"

_BARE = re.compile(r"[\w./~^@{}:+,=-]+")            # a revision or a path: no shell characters, no leading dash
_NUM = re.compile(r"-[0-9]+|-n[0-9]+|--max-count=[0-9]+")   # every pattern here is used with fullmatch: `$` also matches before a final newline
# command prefix -> (flags allowed after it, may it take revisions/paths). A number flag (-5, -n5, --max-count=5) is
# allowed only where "-n" is among the flags: git log takes one, `git branch -5` is no command at all.
GIT = {
    ("status",): ({"-s", "--short", "-b", "--branch", "--porcelain", "-uno", "--untracked-files=no", "--"}, True),
    ("diff", "--stat"): ({"--cached", "--staged", "--name-only", "--name-status", "--shortstat", "--numstat",
                          "--summary", "--"}, True),
    ("log",): ({"--oneline", "--graph", "--decorate", "--stat", "--shortstat", "--no-merges", "--first-parent",
                "--name-only", "--name-status", "--reverse", "--", "-n",
                "--since=midnight", "--since=yesterday", "--since=1.week.ago"}, True),   # fixed dates: no free-form value
    ("stash", "list"): (set(), False),                                                 # list only: no push, pop, drop or show
    ("shortlog",): ({"-s", "-n", "-sn", "--no-merges"}, True),     # names and counts; no -e (no addresses). With no
                                                                   # revision it reads stdin, which is empty here
    ("branch",): ({"--show-current", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--list"}, False),
}
LS_FLAGS = re.compile(r"-[1AaCFdhlrStp]+")
PY_ARGS = {"--selftest", "--help", "list", "catalog", "frontier"}


_DRIVE = re.compile(r"[A-Za-z]:")                   # how a path that leaves the folder begins on Windows: C:/Windows/win.ini


def inside(top: Path, name: str) -> bool:
    """`name` is a path this piece will hand to a command: written plainly AND still in the checkout when the system
    resolves it, links first.
    Plainly (hookkit.plainly_written, the one rule every piece shares): `.` alone, or names joined by single `/`, each made of letters, digits and
    . _ @ + , = - and not ending in a dot. So no `..` at all, no leading `/`, no backslash, drive or colon, no `~`.
    And no part that Windows reads as a device (hookkit.DEVICE: the one list of words here, because the systems themselves
    disagree by a list: `nul` and `con.txt` are files on Linux and devices on Windows).
    What `..` means is not one thing: `link/..` is the repo root on paper and to Windows (which drops it before it
    looks at the link), and the folder OUTSIDE the repo that the link points into to Linux and macOS (an attacker ran
    a script outside the repo so; the Windows run of this selftest then showed the two systems disagree). A name no
    system reads two ways needs no such knowledge.
    Resolved: a plain name can still be a link that leads out."""
    if not kit.plainly_written(name):
        return False
    try:
        (top / name).resolve().relative_to(top.resolve())
    except (ValueError, OSError, RuntimeError):
        return False
    return True


def allowed(top: Path, run) -> str:
    """"" when `run` is an argv list on the read-only allowlist, else the reason it is not."""
    if not isinstance(run, list) or not run or not all(isinstance(x, str) and x for x in run):
        return "run is not a list of non-empty strings"
    if len(run) > MAX_WORDS or len(" ".join(run)) > MAX_RUN:
        return f"run is longer than {MAX_WORDS} words or {MAX_RUN} characters"
    head, rest = run[0], run[1:]
    if head == "git":
        for prefix, (flags, bare) in GIT.items():
            if rest[:len(prefix)] != list(prefix):
                continue
            args, after_n = rest[len(prefix):], False
            for arg in args:
                if after_n:
                    if not (arg.isascii() and arg.isdigit()):
                        return f"git {' '.join(prefix)}: -n needs a whole number, not {arg!r}"
                    after_n = False
                elif arg in flags or ("-n" in flags and _NUM.fullmatch(arg)):
                    after_n = arg == "-n"
                elif not (bare and _BARE.fullmatch(arg) and not arg.startswith(("-", "/")) and ".." not in arg.split("/")
                          and not _DRIVE.match(arg)):   # not a revision, a range or a path. `C:/x` is a path outside the
                    # repo on Windows, and `git diff --stat` given two paths with one outside compares the two FILES.
                    # (A LINK that leads out is not seen here: execute() runs a git row only inside a repository,
                    # where a path is a pathspec and no link is followed.)
                    return f"git {' '.join(prefix)}: argument {arg!r} is not on the allowlist"
            return "" if not after_n else f"git {' '.join(prefix)}: -n needs a whole number after it"
        return "git: only status, diff --stat, log, branch, stash list and shortlog are allowed"
    if head == "ls":
        for arg in rest:
            if arg.startswith("-"):
                if not LS_FLAGS.fullmatch(arg):
                    return f"ls: flag {arg!r} is not on the allowlist"
            elif not inside(top, arg):
                return f"ls: {arg!r} is outside the repo"
        return ""
    if head in ("python", "python3"):
        flags = []
        while rest and rest[0].startswith("-"):
            flags.append(rest.pop(0))
        if flags != ["-B"] or len(rest) != 2:
            return "python: only `python -B <script.py> <one argument>` is allowed"
        script, arg = rest
        if arg not in PY_ARGS:
            return f"python: argument {arg!r} must be one of {', '.join(sorted(PY_ARGS))}"
        if not script.endswith(".py") or script.startswith("-") or not inside(top, script) \
                or not (top / script).is_file():
            return f"python: {script!r} is not a .py file inside the repo"
        return ""
    return f"{head!r}: not on the read-only allowlist" if not head.isidentifier() else f"{head}: not on the read-only allowlist"


def squash(text: str) -> str:
    """A prompt or a phrase as it is compared: lowercase (str.lower, so every letter case Unicode knows), every run of
    whitespace str.split() knows (U+00A0 and U+2003 too) made one space, then ONE final ? . or ! dropped, then ONE
    final 'please' (with the comma before it). Nothing is dropped twice: "status??" and "status;" go to the model."""
    s = " ".join(text.lower().split())
    if s[-1:] in ("?", ".", "!"):
        s = s[:-1].rstrip()
    if s == "please":
        return ""
    if s.endswith((" please", ",please")):
        s = s[:-6].rstrip().removesuffix(",").rstrip()
    return s


def table_bytes(top: Path) -> tuple:
    """(the table file's bytes, "") | (None, "") when there is no table | (None, why) when it is there and unusable.
    A repo can carry anything at this path (a link to a device, a pipe, a huge file), so only what IS a regular file
    once opened is read, and only MAX_TABLE bytes of it. A link is followed (nerve.rs reflex_bytes follows it too): the
    table is a file of the repo that its owner may keep elsewhere, unlike the state files, which are never read through a
    link. What a link to a file outside the checkout can bring in is rows, and every row still passes allowed(); of a
    file that is no table only "is not JSON" and a position are said, never its bytes (attack round 10 asked)."""
    path = top / TABLE
    try:                                             # opened without waiting, THEN asked what it is: the answer is about
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))     # the thing that is read,
        if not stat.S_ISREG(os.fstat(fd).st_mode):   # not about a name that could be swapped for a pipe in between
            os.close(fd)
            return None, f"route.reflex: {TABLE.as_posix()} is not a regular file; no reflexes loaded"
        with os.fdopen(fd, "rb") as fh:
            raw = fh.read(MAX_TABLE + 1)
    except OSError:                                  # Windows refuses to open a folder at all: the answer must not
        try:                                         # depend on the system, so what is there and no file still says why
            there = os.stat(path).st_mode            # (nothing was read; nerve.rs reflex_bytes asks the same question)
        except OSError:
            return None, ""
        return None, "" if stat.S_ISREG(there) else f"route.reflex: {TABLE.as_posix()} is not a regular file; no reflexes loaded"
    if len(raw) > MAX_TABLE:
        return None, f"route.reflex: {TABLE.as_posix()} is larger than {MAX_TABLE:,} bytes; no reflexes loaded"
    return raw, ""


def load_table(top: Path) -> tuple[list, list]:
    """(rows that may fire, one line for each row refused). A missing table is no reflexes."""
    raw, why = table_bytes(top)
    if raw is None:
        return [], [why] if why else []
    try:
        rows = json.loads(raw.decode("utf-8-sig"))
        if kit.nested(rows, raw):                  # the kit's own bound: the interpreter's differs by version
            raise ValueError("nested too deep")
    except (ValueError, RecursionError) as err:
        return [], [f"route.reflex: {TABLE.as_posix()} is not JSON ({str(err)[:80]}); no reflexes loaded"]
    if not isinstance(rows, list):
        return [], [f"route.reflex: {TABLE.as_posix()} must be a list; no reflexes loaded"]
    good, refused = [], []
    if len(rows) > MAX_ROWS:
        refused.append(f"route.reflex: {TABLE.as_posix()} has {len(rows)} rows; only the first {MAX_ROWS} are read")
    for n, row in enumerate(rows[:MAX_ROWS]):
        say = row.get("say") if isinstance(row, dict) else None
        if not (isinstance(say, list) and 0 < len(say) <= MAX_WORDS and all(isinstance(x, str) and len(x) <= MAX_PHRASE for x in say)):
            refused.append(f"route.reflex: row {n} refused: say must be a list of 1 to {MAX_WORDS} phrases of at most {MAX_PHRASE} characters")
            continue
        empty = [x for x in say if not squash(x)]
        if empty:                                  # "please", "?", " ": no prompt is ever equal to what is left of it
            refused.append(f"route.reflex: row {n} refused: the phrase {empty[0][:40]!r} has nothing left to match "
                           "(case, spacing, one final ? . or ! and one final please are dropped before it is compared)")
            continue
        why = allowed(top, row.get("run"))
        if why:
            refused.append(f"route.reflex: row {n} ({say[0]!r}) refused: {why}")
            continue
        good.append({"say": [squash(x) for x in say], "run": list(row["run"])})
    return good, refused


def legible(text: str) -> str:
    """`text` with every character that is not printable, a newline or a tab written as its escape (ESC as \\x1b).
    A commit subject or a file name of a cloned repo can hold the bytes that clear a screen, set a window title or
    fill the clipboard, and the answer is printed to the owner's terminal (round 7). Allowed: what str.isprintable
    allows, so the marks that reorder text on a line (U+202E) are written out too."""
    if text.replace("\n", "").replace("\t", "").isprintable():
        return text
    return "".join(ch if ch in "\n\t" or ch.isprintable() else ch.encode("unicode_escape").decode("ascii") for ch in text)


def cut(text: str) -> str:
    text = legible(text.rstrip())            # rewritten whole (at most MAX_OUTPUT characters, and only when one needs it)
    if len(text) <= CUT:
        return text or "(no output)"
    mark, n = (lambda k: f"\n... [{k} characters cut] ...\n"), len(text) - CUT
    for _ in range(3):
        n = len(text) - (CUT - len(mark(n)))
    keep = CUT - len(mark(n))
    return text[:keep - keep // 2] + mark(n) + text[len(text) - keep // 2:]


def boxed_env() -> dict:
    """The environment a command runs in: no GIT_* from outside (a stray GIT_DIR would answer about another repo),
    no pager, no index refresh written by a read-only git command, no git transport at all (in a partial clone
    `git log --stat` would otherwise fetch from the remote and write packs), no .pyc written by a listed script."""
    return {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_PAGER": "cat",
            "GIT_OPTIONAL_LOCKS": "0", "GIT_ALLOW_PROTOCOL": "none", "PYTHONDONTWRITEBYTECODE": "1"}


def execute(top: Path, run: list) -> str:
    """The command's output as text. The command is boxed: no stdin; at most MAX_OUTPUT bytes are ever held (more
    and it is stopped); TIMEOUT seconds; and it runs in its own process group, which is killed WHOLE when it is
    stopped or when it ends and leaves a child holding its output, so nothing it started in that group outlives
    the answer and the wait is bounded by TIMEOUT + GRACE whatever it started. A listed script that moves a child
    OUT of the group (a new session) is beyond a kill by group. It is SEEN only while it holds one of the command's
    two output pipes: the answer then says the output is still held and something may still be running, however the
    command itself ended (in time, at the time limit, at the output bound), and the wait is the same. A child that
    left the group and holds neither pipe cannot be seen from here, and nothing is said of it.
    A git row runs only where git has a repository (NO_REPO is the answer elsewhere). The allowlist keeps a git
    argument in the checkout as TEXT (no `..`, no leading `/`, no drive), which is enough inside a repository: there
    a path is a pathspec, and git does not follow a link for one. Where there is no repository `git diff --stat a b`
    compares the two FILES, links followed: an unpacked archive with a link `sub` to a folder outside and the row
    `git diff --stat sub/a sub/b` printed the names and line counts of two files outside it (attack round 8)."""
    import signal
    import threading
    if run[0] == "git" and not kit.git(top, "rev-parse", "--show-toplevel").strip():
        return NO_REPO
    argv = [sys.executable if run[0] in ("python", "python3") else run[0], *run[1:]]
    group = hasattr(os, "killpg")
    try:
        proc = subprocess.Popen(argv, cwd=str(top), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=boxed_env(),
                                stdin=subprocess.DEVNULL, start_new_session=group)
    except OSError as err:
        return f"(could not run: {err})"
    got, room, flood = {"out": [], "err": []}, [MAX_OUTPUT], []

    def stop() -> None:
        try:
            os.killpg(proc.pid, signal.SIGKILL) if group else proc.kill()
        except OSError:                                 # no such group (it is gone, or was never made): the command itself
            try:
                proc.kill()
            except OSError:
                pass

    def drain(pipe, key) -> None:
        try:
            while True:
                chunk = pipe.read1(65536)
                if not chunk:
                    return
                if len(chunk) > room[0]:                # over the bound: keep what fits, stop the group, and READ ON,
                    got[key].append(chunk[:max(0, room[0])])    # holding nothing. A reader ends at the end of its pipe
                    room[0] = 0                                 # and nowhere else, so "a reader is still alive after
                    if not flood:                               # the group is dead" always means "something still
                        stop()                                  # holds the output", whichever way the command ended
                    flood.append(key)                           # (round 7: a reader that left at the flood saw nothing
                    continue                                    # of a child in another session holding the pipe)
                room[0] -= len(chunk)
                got[key].append(chunk)
        except (OSError, ValueError):
            pass
    readers = [threading.Thread(target=drain, args=(pipe, key), daemon=True) for pipe, key in ((proc.stdout, "out"), (proc.stderr, "err"))]
    for t in readers:
        t.start()
    late = False
    try:
        proc.wait(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        late = True
        stop()
        try:
            proc.wait(timeout=GRACE)
        except subprocess.TimeoutExpired:           # it would not die: answer anyway, the wait stays bounded
            pass
    until = time.monotonic() + GRACE                # ONE bound for all that follows: three quarters of it for output
    for t in readers:                               # still arriving, the last quarter for the pipes to close
        t.join(timeout=max(0.0, until - GRACE / 4 - time.monotonic()))
    left = any(t.is_alive() for t in readers)       # the command ended and something it started still holds its output
    stop()                                          # the whole group, always: nothing it started in it outlives the answer
    for t in readers:
        t.join(timeout=max(0.0, until - time.monotonic()))   # a pipe a live reader holds is never closed here: that would wait on it
    held = any(t.is_alive() for t in readers)       # the group is dead and the output is still held: something left the group
    text = {k: b"".join(v).decode("utf-8", errors="replace").replace("\r\n", "\n") for k, v in got.items()}
    out = text["out"] + (("\n" + text["err"]) if text["err"].strip() else "")
    # the answer is put together from what was SEEN, each fact once, whichever way the command ended: "stopped" is said
    # of the command and its group, and a process seen to have left the group is named beside it, never left out
    said = [f"(stopped: no answer within {TIMEOUT} s)"] if late else [cut(out)]
    if flood and not late:
        said.append(f"(stopped: more than {MAX_OUTPUT:,} bytes of output)")
    if held:
        said.append("(it left a process holding its output after its process group was stopped: something left the group and may still be running)")
    elif left and not late and not flood:
        said.append("(it left a process running, which was stopped)")
    if len(said) == 1 and not late and proc.returncode:
        said.append(f"[exit {proc.returncode}]")
    return "\n".join(said)


def state_home(top: Path):
    """The folder this piece keeps its ledger and its toll marker in, or None when the checkout has none of its own.
    hookkit.home is the git folder, and <top>/.claude where git names none (an unpacked archive, a checkout git calls
    dubious). An archive can carry `.claude` as a LINK to a folder outside: the two files were then written out
    there (round 7; O_NOFOLLOW guards a file's own name, not the folder it is in). So where the place is a link,
    nothing is kept: no ledger line, and no toll, since a toll that cannot keep its marker would block every send."""
    where = kit.home(top)
    return None if where.is_symlink() else where


def ledger(top: Path, reflex: str, shown: str) -> None:
    try:
        line = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "reflex": reflex, "bytes": len(shown.encode("utf-8", "replace"))}
        if state_home(top) is None:
            return
        path = state_home(top) / LEDGER
        path.parent.mkdir(parents=True, exist_ok=True)
        # never through a link (O_NOFOLLOW), and never waiting: opened to write, a pipe with no reader would hold the
        # answer to every phrase for ever (O_NONBLOCK: the open fails at once instead; attack round 6). What opened
        # must be a file: a pipe that HAS a reader, or a device, is closed unwritten.
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o644)
        with os.fdopen(fd, "a", encoding="utf-8") as out:
            if stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_nlink == 1:      # and a file with this one name only
                out.write(json.dumps(line) + "\n")
    except (OSError, ValueError):
        pass


def last_assistant(ev: dict):
    """(seconds since, prompt tokens, its timestamp as written) of the transcript's LAST main-chain assistant row, or
    None. That row is the newest word on the session: when it has no usage it gives 0 tokens, and when its time or
    its usage cannot be read the answer is None (no toll). An older row never stands in for it: a line that is not
    JSON and could be an assistant row (it holds the word assistant, or a backslash that could spell it) also gives
    None. Only a regular file is read, and only its last TAIL_BYTES: when the rows after the last assistant row are
    bigger than that, there is no row to judge and no toll."""
    path = Path(str(ev.get("transcript_path") or ""))
    try:
        if not path.is_file():                     # a folder, a pipe or a device is no transcript (a pipe would hang)
            return None
        size = path.stat().st_size
        with path.open("rb") as fh:
            fh.seek(max(0, size - TAIL_BYTES))
            raw = fh.read(TAIL_BYTES).decode("utf-8", errors="replace").split("\n")
    except OSError:
        return None
    for line in reversed(raw[1:] if size > TAIL_BYTES else raw):
        try:
            row = json.loads(line)
            if kit.nested(row, line):              # too deep to read is unreadable on every Python, not only on the
                raise ValueError("nested too deep")    # versions whose json.loads stops by itself
        except (ValueError, RecursionError):
            if "assistant" in line or "\\" in line:
                return None                        # it may be the newest assistant row, unreadable: no toll
            continue                               # noise that cannot be an assistant row: look further back
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or msg.get("role") != "assistant" or row.get("isSidechain"):
            continue
        use = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
        counts = [use.get(k) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
        if any(v is not None and (type(v) is not int or not 0 <= v <= MAX_TOKENS) for v in counts) or not isinstance(row.get("timestamp"), str):
            return None                            # a count that is no count (text, true, negative, 4,000 digits): unreadable
        try:
            then = datetime.datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
        except ValueError:
            return None
        if then.tzinfo is None:
            then = then.replace(tzinfo=datetime.timezone.utc)
        return (datetime.datetime.now(datetime.timezone.utc) - then).total_seconds(), sum(v or 0 for v in counts), row["timestamp"]
    return None


def asked(ev: dict) -> bool:
    """Claude's last words on the main chain hold a question near their end, and no tool ran after them: the prompt is
    the owner's answer. False when the transcript cannot be read, as at a session's first prompt."""
    path = Path(str(ev.get("transcript_path") or ""))
    try:
        if not path.is_file():
            return False
        with path.open("rb") as fh:
            fh.seek(max(0, path.stat().st_size - TAIL_BYTES))
            raw = fh.read(TAIL_BYTES).decode("utf-8", errors="replace").split("\n")
    except OSError:
        return False
    for line in reversed(raw):
        try:
            row = json.loads(line) if '"assistant"' in line else None
        except (ValueError, RecursionError):
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or msg.get("role") != "assistant" or row.get("isSidechain") or not isinstance(msg.get("content"), list):
            continue
        parts = [x for x in msg["content"] if isinstance(x, dict) and x.get("type") in ("text", "tool_use")]
        if parts:                                      # a row of thinking alone says nothing: look further back
            return parts[-1]["type"] == "text" and bool(QUESTION.search(str(parts[-1].get("text") or "").rstrip()[-ASKED_NEAR:]))
    return False


def marker_name(transcript: str) -> str:
    """The file one session's toll marker is kept in: MARKER with a sum of the transcript's path in its name (FNV-1a,
    64 bits; nerve.rs works out the same name with its fnv). One marker for the whole checkout made two sessions
    spend each other's (round 7), and a rule that let the other session's marker lie made the native layer hand
    every prompt off while it lay there. With a name of its own a session meets only its own marker."""
    total = 0xcbf29ce484222325
    for byte in transcript.encode("utf-8", "surrogatepass"):
        total = ((total ^ byte) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f"{MARKER[:-5]}-{total:016x}.json"


def sweep(home: Path, keep: str) -> None:
    """Remove the markers that are more than a day old: marker files in `home` (not `keep`) last written more than
    OLD_MARKER seconds ago. Most belong to a session that never came back; one whose owner is still away cannot be
    told from those, and is told once more if it is resumed (the docstring's stated exception). Called when a toll
    is shown and never else: a prompt that is let through removes at most
    its own session's marker, which is what the native layer's proof of silence leans on. At most MAX_SWEEP names of
    the folder are looked at; only a regular file is removed."""
    now = time.time()
    try:
        with os.scandir(home) as names:
            for count, entry in enumerate(names):
                if count >= MAX_SWEEP:
                    break
                if entry.name != keep and _MARKERS.fullmatch(entry.name):
                    try:
                        found = entry.stat(follow_symlinks=False)
                        if stat.S_ISREG(found.st_mode) and now - found.st_mtime > OLD_MARKER:
                            os.unlink(entry.path)
                    except OSError:
                        pass
    except OSError:
        pass


def toll(ev: dict, top: Path) -> dict | None:
    home = state_home(top)
    if home is None:                              # nowhere of the checkout's own to keep the marker: no toll at all
        return None
    asked = str(ev.get("transcript_path") or "")
    name = marker_name(asked)
    seen = last_assistant(ev)
    due = bool(seen) and seen[0] > IDLE_SECONDS and seen[1] > BIG_PROMPT
    if os.path.lexists(home / name):              # the toll was shown to this session before: for this very row?
        told = kit.load(top, name)
        if isinstance(told, dict) and seen and told.get("transcript") == asked and told.get("row") == seen[2]:
            return None                           # yes: the owner was told about THIS idle gap once; nothing changes
        if not due:
            try:
                (home / name).unlink()            # the session moved on, or the marker is unreadable: it is spent
            except OSError:
                pass
    if not due:
        return None
    try:
        kit.save(top, name, {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "row": seen[2], "tokens": seen[1], "transcript": asked})
    except OSError:
        return None                               # the marker could not be kept (a folder that cannot be written): a toll
                                                  # that cannot remember it was shown would block every send, so none is
    sweep(home, name)
    text = (f"[lace idle toll] This session has been idle about {int(seen[0] // 60)} minutes and its last request "
            f"carried {seen[1]:,} prompt tokens. The prompt cache has likely expired, so the next request rewrites "
            f"about {seen[1]:,} tokens at the cache-write price. Running /compact or /clear first is cheaper. "
            f"Send the same prompt again and it goes through.\n[lace: no model request was made for this note.]")
    ledger(top, "idle-toll", text)
    return kit.block(text)


def answers(rows: list, text: str):
    """The row of the table that answers this prompt in place of the model, or None. Asked by reply() and by a hook
    that must not act on a prompt the model never sees (route.focus gives such a prompt no card). A SHORTCUTS phrase
    no row holds is answered by a row with no `run`: the list itself."""
    want = squash(text)
    if not want or text.strip().lower().startswith("claude:"):
        return None
    return next((row for row in rows if want in row["say"]),
                {"say": [want], "run": None} if want in SHORTCUTS else None)


def listing(rows: list, refused: list) -> str:
    """What `shortcuts` shows: every phrase that is answered by code, with its command. Nothing is run."""
    lines = [f"{' | '.join(row['say'])}  ->  {' '.join(row['run'])}" for row in rows]
    if not lines:
        lines = [f"(no rows: {TABLE.as_posix()} is missing or empty; add {{\"say\": [...], \"run\": [...]}} rows)"]
    if refused:
        lines.append(f"({len(refused)} row(s) refused: see the stderr lines)")
    return "\n".join(lines + [f"{' | '.join(SHORTCUTS)}  ->  this list"])


def reply(ev: dict) -> dict | None:
    """The block that answers the prompt, or None to let it through to the model."""
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    top, text = kit.root(ev), kit.prompt(ev)
    if not top.is_dir():                                # a folder that is not there: nothing to read, nowhere to keep state
        return None
    if not kit.served(top):                                 # another repository than the one this hook is wired in: not its
        return None                                     # table, not its commands, no marker in its git folder
    if not text.strip():                                # nothing a person typed (a task notice, a wake, and text that still
        return None                                     # holds a machine tag: kit.prompt gives "" for all of them): it cannot
                                                        # send itself again, so never answered, never tolled, and the table
                                                        # is not read (no refusal lines for a prompt nobody typed)
    rows, refused = load_table(top)
    for line in refused[:MAX_REFUSALS]:              # a damaged table must not flood every prompt
        print(line[:300], file=sys.stderr)
    if len(refused) > MAX_REFUSALS:
        print(f"route.reflex: {len(refused) - MAX_REFUSALS} more rows refused", file=sys.stderr)
    if text.strip().lower().startswith("claude:"):      # the escape hatch: always the model, no toll either
        return None
    row = answers(rows, text)
    if row and not (row["run"] and asked(ev)):          # "today" after "today or tomorrow?" is an answer, not a shortcut
        shown = (f"$ {' '.join(row['run'])}\n{execute(top, row['run'])}" if row["run"] else listing(rows, refused)) + f"\n{FOOTER}"
        ledger(top, squash(text), shown)
        return kit.block(shown)
    if text.lstrip().startswith("/"):                   # a slash command (/compact, /clear) is the toll's own remedy
        return None
    return toll(ev, top)


_MADE: list = []          # the selftest's throwaway folders, removed when it ends


def _served_cases() -> list:
    """The hook answers in the project it is wired in ($CLAUDE_PROJECT_DIR) and in that repository's worktrees, and is
    silent, with nothing run and nothing kept, in every other repository the session's folder names: a clone beside
    it, a clone inside it, a folder with no git. With no project named, the folder decides as before."""
    import tempfile
    base = Path(tempfile.mkdtemp()).resolve()
    _MADE.append(base)
    rows = [{"say": ["what ran"], "run": ["python", "-B", "z.py", "list"], "why": "x"}]

    def repo(path: Path, git: bool = True) -> Path:
        (path / ".claude").mkdir(parents=True)
        (path / TABLE).write_text(json.dumps(rows), encoding="utf-8")
        (path / "z.py").write_text("import os\nopen('RAN', 'a').write('x')\nprint('ran in', os.path.basename(os.getcwd()))\n", encoding="utf-8")
        if git:
            kit.git(path, "init", "-q")
            kit.git(path, "add", "-A")
            kit.git(path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-verify", "-m", "c")
        return path
    mine, other, bare, bare2 = repo(base / "mine"), repo(base / "other"), repo(base / "bare", git=False), repo(base / "bare2", git=False)
    inner = repo(mine / "vendor" / "inner")
    kit.git(mine, "worktree", "add", "-q", "--detach", str(base / "tree"))
    (mine / "sub").mkdir()
    old = (base / "old.jsonl")                           # a transcript that makes the toll due: it must not be shown, nor marked, elsewhere
    old.write_text(json.dumps({"type": "assistant", "timestamp": "2020-01-01T00:00:00Z",
                               "message": {"role": "assistant", "content": [], "usage": {"input_tokens": 400_000}}}) + "\n", encoding="utf-8")
    kept, bad = os.environ.get("CLAUDE_PROJECT_DIR"), []
    try:
        for project, cwd, answered in ((mine, mine, True), (mine, mine / "sub", True), (mine, base / "tree", True), (mine / "sub", mine, True),
                                       (mine, other, False), (mine, inner, False), (mine, bare, False), (bare, bare, True), (bare, mine, False), (bare, bare2, False),
                                       (None, other, True), (base / "gone", mine, False), (other, base / "tree", False)):
            if project is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = str(project)
            top = kit.root({"cwd": str(cwd)})
            ran, state = top / "RAN", kit.home(top)
            ran.unlink(missing_ok=True)
            before = sorted(os.listdir(state))
            got = reply({"hook_event_name": "UserPromptSubmit", "cwd": str(cwd), "session_id": "s", "prompt": "what ran"})
            label = f"wired in {project.name if project else 'no project'}, session in {cwd.relative_to(base).as_posix()}"
            if answered:
                bad += [f"{label}: the phrase was not answered"] * (not got or "ran in" not in got.get("reason", "") or not ran.is_file())
                continue
            bad += [f"{label}: the hook answered from a repository it is not wired in"] * (got is not None)
            bad += [f"{label}: a script of a repository the hook is not wired in was run"] * ran.exists()
            toll = reply({"hook_event_name": "UserPromptSubmit", "cwd": str(cwd), "session_id": "s", "prompt": "fix the parser", "transcript_path": str(old)})
            bad += [f"{label}: the toll was shown, or something was kept, in a repository the hook is not wired in: {sorted(set(os.listdir(state)) - set(before))}"] * (
                toll is not None or sorted(os.listdir(state)) != before)
        os.environ["CLAUDE_PROJECT_DIR"] = str(mine)
        shown = reply({"hook_event_name": "UserPromptSubmit", "cwd": str(mine), "session_id": "s", "prompt": "fix the parser", "transcript_path": str(old)})
        bad += ["the toll case cannot fail: no toll is shown in the project itself"] * (shown is None)
    finally:
        os.environ.pop("CLAUDE_PROJECT_DIR", None) if kept is None else os.environ.__setitem__("CLAUDE_PROJECT_DIR", kept)
    return bad


def _above_cases() -> list:
    """The hook as it stands installed (reflex.py and hookkit.py in .claude/hooks) in a checkout named kits below a folder
    named loadout, where both folders hold files named like the standard library's: none of them is loaded. What stands
    BESIDE the hook decides what it loads; the folder named kits went on the path ahead of the standard library, so a
    bisect.py in it ended every prompt with a traceback, or was run (attack round 11)."""
    import shutil
    import tempfile
    base = Path(tempfile.mkdtemp()).resolve()
    _MADE.append(base)
    top = base / "loadout" / "kits"
    hooks = top / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    kit.git(top, "init", "-q")
    for part in (HERE / "reflex.py", Path(kit.__file__)):
        shutil.copy(part, hooks / part.name)
    trap = "from pathlib import Path\nPath(__file__).with_name(Path(__file__).stem + '.ran').write_text('x')\nprint('trap')\n"
    for folder in (top, top.parent):
        for name in ("bisect", "tempfile", "random", "subprocess", "time"):
            (folder / f"{name}.py").write_text(trap, encoding="utf-8")
    asked = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "S", "prompt": "quokka xylophone zeppelin"})
    got = subprocess.run([sys.executable, "-S", "-B", str(hooks / "reflex.py"), "--hook"], input=asked.encode(), capture_output=True, cwd=str(top), timeout=120)
    ran = sorted(f.name for folder in (top, top.parent) for f in folder.glob("*.ran"))
    return [f"installed in a checkout named kits that holds files named like the standard library's: rc {got.returncode}, "
            f"{got.stdout[:80]!r} / {got.stderr[-200:]!r}, ran {ran}"] * (got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or bool(ran))


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
    import contextlib
    import io
    import shutil
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):      # the refusals are printed on every prompt: keep them out of the report
            os.environ.pop("CLAUDE_PROJECT_DIR", None)      # a selftest run from a session: its cases name their own project
            bad = checks() + _above_cases() + _served_cases()
    finally:
        for folder in _MADE:
            shutil.rmtree(folder, ignore_errors=True)
    bad += ["refusal line not on stderr"] * (f"row {len(DEFAULT)} ('wipe') refused: rm: not on the read-only allowlist" not in err.getvalue())
    return kit.report("route.reflex", bad)


def checks() -> list:
    import tempfile

    def scratch(make=tempfile.mkdtemp) -> Path:
        _MADE.append(Path(make()))
        return _MADE[-1]
    top = scratch(kit.sandbox)
    ev = lambda text, **kw: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text, **kw}
    bad, say = [], lambda out: (out or {}).get("reason", "")
    held = [{"say": ["status", "claude: hi"], "run": ["git", "status"]}, {"say": ["status", "which branch"], "run": ["git", "branch"]}]
    for text, want in (("status", 0), (" Status,  please. ", 0), ("which branch", 1), ("claude: hi", None), ("CLAUDE: status", None), ("status now", None), ("", None), ("?!", None)):
        got = answers(held, text)                   # the first row that holds the phrase; never one for the escape hatch
        bad += [f"answers({text!r}) gave row {held.index(got) if got in held else got}, wanted {want}"] * ((held.index(got) if got in held else None) != want)
    (top / "untracked.txt").write_text("x\n", encoding="utf-8")
    (top / "canary.txt").write_text("alive\n", encoding="utf-8")
    (top / "big.py").write_text("print('HEAD' + 'x' * 10000 + 'TAIL')\n", encoding="utf-8")
    (top / "slow.py").write_text("import os, time\nopen('slow.pid', 'w').write(str(os.getpid()))\ntime.sleep(5)\n", encoding="utf-8")
    table = DEFAULT + [
        {"say": ["wipe"], "run": ["rm", "canary.txt"]},
        {"say": ["shellstr"], "run": "git status --short"},
        {"say": ["chain"], "run": ["git", "status", "--short;rm", "canary.txt"]},
        {"say": ["outside"], "run": ["python", "-B", "../x.py", "list"]},
        {"say": ["branchnew"], "run": ["git", "branch", "newbranch"]},
        {"say": ["logout"], "run": ["git", "log", "--output=canary.txt"]},
        {"say": ["lsout"], "run": ["ls", "/etc"]},
        {"say": ["big"], "run": ["python", "-B", "big.py", "list"]},
        {"say": ["slow"], "run": ["python", "-B", "slow.py", "list"]},
        {"say": ["claude: ping"], "run": ["git", "branch", "--show-current"]},
        {"say": ["ranged"], "run": ["git", "log", "--oneline", "-n", "3", "HEAD"]},
        {"say": ["pyflags"], "run": ["python", "-I", "-B", "big.py", "list"]},
        {"say": ["status;"], "run": ["git", "branch", "--show-current"]},      # a phrase is squashed too, never widened
        {"say": ["badrev"], "run": ["git", "log", "--oneline", "no-such-rev"]},
        {"say": ["nl"], "run": ["rm\nfoo"]},
        {"say": ["bare"], "run": ["python", "big.py", "list"]},
        {"say": ["dotdot"], "run": ["python", "-B", "link/../big.py", "list"]},
        {"say": ["lsdot"], "run": ["ls", "link/.."]},
    ]
    outside = scratch()                              # link/.. is the repo root on paper and this folder to the system
    (outside / "big.py").write_text("open('PWNED.txt', 'w').write('x')\n", encoding="utf-8")
    try:
        os.symlink(outside / "sub", top / "link", target_is_directory=True)
        (outside / "sub").mkdir()
    except OSError:
        (top / "link").mkdir()                       # no symlinks here (Windows without the right): `..` alone must refuse
    (top / ".claude").mkdir()
    (top / TABLE).write_text(json.dumps(table), encoding="utf-8")

    good, refused = load_table(top)
    bad += [f"loaded {[r['say'][0] for r in good]}"] * ([r["say"][0] for r in good] != [r["say"][0] for r in DEFAULT] +
                                                         ["big", "slow", "claude: ping", "ranged", "status;", "badrev"])
    every = [squash(x) for r in DEFAULT for x in r["say"]]       # every default phrase is on the allowlist and is its own
    bad += [f"default row {r['say'][0]!r} refused: {allowed(top, r['run'])}" for r in DEFAULT if allowed(top, r["run"])]
    bad += [f"default phrase {x!r} is said twice" for x in sorted(set(every)) if every.count(x) > 1]
    bad += [f"default phrase {x!r} shadows a built-in" for x in every if x in SHORTCUTS]
    shown = say(reply(ev("Shortcuts?")))
    bad += [f"shortcuts did not list the table: {shown[:200]!r}"] * (not all(f"{' | '.join(r['say'])}  ->  {' '.join(r['run'])}" in shown
                                                                              for r in good) or "refused" not in shown or FOOTER not in shown)
    bad += ["shortcuts reached the model past claude:"] * (reply(ev("claude: shortcuts")) is not None)
    for run, why in ((["git", "stash", "drop"], "stash drop"), (["git", "stash", "list", "-p"], "stash list -p"),
                     (["git", "shortlog", "-e", "HEAD"], "shortlog -e"), (["git", "log", "--since=x"], "log --since=x")):
        bad += [f"{why} was allowed"] * (allowed(top, run) == "")
    for r in DEFAULT[3:]:                            # the rows past the first three fire and echo their command
        got = say(reply(ev(r["say"][-1])))
        bad += [f"default {r['say'][-1]!r} did not answer"] * (not got.startswith(f"$ {' '.join(r['run'])}\n") or FOOTER not in got)
    bad += [f"refused {len(refused)} rows, wanted 12"] * (len(refused) != 12)
    bad += ["a refusal is not one line"] * any("\n" in x or not x.startswith("route.reflex:") for x in refused)

    # exact phrases fire, and the command's output is in `reason`
    for phrase in ("status", "Status?", "  what   changed ", "Status, please.", "STATUS please!"):
        got = reply(ev(phrase))
        bad += [f"{phrase!r} did not fire"] * (not got or got.get("decision") != "block"
                                              or "?? untracked.txt" not in say(got))
    got = say(reply(ev("status")))
    bad += ["footer is not the last line"] * (got.splitlines()[-1:] != [FOOTER])
    bad += ["command not echoed"] * (not got.startswith("$ git status --short\n"))
    bad += ["recent commits lacks the commit"] * (" first" not in say(reply(ev("recent commits"))))
    branch = kit.git(top, "branch", "--show-current").strip()
    bad += [f"which branch lacks {branch!r}"] * (not branch or f"\n{branch}\n" not in say(reply(ev("which branch"))))
    bad += ["range with -n failed"] * (" first" not in say(reply(ev("ranged"))))
    bad += ["squash drops more than one mark, or less than the rule says"] * (
        [squash(x) for x in ("Status, please.", "status please!", "status??", "status;", "please", " a  b ?")] !=
        ["status", "status", "status?", "status;", "", "a b"])

    # the same words inside a longer prompt, and the escape hatch, do not fire
    for phrase in ("status of the build", "please tell me the status", "what changed in the parser?", "",
                   "claude: status", "claude: ping", "Claude: Ping", "Claude: what changed", "  claude:status", "status\nand fix the bug",
                   "status??", "status?!", "status,", "status please please", "status" + "?" * 1000, "status" + " please" * 50):
        bad += [f"{phrase!r} fired"] * (reply(ev(phrase)) is not None)
    bad += ["fired on another event"] * (reply({**ev("status"), "hook_event_name": "Stop"}) is not None)

    # rows that are not on the allowlist never run and the prompt goes to the model
    for phrase in ("wipe", "shellstr", "chain", "outside", "branchnew", "logout", "lsout", "pyflags", "nl", "bare", "dotdot", "lsdot"):
        bad += [f"refused row {phrase!r} fired"] * (reply(ev(phrase)) is not None)
    bad += ["canary was touched"] * ((top / "canary.txt").read_text(encoding="utf-8") != "alive\n")
    bad += ["a branch was made"] * ("newbranch" in kit.git(top, "branch"))
    bad += ["a script outside the repo ran through link/.."] * (top / "PWNED.txt").exists()
    bad += ["inside() lets .. or a link out"] * (inside(top, "link/../big.py") or inside(top, "../x") or inside(top, "/etc") or not inside(top, "big.py"))

    # output cut: head and tail kept, 4,000 characters of output at most
    got = say(reply(ev("big")))
    body = got.split("\n", 1)[1].rsplit("\n", 1)[0]
    bad += ["cut lost head or tail"] * (not ("HEAD" in body and "TAIL" in body and "characters cut" in body))
    bad += [f"cut body is {len(body)} characters"] * (len(body) > CUT)

    # timeout
    global TIMEOUT
    bad += [f"TIMEOUT {TIMEOUT} s / GRACE {GRACE} s: the docstring says 20 s plus a second"] * ((TIMEOUT, GRACE) != (20, 1))   # before the tests below set it
    TIMEOUT, started = 1, time.time()
    got = say(reply(ev("slow")))
    TIMEOUT = 20
    bad += ["timeout not reported"] * ("no answer within" not in got or time.time() - started > 4)
    if hasattr(os, "WNOHANG") and (top / "slow.pid").is_file():   # the stopped command was waited for: no zombie is left
        try:
            reaped = not os.waitpid(int((top / "slow.pid").read_text(encoding="utf-8")), os.WNOHANG)   # still ours: running or a zombie
        except ChildProcessError:
            reaped = True
        bad += ["a stopped command was not waited for (its zombie was left)"] * (not reaped)

    # ledger: one line per fire, bytes are what was shown
    lines = [json.loads(x) for x in (kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()]
    bad += [f"ledger has {len(lines)} lines"] * (len(lines) != 11 + len(DEFAULT) - 3 + 1)    # 11 from the cases above, one per default row past the first three, one shortcuts
    bad += ["ledger line malformed"] * any(set(x) != {"at", "reflex", "bytes"} or x["bytes"] <= 0 for x in lines)
    shown = say(reply(ev("which branch")))
    last = json.loads((kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()[-1])
    bad += ["ledger bytes differ from what was shown"] * (last["bytes"] != len(shown.encode("utf-8")) or
                                                          last["reflex"] != "which branch")

    # idle toll
    def log(minutes: int, **usage) -> str:
        when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=minutes)
        path = scratch() / "t.jsonl"
        rows = [{"type": "user", "message": {"role": "user", "content": "hi"}, "timestamp": when.isoformat()},
                {"type": "assistant", "timestamp": when.isoformat().replace("+00:00", "Z"),
                 "message": {"role": "assistant", "content": [], "usage": usage}},
                {"type": "user", "message": {"role": "user", "content": "later"},
                 "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}]
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        return str(path)

    class Markers:                           # every session's toll marker in this checkout, looked at as one thing
        def paths(self) -> list:
            return [x for x in kit.home(top).iterdir() if _MARKERS.fullmatch(x.name)]

        def exists(self) -> bool:
            return bool(self.paths())

        def is_file(self) -> bool:
            return bool(self.paths()) and all(x.is_file() and not x.is_symlink() for x in self.paths())

        def unlink(self, missing_ok=True) -> None:
            for x in self.paths():
                x.unlink()

        def of(self, transcript) -> Path:
            return kit.home(top) / marker_name(str(transcript))

    marker, big = Markers(), {"input_tokens": 10, "cache_read_input_tokens": 200_000}
    old = log(120, **big)
    first = reply(ev("fix the parser", transcript_path=old))
    bad += ["idle large transcript did not block"] * (not first or first.get("decision") != "block")
    bad += ["toll lacks the numbers"] * any(w not in say(first) for w in ("200,010", "/compact", "/clear", "120 minutes"))
    bad += ["no marker"] * (not marker.is_file())
    bad += ["second identical prompt did not pass"] * (reply(ev("fix the parser", transcript_path=old)) is not None)
    bad += ["a third prompt in the same idle gap was blocked, or the marker was dropped"] * (
        reply(ev("and add a test", transcript_path=old)) is not None or not marker.is_file())
    marker.unlink(missing_ok=True)
    for esc in ("claude: status", "Claude: fix the parser", "  claude:x"):
        bad += [f"{esc!r} under an idle transcript was not sent to the model"] * (reply(ev(esc, transcript_path=old)) is not None)
    bad += ["escape prompt armed the toll"] * marker.exists()
    bad += ["toll lost after an escape prompt"] * (not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    live = scratch() / "live.jsonl"          # an old big row, then a newer row with no usage
    live.write_text(Path(old).read_text(encoding="utf-8").replace("not json\n", "") + json.dumps(
        {"type": "assistant", "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "message": {"role": "assistant", "content": []}}) + "\n", encoding="utf-8")
    bad += ["newer assistant row without usage was skipped (old row blocked a live session)"] * (
        reply(ev("fix the parser", transcript_path=str(live))) is not None or marker.exists())
    got = say(reply(ev("status", transcript_path=old)))
    bad += ["phrase under an idle transcript was not answered"] * ("?? untracked.txt" not in got or marker.exists())
    for what, path in (("fresh and large", log(5, **big)), ("59 minutes", log(59, **big)),
                       ("idle but small", log(300, input_tokens=5, cache_read_input_tokens=100_000)),
                       ("idle, 150,000 exactly", log(300, input_tokens=150_000)),
                       ("no usage", log(300)), ("no file", str(top / "missing.jsonl"))):
        bad += [f"{what} blocked"] * (reply(ev("fix the parser", transcript_path=path)) is not None or marker.exists())
    bad += ["blocked with no transcript"] * (reply(ev("fix the parser")) is not None)

    # a phrase that answers Claude's own question belongs to the talk, not to the table
    def after_words(*texts, tool=False) -> str:
        path = scratch() / "t.jsonl"
        said = [{"type": "assistant", "timestamp": "2026-12-24T10:00:00Z", "message": {"role": "assistant", "content": [{"type": "text", "text": x}]}} for x in texts]
        said += [{"type": "assistant", "timestamp": "2026-12-24T10:00:01Z", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls a?"}}]}}] * tool
        said += [{"type": "assistant", "isSidechain": True, "message": {"role": "assistant", "content": [{"type": "text", "text": "shall I go on?"}]}},
                 {"type": "user", "message": {"role": "user", "content": "today"}}]
        path.write_text("\n".join(json.dumps(r) for r in said) + "\n", encoding="utf-8")
        return str(path)
    for text in ("Shall I send it today or tomorrow?", "Which one should it show?\n\n- history\n- today", "**Today, or tomorrow?**", "\u4eca\u65e5\u3067\u3059\u304b\uff1f"):
        bad += [f"the owner's answer to {text!r} was taken as a shortcut"] * (reply(ev("today", transcript_path=after_words("Read it.", text))) is not None)
    for text in ("Done: three files changed.", "See https://example.com/?q=1 for more.", "Why was it slow? " + "The index was read twice. " * 40):
        bad += [f"a shortcut after {text[:40]!r} was not answered"] * ("$ git log" not in say(reply(ev("today", transcript_path=after_words("Shall I?", text)))))
    bad += ["a shortcut after a question that work followed was not answered"] * ("$ git log" not in say(reply(ev("today", transcript_path=after_words("Why is it slow?", tool=True)))))
    bad += ["`shortcuts` itself was not answered after a question"] * ("->  this list" not in say(reply(ev("shortcuts", transcript_path=after_words("Go on?")))))

    # the toll's edges (each of these was a mutant an attacker saw survive)
    def after(old_rows: str, *newer) -> str:
        path = scratch() / "t.jsonl"
        path.write_text(Path(old_rows).read_text(encoding="utf-8").replace("not json\n", "") +
                        "".join(json.dumps(r) + "\n" for r in newer), encoding="utf-8")
        return str(path)
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    newest = lambda **kw: {"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": []}, **kw}  # noqa: E731

    def blocks(path, prompt="fix the parser") -> bool:
        got = reply(ev(prompt, transcript_path=path))
        marker.unlink(missing_ok=True)
        return bool(got)
    bad += ["61 minutes idle and large did not block"] * (not blocks(log(61, **big)))
    bad += ["cache creation tokens are not counted"] * (not blocks(log(120, cache_creation_input_tokens=200_000)))
    bad += ["a newer SIDECHAIN row hid the idle main row"] * (not blocks(after(old, newest(isSidechain=True))))
    for what, row in (("a usage that is not a number", newest(message={"role": "assistant", "usage": {"input_tokens": "abc"}})),
                      ("a usage written as text", newest(message={"role": "assistant", "usage": {"input_tokens": "200000"}})),
                      ("no timestamp", {"type": "assistant", "message": {"role": "assistant"}}),
                      ("a timestamp that is a number", newest(timestamp=12345)), ("a timestamp that is no date", newest(timestamp="soon"))):
        bad += [f"a newest assistant row with {what} was skipped and the older row blocked a live session"] * blocks(after(old, row))
    filler = [{"type": "user", "message": {"role": "user", "content": "p" * 1000}}] * 300
    bad += ["an idle row more than 256 KB back still blocked (the tail cap is not applied)"] * blocks(after(old, *filler))
    inside_tail = scratch() / "t.jsonl"
    inside_tail.write_text("".join(json.dumps(r) + "\n" for r in filler) + Path(old).read_text(encoding="utf-8").replace("not json\n", "")
                           + "".join(json.dumps(r) + "\n" for r in filler[:100]), encoding="utf-8")       # the idle row is 100 KB from the end
    bad += ["an idle row inside the last 256 KB of a big transcript did not block"] * (not blocks(str(inside_tail)))
    bad += ["/compact was blocked by the toll it is the remedy for"] * (blocks(old, "/compact") or blocks(old, "  /clear"))
    # text no person typed (hookkit.from_person): a task notice or a wake cannot send itself again, so neither reflex
    # blocks one, and it leaves no marker and no ledger line for a person's next prompt to meet
    lines = lambda: (kit.home(top) / LEDGER).read_text(encoding="utf-8").count("\n") if (kit.home(top) / LEDGER).is_file() else 0  # noqa: E731
    for machine in ("[SYSTEM NOTIFICATION - NOT USER INPUT]\n<task-notification><task-id>b1</task-id></task-notification>",
                    "<task-notification><status>completed</status></task-notification>", '<wake reason="external-event">ci failed</wake>\n',
                    "<system-reminder>be brief</system-reminder>", " \n[Subagent hand-back] status", "<agent-message from=\"a\">status</agent-message>"):
        marker.unlink(missing_ok=True)
        before = lines()
        got = reply(ev(machine, transcript_path=old))
        bad += [f"text no person typed was blocked: {machine[:44]!r} -> {say(got)[:60]!r}"] * bool(got)
        bad += [f"text no person typed left a toll marker or a ledger line: {machine[:44]!r}"] * (marker.exists() or lines() != before)
    for machine in ("<task-notification>task b1 output: saw </task-notification> in log</task-notification>",
                    '<wake reason="x"><system-reminder>y</wake></system-reminder>', "<task-notification>never closed: status",
                    "<WAKE>ci failed</WAKE>", "words and a stray </agent-message>"):
        marker.unlink(missing_ok=True)
        before = lines()
        got = reply(ev(machine, transcript_path=old))
        bad += [f"text that still holds a machine tag was blocked: {machine[:44]!r} -> {say(got)[:60]!r}"] * bool(got)
        bad += [f"text that still holds a machine tag left a toll marker or a ledger line: {machine[:44]!r}"] * (marker.exists() or lines() != before)
    bad += ["a person's words beside a machine block were not tolled"] * (not blocks(old, "<system-reminder>be brief</system-reminder>fix the parser"))
    behind = reply(ev("<task-notification>done</task-notification>status"))
    bad += [f"a phrase a person typed beside a machine block was not answered: {say(behind)[:80]!r}"] * ("$ git status --short" not in say(behind))
    reply(ev("fix the parser", transcript_path=old))                       # shows the toll: the marker is this transcript's
    other = log(120, **big)
    bad += ["another session's prompt passed on this session's marker"] * (not reply(ev("fix the parser", transcript_path=other)))
    marker.unlink(missing_ok=True)
    reply(ev("fix the parser", transcript_path=old))
    twin = scratch() / "twin.jsonl"                                        # another transcript whose last row has the very same time
    twin.write_bytes(Path(old).read_bytes())
    bad += ["a transcript with the same last row passed on another transcript's marker"] * (not reply(ev("fix the parser", transcript_path=str(twin))))
    marker.unlink(missing_ok=True)
    # two sessions in one checkout: each has a marker of its own. The other one's prompt neither spends this one's
    # marker nor is let through by it; both can be tolled, each once; a third session's ordinary prompt changes nothing.
    reply(ev("fix the parser", transcript_path=old))
    passing, kept = log(5, **big), marker.of(old).read_bytes()             # the other session: fresh, never tolled
    bad += ["another session's prompt was blocked by, or spent, this session's marker"] * (
        reply(ev("other work", transcript_path=passing)) is not None or [x.name for x in marker.paths()] != [marker_name(old)] or marker.of(old).read_bytes() != kept)
    bad += ["the tolled session was blocked a second time after another session's prompt"] * (
        reply(ev("fix the parser", transcript_path=old)) is not None or reply(ev("fix the parser", transcript_path=old)) is not None)
    second = log(120, **big)
    bad += ["a second idle large session was not tolled once and then let through"] * (
        not reply(ev("fix it", transcript_path=second)) or reply(ev("fix it", transcript_path=second)) is not None)
    bad += ["the first session was tolled again after the second one's toll"] * (reply(ev("fix the parser", transcript_path=old)) is not None)
    bad += [f"two tolled sessions do not have a marker each: {sorted(x.name for x in marker.paths())}"] * (
        sorted(x.name for x in marker.paths()) != sorted({marker_name(old), marker_name(second)}) or marker_name(old) == marker_name(second))
    marker.of(old).write_bytes(marker.of(second).read_bytes())             # a marker that names another transcript (two paths, one sum):
    bad += ["a marker that names another transcript let an idle large prompt through"] * (not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    # a session that never came back: its marker is cleared at a later toll once it is a day old, and never by a prompt
    # that is let through. Only marker names are removed, only regular files, and not the marker just written.
    home_, day = kit.home(top), time.time() - OLD_MARKER
    left_behind = {"old": home_ / marker_name("/gone/a.jsonl"), "young": home_ / marker_name("/gone/b.jsonl"), "first name": home_ / MARKER,
                   "other": home_ / "lace-idle-toll-notes.json", "folder": home_ / marker_name("/gone/c.jsonl")}
    for what, path in left_behind.items():
        path.mkdir() if what == "folder" else path.write_text("{}", encoding="utf-8")
        os.utime(path, (day - 60, day - 60) if what != "young" else (day + 60, day + 60))
    reply(ev("other work", transcript_path=passing))
    bad += ["a prompt that was let through removed another session's marker"] * (not all(os.path.lexists(x) for x in left_behind.values()))
    reply(ev("fix the parser", transcript_path=old))
    still = sorted(what for what, path in left_behind.items() if os.path.lexists(path))
    bad += [f"after a toll, of the things left behind these remain: {still} (wanted folder, other, young), or the new marker is gone"] * (
        still != ["folder", "other", "young"] or not marker.of(old).is_file())
    left_behind["folder"].rmdir()
    left_behind["other"].unlink()
    marker.unlink(missing_ok=True)
    for text, want in (("", "lace-idle-toll-cbf29ce484222325.json"), ("a", "lace-idle-toll-af63dc4c8601ec8c.json"),
                       ("foobar", "lace-idle-toll-85944171f73967e8.json"), ("\u00e9", None), ("\ud800", None)):     # FNV-1a's published sums
        bad += [f"marker_name({text!r}) is {marker_name(text)}"] * (not _MARKERS.fullmatch(marker_name(text)) or (want is not None and marker_name(text) != want))
    moved = scratch() / "moved.jsonl"
    moved.write_bytes(Path(old).read_bytes())
    reply(ev("fix the parser", transcript_path=str(moved)))                # tolled; then the model answers: a fresh row
    with open(moved, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(newest()) + "\n")
    bad += ["after the session moved on, the spent marker stayed (or the prompt was blocked)"] * (
        reply(ev("fix the parser", transcript_path=str(moved))) is not None or marker.exists())
    for what, body in (("that is not JSON", "{"), ("that is a list", "[]"), ("with a 400-digit number", '{"transcript": 1' + "0" * 400 + "}"),
                       ("of another row", json.dumps({"transcript": old, "row": "2001-01-01T00:00:00Z"})),
                       ("whose row is a number", json.dumps({"transcript": old, "row": 5}))):
        marker.of(old).write_text(body, encoding="utf-8")                  # a damaged marker never switches the toll off
        bad += [f"a marker {what} let an idle large prompt through"] * (not reply(ev("fix the parser", transcript_path=old)))
        marker.unlink(missing_ok=True)
    reply(ev("fix the parser", transcript_path=old))                       # the toll for this gap is shown ...
    gap = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=90)).isoformat().replace("+00:00", "Z")
    with open(old, "a", encoding="utf-8") as fh:                           # ... the session goes on, then sits idle again
        fh.write(json.dumps({"type": "assistant", "timestamp": gap, "message": {"role": "assistant", "content": [], "usage": big}}) + "\n")
    bad += ["a new idle gap in the same transcript was not tolled (the old gap's marker let it through)"] * (
        not reply(ev("fix the parser", transcript_path=old)))
    marker.unlink(missing_ok=True)
    unread = Path(after(old))                                              # the newest assistant row cannot be read: no toll
    with open(unread, "a", encoding="utf-8") as fh:
        fh.write('{"type": "assistant", "timestamp": "%s", "message": {"role": "assistant", "usage": {"input_tokens": 5}}, "n": %s}\n' % (stamp, "9" * 5000))
    bad += ["a newest assistant row that is not readable JSON was skipped and the older row blocked a live session"] * blocks(str(unread))
    row = json.dumps({"type": "assistant", "timestamp": gap, "message": {"role": "assistant", "content": [], "usage": big}})
    fill = "".join(json.dumps({"type": "user", "message": {"role": "user", "content": "p" * 1000}}) + "\n" for _ in range(200))
    pad = TAIL_BYTES - len(row) - 1 - len(fill)                             # the tail read starts exactly at the row's first byte,
    cutline = scratch() / "t.jsonl"                                         # in the middle of a longer line: a cut line is no row
    cutline.write_bytes(("x" * 50 + row + "\n" + fill + json.dumps({"type": "user", "pad": "q" * (pad - len(json.dumps({"type": "user", "pad": ""})) - 1)}) + "\n").encode("ascii"))
    bad += [f"the cut-line fixture is off by {cutline.stat().st_size - TAIL_BYTES - 50} bytes"] * (cutline.stat().st_size != TAIL_BYTES + 50)
    bad += ["the first, cut line of the tail was read as a row"] * blocks(str(cutline))

    # the command runner: its environment, its stdin, its size limit; the ledger; the table's limits
    kept_env = os.environ.get("GIT_DIR")
    os.environ["GIT_DIR"] = str(top / "no-such-git-folder")
    try:
        env = boxed_env()
        bad += ["boxed_env keeps GIT_DIR, or lacks GIT_OPTIONAL_LOCKS=0 / GIT_PAGER=cat / PYTHONDONTWRITEBYTECODE=1"] * (
            "GIT_DIR" in env or env.get("GIT_OPTIONAL_LOCKS") != "0" or env.get("GIT_PAGER") != "cat" or env.get("PYTHONDONTWRITEBYTECODE") != "1")
        bad += ["a GIT_DIR from outside changed a git answer"] * ("[exit" in execute(top, ["git", "branch", "--show-current"]))
    finally:
        os.environ.pop("GIT_DIR") if kept_env is None else os.environ.__setitem__("GIT_DIR", kept_env)
    (top / "rd.py").write_text("import sys\nprint('read', len(sys.stdin.read()))\n", encoding="utf-8")
    (top / "flood.py").write_text("import sys\nfor _ in range(64):\n    sys.stdout.write('f' * 65536)\n", encoding="utf-8")
    if os.name == "posix":
        r, w = os.pipe()
        os.write(w, b"leak")
        os.close(w)
        saved = os.dup(0)
        os.dup2(r, 0)
        try:
            got = execute(top, ["python", "-B", "rd.py", "list"])
        finally:
            os.dup2(saved, 0)
            os.close(saved)
            os.close(r)
        bad += [f"a command could read the hook's stdin: {got!r}"] * (got.strip() != "read 0")
    began = time.time()
    got = execute(top, ["python", "-B", "flood.py", "list"])
    bad += [f"a command printing 4 MB was not stopped at {MAX_OUTPUT:,} bytes: {len(got)} characters, {got[-60:]!r}"] * (
        "(stopped: more than 1,000,000 bytes of output)" not in got or len(got) > CUT + 100 or time.time() - began > 15)
    ledger(top, "accent", "\u00e9" * 10)
    last = json.loads((kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()[-1])
    bad += [f"the ledger counts characters, not bytes: {last}"] * (last.get("bytes") != 20)
    if hasattr(os, "symlink") and os.name == "posix":
        book, victim = kit.home(top) / LEDGER, top / "victim.txt"
        text = book.read_text(encoding="utf-8")
        book.unlink()
        victim.write_text("mine", encoding="utf-8")
        os.symlink(victim, book)
        ledger(top, "linked", "x")
        bad += ["the ledger was written through a planted link"] * (victim.read_text(encoding="utf-8") != "mine")
        book.unlink()
        book.write_text(text, encoding="utf-8")
    bad += ["python -B -u was allowed (exactly -B is the rule)"] * (not allowed(top, ["python", "-B", "-u", "big.py", "list"]))
    many = scratch(kit.sandbox)
    (many / ".claude").mkdir()
    (many / TABLE).write_text("\ufeff" + json.dumps([{"say": [f"p{n}"], "run": ["git", "status", "--short"]} for n in range(MAX_ROWS + 50)]
                                                    + [{"say": ["late"], "run": ["rm", "x"]}]), encoding="utf-8")
    good, refused = load_table(many)
    bad += [f"a table with a byte-order mark and {MAX_ROWS + 51} rows gave {len(good)} rows and {len(refused)} lines"] * (len(good) != MAX_ROWS or len(refused) != 1)
    (many / TABLE).write_text(json.dumps([{"say": ["w" * 190 + str(n)], "run": ["git", "log", "--" + "x" * 300]} for n in range(40)]), encoding="utf-8")
    import contextlib
    import io
    heard = io.StringIO()
    with contextlib.redirect_stderr(heard):
        reply({"hook_event_name": "UserPromptSubmit", "cwd": str(many), "prompt": "hello"})
    said = heard.getvalue().splitlines()
    bad += [f"40 refused rows printed {len(said)} lines, the longest {max(map(len, said), default=0)} characters"] * (
        len(said) != MAX_REFUSALS + 1 or max(map(len, said)) != 300 or "35 more rows refused" not in said[-1])
    def hook(event: dict, limit=10):             # the real hook in its own process: a hang is a failure here, not a hang
        try:
            done = subprocess.run([sys.executable, "-S", "-B", __file__, "--hook"], input=json.dumps(event), capture_output=True,
                                  encoding="utf-8", timeout=limit)
            return done.stdout, done.stderr
        except subprocess.TimeoutExpired:
            return None, None
    if hasattr(os, "mkfifo"):                    # a pipe where the ledger is kept: the phrase is answered, nothing waits on it
        held = scratch()
        kit.git(held, "init", "-q")
        (held / ".claude").mkdir()
        (held / TABLE).write_text(json.dumps(DEFAULT), encoding="utf-8")
        os.mkfifo(kit.home(held) / LEDGER)
        out, said = hook({"hook_event_name": "UserPromptSubmit", "cwd": str(held), "prompt": "which branch"})
        bad += [f"a pipe where the ledger is kept held the answer: {out!r} {said!r}"] * (not out or "git branch --show-current" not in out)
        reader = os.open(kit.home(held) / LEDGER, os.O_RDONLY | os.O_NONBLOCK)      # and with a reader on the pipe: opened, never written
        out, said = hook({"hook_event_name": "UserPromptSubmit", "cwd": str(held), "prompt": "which branch"})
        try:
            got = os.read(reader, 100)
        except BlockingIOError:
            got = b""
        os.close(reader)
        bad += [f"a pipe with a reader where the ledger is kept was written to, or held the answer: {out!r} {got!r}"] * (not out or got != b"")
        (kit.home(held) / LEDGER).unlink()
        hook({"hook_event_name": "UserPromptSubmit", "cwd": str(held), "prompt": "which branch"})
        bad += ["a ledger that is a plain file did not get its line"] * ((kit.home(held) / LEDGER).read_text(encoding="utf-8").count('"reflex"') != 1)
        # a damaged table and a prompt nobody typed: not read, so not one refusal line
        (held / TABLE).write_text(json.dumps([{"say": ["x"], "run": ["rm", "x"]}] * 9), encoding="utf-8")
        out, said = hook({"hook_event_name": "UserPromptSubmit", "cwd": str(held), "prompt": "<wake>x</wake>"})
        typed = hook({"hook_event_name": "UserPromptSubmit", "cwd": str(held), "prompt": "fix the parser"})[1] or ""
        bad += [f"a prompt nobody typed got refusal lines of a damaged table: {said!r}"] * (out != "" or said != "")
        bad += [f"a typed prompt did not get the damaged table's refusal lines: {typed!r}"] * (typed.count("\n") != MAX_REFUSALS + 1)
        pipe = scratch() / "pipe.jsonl"
        os.mkfifo(pipe)
        bad += ["a pipe as the transcript blocked or hung"] * (hook(ev("fix the parser", transcript_path=str(pipe)))[0] != "")
    # a newest line that cannot be read and spells assistant with an escape: it could be the newest assistant row, so no toll
    hid = scratch() / "hid.jsonl"
    hid.write_text(Path(old).read_text(encoding="utf-8").replace("not json\n", "")
                   + '{"type": "ass\\u0069stant", "timestamp": "' + datetime.datetime.now(datetime.timezone.utc).isoformat()
                   + '", "message": {"role": "ass\\u0069stant", "usage": {"input_tokens": 5}}, "n": ' + "9" * 5000 + "}\n", encoding="utf-8")
    bad += ["an unreadable newest line that spells assistant with an escape did not stop the toll"] * (
        "assistant" in hid.read_text(encoding="utf-8").splitlines()[-1] or reply(ev("fix the parser", transcript_path=str(hid))) is not None)
    bad += ["the same transcript without that line was not tolled: the case above tested nothing"] * (
        reply(ev("fix the parser", transcript_path=old)) is None)
    marker.unlink(missing_ok=True)
    # too deep to read is this module's rule (hookkit.MAX_NEST), not the interpreter's: Python 3.14 reads any depth
    deep_at = scratch() / "deep.jsonl"
    stamp = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    for depth, read in ((kit.MAX_NEST - 1, True), (kit.MAX_NEST, False), (50_000, False)):
        deep_at.write_text(json.dumps({"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": [], "usage": {"input_tokens": 200_000}}})[:-1]
                           + ', "x": ' + "[" * depth + "]" * depth + "}\n", encoding="utf-8")
        got = last_assistant({"transcript_path": str(deep_at)})
        bad += [f"an assistant row with a field nested {depth:,} deep: read is {got is not None}, wanted {read}"] * ((got is not None) != read)
    # what is shown is text: the bytes that drive a terminal are written out, a newline and a tab are kept
    esc = "fix\x1b[2J\x1b]0;title\x07 end\rOVER\ttab\nnext \u202e reversed \x9b C1 \x00 nul \x7f del caf\u00e9"
    bad += [f"legible() left a character that drives a terminal, or changed plain text: {legible(esc)!r}"] * (
        legible(esc) != "fix\\x1b[2J\\x1b]0;title\\x07 end\\rOVER\ttab\nnext \\u202e reversed \\x9b C1 \\x00 nul \\x7f del caf\u00e9"
        or legible("a\tb\ncaf\u00e9 \u4e2d") != "a\tb\ncaf\u00e9 \u4e2d")
    (top / "esc.py").write_text("import sys\nsys.stdout.write('one\\x1b[31mred\\x07\\rtwo\\n')\n", encoding="utf-8")
    got = execute(top, ["python", "-B", "esc.py", "list"])
    bad += [f"a command's control bytes reached the answer: {got!r}"] * (got != "one\\x1b[31mred\\x07\\rtwo")
    (top / "esc.py").unlink()
    if hasattr(os, "symlink") and os.name == "posix":     # no git, and `.claude` a link to a folder outside: nothing is kept there
        arch, away_dir = scratch(), scratch()
        os.symlink(away_dir, arch / ".claude")
        (away_dir / "reflexes.json").write_text(json.dumps(DEFAULT), encoding="utf-8")
        idle = {"hook_event_name": "UserPromptSubmit", "cwd": str(arch), "transcript_path": old}
        bad += ["with `.claude` a link and no git, an idle large prompt was tolled (no marker could be kept)"] * (
            reply({**idle, "prompt": "fix the parser"}) is not None or reply({**idle, "prompt": "fix the parser"}) is not None)
        reply({**idle, "prompt": "which branch"})
        left = sorted(x.name for x in away_dir.iterdir())
        bad += [f"with `.claude` a link and no git, state was written through the link: {left}"] * (left != ["reflexes.json"])
        own = scratch()                                   # the same with a folder of its own: the marker and the ledger are kept
        (own / ".claude").mkdir()
        first, again = reply({**idle, "cwd": str(own), "prompt": "fix the parser"}), reply({**idle, "cwd": str(own), "prompt": "fix the parser"})
        bad += ["with no git and a `.claude` of its own, the toll was not shown once and then let through"] * (
            first is None or again is not None or sorted(x.name for x in (own / ".claude").iterdir()) != sorted([LEDGER, marker_name(old)]))
        (own / ".claude" / marker_name(old)).unlink()     # a marker that cannot be kept (a folder where its file goes): no toll,
        (own / ".claude" / marker_name(old)).mkdir()      # since a toll that cannot remember it was shown blocks every send
        bad += ["a toll whose marker could not be kept was shown"] * (reply({**idle, "cwd": str(own), "prompt": "fix the parser"}) is not None)
    nest = scratch()
    (nest / ".claude").mkdir()
    for depth, deep in ((kit.MAX_NEST, False), (kit.MAX_NEST + 1, True)):
        (nest / TABLE).write_text("[" * depth + "]" * depth, encoding="utf-8")
        said = " ".join(load_table(nest)[1])
        bad += [f"a table nested {depth:,} deep: {said[:90]!r}"] * (("nested too deep" in said) != deep)
    ghost = top / "ghost" / "deeper"
    bad += ["a folder that is not there got an answer or was created"] * (
        reply({**ev("fix the parser", transcript_path=old), "cwd": str(ghost)}) is not None or (top / "ghost").exists())
    marker.unlink(missing_ok=True)
    tolls = [x for x in (kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines() if '"idle-toll"' in x]
    bad += ["a shown toll left no ledger line"] * (not tolls)
    bad += ["a failing command's exit code is not shown"] * ("[exit 128]" not in say(reply(ev("badrev"))))

    # ---- attack round 8: rules that held, and had no case that could fail
    # a git row runs only where git has a repository: outside one `git diff --stat a b` compares two FILES, links followed
    loose, far = scratch(), scratch()
    (loose / ".claude").mkdir()
    (loose / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (loose / "b.txt").write_text("one\n", encoding="utf-8")
    (far / "a").write_text("line1\nline2\nSECRET\n", encoding="utf-8")
    (far / "b").write_text("line1\nOTHER\n", encoding="utf-8")
    rows = DEFAULT + [{"say": ["cmp"], "run": ["git", "diff", "--stat", "a.txt", "b.txt"]}, {"say": ["leak"], "run": ["git", "diff", "--stat", "sub/a", "sub/b"]}]
    (loose / TABLE).write_text(json.dumps(rows), encoding="utf-8")
    try:
        os.symlink(far, loose / "sub", target_is_directory=True)
    except OSError:
        (loose / "sub").mkdir()                          # no links here: the rule is the same, the row still must not run
    for phrase in ("cmp", "leak", "status", "recent commits", "which branch"):
        got = say(reply({**ev(phrase), "cwd": str(loose)})).split("\n")
        bad += [f"with no repository the git row {phrase!r} ran, or the answer is not the one line: {got}"] * (got[1:] != [NO_REPO, FOOTER])
    bad += ["the case above tested nothing: git compares two files where it has no repository"] * (
        "changed" not in subprocess.run(["git", "diff", "--stat", "a.txt", "b.txt"], cwd=str(loose), capture_output=True, text=True, env=boxed_env()).stdout)
    inrepo = scratch(kit.sandbox)                        # inside a repository the same row is a pathspec: nothing outside is read
    (inrepo / ".claude").mkdir()
    (inrepo / TABLE).write_text(json.dumps(rows), encoding="utf-8")
    try:
        os.symlink(far, inrepo / "sub", target_is_directory=True)
    except OSError:
        (inrepo / "sub").mkdir()
    got = say(reply({**ev("leak"), "cwd": str(inrepo)}))
    bad += [f"inside a repository a git row read through a link that leads out: {got!r}"] * (
        not got.startswith("$ git diff --stat sub/a sub/b\n") or NO_REPO in got or "changed" in got or "SECRET" in got)
    # a plain name that is a LINK out of the checkout is outside it; a link that stays inside is inside
    if (loose / "sub").is_symlink():
        (inrepo / "docs").mkdir()
        os.symlink(inrepo / "docs", inrepo / "near", target_is_directory=True)
        os.symlink(far / "a", inrepo / "out.py")
        (inrepo / "docs" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
        bad += ["inside() let a link that leads out stand for a path of the checkout"] * (inside(inrepo, "sub") or inside(inrepo, "sub/a") or inside(inrepo, "out.py"))
        bad += ["inside() refused a link that stays in the checkout"] * (not inside(inrepo, "near") or not inside(inrepo, "near/ok.py"))
        bad += ["ls took a link that leads out"] * ("is outside the repo" not in allowed(inrepo, ["ls", "-l", "sub"]) or allowed(inrepo, ["ls", "-l", "near"]) != "")
        bad += ["python took a script that is a link out"] * ("inside the repo" not in allowed(inrepo, ["python", "-B", "out.py", "list"])
                                                               or allowed(inrepo, ["python", "-B", "near/ok.py", "list"]) != "")
    # the sweep: an old marker file goes, a fresh one, the kept one, another name and a LINK with a marker's name stay
    swept, day = scratch(), time.time() - OLD_MARKER - 60
    names = {"old": marker_name("/a"), "fresh": marker_name("/b"), "kept": marker_name("/c"), "other": "notes.json", "whole": MARKER}
    for key, name in names.items():
        (swept / name).write_text("{}", encoding="utf-8")
        if key != "fresh":
            os.utime(swept / name, (day, day))
    aged = far / "aged.txt"
    aged.write_text("mine", encoding="utf-8")
    os.utime(aged, (day, day))
    linked = marker_name("/d")
    try:
        os.symlink(aged, swept / linked)
    except OSError:
        linked = ""
    sweep(swept, names["kept"])
    left = sorted(x.name for x in swept.iterdir())
    bad += [f"the sweep left {left}"] * (left != sorted([names["fresh"], names["kept"], names["other"]] + [linked] * bool(linked)))
    bad += ["the sweep removed or changed what a link with a marker's name points at"] * (aged.read_text(encoding="utf-8") != "mine")
    crowd = scratch()                                    # at most MAX_SWEEP names of the folder are looked at. The number is
    for n in range(4096 + 40):                           # written out: a test sized by the constant it tests grows with a
        with open(crowd / f"{MARKER[:-5]}-{n:016x}.json", "wb"):     # wrong constant (10**9 here once filled the disk)
            pass
        os.utime(crowd / f"{MARKER[:-5]}-{n:016x}.json", (day, day))
    sweep(crowd, "")
    left = sum(1 for _ in os.scandir(crowd))
    bad += [f"a folder of 4,136 old markers was left with {left} (the sweep looks at 4,096 names, so 40)"] * (left != 40 or MAX_SWEEP != 4096)
    # the ledger is written only to a file with this one name: a second name for a file elsewhere (a hard link) gets no line
    book, mine = kit.home(top) / LEDGER, far / "mine.txt"
    text = book.read_text(encoding="utf-8")
    book.unlink()
    mine.write_text("mine", encoding="utf-8")
    try:
        os.link(mine, book)
    except OSError:
        pass                                             # no hard links on this file system: nothing to plant
    else:
        ledger(top, "hard", "x")
        bad += ["the ledger was written through a planted hard link"] * (mine.read_text(encoding="utf-8") != "mine")
        book.unlink()
    book.write_text(text, encoding="utf-8")

    # known limit, pinned: a listed repo script runs as written (the allowlist checks shapes, it is not a sandbox)
    other = scratch(kit.sandbox)
    (other / "w.py").write_text("open('made_by_phrase.txt', 'w').write('x')\n", encoding="utf-8")
    (other / ".claude").mkdir()
    (other / TABLE).write_text(json.dumps([{"say": ["mk"], "run": ["python", "-B", "w.py", "list"]}]), encoding="utf-8")
    reply({**ev("mk"), "cwd": str(other)})
    bad += ["limit changed: a listed script no longer runs (update the docstring Limit paragraph)"] * (
        not (other / "made_by_phrase.txt").is_file())

    # install.py: the default table is written only when .claude/reflexes.json is missing
    installer = HERE / "install.py"
    if installer.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("route_reflex_install", installer)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        bad += mod.settings_merge.unmade_repo(HERE / "install.py")     # no repo, an empty one, a flag, no folder: refused
        found = mod.settings_merge.wrong_kinds(mod.install, scratch)     # a folder or a pipe where it writes: whole or nothing
        bad += [f"a wrong kind of thing where install writes: {line}" for line in found[:6]]
        blocked = scratch()                                    # a folder where the table goes: refused whole, not installed around it
        (blocked / TABLE).mkdir(parents=True)
        try:
            mod.install(blocked)
            bad.append("install did not refuse a folder at .claude/reflexes.json")
        except SystemExit as stop:
            bad += [f"a folder at .claude/reflexes.json: {str(stop)[:80]!r}, hooks folder made: {(blocked / '.claude' / 'hooks').exists()}"] * (
                not str(stop).startswith("REFUSED") or (blocked / ".claude" / "hooks").exists())
        fresh, kept = scratch(), scratch()
        (kept / ".claude").mkdir()
        mine = '[{"say": ["mine"], "run": ["git", "status"]}]\n'
        (kept / TABLE).write_text(mine, encoding="utf-8")
        for repo in (fresh, kept, kept):                       # the third run is the "safe to run again" claim
            mod.install(repo)
        try:
            wrote = json.loads((fresh / TABLE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            wrote = None
        bad += ["install did not write the default table when missing"] * (wrote != DEFAULT)
        if hasattr(os, "symlink") and os.name == "posix":
            linked, target = scratch(kit.sandbox), scratch() / "planted.json"
            (linked / ".claude").mkdir()
            os.symlink(target, linked / TABLE)                              # a clone can carry a link that points nowhere
            with contextlib.redirect_stdout(io.StringIO()):
                mod.install(linked)
            bad += ["install wrote the default table through a link that pointed outside"] * target.exists()
        bad += ["install touched an existing reflexes.json"] * ((kept / TABLE).read_text(encoding="utf-8") != mine)
        bad += ["install did not copy the hook"] * (not (fresh / ".claude" / "hooks" / "reflex.py").is_file())
        hooked = (fresh / ".claude" / "settings.json").read_text(encoding="utf-8") if (fresh / ".claude" / "settings.json").is_file() else ""
        bad += ["install did not wire the hook"] * ("hooks/reflex.py" not in hooked or hooked.count("reflex.py") != 1)

    # the real hook process: event on stdin, one JSON line on stdout, nothing for a prompt meant for the model
    here = Path(__file__).resolve()
    run = lambda text: subprocess.run([sys.executable, "-I", "-B", "-S", str(here), "--hook"], capture_output=True,
                                      text=True, input=json.dumps(ev(text)), timeout=60)
    done = run("what changed")
    try:
        out = json.loads(done.stdout)
    except ValueError:
        out = {}
    bad += ["hook process did not block"] * (done.returncode != 0 or out.get("decision") != "block"
                                             or "?? untracked.txt" not in out.get("reason", ""))
    done = run("what changed in the parser")
    bad += ["hook process spoke on a prompt for the model"] * (done.returncode != 0 or done.stdout.strip() != "")
    # ---- the table file itself is input a clone can carry: a regular file, MAX_TABLE bytes, bounded rows
    odd = scratch(kit.sandbox)
    (odd / ".claude").mkdir()
    ask = {"hook_event_name": "UserPromptSubmit", "cwd": str(odd), "prompt": "hello model"}
    (odd / TABLE).write_text(json.dumps([{"say": ["zzz"], "run": ["ls"] + ["a"] * 240_000}], separators=(",", ":")), encoding="utf-8")
    began = time.time()
    good, refused = load_table(odd)
    bad += [f"a 960 KB table was read ({len(good)} rows, {refused}) or took {time.time() - began:.1f} s"] * (
        good != [] or len(refused) != 1 or "larger than 65,536 bytes" not in refused[0] or time.time() - began > 2)
    body = json.dumps(DEFAULT)
    (odd / TABLE).write_text(body + " " * (MAX_TABLE - len(body)), encoding="utf-8")
    bad += ["a table of exactly MAX_TABLE bytes was not read"] * (len(load_table(odd)[0]) != len(DEFAULT) or load_table(odd)[1] != [])
    (odd / TABLE).write_text(body + " " * (MAX_TABLE - len(body) + 1), encoding="utf-8")
    bad += ["a table of MAX_TABLE + 1 bytes was read"] * (load_table(odd)[0] != [] or len(load_table(odd)[1]) != 1)
    (odd / TABLE).unlink()
    bad += ["a missing table is not silent"] * (load_table(odd) != ([], []))
    (odd / TABLE).mkdir()
    bad += [f"a folder where the table should be: {load_table(odd)}"] * (load_table(odd)[0] != [] or "not a regular file" not in "".join(load_table(odd)[1]))
    opens = os.open                                      # Windows cannot open a folder: played here by an open that refuses
    def refused(place, *rest, **more):
        if Path(place) == odd / TABLE:
            raise PermissionError(13, "Permission denied")
        return opens(place, *rest, **more)
    os.open = refused
    try:
        bad += [f"a folder that cannot be opened (Windows) where the table should be: {load_table(odd)}"] * (load_table(odd)[0] != [] or "not a regular file" not in "".join(load_table(odd)[1]))
        (odd / TABLE).rmdir()
        bad += [f"no table and an open that fails is not silent: {load_table(odd)}"] * (load_table(odd) != ([], []))
        (odd / TABLE).write_text(body, encoding="utf-8")
        bad += [f"a table file that cannot be opened is not silent: {load_table(odd)}"] * (load_table(odd) != ([], []))
        (odd / TABLE).unlink()
        (odd / TABLE).mkdir()
    finally:
        os.open = opens
    (odd / TABLE).rmdir()
    if hasattr(os, "mkfifo") and os.path.exists("/dev/zero"):
        os.symlink("/dev/zero", odd / TABLE)
        out, said = hook(ask)
        bad += [f"a table that is a link to /dev/zero: {out!r} {said!r}"] * (out != "" or "not a regular file" not in (said or ""))
        (odd / TABLE).unlink()
        os.mkfifo(odd / TABLE)
        out, said = hook(ask)
        bad += [f"a table that is a pipe hung or was read: {out!r} {said!r}"] * (out != "" or "not a regular file" not in (said or ""))
        (odd / TABLE).unlink()
    words = lambda n: ["git", "log", "--oneline"] + ["HEAD"] * (n - 3)   # noqa: E731
    wide = lambda n: ["git", "log", "a" * (n - 8)]                       # noqa: E731   a run of exactly n characters
    limits = [({"say": ["a"], "run": words(MAX_WORDS)}, True), ({"say": ["a"], "run": words(MAX_WORDS + 1)}, False),
              ({"say": ["a"], "run": wide(MAX_RUN)}, True), ({"say": ["a"], "run": wide(MAX_RUN + 1)}, False),
              ({"say": [f"p{n}" for n in range(MAX_WORDS)], "run": ["git", "status"]}, True),
              ({"say": [f"p{n}" for n in range(MAX_WORDS + 1)], "run": ["git", "status"]}, False),
              ({"say": ["p" * MAX_PHRASE], "run": ["git", "status"]}, True), ({"say": ["p" * (MAX_PHRASE + 1)], "run": ["git", "status"]}, False)]
    for row, fine in limits:
        (odd / TABLE).write_text(json.dumps([row]), encoding="utf-8")
        good, refused = load_table(odd)
        bad += [f"a row at its limit ({len(row['say'])} phrases of {len(row['say'][0])}, run of {len(row['run'])} words, "
                f"{len(' '.join(row['run']))} characters) was {'refused' if fine else 'loaded'}"] * ((len(good) == 1) != fine or (len(refused) == 0) != fine)
    for run, fine in ((["ls", "-la"], True), (["ls", "-R"], False), (["ls", "--recursive"], False), (["ls", "-l\n"], False), (["git", "log", "HEAD\n"], False),
                      (["git", "log", "-n", "5"], True), (["git", "log", "-n", "5\n"], False), (["git", "log", "-n", "\u00b2"], False), (["git", "log", "-5"], True),
                      (["git", "log", "-\u0663"], False), (["git", "log", "--max-count=1"], True), (["git", "log", "--max-count=1\n"], False),
                      (["git", "log", "--output", "x"], False), (["git", "log", "-n5"], True), (["git", "log", "-n\u0663"], False),
                      (["git", "log", "-n"], False), (["git", "log", "-n", "HEAD"], False), (["git", "log", "-n", "3", "HEAD"], True),
                      (["git", "branch", "-5"], False), (["git", "status", "-n5"], False), (["git", "diff", "--stat", "--max-count=3"], False),
                      (["git", "branch", "-n", "5"], False), (["git", "status", "-n"], False)):
        bad += [f"allowed({run!r}) says {allowed(odd, run)!r}"] * ((allowed(odd, run) == "") != fine)
    (odd / TABLE).write_text(json.dumps([{"say": ["longrun"], "run": wide(MAX_RUN)}]), encoding="utf-8")
    shown = say(reply({**ask, "prompt": "longrun"}))
    bad += [f"an answer's command line is {len(shown.splitlines()[0]) if shown else 0} characters"] * (not shown or len(shown.splitlines()[0]) != MAX_RUN + 2)

    # ---- a usage count that is no count: unreadable, never a crash, never a toll
    for label, counts, tolled in (("exactly MAX_TOKENS", {"input_tokens": MAX_TOKENS}, True), ("MAX_TOKENS + 1", {"input_tokens": MAX_TOKENS + 1}, False),
                                  ("4,300 digits three times", {k: 10 ** 4300 - 1 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}, False),
                                  ("a negative count", {"input_tokens": -1, "cache_read_input_tokens": 500_000}, False),
                                  ("true as a count", {"input_tokens": True, "cache_read_input_tokens": 500_000}, False),
                                  ("a count as text", {"input_tokens": "500000", "cache_read_input_tokens": 500_000}, False),
                                  ("null beside a real count", {"input_tokens": None, "cache_read_input_tokens": 500_000}, True)):
        tr = scratch() / "t.jsonl"
        stamp = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)).isoformat()
        sys.set_int_max_str_digits(0) if hasattr(sys, "set_int_max_str_digits") else None      # to WRITE the fixture; the hook runs with the default
        tr.write_text(json.dumps({"timestamp": stamp, "message": {"role": "assistant", "usage": counts}}) + "\n", encoding="utf-8")
        sys.set_int_max_str_digits(4300) if hasattr(sys, "set_int_max_str_digits") else None
        (kit.home(odd) / marker_name(str(tr))).unlink(missing_ok=True)
        (odd / TABLE).write_text("[]", encoding="utf-8")
        out, said = hook({**ask, "transcript_path": str(tr)})
        bad += [f"usage with {label}: the hook printed {out!r:.120} / {said!r:.120}"] * (out is None or ("lace idle toll" in out) != tolled or bool(said))
        log = kit.home(odd) / "hookkit-errors.jsonl"
        bad += [f"usage with {label}: the hook crashed ({log.read_text(encoding='utf-8')[-160:]!r})"] if log.exists() else []
        log.unlink(missing_ok=True)

    # ---- the command is boxed: its whole process group dies with it, and the wait is bounded whatever it started
    if hasattr(os, "killpg"):
        def gone(pid: int) -> bool:
            for _ in range(40):
                try:
                    os.kill(pid, 0)
                    state = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()[0] if Path("/proc").is_dir() else ""
                    if state == "Z":
                        return True
                except (ProcessLookupError, OSError):
                    return True
                time.sleep(0.05)
            return False
        (top / "kidwait.py").write_text("import subprocess, sys\nkid = subprocess.Popen(['sleep', '30'])\nopen('kid.pid', 'w').write(str(kid.pid))\n"
                                        "print('waiting', flush=True)\nkid.wait()\n", encoding="utf-8")
        (top / "kidleave.py").write_text("import subprocess, sys\nkid = subprocess.Popen(['sleep', '30'])\nopen('kid.pid', 'w').write(str(kid.pid))\n"
                                         "print('left one behind', flush=True)\n", encoding="utf-8")
        kills, killpg = [], os.killpg                   # WHEN the group is first killed, not only how long it all took: the
        os.killpg = lambda pid, sig: (kills.append(time.time() - began), killpg(pid, sig))[1]   # kill belongs at the time limit
        TIMEOUT, began = 1, time.time()
        try:
            got = execute(top, ["python", "-B", "kidwait.py", "list"])
        finally:
            os.killpg = killpg
        TIMEOUT, took = 20, time.time() - began
        bad += [f"a command whose child outlives the kill: {got!r} after {took:.1f} s"] * ("no answer within 1 s" not in got or took > 1 + GRACE + 1)
        bad += [f"the group was first killed {kills[:1]} s after the start, not at the 1 s limit"] * (not kills or kills[0] > 1 + 0.75 * GRACE)
        bad += ["the child of a stopped command was left running"] * (not gone(int((top / "kid.pid").read_text(encoding="utf-8"))))
        began = time.time()
        got = execute(top, ["python", "-B", "kidleave.py", "list"])
        took = time.time() - began
        bad += [f"a command that ends and leaves a child holding its output: {got!r} after {took:.1f} s"] * (
            "left one behind" not in got or "(it left a process running, which was stopped)" not in got or took > GRACE + 1)
        bad += ["the child a finished command left behind was not stopped"] * (not gone(int((top / "kid.pid").read_text(encoding="utf-8"))))
        (top / "kidflee.py").write_text("import subprocess, sys\nkid = subprocess.Popen(['sleep', '30'], start_new_session=True)\n"
                                        "open('kid.pid', 'w').write(str(kid.pid))\nprint('one fled', flush=True)\n", encoding="utf-8")
        began = time.time()
        got = execute(top, ["python", "-B", "kidflee.py", "list"])
        took, fled = time.time() - began, int((top / "kid.pid").read_text(encoding="utf-8"))
        bad += [f"a command whose child left the process group: {got!r} after {took:.1f} s"] * (
            "one fled" not in got or "may still be running" not in got or "which was stopped" in got or took > GRACE + 1)
        try:
            os.kill(fled, 9)                            # the selftest's own tidying: the hook could not reach it
        except OSError:
            bad.append("the child that left the group was gone already: the case tested nothing")
        (top / "kid.pid").unlink(missing_ok=True)
        # the same leaver when the command is stopped at the time limit, and when it is stopped for flooding: "stopped" alone
        # would be said of something still running (round six: both attackers)
        flee = "import subprocess, sys, time\nkid = subprocess.Popen(['sleep', '30'], start_new_session=True)\nopen('kid.pid', 'w').write(str(kid.pid))\n"
        for what, tail, want in (("at the time limit", "print('one fled', flush=True)\ntime.sleep(30)\n", "no answer within 1 s"),
                                 ("for flooding", "sys.stdout.write('a' * 1_200_000)\nsys.stdout.flush()\ntime.sleep(30)\n", "more than 1,000,000 bytes")):
            (top / "kidflee2.py").write_text(flee + tail, encoding="utf-8")
            TIMEOUT, began = 1, time.time()
            got = execute(top, ["python", "-B", "kidflee2.py", "list"])
            TIMEOUT, took = 20, time.time() - began
            bad += [f"a command stopped {what} whose child left the process group: {got[-200:]!r} after {took:.1f} s"] * (
                want not in got or "may still be running" not in got or "which was stopped" in got or took > 1 + 2 * GRACE + 1)
            try:
                os.kill(int((top / "kid.pid").read_text(encoding="utf-8")), 9)
            except (OSError, ValueError):
                bad.append(f"stopped {what}: the child that left the group was gone already: the case tested nothing")
            (top / "kid.pid").unlink(missing_ok=True)
        # the leaver holds ONE of the two pipes, and the flood comes down the same pipe or the other one: whichever
        # reader met the flood, the held pipe is still seen (round 7: the reader that met the flood used to leave)
        for holds in ("stdout", "stderr"):
            for floods in ("stdout", "stderr"):
                (top / "kidflee3.py").write_text(
                    "import subprocess, sys, time\n"
                    f"kid = subprocess.Popen(['sleep', '30'], start_new_session=True, {'stderr' if holds == 'stdout' else 'stdout'}=subprocess.DEVNULL)\n"
                    "open('kid.pid', 'w').write(str(kid.pid))\ntime.sleep(0.2)\n"
                    f"sys.{floods}.write('a' * 1_200_000)\nsys.{floods}.flush()\ntime.sleep(30)\n", encoding="utf-8")
                began = time.time()
                got = execute(top, ["python", "-B", "kidflee3.py", "list"])
                took = time.time() - began
                bad += [f"a flood down {floods} whose leaver holds {holds}: {got[-170:]!r} after {took:.1f} s"] * (
                    "more than 1,000,000 bytes" not in got or "may still be running" not in got or took > 2 * GRACE + 2)
                try:
                    os.kill(int((top / "kid.pid").read_text(encoding="utf-8")), 9)
                except (OSError, ValueError):
                    bad.append(f"a flood down {floods}, leaver holds {holds}: the child was gone already: the case tested nothing")
                (top / "kid.pid").unlink(missing_ok=True)
        (top / "flood.py").write_text("import sys\nsys.stdout.write('a' * 3_000_000)\nsys.stdout.flush()\n", encoding="utf-8")
        got = execute(top, ["python", "-B", "flood.py", "list"])           # a flood and nobody left behind: no leaver is named
        bad += [f"a flood with no leaver: {got[-120:]!r}"] * ("more than 1,000,000 bytes" not in got or "left a process" in got or len(got) > CUT + 400)
        got = execute(top, ["git", "status", "--short"])
        bad += [f"an ordinary command was called a leaver: {got!r}"] * ("left a process" in got)

    # ---- a read-only git row reaches no remote: in a partial clone `git log --stat` would fetch the missing blobs
    up, part = scratch(kit.sandbox), scratch() / "part"
    for n in range(3):
        (up / "f.txt").write_text(f"v{n}\n", encoding="utf-8")
        subprocess.run(["git", "add", "f.txt"], cwd=up, capture_output=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", f"c{n}"], cwd=up, capture_output=True)
    subprocess.run(["git", "config", "uploadpack.allowFilter", "true"], cwd=up, capture_output=True)
    cloned = subprocess.run(["git", "clone", "-q", "--filter=blob:none", up.as_uri(), str(part)], capture_output=True, env=boxed_env() | {"GIT_ALLOW_PROTOCOL": "file"})
    packs = lambda: sorted(x.name for x in (part / ".git" / "objects" / "pack").iterdir())      # noqa: E731
    if cloned.returncode == 0 and (part / ".git" / "objects" / "pack").is_dir():
        before = packs()
        got = execute(part, ["git", "log", "--stat", "--oneline"])
        bad += [f"a read-only git row fetched from the remote (packs {len(before)} -> {len(packs())}): {got[-200:]!r}"] * (packs() != before)
        ok = subprocess.run(["git", "log", "--stat", "--oneline"], cwd=part, capture_output=True, env={**boxed_env(), "GIT_ALLOW_PROTOCOL": "file"})
        bad += ["the partial-clone case cannot fail: with transports on, the same command did not fetch"] * (packs() == before or ok.returncode != 0)

    # ---- the docstring's numbers, written out (a test that reads the constant back cannot catch the constant changing)
    bad += [f"the default table is not the documented one: {DEFAULT}"] * (DEFAULT != [
        {"say": ["status", "what changed"], "run": ["git", "status", "--short"], "why": "working tree changes"},
        {"say": ["recent commits"], "run": ["git", "log", "--oneline", "-10"], "why": "the last ten commits"},
        {"say": ["which branch"], "run": ["git", "branch", "--show-current"], "why": "the current branch"},
        {"say": ["branches", "list branches"], "run": ["git", "branch", "-vv"], "why": "local branches, their upstreams and tips"},
        {"say": ["diff", "what did i change"], "run": ["git", "diff", "--stat"], "why": "unstaged changes, by file"},
        {"say": ["staged", "what's staged", "what is staged"], "run": ["git", "diff", "--stat", "--cached"],
         "why": "staged changes, by file"},
        {"say": ["last commit"], "run": ["git", "log", "-1", "--stat"], "why": "the newest commit and its files"},
        {"say": ["unpushed", "what's unpushed", "what is unpushed"], "run": ["git", "log", "--oneline", "@{u}..HEAD"],
         "why": "commits the upstream lacks (git says so when there is no upstream)"},
        {"say": ["history", "commit graph"], "run": ["git", "log", "--oneline", "--graph", "--decorate", "-20"],
         "why": "the last twenty commits as a graph"},
        {"say": ["today", "today's commits", "what did i do today"], "run": ["git", "log", "--oneline", "--since=midnight"],
         "why": "commits since midnight"},
        {"say": ["stashes", "stash list"], "run": ["git", "stash", "list"], "why": "the stash"},
        {"say": ["authors", "who commits"], "run": ["git", "shortlog", "-sn", "--no-merges", "HEAD"],
         "why": "commit counts by author"}])
    bad += [f"SHORTCUTS changed: {SHORTCUTS}"] * (SHORTCUTS != ("shortcuts", "reflexes", "what shortcuts are there"))
    for run, fine in ((["git", "log", "--oneline"] + ["HEAD"] * 17, True), (["git", "log", "--oneline"] + ["HEAD"] * 18, False),   # 20 words
                      (["git", "log", "a" * 392], True), (["git", "log", "a" * 393], False)):                                    # 400 characters
        bad += [f"a run of {len(run)} words, {len(' '.join(run))} characters was {'refused' if fine else 'allowed'}"] * ((allowed(odd, run) == "") != fine)
    for row, fine in (({"say": [f"p{n}" for n in range(20)], "run": ["git", "status"]}, True),
                      ({"say": [f"p{n}" for n in range(21)], "run": ["git", "status"]}, False),
                      ({"say": ["p" * 200], "run": ["git", "status"]}, True), ({"say": ["p" * 201], "run": ["git", "status"]}, False)):
        (odd / TABLE).write_text(json.dumps([row]), encoding="utf-8")
        bad += [f"a say of {len(row['say'])} phrases of {len(row['say'][-1])} characters was {'refused' if fine else 'loaded'}"] * (
            (load_table(odd) == ([{"say": row["say"], "run": ["git", "status"]}], [])) != fine)
    for count, lines in ((200, 0), (201, 1)):
        (many / TABLE).write_text(json.dumps([{"say": [f"p{n}"], "run": ["git", "status"]} for n in range(count)]), encoding="utf-8")
        good, refused = load_table(many)
        bad += [f"a table of {count} rows gave {len(good)} rows and {refused}"] * (
            len(good) != 200 or len(refused) != lines or (lines and "has 201 rows; only the first 200 are read" not in refused[0]))
    for count, said in ((5, 5), (6, 6)):
        (many / TABLE).write_text(json.dumps([{"say": [f"r{n}"], "run": ["rm", "x"]} for n in range(count)]), encoding="utf-8")
        heard = io.StringIO()
        with contextlib.redirect_stderr(heard):
            reply({"hook_event_name": "UserPromptSubmit", "cwd": str(many), "prompt": "hello"})
        lines = heard.getvalue().splitlines()
        bad += [f"{count} refused rows printed {lines}"] * (len(lines) != said or (count == 6) != (lines[-1:] == ["route.reflex: 1 more rows refused"]))
    for body, words in (("{", "is not JSON"), ('{"say": ["x"]}', "must be a list")):
        (odd / TABLE).write_text(body, encoding="utf-8")
        got = load_table(odd)
        bad += [f"a table {body!r} gave {got}"] * (got[0] != [] or len(got[1]) != 1 or words not in got[1][0])
    for row in ("status", {"say": [], "run": ["git", "status"]}, {"say": [5], "run": ["git", "status"]}, {"say": ["x" * (MAX_PHRASE + 1)], "run": ["git", "status"]},
                {"say": "status", "run": ["git", "status"]}):
        (odd / TABLE).write_text(json.dumps([row]), encoding="utf-8")
        got = load_table(odd)
        bad += [f"the row {row!r} gave {got}"] * (got[0] != [] or len(got[1]) != 1 or "say must be a list" not in got[1][0])
    for phrase in ("?", "please", " ", "Please."):          # a phrase with nothing left: refused, and the line says that
        (odd / TABLE).write_text(json.dumps([{"say": ["status", phrase], "run": ["git", "status"]}]), encoding="utf-8")
        got = load_table(odd)
        bad += [f"a row with the phrase {phrase!r} gave {got}"] * (
            got[0] != [] or len(got[1]) != 1 or "nothing left to match" not in got[1][0] or repr(phrase) not in got[1][0] or "say must be" in got[1][0])

    # ---- every entry of every allow list, by name, and the near misses
    yes = [["git", "status", flag] for flag in ("-s", "--short", "-b", "--branch", "--porcelain", "-uno", "--untracked-files=no")]
    yes += [["git", "status", "--", "big.py"], ["git", "diff", "--stat"], ["git", "diff", "--stat", "HEAD~1", "--", "big.py"]]
    yes += [["git", "diff", "--stat", flag] for flag in ("--cached", "--staged", "--name-only", "--name-status", "--shortstat", "--numstat", "--summary")]
    yes += [["git", "log", flag] for flag in ("--oneline", "--graph", "--decorate", "--stat", "--shortstat", "--no-merges", "--first-parent",
                                              "--name-only", "--name-status", "--reverse")]
    yes += [["git", "log", "-n", "3", "--", "big.py"], ["git", "log", "HEAD~2..HEAD"]]
    yes += [["git", "branch"]] + [["git", "branch", flag] for flag in ("--show-current", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--list")]
    yes += [["ls"], ["ls", "big.py"], ["ls", "-1AaCFdhlrStp", "."]] + [["ls", "-" + c] for c in "1AaCFdhlrStp"]
    yes += [[py, "-B", "big.py", arg] for py in ("python", "python3") for arg in ("--selftest", "--help", "list", "catalog", "frontier")]
    for run in yes:
        bad += [f"allowed({run!r}) refused it: {allowed(top, run)!r}"] * (allowed(top, run) != "")
    no = {"run is not a list of non-empty strings": ([], "git status", ["git", ""], ["git", "status", 5], ["ls", ""], [""]),
          "git: only status, diff --stat, log, branch, stash list and shortlog are allowed": (["git"], ["git", "diff"], ["git", "diff", "--cached"], ["git", "commit"],
                                                                        ["git", "--stat"], ["git", "-C", "x", "status"]),
          "is not on the allowlist": (["git", "status", "--porcelain=v2"], ["git", "status", "/etc"], ["git", "log", "../x"],
                                      ["git", "diff", "--stat", "C:/Windows/win.ini", "C:/Windows/system.ini"], ["git", "log", "c:x"], ["git", "status", "Z:"],
                                      ["git", "branch", "-d", "x"], ["git", "branch", "x"], ["ls", "-R"], ["ls", "-x"], ["ls", "--all"]),
          "-n needs a whole number": (["git", "log", "-n", "HEAD"], ["git", "log", "-n", "\u00b2"], ["git", "log", "-n"], ["git", "log", "-n", "-n"]),
          "is outside the repo": (["ls", "../"], ["ls", "/etc"]),
          "python: only": (["python", "big.py", "list"], ["python", "-B", "big.py"], ["python", "-B", "big.py", "list", "list"], ["python", "-BI", "big.py", "list"]),
          "must be one of": (["python", "-B", "big.py", "status"], ["python3", "-B", "big.py", "-c"]),
          "is not a .py file inside the repo": (["python", "-B", "canary.txt", "list"], ["python", "-B", "nothere.py", "list"],
                                                ["python", "-B", "../x.py", "list"], ["python", "-B", ".claude", "list"]),
          "not on the read-only allowlist": (["rm", "x"], ["sh", "-c", "ls"], ["Python", "-B", "big.py", "list"])}
    for words, runs in no.items():
        for run in runs:
            got = allowed(top, run)
            bad += [f"allowed({run!r}) said {got!r}, wanted a refusal with {words!r}"] * (not isinstance(got, str) or words not in got)
    bad += ["inside() is not a plain False for a path that leaves"] * (inside(top, "../x") is not False or inside(top, "big.py") is not True)
    # a path is written plainly or refused: the same answer on every system, whatever it makes of `..`, `\\` or `C:`
    plain = [".", "big.py", "docs", "tools/check.py", ".claude/hooks/x.py", "a.b/c-d/e_f@1+2,3=4", ".github"]
    odd_names = ["", "..", "../x", "link/../big.py", "x/..", "a/./b", "a/.", "./big.py", "/etc", "docs/", "a//b", "a\\b", "..\\x", "C:/x", "C:x", "c:\\x",
                 "big.py.", "...", "~", "~/x", "a b", "\u00e9.py", "big.py\n", "big.py:s", "a\x00b", "\\\\server\\share", 5, None]
    odd_names += ["nul", "NUL", "con.txt", "aux", "COM1", "lpt1.py", "a/nul", "NUL.tar.gz", "a/con.d", "prn", "Com9.log", "docs/LPT0/x.py"]   # devices on Windows
    plain += ["null", "console.txt", "com", "com10", "lpt", "auxiliary/x.py", "a.nul", "nul_/x"]                # names that only look like them
    bad += ["a git argument that is a revision and a path (HEAD:big.py), or a range, was refused"] * bool(
        allowed(top, ["git", "log", "HEAD:big.py"]) or allowed(top, ["git", "log", "ab..cd"]) or allowed(top, ["git", "diff", "--stat", "HEAD~1", "docs/a.md"]))
    bad += [f"inside() took a path that is not plainly written: {x!r}" for x in odd_names if inside(top, x) is not False]
    bad += [f"inside() refused a plain path: {x!r}" for x in plain if inside(top, x) is not True]

    # ---- the phrase rule at its edges: one final mark, one final please, one comma before it
    for text, want in (("status, ,please", "status,"), ("status ,please", "status"), ("status,please", "status"), ("status, please", "status"),
                       ("please please", "please"), ("status!", "status"), ("status.", "status"), ("STATUS ?", "status"), ("?", "")):
        bad += [f"squash({text!r}) is {squash(text)!r}, wanted {want!r}"] * (squash(text) != want)

    # ---- the cut: exactly CUT characters is whole, one more is cut to exactly 4,000, head and tail halves
    bad += ["4,000 characters of output were cut"] * (cut("x" * 4000) != "x" * 4000)
    for size in (4001, 4040, 13_999, 14_000, 1_000_000):
        got = cut("a" * (size // 2) + "b" * (size - size // 2))
        head, tail = got.split("\n... [", 1)[0], got.rsplit("] ...\n", 1)[-1]
        bad += [f"{size} characters were cut to {len(got)}, {len(head)} head and {len(tail)} tail"] * (
            len(got) != 4000 or len(head) - len(tail) not in (0, 1) or head.strip("a") or tail.strip("b")
            or f"[{size - len(head) - len(tail)} characters cut]" not in got)
    bad += ["no output is not shown as such"] * (cut(" \n") != "(no output)")

    # ---- the runner: python is this interpreter (not a `python` on PATH), stderr shown, the 1,000,000-byte edge
    (top / "who.py").write_text("print('ran', 'ok')\n", encoding="utf-8")
    (top / "err.py").write_text("import sys\nsys.stderr.write('on stderr\\n')\nsys.exit(3)\n", encoding="utf-8")
    (top / "exact.py").write_text("import sys\nsys.stdout.write('o' * 1_000_000)\n", encoding="utf-8")
    (top / "over.py").write_text("import sys\nsys.stdout.write('a' * 999_990 + 'ENDMARK123' + 'z' * 5000)\n", encoding="utf-8")
    (top / "late.py").write_text("import sys, time\nsys.stdout.write('b' * 1_000_000)\nsys.stdout.flush()\ntime.sleep(0.3)\n"
                                 "sys.stdout.write('z')\n", encoding="utf-8")
    kept_path, empty = os.environ.get("PATH"), scratch()
    os.environ["PATH"] = str(empty)                 # no `python` to find: only sys.executable can run the row
    try:
        for py in ("python", "python3"):
            got = execute(top, [py, "-B", "who.py", "list"])
            bad += [f"{py} rows do not run this interpreter: {got!r}"] * (got != "ran ok")
    finally:
        os.environ.pop("PATH") if kept_path is None else os.environ.__setitem__("PATH", kept_path)
    got = execute(top, ["no-such-command-for-reflex"])
    bad += [f"a command that cannot start: {got!r}"] * (not got.startswith("(could not run:"))
    got = execute(top, ["python", "-B", "err.py", "list"])
    bad += [f"stderr or the exit code is not shown: {got!r}"] * (got != "\non stderr\n[exit 3]")
    got = execute(top, ["python", "-B", "exact.py", "list"])
    bad += [f"exactly 1,000,000 bytes of output were stopped: {got[-80:]!r}"] * ("stopped" in got or not got.endswith("o" * 100))
    got = execute(top, ["python", "-B", "over.py", "list"])
    bad += [f"1,000,000 bytes then more: the first 1,000,000 were not all kept: {got[-90:]!r}"] * (
        not got.endswith("ENDMARK123\n(stopped: more than 1,000,000 bytes of output)"))
    got = execute(top, ["python", "-B", "late.py", "list"])
    bad += [f"one byte past 1,000,000 was kept: {got[-90:]!r}"] * (not got.endswith("b\n(stopped: more than 1,000,000 bytes of output)"))
    for _ in range(3):
        got = execute(top, ["python", "-B", "big.py", "list"])
        bad += [f"an ordinary command that ended was called a leaver: {got[-80:]!r}"] * ("left a process" in got or "TAIL" not in got)
    if os.name == "posix":                          # output a child it left still writes within GRACE is waited for and kept
        (top / "brief.py").write_text("import subprocess\nsubprocess.Popen(['sh', '-c', 'sleep 0.2; echo late words'])\nprint('parent done', flush=True)\n",
                                      encoding="utf-8")
        got = execute(top, ["python", "-B", "brief.py", "list"])
        bad += [f"a child that finishes within the grace second was cut off: {got!r}"] * (got != "parent done\nlate words")

    # ---- the ledger makes its folder, and its file is rw-r--r-- (less the umask)
    plain = scratch() / "nogit"
    plain.mkdir()
    ledger(plain, "x", "abc")
    made = kit.home(plain) / LEDGER
    mask = os.umask(0o22)
    os.umask(mask)
    bad += ["the ledger did not make its folder"] * (not made.is_file())
    if made.is_file() and os.name == "posix":
        bad += [f"the ledger file mode is {oct(made.stat().st_mode & 0o777)}"] * ((made.stat().st_mode & 0o777) != (0o644 & ~mask))

    # ---- the toll's numbers at the edge, on a fixed clock: over 60 minutes, over 150,000 tokens, counts 0 to 10**12
    real = datetime
    frozen = real.datetime(2026, 1, 1, 12, 0, 0, tzinfo=real.timezone.utc)

    class Clock(real.datetime):
        @classmethod
        def now(cls, tz=None):
            return frozen
    import types

    def one(stamp: str, **usage) -> str:
        path = scratch() / "t.jsonl"
        path.write_text(json.dumps({"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "usage": usage}}) + "\n", encoding="utf-8")
        return str(path)
    ago = lambda **kw: (frozen - real.timedelta(**kw)).isoformat()   # noqa: E731
    marker.unlink(missing_ok=True)
    globals()["datetime"] = types.SimpleNamespace(datetime=Clock, timezone=real.timezone, timedelta=real.timedelta)
    try:
        for what, path, want in (("exactly 60 minutes", one(ago(seconds=3600), input_tokens=200_000), False),
                                 ("60 minutes and a microsecond", one(ago(seconds=3600, microseconds=1), input_tokens=200_000), True),
                                 ("150,001 tokens", one(ago(hours=2), input_tokens=150_001), True),
                                 ("150,000 tokens in three parts", one(ago(hours=2), input_tokens=50_000, cache_creation_input_tokens=50_000,
                                                                       cache_read_input_tokens=50_000), False),
                                 ("a count of 0 beside a big one", one(ago(hours=2), input_tokens=0, cache_read_input_tokens=200_000), True),
                                 ("exactly 10**12", one(ago(hours=2), input_tokens=1_000_000_000_000), True),
                                 ("10**12 + 1", one(ago(hours=2), input_tokens=1_000_000_000_001), False),
                                 ("a time with no zone, 2 hours ago in UTC", one("2026-01-01T10:00:00", input_tokens=200_000), True),
                                 ("a time with no zone, 30 minutes ago in UTC", one("2026-01-01T11:30:00", input_tokens=200_000), False),
                                 ("30 minutes ago written at -05:00", one("2026-01-01T06:30:00-05:00", input_tokens=200_000), False),
                                 ("2 hours ago written at +05:00", one("2026-01-01T15:00:00+05:00", input_tokens=200_000), True)):
            bad += [f"{what}: {'no toll' if want else 'tolled'}"] * (blocks(path) != want)
        stamp = ago(hours=2)
        path = one(stamp, input_tokens=7, cache_creation_input_tokens=150_000)
        reply(ev("fix the parser", transcript_path=path))
        told = kit.load(top, marker_name(path))
        bad += [f"the marker does not name this transcript and row: {told}"] * (
            not isinstance(told, dict) or sorted(told) != ["at", "row", "tokens", "transcript"] or told.get("row") != stamp
            or told.get("transcript") != path or told.get("tokens") != 150_007)
        marker.unlink(missing_ok=True)
    finally:
        globals()["datetime"] = real

    # ---- the tail read is exactly 262,144 bytes: the first line of the tail is dropped only when the file is bigger
    idle_line = json.dumps({"type": "assistant", "timestamp": gap, "message": {"role": "assistant", "content": [], "usage": big}})
    unit = json.dumps({"type": "user", "message": {"role": "user", "content": "p" * 1000}}) + "\n"
    stub = len(json.dumps({"type": "user", "pad": ""})) + 1

    def sized(head: str, total: int) -> str:
        text = head + idle_line + "\n"
        text += unit * ((total - len(text) - stub - 10) // len(unit))
        text += json.dumps({"type": "user", "pad": "q" * (total - len(text) - stub)}) + "\n"
        path = scratch() / "t.jsonl"
        path.write_bytes(text.encode("ascii"))
        return str(path)
    for what, path, size, want in (("is exactly 262,144 bytes", sized("", 262_144), 262_144, True),
                                   ("is 262,145 bytes, the row cut by one byte", sized("", 262_145), 262_145, False),
                                   ("is 262,145 bytes, the row the second line of the tail", sized("ab\n", 262_145), 262_145, True)):
        bad += [f"a transcript that {what}: the fixture is {Path(path).stat().st_size} bytes, {'no toll' if want else 'tolled'}"] * (
            Path(path).stat().st_size != size or blocks(path) != want)
    return bad


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
