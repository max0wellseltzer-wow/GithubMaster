"""synapse: what fires together. A sparse table learned from past Claude Code transcripts, no model: prompt words -> the
files and commands that sessions then used. Standard library, and kits/hookkit.py (copied beside it) for one question:
which part of a prompt a person typed (from_person). A task notice, a wake or a reminder block starts no episode and
gives no words; so does text that still holds a machine tag after the blocks are cut (machine_left). The tool calls
that follow such a line still belong to the last prompt a person typed: the work goes on for that ask.

    python -I -B synapse.py learn   [paths...]                 learn from transcripts; prints episodes, terms, targets
    python -I -B synapse.py ask     "<prompt>" [-k 3] [--json]  the targets this prompt's words lead to (exit 1, no output: none; exit 2: no or broken table)
    python -I -B synapse.py replay  [paths...] [-k 3]           predict each episode from EARLIER ones only; prints hit@k
    python -I -B synapse.py reflexes [paths...]                 prompts always answered by one read-only command (printed only)
    python -I -B synapse.py --selftest

Transcript: a .jsonl under ~/.claude/projects/<folder>/ (also subagents/**); `learn` with no path reads this repo's
folder there. Episode: one real user prompt (not a tool_result, not a meta line) and every tool call up to the next one.
Targets of an episode: each file used (relative to the repo folder when under the session's cwd and the repo, else kept absolute; the repo folder
stands in for a cwd the transcript line does not give),
weight 3 if edited or written, else 1 (read or searched; a Grep/Glob `path` counts only when it ends in an extension,
which is how a file is told from a folder here: `Makefile` is missed); each Bash
command's head (its first two words, a leading `cd ...` skipped), weight 1, written "$ git status".
Terms of a prompt: lowercase words of 3 to 40 letters and path-like tokens (and a path's file name) from tokens of at
most 200 characters (a longer unbroken run is a blob, not a term), minus a small stop list, at most 40. Learning is Hebbian, by count: w[term][target] += weight, df[term] += 1, n += 1 per episode.
Score of a target for a prompt = sum over its terms of idf(term) * w[term][target], idf = log((n+1)/(df+1)), divided by
sqrt(1 + total weight of the target), so a file every prompt touches does not always win. A target is offered only when
it was seen in at least LAW_AT = 3 episodes (assay's threshold: a habit, not a one-off), `ask` only when the file still
exists (a file, not a folder), and only at a score of FLOOR or more (chosen, not tuned).
The table is one JSON file, synapse.json, in the git COMMON folder (`git rev-parse --git-common-dir`): never tracked,
shared by every worktree of the repo. `learn` rebuilds it whole from the transcripts, so it is safe to run twice.
The ledger (route.focus writes it): `lace-cards.jsonl` (not route.reflex's lace-ledger.jsonl: one file, one writer) in the checkout's own git folder (kit.home, one per worktree), one JSON line per
card shown: time `t`, session `sid`, helper `agent` ("" for the session itself), the `files` named (1 to 3). `learn` reads it after
every episode is learned, and only as a regular file (never through a link), at most 2,097,152 bytes, its newest 1,000 lines, each
at most 2,048 bytes; a damaged line, or a line with a wrong type or a number past its bound, is skipped (never an error). A card
belongs to the one episode of that session (and agent) whose prompt began within 30 seconds of it: none or two, and it is not
counted; one card per episode, the last. A card is a HIT when a file it named was touched in that episode (for the session's own
card, also in a helper's episode before the session's next prompt); a card with no hit takes 1 off each link (word of the prompt)
-> (named file), never below 0, so a card that keeps missing goes silent by itself. `learn` prints one more line when it read cards.
The ledger is per worktree: a `learn` run in another worktree does not see this one's. `replay` ignores it (it replays prompts, not cards).
`replay` walks episodes in time order, scores each from the table of the earlier ones, then learns it. It prints the
episodes scored, hit@k (an offered target was really touched), the same not counting targets that over half the
EARLIER episodes touched (at least LAW_AT of them; those hit anyway; counted from the past only), the share with no offer, and the search calls (Grep, Glob, ls, find, rg, grep) made
before the first hit target was touched: the turns a right card could remove. Like `ask`, it offers a file only if it exists now: an episode whose learned files are all gone counts as "no offer".
`reflexes` calls a command read-only by an ALLOW list, never a ban list: ONE simple command that means the same with
and without a shell (words of letters, digits and _ @ % + = : , . / - with spaces between; no quote, brace, glob, pipe,
`cd` or any other shell sign), at most 4,000 characters, a known head (ls, cat, git log, ...) and every option one
that head is listed with; anything else is not offered. `ask` walks only habits (targets seen LAW_AT times), the terms
that lead to the fewest first, and stops before 2,000 links (chosen, not tuned); it then looks on disk for at most
64 of the best targets, best first. So one ask costs the same whatever the transcripts held, and `replay`, which
asks once per episode, costs in step with its input; it prints how many asks stopped at either limit. (Measured
2026-12-04: a 1 MB transcript built to cost the most, 4,400 one-line episodes that each walk 1,900 links, replays in
about 5 s; this machine's real transcripts, 105 prompts, in 0.7 s.)
Why: a session that is not told where past sessions like this one went searches for it first.
Learned on this machine's transcripts only; it names what was touched, not why. Cost every session: nothing at start,
no hook; it runs when a rule or a person calls it. Not measured on the bench: no token saving is claimed, and no hit@k
on real transcripts is claimed here: run `replay` and read its number.
"""

import argparse
import atexit
import bisect
import functools
import hashlib
import heapq
import json
import math
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402   from_person: the one list of what the harness sends as a prompt

LAW_AT = 3                     # assay's threshold: seen in this many episodes is a habit, fewer is a one-off
FLOOR = 0.1                    # lowest score offered by `ask`: chosen, not tuned
MAX_TERMS = 40
MAX_TOKEN, MAX_WORD = 200, 40  # a longer unbroken token or word is a blob (base64, a log line), not a term
STORE = "synapse.json"
MAX_COUNT = 10 ** 12           # no real count or weight is near this; a bigger one in the store is damage (NaN fails it too)
EDIT_TOOLS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
READ_TOOLS = {"Read": "file_path", "Grep": "path", "Glob": "path"}
SEARCH_BASH = {"ls", "find", "rg", "grep"}
MAX_WALK = 2000                # links one `ask` may walk, the most specific terms first: chosen, not tuned (the largest real ask
                               # measured walked 1,135). It is what keeps replay's cost in step with its input.
MAX_CHECK = 64                 # files one `ask` may look for on disk, best first: round five's attackers made every scored target a
                               # stat call (1,900 an ask, 76 s of replay on a 1 MB transcript); an ask that finds 64 offered files gone stops
MAX_STORE = 64 * 1024 * 1024   # bytes of the table that are read; a bigger file is not a table this tool wrote for real transcripts
MAX_PROMPT_TABLE = 4 * 1024 * 1024  # bytes of the table a reader at PROMPT time takes: route.focus parses the table whole at every prompt
                               # and is silent for a bigger one (its MAX_TABLE; its selftest keeps the two equal). `learn` wrote
                               # tables up to MAX_STORE and said nothing: every card gone, and nobody told (found by following the
                               # kind "what a writer writes, its reader reads back" after attack round 14). It says so now.
MAX_TARGETS, MAX_NAME = 256, 300   # files one episode may teach, and the longest name kept (the largest real episode measured here
                               # touched 52 files, the longest name was 126 characters): the table holds terms x files for an
                               # episode, so without these 2 MB of made-up paths wrote a 78 MB table (an attacker did)
MAX_PATH = 4096                # a session folder or a file name written longer than this is no place on any system
                               # here: it is not learned from. Round 7: a cwd of 480,000 characters was read again for each
                               # of 7,800 calls (31 s for 1 MB). The cwd and the root are also normalised once, not per call.
MAX_COMMAND = 4000             # a longer Bash command is read up to here for its head and is never a reflex candidate
# The ledger route.focus writes (one JSON line per card it showed) and `learn` reads. Every number is written out and
# tested by its number on both sides: the reader takes the file whole or not at all, and each line whole or not at all.
LEDGER = "lace-cards.jsonl"    # in the git folder (kit.home), beside hookkit-errors.jsonl; never tracked; not route.reflex's lace-ledger.jsonl (one file, one writer)
MAX_LEDGER = 2_097_152         # bytes of the file that are read: a bigger file is not one the card hook wrote (it keeps it under this)
MAX_LEDGER_LINES = 1000        # the newest this many lines are read; the writer keeps the same number
MAX_LEDGER_LINE = 2048         # bytes of one line, not counting its line end; 1000 of them fit MAX_LEDGER
MAX_NAMED = 3                  # files one card names
MAX_ID = 200                   # characters of a session or an agent id
MAX_TIME = 10 ** 10            # seconds since 1970 (the year 2286): a later time in a line is damage
MATCH_SECONDS = 30             # a card belongs to the episode of its session that began within this many seconds of it AND has the
                               # card's mark, and only when that is the one such episode (two: the card is not counted at all)
MAX_NEAR = 8                   # prompts of one session within that window that a card is compared with; more than this is no person
                               # typing, and the card is not counted (a transcript is hostile text: the compare stays bounded)
MAX_ASKED = 4000               # characters of a prompt the card hook reads: a card's words and its mark both come from these
MARK = re.compile(r"[0-9a-f]{16}")     # a card's mark as it is written in a ledger line (fullmatch)
# What a read-only command may carry: (letters allowed in a short cluster such as -la, patterns for whole option
# words). An option that is on no list is a refusal. So a new spelling of a writing option (file --comp, tail --f,
# rg --pre) cannot slip through: three attack rounds each found one more spelling a list of BAD options had missed.
# Not date (it sets the clock) and not tree (-o writes). Words that are not options (paths, patterns) are free, but
# every word is made of PLAIN characters only: ones no shell rewrites. Round four got an option past the list inside
# a brace ({--output=x,--no-color}); the rule that ends that family is not one more banned character, it is that a
# candidate must mean the same with and without a shell, which is also how a reflex runs it (an argv, no shell).
PLAIN_WORD = re.compile(r"[A-Za-z0-9_@%+=:,./-]+")
_N = r"\d+"
READ_ONLY = {
    "ls": ("1AFRSXadhlrt", ("--all", "--almost-all", "--human-readable", "--recursive", "--reverse", "--directory", r"--color(=\w+)?")),
    "cat": ("AEnbsTv", ()), "pwd": ("LP", ()), "wc": ("clmwL", ()), "which": ("a", ()), "whoami": ("", ()),
    "head": ("qv", ("-n", "-c", "-" + _N, "-n" + _N, "-c" + _N)), "tail": ("qv", ("-n", "-c", "-" + _N, r"-n\+?" + _N, r"-c\+?" + _N)),
    "df": ("HTahikm", ()), "du": ("achkms", ("-d", "-d" + _N, "--max-depth=" + _N)), "uname": ("amnoprsv", ()),
    "stat": ("Lt", ("-c", "--format=.*", "--printf=.*")), "file": ("Lbhik", ("--brief", "--mime", "--mime-type", "--mime-encoding")),
    "echo": ("Een", ()), "ps": ("AFaeflux", ()),
    "find": ("HLP", ("-name", "-iname", "-path", "-ipath", "-type", "-maxdepth", "-mindepth", "-newer", "-mtime", "-mmin", "-size",
                     "-empty", "-not", "-o", "-a", "-print", "-print0", "-prune")),
    "grep": ("EFHIRchilnorsvwx", ("-e", "-[ABCm]" + f"({_N})?", r"--include=.*", r"--exclude=.*", r"--exclude-dir=.*", r"--color(=\w+)?")),
    "rg": ("FHNSUcilnsuvw", ("-e", "-g", "-t", "-[ABCm]" + f"({_N})?", r"--glob(=.*)?", r"--type(=\w+)?", "--files", "--hidden", "--no-ignore",
                             r"--max-count(=\d+)?")),
}
READ_ONLY_GIT = {"status", "log", "diff", "branch", "show", "remote", "rev-parse", "describe", "blame"}
# The value of git's --format / --pretty is a small language of its own, so it has its own allow list: a built-in
# name, or text whose % placeholders are all on the list below (hashes, names, dates, subject, body, refs). Not on it,
# so refused: %G? %GG %GS %GK, which run gpg on a signed commit (a clone can carry one; round five), %N, %g, colours,
# and a bare name that is no built-in (git looks such a name up in the repo's config).
_GIT_HOLDER = r"%(?:[HhTtPpdDSesfbBn%]|[ac][nNeElLdDrtiIsh])"
_GIT_FORMAT = (rf"(?:oneline|short|medium|full|fuller|reference|email|raw|t?format:(?:[^%]|{_GIT_HOLDER})*"
               rf"|(?:[^%]|{_GIT_HOLDER})*{_GIT_HOLDER}(?:[^%]|{_GIT_HOLDER})*)")
GIT_OPTION = re.compile(r"-[abnprsvwM]|-vv|-n?\d+|--(stat|shortstat|numstat|oneline|short|porcelain|name-only|name-status|cached|staged|graph|all|"
                        r"decorate|abbrev-ref|show-toplevel|show-current|list|remotes|verbose|follow|tags|always|dirty|word-diff|no-color|"
                        rf"since=.*|until=.*|author=.*|(?:format|pretty)={_GIT_FORMAT}|max-count=\d+|abbrev(=\d+)?)")
# Lines Claude Code itself writes as a user line: these start no episode. An interrupt notice is matched whole and
# the caveat by its whole first sentence (what follows it differs by version). Round 7: a prompt a person typed
# that only BEGAN "Caveat:" or "[Request interrupted" started no episode either, so its calls were taught to the
# prompt before it. A system-reminder is cut by the kit (from_person), like every machine block.
INTERRUPTED = ("[Request interrupted by user]", "[Request interrupted by user for tool use]")
CAVEAT = "Caveat: The messages below were generated by the user while running local commands."
# The blocks Claude Code itself writes at the start of a user line of a transcript, none of them typed as a prompt:
# what a local command printed, a slash command's name and message (its ARGUMENTS are what the person typed after
# it, and are kept), a `!` command and what it printed, a skill's mark. And one a harness has written anywhere in the
# line: what a UserPromptSubmit hook said. route.focus is such a hook, and a line that held its card would teach the
# table the card's own file names as the person's words (attack round 15: every one of these was learned from).
_LOCAL = re.compile(r"<(local-command-[a-z]+|command-(?:name|message|args)|bash-(?:input|stdout|stderr)|skill-format|user-prompt-submit-hook)>")
_HOOK_SAID = ("<user-prompt-submit-hook>", "</user-prompt-submit-hook>")
SUMMARY = "This session is being continued from a previous conversation"     # a compaction summary from before the mark existed
STOP = set("the and for that this with you your are was were has have had not but all can any from into out our its what "
           "when how why who they them then than there here will would should could just also now get got let use using "
           "please make made want need like see look about over under more some one two".split())
WORD = re.compile(r"[^\W\d_]{3,}")   # letters of any alphabet
UNSPACED = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]+")      # Chinese and Japanese put no spaces between words
PATHLIKE = re.compile(r"(?<![\w\-])[\w\-]++(?:[/.][\w\-]++)+")     # one pass: a run is tried once, from its start, and never given back


# ---------------------------------------------------------------- reading transcripts

def git(*args, cwd=None) -> str:
    """The path git answered with, or "" when it gave none: an error from git, no git on this machine, a cwd that is no
    folder. Less its one line end and nothing else (kit.named): stripped of every space, the table of a checkout in
    `proj ` was written into the git folder of its neighbour `proj` (the kind attack round 15 found in the kit)."""
    try:
        done = subprocess.run(["git", *args], cwd=cwd, capture_output=True)      # bytes: text reading turns a carriage return into a line feed
    except OSError:
        return ""
    return kit.named(done.stdout) if done.returncode == 0 else ""


def repo_root(cwd=None) -> Path:
    return Path(git("rev-parse", "--show-toplevel", cwd=cwd) or cwd or Path.cwd()).resolve()


def store_path(cwd=None) -> Path:
    common = git("rev-parse", "--git-common-dir", cwd=cwd)
    if not common:
        raise SystemExit("synapse: not in a git repo; pass --store FILE")
    return (Path(cwd or Path.cwd()) / common).resolve() / STORE


def transcripts_folder(root: Path) -> Path:
    """Claude Code names a project's folder after its path, every character that is not a letter or digit as '-'."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))


def transcripts_in(paths) -> list:
    found = []
    for p in map(Path, paths):
        found += sorted(f for f in p.rglob("*.jsonl") if f.is_file()) if p.is_dir() else [p] * p.is_file()
    return found            # regular files only: a pipe would hang the read, a device would never end


def terms_of(prompt: str) -> list:
    text, out = prompt.lower(), []
    for token in text.split():               # token by token, and only tokens of a bounded length
        if len(token) <= MAX_TOKEN and ("/" in token or "." in token):
            for m in PATHLIKE.finditer(token):
                if re.search("[a-z]", m.group()):
                    out += [m.group()] + [m.group().rsplit("/", 1)[-1]] * ("/" in m.group())
    out += [w for w in WORD.findall(UNSPACED.sub(" ", text)) if len(w) <= MAX_WORD]
    if not text.isascii():
        out += [run[i:i + 2] for run in UNSPACED.findall(text[:MAX_WORD * MAX_TERMS]) for i in range(len(run) - 1)]   # pairs of signs
    seen, kept = set(), []
    for t in out:
        if t not in STOP and t not in seen:
            seen.add(t)
            kept.append(t)
    return kept[:MAX_TERMS]


def asked_terms(text: str) -> list:
    """The words the card hook asks the table with: terms_of the prompt's first MAX_ASKED characters. One rule for the hook
    and for `learn`, so a card's mark means the same on both sides."""
    return terms_of(text[:MAX_ASKED])


def card_mark(text: str) -> str:
    """The mark a card carries for the prompt it was made for: 16 hex digits of SHA-256 over asked_terms(text). A card is
    counted only against an episode with the same mark. Without it a card was matched by time alone: the idle toll (and
    any hook that blocks a prompt) leaves a card for a prompt the model never saw, and that card was then counted against
    whatever prompt the session sent within MATCH_SECONDS (attack rounds 9 and 10). The WORDS are marked, not the raw
    text, because the words are what the card came from and what a miss lowers: two prompts with the same words are the
    same question to the table."""
    return hashlib.sha256("\n".join(asked_terms(text)).encode("utf-8", "backslashreplace")).hexdigest()[:16]


def bash_head(command: str) -> str:
    """First two words of the first command that is not a `cd`, skipping leading NAME=value words. Only the first
    MAX_COMMAND characters are read; a head that holds a control character (a terminal escape) is no head."""
    for part in re.split(r"&&|\|\||;|\||\n", command[:MAX_COMMAND]):
        words = part.split()
        skip = 0
        while skip < len(words) and re.match(r"^\w+=", words[skip]):
            skip += 1
        if skip < len(words) and words[skip] != "cd":
            head = " ".join(words[skip:skip + 2])
            return head if head.isprintable() else ""
    return ""


def is_search(name: str, inp: dict) -> bool:
    if name in ("Grep", "Glob"):
        return True
    command = inp.get("command")
    head = bash_head(command) if name == "Bash" and isinstance(command, str) else ""
    return bool(head) and head.split()[0] in SEARCH_BASH


GIT_PLAIN = {"branch": {"-a", "-r", "-v", "-vv", "--all", "--remotes", "--list", "--show-current"}, "remote": {"-v", "--verbose"}}


def _option_ok(head: str, word: str) -> bool:
    letters, patterns = READ_ONLY[head]
    if len(word) > 1 and not word.startswith("--") and all(c in letters for c in word[1:]):
        return True
    return any(re.fullmatch(pat, word) for pat in patterns)


def read_only_head(command: str) -> str:
    """The head of a command that is read-only as a WHOLE, else ''. A candidate is ONE simple command that means the
    same with and without a shell: words of PLAIN characters with spaces between them and nothing else. So a quote, a
    backslash, a brace, a glob, ~, $, a backtick, a redirect, a pipe, `;`, `&`, a tab, a newline and a leading `cd` or
    NAME=value all refuse it, as does a command over MAX_COMMAND characters. Then the first word must be in READ_ONLY
    (or `git` with a verb in READ_ONLY_GIT) and every option word on that command's list; `git branch NAME` and
    `git remote add` are refused. Read-only means: it changes no file of the working tree, no ref and nothing git
    tracks, and it runs no other program. One thing it may still rewrite is git's own cache of file times,
    .git/index: `git status`, `git diff` and `git describe --dirty` refresh it when a file's time changed. Measured
    with git 2.43 on 2026-12-04: GIT_OPTIONAL_LOCKS=0 (which route.reflex sets) stops that for status, and does NOT
    stop it for diff or describe --dirty."""
    words = [w for w in command.split(" ") if w]
    if len(command) > MAX_COMMAND or not words or not all(PLAIN_WORD.fullmatch(w) for w in words):
        return ""
    head, rest = words[0], words[1:]
    if head == "git":
        ok = bool(rest) and rest[0] in READ_ONLY_GIT and all(GIT_OPTION.fullmatch(w) for w in rest[1:] if w.startswith("-"))
        ok = ok and (rest[0] not in GIT_PLAIN or all(w in GIT_PLAIN[rest[0]] for w in rest[1:]))
    else:
        ok = head in READ_ONLY and all(_option_ok(head, w) for w in rest if w.startswith("-"))
    return " ".join(words[:2]) if ok else ""


_DRIVE = re.compile(r"[A-Za-z]:[\\/]|\\\\")            # C:\ or C:/ or \\server: a path written the Windows way
_DRIVE_ONLY = re.compile(r"[A-Za-z]:(?![\\/])")        # D:foo.py: read from drive D's OWN current folder, not from its top
_VERBATIM = re.compile(r"\\\\[?.]\\(?:(UNC\\)|(?=[A-Za-z]:))")   # \\?\C:\x, \\.\C:\x and \\?\UNC\server\x: the places C:\x and \\server\x
_FOLD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
_REAL = {}


def local(name: str) -> bool:
    """False for a name that begins with two slashes or backslashes: on Windows that is another machine's share (or a
    device), and asking the file system about it is a network request. A name out of a transcript that is not
    local is never given to the file system: not learned from as a folder, never looked for by `ask`."""
    return not name.startswith(("//", "\\\\"))


def rooted(folder: str) -> bool:
    """True for a folder written from a root (/x, C:\\x, \\\\server). A session folder written any other way (`work`,
    `../x`, `C:x`) is no place: only the process that wrote it knew where it stood, and asking this system about it
    would read this process's own folder instead."""
    return folder.startswith("/") or bool(_DRIVE.match(folder))


def resolved(folder: str) -> str:
    """`folder` as this system resolves it (links, Windows short names) when it is a folder here and differs; else "".
    One lookup for each different cwd a transcript names (kept; at most 1,000 at a time), none for a name not local().
    episodes_of gives it to relative() as bases[2]."""
    if folder not in _REAL:
        if len(_REAL) >= 1000:
            _REAL.clear()
        try:
            found = os.path.realpath(folder) if local(folder) and os.path.isdir(folder) else ""
        except (OSError, ValueError):
            found = ""
        _REAL[folder] = "" if found == folder else found
    return _REAL[folder]


def _plain(x: str) -> str:
    """x without a Windows verbatim or device prefix that names an ordinary drive or share."""
    m = _VERBATIM.match(x) if x.startswith("\\\\") else None
    return (("\\\\" if m.group(1) else "") + x[m.end():]) if m else x


def _slashed(path: str, bases: tuple) -> tuple:
    """(path, cwd, root, windows): each as text with `/` between names when IT is written the Windows way (a drive,
    a share; a relative path is when its cwd or root is), so a POSIX name that holds a backslash keeps it. `windows`
    says how the path itself was written. A transcript names files the way its own system does, which need not be
    the system reading it."""
    path, cwd, root = _plain(path), _plain(str(bases[0])), _plain(str(bases[1]))
    windows = bool(_DRIVE.match(path)) or (not path.startswith("/") and any(_DRIVE.match(x) for x in (cwd, root)))
    flat = lambda x, yes: x.replace("\\", "/") if yes else x     # noqa: E731
    return flat(path, windows), flat(cwd, bool(_DRIVE.match(cwd))), flat(root, bool(_DRIVE.match(root))), windows


def _norm(x: str, windows: bool) -> str:
    """x with `.`, `..` and doubled slashes worked out. A Windows drive (C:) or share (//server/share) is kept apart
    first: `..` never climbs above it (C:/../x is C:/x, as Windows reads it), where plain normpath took `C:` for a
    folder's name and gave the repo-relative looking `x` (round 7). POSIX: read from the root, always (//x is /x, and
    a name with no root is given one), so what this returns can never be taken for a repo-relative name."""
    if not windows:
        return posixpath.normpath("/" + x.lstrip("/"))
    if x.startswith("//"):
        parts = x.split("/", 4)
        drive, rest = "/".join(parts[:4]), "/" + (parts[4] if len(parts) > 4 else "")
    elif len(x) > 2 and x[1] == ":" and x[2] == "/":
        drive, rest = x[:2], x[2:]
    else:
        return posixpath.normpath(x)
    rest = posixpath.normpath(rest)
    return drive + ("" if rest == "/" else rest)


_base = functools.lru_cache(maxsize=32)(_norm)     # a cwd, a root: the same few for every call of an episode, worked out once


def relative(path: str, bases: tuple) -> str:
    """bases = (cwd, root) or (cwd, root, resolved(cwd)). Repo-relative (to root, names joined by `/` on every system) only
    when the path is under the session's cwd and under the repo; else the normalised path, unchanged. A relative
    path is read from the cwd, as the tool that was given it read it. A cwd reached through a link (or a Windows
    short name) is the folder it resolves to: bases[2] carries that, looked up once per cwd by the caller. Windows
    paths are compared without regard to the case of the letters A to Z (a transcript says c:\\ where git says
    C:/); the name kept is the path's own. A drive-relative name (D:foo.py) is read from the cwd when the cwd is on
    that drive, and is left as it was written when it is not: only the system that wrote it knows that drive's
    current folder. Not folded: a trailing dot or space and a `:stream`, which Windows reads as the same file (such
    a spelling is learned as its own name). A cwd or a root with no root of its own (`work`, `.`) is no place: the path
    comes back normalised and rooted, never as a repo-relative name."""
    path, cwd, root, windows = _slashed(path, bases)
    if windows and _DRIVE_ONLY.match(path):
        if path[:2].translate(_FOLD) != cwd[:2].translate(_FOLD):
            return path
        path = path[2:]
    if not (path.startswith("/") or re.match(r"[A-Za-z]:/", path)):
        path = cwd.rstrip("/") + "/" + path
    if not (rooted(cwd) and rooted(root)):             # no place to read it from: never a repo-relative name
        return _norm(path, windows)
    path, cwd, root = _norm(path, windows), _base(cwd, windows), _base(root, windows)
    same = (lambda x: x.translate(_FOLD)) if windows else (lambda x: x)        # noqa: E731   length is kept: the cuts below are exact
    under = lambda p, base: same(p) == same(base) or same(p).startswith(same(base).rstrip("/") + "/")  # noqa: E731
    if not under(path, cwd):
        return path
    if len(bases) > 2 and bases[2]:
        there = _base(bases[2].replace("\\", "/") if _DRIVE.match(bases[2]) else bases[2], windows)
        path, cwd = there.rstrip("/") + path[len(cwd.rstrip("/")):], there
    return (path[len(root.rstrip("/")) + 1:] or ".") if under(path, root) else path


def _typed(body: str):
    """body after the blocks Claude Code wrote at its start (_LOCAL: <local-command-stdout>...</local-command-stdout>,
    <command-name>...</command-name> and the rest, one after another), with what stood in <command-args> put first
    (the words typed after a slash command) and without any block a prompt hook's words were written in; None when a
    block is never closed (not shown to be a person's words). One pass."""
    at, said, skill = 0, [], False
    while True:
        while at < len(body) and body[at] in kit.SPACE:
            at += 1
        opened = _LOCAL.match(body, at)
        if not opened:
            break
        closing = f"</{opened.group(1)}>"
        end = body.find(closing, opened.end())
        if end < 0:
            return None
        if opened.group(1) == "command-args":
            said.append(body[opened.end():end])
        skill = skill or opened.group(1) == "skill-format"
        at = end + len(closing)
    if skill:                           # a skill the MODEL started: the words after its name are the model's, not a person's
        said.clear()
    while True:
        start = body.find(_HOOK_SAID[0], at)
        if start < 0:
            said.append(body[at:])
            break
        end = body.find(_HOOK_SAID[1], start)
        if end < 0:
            return None
        said.append(body[at:start])
        at = end + len(_HOOK_SAID[1])
    return "\n".join(part for part in said if part.strip()) if len(said) > 1 else said[0]


def prompt_of(event: dict):
    """The text of a real user prompt, else None (assistant lines, tool results, meta lines, empty ones, and the
    summary Claude Code writes when it compacts a long session: a user line marked isCompactSummary that nobody
    typed. It was learned from as a prompt: measured 2026-12-05 on the session that built this, 16 of the 21
    "prompts" of the main transcript were such summaries, about 25,000 characters each, and each one names the
    files in work, so replay scored itself against its own notes. The work after a summary still belongs to the
    prompt before it. The house reads the same mark in compact.base, packet.state and budget.meter.)"""
    if event.get("type") != "user" or event.get("isMeta") or event.get("isCompactSummary"):
        return None
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    if isinstance(body, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in body):
            return None
        body = "\n".join(str(b.get("text", "")) for b in body if isinstance(b, dict) and b.get("type") == "text")
    body = kit.from_person(body) if isinstance(body, str) else ""     # measured here 2026-12-04: 4 of 18 "prompts" were task notices
    body = None if kit.machine_left(body) else _typed(body)
    if body is None or not body.strip() or body.strip() in INTERRUPTED or body.startswith((CAVEAT, SUMMARY)):
        return None
    return body


def when_of(event: dict, fallback: float) -> float:
    try:
        return datetime.fromisoformat(str(event["timestamp"]).replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError):
        return fallback


def calls_of(event: dict, bases: tuple) -> list:
    """[(is_search, {target: weight})] for each tool_use block of an assistant line."""
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    out = []
    for block in body if event.get("type") == "assistant" and isinstance(body, list) else []:
        if not (isinstance(block, dict) and block.get("type") == "tool_use" and isinstance(block.get("input"), dict)):
            continue
        name, inp, got = str(block.get("name", "")), block["input"], {}
        key, weight = (EDIT_TOOLS.get(name), 3) if name in EDIT_TOOLS else (READ_TOOLS.get(name), 1)
        path = inp.get(key) if key else None
        if isinstance(path, str) and path and len(path) <= MAX_PATH and (name not in ("Grep", "Glob") or posixpath.splitext(_slashed(path, bases)[0])[1]):
            target = relative(path, bases)
            if len(target) <= MAX_NAME:
                got[target] = weight
        head = bash_head(inp["command"]) if name == "Bash" and isinstance(inp.get("command"), str) else ""
        if head and len(head) <= MAX_NAME:               # a head is a name in the table too: the same cut as a file's
            got["$ " + head] = 1
        out.append((is_search(name, inp), got))
    return out


def commands_of(event: dict) -> list:
    """The Bash command strings of an assistant line's tool_use blocks (the whole command, not its head)."""
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    return [b["input"]["command"] for b in (body if event.get("type") == "assistant" and isinstance(body, list) else [])
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash" and isinstance(b.get("input"), dict)
            and isinstance(b["input"].get("command"), str)]


MAX_LINE = 8 * 1024 * 1024     # a longer transcript line is skipped whole (a pasted file, an image); memory stays bounded


def _lines(fh):
    """The file's lines as text, cut at "\n" only. A line over MAX_LINE is dropped, however long it is."""
    with fh:
        while True:
            raw = fh.readline(MAX_LINE + 1)
            if not raw:
                return
            if len(raw) > MAX_LINE and not raw.endswith(b"\n"):
                while raw and not raw.endswith(b"\n"):       # read on to the end of this line, keeping nothing
                    raw = fh.readline(MAX_LINE)
                continue
            yield raw.decode("utf-8", errors="replace")


def episodes_of(paths, root: Path) -> list:
    """Episodes in time order: dicts with prompt, terms, mark (card_mark of the prompt), targets {target: weight}, cut (True when
    files past MAX_TARGETS were left out of targets), answered (True once a row of the model follows the prompt),
    calls [(is_search, {target: w})]."""
    eps = []
    for order, path in enumerate(paths):
        try:
            mtime = Path(path).stat().st_mtime
            fh = open(path, "rb")                 # line by line, split on "\n" ONLY: str.splitlines() also cuts at U+2028,
        except OSError:                           # U+2029 and U+0085, which Claude Code writes raw inside a prompt
            continue
        cur = None
        for i, raw in enumerate(_lines(fh)):
            try:
                event = json.loads(raw)
                if kit.nested(event, raw):        # the kit's bound, the same on every Python (3.14 reads any depth)
                    continue
            except (ValueError, RecursionError):  # not JSON, or nested too deep to read: not a row
                continue
            if not isinstance(event, dict):
                continue
            text = prompt_of(event)
            if text is not None:
                cwd = event.get("cwd")
                sid, agent = event.get("sessionId"), event.get("agentId")      # the ledger names a card by these and by its time
                cur = {"prompt": text, "terms": terms_of(text), "mark": card_mark(text), "targets": {}, "cut": False, "answered": False, "calls": [], "cmds": [], "key": (when_of(event, mtime), order, i),
                       "sid": sid if isinstance(sid, str) and len(sid) <= MAX_ID else "", "agent": agent if isinstance(agent, str) and len(agent) <= MAX_ID else "",
                       "at": when_of(event, None),
                       "bases": (cwd, root, resolved(cwd)) if isinstance(cwd, str) and len(cwd) <= MAX_PATH and rooted(cwd) else (root, root)}
                eps.append(cur)
            elif cur is not None:
                cur["answered"] = cur["answered"] or event.get("type") == "assistant"
                cur["cmds"] += commands_of(event)
                for search, got in calls_of(event, cur["bases"]):
                    cur["calls"].append((search, got))
                    for target, weight in got.items():
                        if target in cur["targets"] or len(cur["targets"]) < MAX_TARGETS:
                            cur["targets"][target] = max(cur["targets"].get(target, 0), weight)
                        else:
                            cur["cut"] = True         # a file past the cap was not read: what this episode touched is not all known
    return sorted(eps, key=lambda e: e["key"])


# ---------------------------------------------------------------- the table

def _is_file(path: str) -> bool:
    try:
        return os.path.isfile(path)
    except (OSError, ValueError):          # a name too long for the system, a NUL in it: not a file
        return False


class Table:
    def __init__(self, data=None):
        data = data or {}
        self.n = data.get("n", 0)
        self.df = Counter(data.get("df", {}))
        self.w = {t: Counter(c) for t, c in data.get("w", {}).items()}
        self.tw = Counter(data.get("tw", {}))
        self.seen = Counter(data.get("seen", {}))
        # habits[term]: the targets of that term seen in LAW_AT episodes or more: the only ones ask may offer, so the
        # only ones it walks. young[target]: the terms of a target that is not a habit yet (it moves over when it is).
        self.habits, self.young, self.cut, self.lost = {}, {}, 0, 0
        for term, row in self.w.items():
            for target in row:
                if self.seen[target] >= LAW_AT:
                    self.habits.setdefault(term, set()).add(target)
                else:
                    self.young.setdefault(target, set()).add(term)

    def learn(self, ep: dict) -> None:
        self.n += 1
        for term in ep["terms"]:
            self.df[term] += 1
        for target, weight in ep["targets"].items():
            self.tw[target] += weight
            self.seen[target] += 1
            for term in ep["terms"]:
                self.w.setdefault(term, Counter())[target] += weight
            if self.seen[target] < LAW_AT:
                self.young.setdefault(target, set()).update(ep["terms"])
            else:
                for term in (*self.young.pop(target, ()), *ep["terms"]):
                    self.habits.setdefault(term, set()).add(target)

    def ask(self, terms: list, k: int, root=None, floor=FLOOR) -> list:
        """[(score, target)] best first. root: offer a file only when it still exists there (None: do not check).
        Only habits are walked, the terms that lead to the fewest first, and the walk stops before it would pass
        MAX_WALK links (self.cut counts the asks that stopped); then at most MAX_CHECK targets are looked for on disk,
        best first (self.lost counts the asks that stopped there): the cost is bounded whatever the transcripts held."""
        scores, walked = {}, 0
        for size, term in sorted((len(self.habits[t]), t) for t in dict.fromkeys(terms) if t in self.habits):
            if walked + size > MAX_WALK:
                self.cut += 1
                break
            walked += size
            idf, row = math.log((self.n + 1) / (self.df[term] + 1)), self.w[term]
            for target in self.habits[term]:
                scores[target] = scores.get(target, 0.0) + idf * row[target]
        tw, sqrt = self.tw, math.sqrt                       # (-score, target): best first, then by name; a name with a
        ranked = [(-raw / sqrt(1 + tw[target]), target) for target, raw in scores.items() if target.isprintable()]   # terminal escape is never printed
        out, looked = [], 0                                 # each entry read below is offered or is a file looked for and
        for minus, target in heapq.nsmallest(k + MAX_CHECK, ranked):       # not found, so k + MAX_CHECK of the best are all it can read
            if len(out) >= k or -minus < floor:             # nothing after this one is wanted, or clears the floor
                break
            if root is not None and not target.startswith("$ "):
                if looked == MAX_CHECK:                     # MAX_CHECK offered files were looked for: the ask stops (self.lost counts)
                    self.lost += 1
                    break
                if ".." in target.replace("\\", "/").split("/"):   # learn never writes such a name (it normalises): a damaged
                    continue                                        # store's, and it would name a file outside the repo
                looked += 1
                if not local(target) or not _is_file(os.path.join(root, target)):
                    continue
            out.append((-minus, target))
        return out

    def demote(self, terms: list, files) -> int:
        """Take 1 off each link term -> file that exists (never below 0: a link that reaches 0 is removed, so ask no longer
        walks it). Returns how many links were lowered. Only for the end of `learn`: it keeps habits right, not `young`."""
        lowered = 0
        for term in terms:
            row = self.w.get(term)
            for target in files if row else ():
                if target in row:
                    lowered += 1
                    row[target] -= 1
                    if row[target] <= 0:
                        del row[target]
                        self.habits.get(term, set()).discard(target)
            if row is not None and not row:
                del self.w[term]
                self.habits.pop(term, None)
        return lowered

    def dump(self) -> dict:
        """Only targets seen LAW_AT times are kept: a one-off can never be offered."""
        keep = {t for t, c in self.seen.items() if c >= LAW_AT}
        w = {t: {g: v for g, v in c.items() if g in keep} for t, c in self.w.items()}
        return {"version": 1, "law_at": LAW_AT, "n": self.n, "df": dict(self.df), "w": {t: c for t, c in w.items() if c},
                "tw": {t: v for t, v in self.tw.items() if t in keep}, "seen": {t: v for t, v in self.seen.items() if t in keep}}


def save(table: Table, path: Path, most: int = MAX_STORE) -> None:
    """Never a table load() would refuse: one over `most` bytes is not written, and the table that was there stays."""
    text = json.dumps(table.dump(), sort_keys=True)
    if len(text.encode("utf-8")) > most:
        raise SystemExit(f"synapse: the table would be {len(text.encode('utf-8')):,} bytes, over the {most:,} that are read back; nothing was "
                         f"written and the table at {path} is as it was (these transcripts name too many long paths: learn from fewer)")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=path.parent, prefix="synapse-", suffix=".tmp")     # a new file, never through a link
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(text)
            if path.is_file() and not path.is_symlink():          # the table that was there keeps who may read it
                os.chmod(name, path.stat().st_mode & 0o777)
            os.replace(name, path)
        except OSError:
            Path(name).unlink(missing_ok=True)
            raise
    except OSError as err:
        raise SystemExit(f"synapse: cannot write the table at {path} ({err})")


def load(path: Path) -> Table:
    if not path.is_file():
        raise SystemExit(f"synapse: no table at {path}; run: synapse.py learn")
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_STORE + 1)
        if len(raw) > MAX_STORE:
            raise ValueError(f"it is over {MAX_STORE:,} bytes")
        data = json.loads(raw.decode("utf-8"))
        num = lambda m: isinstance(m, dict) and all(type(v) in (int, float) and 0 <= v <= MAX_COUNT for v in m.values())  # noqa: E731
        if not (isinstance(data, dict) and type(data.get("n", 0)) is int and 0 <= data.get("n", 0) <= MAX_COUNT and all(num(data.get(k, {})) for k in ("df", "tw", "seen"))
                and isinstance(data.get("w", {}), dict) and all(num(c) for c in data.get("w", {}).values())):
            raise ValueError("not a synapse table")
        if [type(data.get(k)) for k in ("version", "law_at")] != [int, int] or (data["version"], data["law_at"]) != (1, LAW_AT):
            raise ValueError("made by another version of synapse")      # it was cut at another LAW_AT: learn again
        return Table(data)
    except (OSError, ValueError, RecursionError) as err:
        raise SystemExit(f"synapse: the table at {path} is unreadable ({str(err)[:80]}); run: synapse.py learn")


# ---------------------------------------------------------------- the ledger of cards

def ledger_card(line: bytes):
    """(session, agent, time, files, mark) of ONE ledger line, or None when anything about it is off: over MAX_LEDGER_LINE bytes,
    not UTF-8, not JSON, nested deeper than the kit's bound, not an object, a session id that is empty or over MAX_ID
    characters, an agent id over MAX_ID, a time that is not a number from 0 to MAX_TIME, files that are not a list of 1 to
    MAX_NAMED different names of 1 to MAX_NAME characters (one card lowers a link once), none a `$ ` command target (the hook
    names files only: a hand-made line could lower a command's links, attack round 10), a mark `p` that is not 16 hex digits
    (card_mark; a line without one is not a card). A line is hostile text: a damaged one is skipped, never an error. The card
    hook writes a line only after this function took it, so the two ends agree by construction."""
    if len(line) > MAX_LEDGER_LINE:
        return None
    try:
        row = json.loads(line.decode("utf-8"))
    except (ValueError, RecursionError):             # UnicodeDecodeError is a ValueError
        return None
    if not isinstance(row, dict) or kit.nested(row, line):
        return None
    sid, agent, when, files, mark = row.get("sid"), row.get("agent", ""), row.get("t"), row.get("files"), row.get("p")
    if not (isinstance(sid, str) and 1 <= len(sid) <= MAX_ID and isinstance(agent, str) and len(agent) <= MAX_ID):
        return None
    if type(when) not in (int, float) or not 0 <= when <= MAX_TIME:          # NaN and infinity fail this too, and a bool is no number
        return None
    if not (isinstance(files, list) and 1 <= len(files) <= MAX_NAMED and len(set(map(str, files))) == len(files)
            and all(isinstance(f, str) and 1 <= len(f) <= MAX_NAME and not f.startswith("$ ") for f in files)):
        return None
    if not (isinstance(mark, str) and MARK.fullmatch(mark)):
        return None
    return sid, agent, float(when), tuple(files), mark


def ledger_cards(raw) -> list:
    """The cards of a ledger's bytes: its newest MAX_LEDGER_LINES lines (cut at a line feed only), each through ledger_card.
    None or empty: no cards. One pass over the bytes; the file itself was bounded by read_ledger."""
    if not raw:
        return []
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()                                  # the file ends with a line end: that is not one more line
    return [card for card in map(ledger_card, lines[-MAX_LEDGER_LINES:]) if card]


def read_ledger(root):
    """The ledger's bytes, or None: no git folder of the checkout's own (kit.own_home: where it is a link there is no state),
    no file, a link, a folder, a pipe, or over MAX_LEDGER bytes (kit.state_bytes opens it without following a link and
    without waiting, and reads at most that many)."""
    try:
        return kit.state_bytes(kit.own_home(root) / LEDGER, MAX_LEDGER)
    except OSError:
        return None


_RESPELT = re.compile(r"""[\\'"*?\[{$`]""")                # a sign with which a shell line can name a file without holding its name as text
_TEXT_ONLY = {"echo", "printf"}                         # programs whose words are text, never a file they open
MAX_SPELT = 16                 # words with a sign the shell fills in that one command line is matched for; past that the line is not known
_VARIABLE = re.compile(r"\w+|.", re.S)                  # what follows a $: a name, or the one sign of `$@` and its kin
_MOVES = {"cd", "pushd", "popd"}                        # words after which the folder a line reads its names from is not known
_MOVED_BY = {"git", "make", "gmake", "env", "tar", "ninja", "sudo"}      # programs that work in the folder their -C (sudo: -D) names
_MOVED_LONG = ("--directory", "--chdir", "--cwd", "--work-tree", "--git-dir")
_HANDS_ON = re.compile(r"\s-\w*c\s|\beval\s")          # a line that may hand a shell a script (`bash -lc '..'`, eval)
_IMPORTS = re.compile(r"\b(?:import|from)\s+([\w.]+(?:\s*,\s*[\w.]+)*)")


def spelt(tail: str, lasts) -> list:
    """The names of `lasts` the shell could make from `tail`, the last part of a word that holds a sign the shell fills
    in while it runs: * ? [..] {a,b} {a..c} $name ${..} (`billing.*`, `*.py`, `{billing,auth}.py`, `${x}ing.py`). Read wide:
    a variable and a brace list stand for any text, a [..] for any one character. But a tail that is a variable and
    nothing else (`$f`, `"${file}"`) names nothing here: it could be any file, one command in six of a real session
    holds such a word (measured on 6,326 commands, 2026-12-05), and a rule that calls each of them "not known" leaves
    no card to count. A command inside the word (`$(..)`, backticks) is not read either. One pass over the tail
    and, for each name, the two-finger match that goes back to the last * only."""
    pattern, at, size, anchored = [], 0, len(tail), False       # a letter, "?" for any one character, "*" for any text
    while at < size:
        char = tail[at]
        close = tail.find({"[": "]", "{": "}"}.get(char, "\0"), at + 2) if char in "[{" else -1
        if char == "$":
            close = tail.find("}", at) if tail[at + 1:at + 2] == "{" else -1
            name = _VARIABLE.match(tail, at + 1)
            pattern.append("*" if close >= 0 or name else "$")
            at = close + 1 if close >= 0 else name.end() if name else at + 1
        elif char == "*" or (char == "{" and close >= 0 and ("," in tail[at:close] or ".." in tail[at:close]) and " " not in tail[at:close]):
            pattern.append("*")
            anchored = True                             # a sign that stands for files that are there, or for a list written out
            at = close + 1 if char == "{" else at + 1
        elif char == "?" or (char == "[" and close >= 0):
            pattern.append("?")
            at, anchored = (close + 1 if char == "[" else at + 1), True
        else:
            pattern.append(char)
            at, anchored = at + 1, True
    if ("*" not in pattern and "?" not in pattern) or not anchored:
        return []
    out = []
    for name in lasts:
        i = j = 0
        star, mark = -1, 0
        while i < len(name):
            if j < len(pattern) and pattern[j] == "*":
                star, mark, j = j, i, j + 1
            elif j < len(pattern) and pattern[j] in ("?", name[i]):
                i, j = i + 1, j + 1
            elif star >= 0:
                mark += 1
                i, j = mark, star + 1
            else:
                break
        else:
            if all(part == "*" for part in pattern[j:]):
                out.append(name)
    return out


def _commands(command: str, depth: int = 0):
    """Each command of a shell line (kit.shell_commands), and of the script a command hands a shell
    (`bash -c 'wc -l *.py'`, eval), kit.MAX_SHELL_DEPTH deep: the script is one word of its command and a line of
    commands to the shell that runs it."""
    parts, _ = kit.shell_commands(command)
    hands = depth < kit.MAX_SHELL_DEPTH and _HANDS_ON.search(command) is not None
    for part in parts:
        yield part
        script = kit.shell_script(part.words) if hands and len(part.words) > 1 else None
        if script:
            yield from _commands(script, depth + 1)


def _moves(part) -> bool:
    """Whether a command reads its names from another folder than the line's: cd, pushd, popd, a -C of git, make,
    env, tar or ninja (`git -C src add billing.py` names src/billing.py), sudo -D, or a long option that names a
    folder to work in. grep's -C is a count of lines."""
    words = part.words
    if not _MOVES.isdisjoint(words) or any(word.startswith(_MOVED_LONG) for word in words):
        return True
    return any(re.fullmatch(r"-[A-Za-z]*[CD]", word) for word in words) and \
        not _MOVED_BY.isdisjoint(word.replace("\\", "/").rsplit("/", 1)[-1] for word in words)      # env and sudo are wrappers: any word


def named_apart(files, ep: dict) -> int:
    """How an episode names one of a card's `files` OUTSIDE the tool calls that give a target. 2: one of its shell
    commands names that file, read from the episode's folder: as a word of the command or as what a sign reads or
    writes (`cat billing.py`, `sed -i s/x/y/ billing.py`, `python billing.py`, `wc -l < billing.py`): the card was
    followed through the shell, a hit. NAMES, not opens: `ls billing.py`, `git log -- billing.py`, `rm billing.py`
    and `test -f billing.py` are hits too (the model went to the card's file; whether the program read its bytes
    is not asked, and an attacker's strace in round 19 counted 74 such lines as wrong by the other meaning).
    The line is read as the shell reads it (kit.shell_commands): a quoted name
    with a space is one word, `bill\\ing.py` and `bil"l"ing.py` are the word billing.py, and a comment, a heredoc's
    body, a here-string and the words of echo and printf are text, not a file a command opened. The program of a
    command is kit.program's answer (`then echo billing.py`, `time echo billing.py` are echo). The script a
    command hands a shell is read as commands too (_commands), and `python -m billing` names billing.py.
    1: the name is there and that is all that is sure: the line holds the file's last name as text (in a comment, a
    body, a commit message, as part of another word), the line changes folder (_moves: `cd src && cat billing.py`,
    `git -C src add billing.py`: where the command stood is not known here), its quotes do not close, a Python
    one-liner imports a module of that name, or the shell could fill a word in to the file
    while it runs (spelt: `cat billing.*`, `wc -l *.py`, `cat ${x}ing.py`; the word with the name put in must be
    the card's file, so `cat src/*.py` does not name billing.py of another folder; where the word's folder cannot
    be placed, `../*.py` from a folder below the checkout's top or `$PWD/bill*`, it is not known, as
    `cat ../billing.py` is). Counted on 6,559 real commands (2026-12-05): 3.4% answer 1 for a file no command
    names, and the folder that is a variable adds 0.4%.
    Not read, and so 0: a word that is a variable alone (`cat $f`) and a name a command makes (`cat $(ls)`,
    `bill$(true)ing.py`). Or a path the episode touched could not be
    placed in the checkout and ends in that name (an edit through a link that leads into the checkout): not known,
    so not a miss. 0: nothing names it.
    Before round 12 a card followed by `cat billing.py` was a miss and lowered its own links, so a card that was
    right went silent by itself. Until round 18 the line's text was searched for the name first and its words were
    all taken for files: `cat bill\\ing.py` and `cat *.py` were a miss (a right card lowered), and `# see billing.py`
    was a hit (a wrong card kept). One reading of each line that holds the name or a sign that can spell it;
    relative() is asked only for a word that ends in a file's last name, and spelt() for MAX_SPELT words of a line
    at most (a line with more is not known)."""
    lasts, found = {name.rsplit("/", 1)[-1] for name in files}, 0
    stems = {last[:-3] for last in lasts if last.endswith(".py")}     # a module's name, as python is given one
    top = (ep["bases"][1], ep["bases"][1])

    def the_file(path: str) -> bool:
        """Whether a word, placed, is one of the card's files or cannot be told apart from one: relative() gives a
        path under the checkout but outside the episode's folder back as it was."""
        return path in files or ((path.startswith("/") or bool(_DRIVE.match(path))) and relative(path, top) in files)
    for command in ep["cmds"]:
        held = any(last in command for last in lasts)
        python = bool(stems) and "python" in command and any(stem in command for stem in stems)
        if not held and not python and not _RESPELT.search(command):
            continue
        found, asked = found or int(held), 0
        parts = list(_commands(command))                 # placed: the words are known, and the folder they are read from
        placed = all(part.sure for part in parts) and not any(_moves(part) for part in parts)
        for part in parts:
            words = [word.strip("();&|<>") for word in (*part.words, *part.read, *part.wrote)]
            if not any(word.replace("\\", "/").rsplit("/", 1)[-1] in lasts or _RESPELT.search(word) for word in words) and not python:
                continue                                 # nothing in this command to ask about (a line can hold 500,000 commands)
            name, args = kit.program(part.words)
            if name in _TEXT_ONLY:
                words = [word.strip("();&|<>") for word in (*part.read, *part.wrote)]
            elif python and re.fullmatch(r"python[\d.]*", name):
                for n, word in enumerate(args[:-1]):     # -m billing runs billing.py; -c 'import billing' reads one of that name
                    if word.startswith("-") and not word.startswith("--") and word.endswith("m"):
                        words.append(args[n + 1].replace(".", "/") + ".py")
                    elif word.startswith("-") and not word.startswith("--") and word.endswith("c"):
                        found = found or int(any(module.strip().rsplit(".", 1)[-1] in stems for listed in _IMPORTS.findall(args[n + 1]) for module in listed.split(",")))
            for word in words:
                if len(word) > MAX_PATH:
                    continue
                if word.replace("\\", "/").rsplit("/", 1)[-1] in lasts:
                    if placed and relative(word, ep["bases"]) in files:
                        return 2
                    found = 1
                elif not found and _RESPELT.search(word):
                    asked += 1
                    cut = max(word.rfind("/"), word.rfind("\\")) + 1      # the word's folder, and its last part
                    loose = not placed or _RESPELT.search(word[:cut]) is not None      # the folder is not known: the line moved, or it is a variable's
                    names = spelt(word[cut:], lasts) if asked <= MAX_SPELT else ()
                    found = int(asked > MAX_SPELT or any(loose or the_file(relative(word[:cut] + name, ep["bases"])) for name in names))
    if not found and any((target.startswith("/") or _DRIVE.match(target)) and target.replace("\\", "/").rsplit("/", 1)[-1] in lasts
                         for target in ep["targets"]):
        found = 1
    return found


def apply_ledger(table: Table, eps: list, cards: list) -> tuple:
    """Lower the links of every card that missed: (cards counted, hits, misses, links lowered).
    A card belongs to the one episode of its session AND agent whose prompt began within MATCH_SECONDS of the card's time
    AND has the card's mark (none, or two, or more than MAX_NEAR prompts in that window: it is not counted). So a card
    made for a prompt a hook then blocked (the idle toll, a reflex phrase) can only meet that same prompt sent again,
    never another one. An episode the model never answered (no row of the model after the prompt: blocked, cut off, or
    still being answered) proves nothing about a card: it is not counted, like one whose files were cut.
    One card per episode is counted: the last. A card is a HIT when a file it named was
    touched in that episode, by a tool that names its file or as a word of a shell command (named_apart); for a card shown to the session itself (agent "") also in any helper's episode of that
    session that began before the session's next prompt, since the work may have been handed on. A miss takes 1 off each
    link (word of the prompt) -> (file the card named). What was not read is unknown, not a miss; so is a file whose
    last name the episode holds where this code cannot place it (named_apart gives 1): a card with no hit whose
    episode, or any helper episode it looked at, had files cut at MAX_TARGETS is not counted at all (not matched, not hit,
    not missed, nothing lowered). Cost: one bisect per card, one pass over the helper episodes a
    main episode spans (those spans do not overlap), at most MAX_LEDGER_LINES x MAX_NAMED x 40 links lowered."""
    by_key, helpers = {}, {}
    for index, ep in enumerate(eps):
        if ep["at"] is not None and ep["sid"]:
            by_key.setdefault((ep["sid"], ep["agent"]), []).append((ep["at"], index))
            if ep["agent"]:
                helpers.setdefault(ep["sid"], []).append((ep["at"], index))
    for rows in (*by_key.values(), *helpers.values()):
        rows.sort()
    times = {key: [at for at, _ in rows] for key, rows in by_key.items()}
    helper_times = {sid: [at for at, _ in rows] for sid, rows in helpers.items()}
    last = {}
    for sid, agent, when, files, mark in cards:
        rows = by_key.get((sid, agent))
        if rows:
            lo = bisect.bisect_left(times[(sid, agent)], when - MATCH_SECONDS)
            hi = bisect.bisect_right(times[(sid, agent)], when + MATCH_SECONDS)
            near = [n for n in range(lo, hi) if eps[rows[n][1]]["mark"] == mark] if hi - lo <= MAX_NEAR else []
            if len(near) == 1:
                last[rows[near[0]][1]] = (files, sid, agent, rows[near[0] + 1][0] if near[0] + 1 < len(rows) else float("inf"))
    hits = lowered = skipped = 0
    for index, (files, sid, agent, until) in last.items():
        touched, unread = set(eps[index]["targets"]), eps[index]["cut"] or not eps[index]["answered"]
        looked = [eps[index]]
        if not agent and sid in helpers:             # shown to the session: its helpers' work on this prompt counts too
            first = bisect.bisect_left(helper_times[sid], eps[index]["at"])
            for _, other in helpers[sid][first:bisect.bisect_left(helper_times[sid], until)]:
                touched.update(eps[other]["targets"])
                unread = unread or eps[other]["cut"]
                looked.append(eps[other])
        apart = 0 if touched.intersection(files) else max(named_apart(set(files), ep) for ep in looked)
        if touched.intersection(files) or apart == 2:
            hits += 1
        elif unread or apart:
            skipped += 1
        else:
            lowered += table.demote(asked_terms(eps[index]["prompt"]), files)      # the words the card was asked with, no others
    return len(last) - skipped, hits, len(last) - skipped - hits, lowered


# ---------------------------------------------------------------- the commands


def do_learn(paths: list, root: Path, store: Path, ledger=None) -> str:
    files = transcripts_in(paths or [transcripts_folder(root)])
    if not files:
        raise SystemExit("synapse: no transcripts under " + ", ".join(str(p) for p in paths or [transcripts_folder(root)]))   # the paths as
        # they are written, not a list's repr (which doubles every backslash of a Windows path)
    table, eps = Table(), episodes_of(files, root)
    for ep in eps:
        table.learn(ep)
    cards = ledger_cards(ledger)                           # after every episode is learned: a miss lowers what the episodes built
    counted = apply_ledger(table, eps, cards) if cards else None
    save(table, store)
    kept = sum(1 for c in table.seen.values() if c >= LAW_AT)
    said = (f"{table.n} episodes, {len(table.df)} terms, {len(table.seen)} targets seen, {kept} kept "
            f"(seen in {LAW_AT}+ episodes), from {len(files)} transcripts: {store}")
    try:
        size = Path(store).stat().st_size
    except OSError:
        size = 0
    if size > MAX_PROMPT_TABLE:                            # written, and `ask` and `replay` read it; the card hook will not
        said += (f"\nNOTE: the table is {size:,} bytes, over the {MAX_PROMPT_TABLE:,} that are read at prompt time: route.focus shows "
                 "no card from it. Learn from fewer transcripts (name the newest folders) to get cards back.")
    return said + (f"\nledger: {len(cards)} cards read, {counted[0]} matched to an episode, {counted[1]} hit, {counted[2]} missed "
                   f"({counted[3]} links lowered by 1)" if cards else "")


def do_replay(paths: list, root: Path, k: int) -> list:
    files = transcripts_in(paths or [transcripts_folder(root)])
    scored = [e for e in episodes_of(files, root)]
    if not scored:
        raise SystemExit("synapse: no episodes to replay")
    total = sum(1 for e in scored if e["targets"])
    touched, before = Counter(), 0                           # counted from EARLIER episodes only, like the prediction
    table, hit, hit_rare, none, calls, hit_eps = Table(), 0, 0, 0, 0, 0
    for ep in scored:
        if ep["targets"]:
            offered = [t for _, t in table.ask(ep["terms"], k, root)]
            right = [t for t in offered if t in ep["targets"]]
            hit += bool(right)
            hit_rare += any(not (touched[t] >= LAW_AT and 2 * touched[t] > before) for t in right)   # not a target most earlier episodes touched
            none += not offered
            if right:
                hit_eps += 1
                first = next(i for i, (_, got) in enumerate(ep["calls"]) if any(t in got for t in right))
                calls += sum(1 for search, _ in ep["calls"][:first] if search)
            touched.update(list(ep["targets"]))            # a list: one per episode, not the weights
            before += 1
        table.learn(ep)
    pct = lambda x: f"{x / total:.3f}" if total else "n/a"  # noqa: E731
    return [f"episodes scored: {total} (of {len(scored)} with a prompt; {len(scored) - total} touched no file or command)",
            f"hit@{k}: {pct(hit)} ({hit}/{total})",
            f"hit@{k} not counting targets that over half the earlier episodes touched: {pct(hit_rare)} ({hit_rare}/{total}; {sum(1 for c in touched.values() if c >= LAW_AT and 2 * c > before)} such targets by the end)",
            f"no offer: {pct(none)} ({none}/{total})",
            f"asks that stopped at the {MAX_WALK:,}-link budget (their most common words were not heard): {table.cut}",
            f"asks that stopped after looking for {MAX_CHECK} offered files (not all were there): {table.lost}",
            f"search calls before the first hit target was touched: {calls} in {hit_eps} hit episodes"]


def do_reflexes(paths: list, root: Path) -> list:
    groups = Counter()
    for ep in episodes_of(transcripts_in(paths or [transcripts_folder(root)]), root):
        if len(ep["calls"]) == 1 and len(ep["calls"][0][1]) == 1:
            (target,) = ep["calls"][0][1]
            if target.startswith("$ ") and len(ep["cmds"]) == 1 and read_only_head(ep["cmds"][0]) == target[2:]:   # the WHOLE command
                groups[(" ".join(ep["prompt"].lower().split())[:80], target)] += 1
    return [f"{c} x  {p!r} -> {t}" for (p, t), c in groups.most_common() if c >= LAW_AT]


def _count(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError("-k is a whole number, 1 or more")
    return int(text)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", type=Path, help="the table file (default: synapse.json in the git common folder of --root, or of the cwd)")
    ap.add_argument("--root", type=Path, help="the repo folder (default: the git top level of the cwd)")
    sub = ap.add_subparsers(dest="do", required=True)
    for name in ("learn", "replay", "reflexes"):
        p = sub.add_parser(name)
        p.add_argument("paths", nargs="*")
        if name == "replay":
            p.add_argument("-k", type=_count, default=3)
    a_ = sub.add_parser("ask")
    a_.add_argument("prompt")
    a_.add_argument("-k", type=_count, default=3)
    a_.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.root is not None and not a.root.is_dir():
        raise SystemExit(f"synapse: --root {a.root} is not a folder")
    root = (a.root or repo_root()).resolve()
    if a.do == "learn":
        print(do_learn(a.paths, root, a.store or store_path(a.root), read_ledger(root)))
    elif a.do == "replay":
        print("\n".join(do_replay(a.paths, root, a.k)))
    elif a.do == "reflexes":
        out = do_reflexes(a.paths, root)
        print("\n".join(out) if out else f"no prompt was answered by one read-only command {LAW_AT}+ times")
    else:
        got = load(a.store or store_path(a.root)).ask(terms_of(a.prompt), a.k, root)
        if a.json:
            print(json.dumps([{"target": t, "score": round(s, 4)} for s, t in got])) if got else None
        else:
            for score, target in got:
                print(f"{score:.2f} {target}")
        return 0 if got else 1
    return 0


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
    import time
    bad = []
    tmp = Path(tempfile.mkdtemp()).resolve()
    atexit.register(shutil.rmtree, tmp, True)
    repo = tmp / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    for name in ("billing.py", "auth.py", "aaa_decoy.py", "rare.py"):         # ghost.py is never created: it "no longer exists"
        (repo / name).write_text("x = 1\n", encoding="utf-8")
    clock = [1_700_000_000]

    def episode(prompt, calls, as_blocks=False, meta=False, cwd=None):
        clock[0] += 60
        stamp = datetime.fromtimestamp(clock[0]).astimezone().isoformat()
        content = [{"type": "text", "text": prompt}] if as_blocks else prompt
        out = [{"type": "user", "timestamp": stamp, "cwd": str(cwd or repo), "message": {"content": content}}]
        if meta:
            out.append({"type": "user", "isMeta": True, "message": {"content": "meta line, not a prompt"}})
            out.append({"type": "user", "isCompactSummary": True, "isVisibleInTranscriptOnly": True, "timestamp": stamp, "cwd": str(cwd or repo),
                        "message": {"content": "This session is being continued from a previous conversation. Files: billing.py auth.py decoy.py"}})
        for n, (name, inp) in enumerate(calls):
            out.append({"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}, {"type": "tool_use", "name": name, "input": inp}]}})
            out.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": str(n), "content": "fine"}]}})
        return out

    def write(folder: Path, name: str, events: list, junk=False) -> None:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(json.dumps(e) for e in events) + "\n"
        (folder / name).write_text(text + "this line is not json\n" * junk + '{"type": "assist', encoding="utf-8")

    def edit(name, prompt, i):   # one Grep first, the decoy read, then the real edit
        return episode(prompt, [("Grep", {"pattern": "x", "path": str(repo)}), ("Edit", {"file_path": str(repo / "aaa_decoy.py"), "old_string": "a", "new_string": "b"}),
                                ("Edit", {"file_path": str(repo / name), "old_string": "a", "new_string": "b"})], as_blocks=i % 2, meta=i % 5 == 0)

    inv = ["fix the invoice total", "the invoice total is wrong", "invoice rounding bug", "recalculate invoice tax"]
    log = ["login redirect loop", "login fails after password reset", "login session expires early"]
    main_events, sub_events = [], []
    for i in range(50):                      # interleaved in time, split over two files (one under subagents/)
        (main_events if i % 2 else sub_events).extend(edit("billing.py", inv[i % 4], i))
        (sub_events if i % 2 else main_events).extend(edit("auth.py", log[i % 3], i))
    for i in range(2):
        main_events += episode("zebrafish migration notes", [("Edit", {"file_path": str(repo / "rare.py")})])
    for i in range(4):
        sub_events += episode("ghost cleanup", [("Grep", {"pattern": "x", "path": str(repo)}), ("Edit", {"file_path": str(repo / "ghost.py")})])
    corpus = tmp / "projects" / "folder"
    write(corpus, "a.jsonl", main_events, junk=True)
    write(corpus, "subagents/b.jsonl", sub_events)
    store = tmp / "table.json"
    base = [sys.executable, "-I", "-B", __file__]
    cli = lambda *args, cwd=repo: subprocess.run([*base, *args], cwd=cwd, capture_output=True, encoding="utf-8")  # noqa: E731
    with_store = lambda *args: cli("--store", str(store), "--root", str(repo), *args)  # noqa: E731

    learned = with_store("learn", str(corpus))
    bad += [f"learn failed: {learned.stderr.strip()}"] * (learned.returncode != 0)
    kept_bound = MAX_PROMPT_TABLE                          # a table the prompt-time reader will not take is said to be one
    globals()["MAX_PROMPT_TABLE"] = 10
    try:
        noted = do_learn([str(corpus)], repo, tmp / "noted.json")
    finally:
        globals()["MAX_PROMPT_TABLE"] = kept_bound
    bad += ["learn wrote a table over the prompt-time bound and did not say that no card is shown from it"] * ("no card" not in noted)
    bad += [f"learn said NOTE for a table the prompt-time reader takes: {learned.stdout!r}"] * ("NOTE" in learned.stdout or "NOTE" in do_learn([str(corpus)], repo, tmp / "noted.json"))
    bad += [f"learn did not count 106 episodes (meta lines and tool results are not prompts): {learned.stdout!r}"] * (not learned.stdout.startswith("106 episodes,"))
    got = with_store("ask", "fix the invoice total").stdout.splitlines()
    bad += [f"fix the invoice total did not put billing.py first: {got}"] * (not got or not got[0].endswith(" billing.py"))
    bad += [f"auth.py was offered for an invoice prompt: {got}"] * any(g.endswith(" auth.py") for g in got)
    bad += [f"the decoy aaa_decoy.py (touched by every episode) ranked first: {got}"] * bool(got and got[0].endswith(" aaa_decoy.py"))
    both = with_store("ask", "login redirect loop", "-k", "1").stdout.splitlines()
    bad += [f"login redirect loop did not put auth.py first: {both}"] * (not both or not both[0].endswith(" auth.py"))
    as_json = json.loads(with_store("ask", "fix the invoice total", "--json").stdout or "[]")
    bad += [f"--json did not give billing.py first with a score: {as_json}"] * (not as_json or as_json[0].get("target") != "billing.py" or not as_json[0].get("score"))
    for flags in ((), ("--json",), ("--json", "-k", "9")):                       # nothing clears the floor: exit 1 and NO output, in either form
        quiet = with_store("ask", "quokka xylophone zeppelin", *flags)
        bad += [f"ask {flags} for unseen words did not exit 1 with no output: {quiet.returncode} {quiet.stdout!r}"] * ((quiet.returncode, quiet.stdout) != (1, ""))
    for nowhere in (tmp / "no-such-folder", repo / "billing.py"):               # --root that is no folder: one line, no traceback
        for do in (("learn", str(corpus)), ("ask", "invoice"), ("replay", str(corpus))):
            lost = cli("--root", str(nowhere), *do)
            bad += [f"--root {nowhere.name} {do[0]}: exit {lost.returncode} {lost.stderr[-160:]!r}"] * (
                lost.returncode in (0, 1) or "is not a folder" not in lost.stderr or "Traceback" in lost.stderr or lost.stderr.count("\n") != 1)
    bad += ["git() of a folder that does not exist raised or answered"] * (git("rev-parse", "--show-toplevel", cwd=str(tmp / "no-such-folder")) != "")
    try:                                                    # a checkout whose folder name ends in a space, beside one without it
        for name in ("proj", "proj "):
            (tmp / "beside" / name).mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(tmp / "beside" / name)], capture_output=True, check=True)
        if sorted(os.listdir(tmp / "beside")) != ["proj", "proj "]:
            raise OSError
        bad += [f"a checkout whose name ends in a space keeps its table at {store_path(str(tmp / 'beside' / 'proj '))}"] * (
            store_path(str(tmp / "beside" / "proj ")) != (tmp / "beside" / "proj " / ".git" / STORE).resolve()
            or repo_root(str(tmp / "beside" / "proj ")) != (tmp / "beside" / "proj ").resolve())
    except (OSError, subprocess.CalledProcessError):
        print("synapse: NOT RUN here: a checkout in a folder whose name ends in a space", file=sys.stderr)
    # round 7: what one line can cost. A cwd or a path over MAX_PATH is no place; the cwd and the root are normalised
    # once for an episode, never once per call (counted, not timed); a Bash head is cut like a file's name.
    wide = tmp / "wide"
    many = [{"type": "tool_use", "name": "Read", "input": {"file_path": f"src/f{n}.py"}} for n in range(300)]
    long_cwd = "/" + "a" * MAX_PATH
    write(wide, "w.jsonl", [{"type": "user", "cwd": str(repo), "message": {"content": "count the normalising"}}, {"type": "assistant", "message": {"content": many}},
                            {"type": "user", "cwd": long_cwd, "message": {"content": "a session folder too long to be one"}},
                            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "seen.py"}},
                                                                          {"type": "tool_use", "name": "Read", "input": {"file_path": long_cwd + "/far.py"}},
                                                                          {"type": "tool_use", "name": "Read", "input": {"file_path": str(repo / ("d/" * (MAX_PATH // 2)) / "deep.py")}},
                                                                          {"type": "tool_use", "name": "Bash", "input": {"command": "ls " + "y" * MAX_NAME}},
                                                                          {"type": "tool_use", "name": "Bash", "input": {"command": "ls " + "y" * (MAX_NAME - 3)}}]}},
                            {"type": "user", "cwd": long_cwd[:-1], "message": {"content": "the longest session folder that is one"}},
                            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "x.py"}}]}}])
    counted, kept_norm = [], posixpath.normpath
    posixpath.normpath = lambda x: counted.append(len(x)) or kept_norm(x)
    _base.cache_clear()
    try:
        got_wide = episodes_of([wide / "w.jsonl"], repo.resolve())
    finally:
        posixpath.normpath = kept_norm
    bad += [f"{len(counted)} paths were normalised for 306 calls in 3 episodes: the cwd or the root is worked out again for each call"] * (len(counted) > 306 + 9)
    bad += [f"300 calls in one folder taught {len(got_wide[0]['targets']) if got_wide else None} targets, wanted the first {MAX_TARGETS}"] * (not got_wide or len(got_wide[0]["targets"]) != MAX_TARGETS)
    bad += [f"an episode whose cwd is over MAX_PATH did not read its paths from the repo: {sorted(got_wide[1]['targets']) if len(got_wide) > 1 else None}"] * (
        len(got_wide) < 3 or sorted(got_wide[1]["targets"]) != ["$ ls " + "y" * (MAX_NAME - 3), "seen.py"])
    bad += [f"a cwd of exactly MAX_PATH characters was not kept as the cwd: {got_wide[2]['bases'][0][:20] if len(got_wide) > 2 else None!r}"] * (
        len(got_wide) < 3 or got_wide[2]["bases"][0] != long_cwd[:-1] or bool(got_wide[2]["targets"]))     # x.py lies under that cwd: outside the repo, and its name is over MAX_NAME
    # A session folder with no root is no place (found by a planted bug that nothing caught): its paths are read from
    # the repo, this process's own folder is never asked about it, and no path comes out of relative() looking
    # repo-relative when it lies outside the cwd.
    loose = tmp / "loose"
    for n, odd_cwd in enumerate(("work", "../x", ".", "C:work", "")):
        write(loose, f"l{n}.jsonl", [{"type": "user", "cwd": odd_cwd, "message": {"content": "a session folder with no root"}},
                                     {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "seen.py"}},
                                                                                   {"type": "tool_use", "name": "Read", "input": {"file_path": "../out.py"}}]}}])
        asked, real_isdir = [], os.path.isdir
        os.path.isdir = lambda x: asked.append(x) or real_isdir(x)
        try:
            got_loose = episodes_of([loose / f"l{n}.jsonl"], repo.resolve())
        finally:
            os.path.isdir = real_isdir
        bad += [f"a session folder {odd_cwd!r} was used as a place: bases {got_loose[0]['bases'] if got_loose else None}, targets {sorted(got_loose[0]['targets']) if got_loose else None}, asked the disk about {asked}"] * (
            len(got_loose) != 1 or got_loose[0]["bases"] != (repo.resolve(), repo.resolve()) or sorted(got_loose[0]["targets"]) != sorted(["seen.py", (repo.resolve().parent / "out.py").as_posix()]) or odd_cwd in asked)
    bad += [f"rooted() is wrong: {[x for x in ('/a', 'C:/a', 'c:' + chr(92) + 'a', chr(92) * 2 + 'srv') if not rooted(x)]} {[x for x in ('', 'a', './a', '../a', 'C:a', 'C:') if rooted(x)]}"] * (
        not all(rooted(x) for x in ("/a", "C:/a", "c:\\a", "\\\\srv")) or any(rooted(x) for x in ("", "a", "./a", "../a", "C:a", "C:")))
    for path_, bases_, want_ in (("../b.py", ("work/sub", "work/sub"), "/work/b.py"), ("a.py", ("work", "work"), "/work/a.py"), ("../../etc/x", ("a", "a"), "/etc/x"), ("../x.py", (".", "."), "/x.py")):
        bad += [f"relative({path_!r}, {bases_}) gave {relative(path_, bases_)!r}, wanted {want_!r}: a path outside its folder must not look repo-relative"] * (relative(path_, bases_) != want_)
    # round 8: rules that no case could fail on (found by planted bugs), and two small rules of their own.
    climb = tmp / "climb"
    long_name = str(repo.resolve()) + "/" + "d/../" * 1000 + "x.py"            # normalises to x.py, written in 5,000 characters
    write(climb, "c.jsonl", [{"type": "user", "cwd": str(repo), "message": {"content": "a file name too long to be one"}},
                             {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": long_name}},
                                                                           {"type": "tool_use", "name": "Read", "input": {"file_path": "kept.py"}}]}},
                             {"type": "user", "cwd": str(repo), "message": {"content": [{"type": "text", "text": "words beside a tool result"}, {"type": "tool_result", "tool_use_id": "t1", "content": "x"}]}},
                             {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "after.py"}}]}}])
    got_climb = episodes_of([climb / "c.jsonl"], repo.resolve())
    bad += [f"a file name over MAX_PATH was learned from, or a user line holding a tool result started an episode: {[(e['prompt'], sorted(e['targets'])) for e in got_climb]}"] * (
        len(long_name) <= MAX_PATH or len(got_climb) != 1 or sorted(got_climb[0]["targets"]) != ["after.py", "kept.py"])
    bad += [f"the read-only lists changed: {sorted(READ_ONLY_GIT)} {sorted(READ_ONLY)} (a new head or verb is a decision: put it in this case with the reason it writes nothing)"] * (
        sorted(READ_ONLY_GIT) != ["blame", "branch", "describe", "diff", "log", "remote", "rev-parse", "show", "status"]
        or sorted(READ_ONLY) != ["cat", "df", "du", "echo", "file", "find", "grep", "head", "ls", "ps", "pwd", "rg", "stat", "tail", "uname", "wc", "which", "whoami"])
    bad += [f"read_only_head accepts {c!r}" for c in ("git config user.name x", "git push origin main", "git clean", "git fetch origin", "git tag v1", "git commit -m x", "git reset",
                                                    "git checkout x", "git stash", "git gc", "git worktree list", "tee out.txt", "env sh", "xargs rm", "sh x", "python x.py",
                                                    "rm x", "touch x", "sed -n 1p x", "awk 1 x", "curl x", "sudo ls", "nice ls", "timeout 1 ls") if read_only_head(c)]
    for n, held in enumerate(({"tw": {"a.py": -5}}, {"df": {"fix": -1}}, {"seen": {"a.py": -3}}, {"w": {"fix": {"a.py": -5}}}, {"n": -1})):
        (tmp / f"neg{n}.json").write_text(json.dumps({"version": 1, "law_at": LAW_AT, "n": 5, "df": {"fix": 1}, "w": {"fix": {"a.py": 5}}, "tw": {"a.py": 5}, "seen": {"a.py": 3}, **held}), encoding="utf-8")
        try:
            load(tmp / f"neg{n}.json")
            bad += [f"a store holding the count {held} was read"]
        except SystemExit as stop:
            bad += [f"a store holding the count {held} was refused with {stop}"] * ("not a synapse table" not in str(stop))
    up = Table({"n": 5, "df": {"fix": 1}, "w": {"fix": {"../repo/billing.py": 5, "sub/../billing.py": 5, "a..b.py": 5}}, "tw": {"../repo/billing.py": 5, "sub/../billing.py": 5, "a..b.py": 5},
                "seen": {"../repo/billing.py": 3, "sub/../billing.py": 3, "a..b.py": 3}})
    (repo / "sub").mkdir(exist_ok=True)
    (repo / "a..b.py").write_text("x", encoding="utf-8")
    offered = [t for _, t in up.ask(["fix"], 5, root=repo.resolve())]
    (repo / "a..b.py").unlink()
    bad += [f"a stored name that climbs out with `..` was offered, or a name that only holds two dots was not: {offered}"] * (offered != ["a..b.py"])
    heavy = " ".join(["a" * 198 + "."] * 5000)                                # 1 MB of tokens the old pattern read again from every letter
    began = time.time()
    terms_of(heavy)
    bad += [f"terms_of took {time.time() - began:.2f} s for 1 MB of long tokens (it was 2 s; 0.02 s is measured): the pattern is trying a run again from inside it"] * (time.time() - began > 1)
    bad += [f"the path pattern finds {[m.group() for m in PATHLIKE.finditer(t)]} in {t!r}"
            for t, want in (("src/a.py", ["src/a.py"]), ("a.b.", ["a.b"]), ("x", []), ("-a/b-", ["-a/b-"]), ("a//b.c", ["b.c"]), ("..a.b", ["a.b"])) if [m.group() for m in PATHLIKE.finditer(t)] != want]
    if os.name == "posix":
        kept_mode = tmp / "mode.json"
        save(Table(), kept_mode)
        os.chmod(kept_mode, 0o640)
        save(Table(), kept_mode)
        bad += [f"a table written again lost its mode: {oct(kept_mode.stat().st_mode & 0o777)}"] * (kept_mode.stat().st_mode & 0o777 != 0o640)
    told = tmp / "told"                      # a prompt a person typed that begins like a harness line starts its own episode
    write(told, "t.jsonl", [e for n in range(3) for e in episode("login redirect loop", [("Edit", {"file_path": str(repo / "auth.py")})])
                            + episode("Caveat: fix the invoice total", [("Edit", {"file_path": str(repo / "billing.py")})])
                            + episode("[Request interrupted by user]", [("Edit", {"file_path": str(repo / "rare.py")})])])
    got_told = [(e["prompt"], sorted(e["targets"])) for e in episodes_of([told / "t.jsonl"], repo.resolve())]
    bad += [f"a typed prompt that begins 'Caveat:' was not its own episode, or the harness's interrupted line was one: {got_told[:2]}"] * (
        got_told != [("login redirect loop", ["auth.py"]), ("Caveat: fix the invoice total", ["billing.py", "rare.py"])] * 3)
    unseen = with_store("ask", "quokka xylophone zeppelin")
    bad += [f"a prompt of unseen words did not exit 1 with no output: {unseen.returncode} {unseen.stdout!r}"] * ((unseen.returncode, unseen.stdout) != (1, ""))
    rare = with_store("ask", "zebrafish migration notes")
    bad += [f"rare.py, seen in only 2 episodes, was offered: {rare.stdout!r}"] * ("rare.py" in rare.stdout)
    ghost = with_store("ask", "ghost cleanup")
    bad += [f"ghost.py, seen 4 times but deleted, was offered: {ghost.stdout!r}"] * ("ghost.py" in ghost.stdout)
    bad += ["a missing table did not exit 2"] * (cli("--store", str(tmp / "none.json"), "ask", "invoice").returncode != 2)

    replay = with_store("replay", str(corpus), "-k", "1").stdout
    num = lambda pattern: float((re.search(pattern, replay) or [0, -1])[1])  # noqa: E731
    bad += [f"replay: episodes scored is not 106: {replay!r}"] * (num(r"episodes scored: (\d+)") != 106)
    bad += [f"replay: hit@1 is not above 0.8: {replay!r}"] * (not num(r"hit@1: ([\d.]+)") > 0.8)
    bad += [f"replay: hit@1 not counting the decoy is not above 0.8: {replay!r}"] * (not num(r"hit@1 not counting targets that over half the earlier episodes touched: ([\d.]+)") > 0.8)
    bad += [f"replay: the decoy was not named the one target over half the episodes touch: {replay!r}"] * ("; 1 such targets by the end" not in replay)
    sc = re.search(r"search calls before the first hit target was touched: (\d+) in (\d+) hit episodes", replay)
    bad += [f"replay: one Grep before every hit should count as 1 each: {replay!r}"] * (not sc or int(sc[1]) != int(sc[2]) or int(sc[2]) == 0)

    def habit(folder: Path, times: int) -> Path:   # two habits, interleaved; each needs LAW_AT episodes before it can be offered
        ev = []
        for _ in range(times):
            ev += episode("fix the invoice total", [("Edit", {"file_path": str(repo / "billing.py")})])
            ev += episode("login redirect loop", [("Edit", {"file_path": str(repo / "auth.py")})])
        write(folder, "e.jsonl", ev)
        return folder
    three = with_store("replay", str(habit(tmp / "early", 3)), "-k", "1").stdout
    bad += [f"replay leaked the future: 3 episodes of each habit must give hit@1 0.000 and no offer 1.000: {three!r}"] * ("hit@1: 0.000 (0/6)" not in three or "no offer: 1.000 (6/6)" not in three)
    four = with_store("replay", str(habit(tmp / "four", 4)), "-k", "1").stdout
    bad += [f"replay: only the 4th episode of each habit should be a hit (2 of 8): {four!r}"] * ("hit@1: 0.250 (2/8)" not in four)

    reflex = tmp / "reflex"                  # reflexes: one read-only command, same prompt, 3+ times
    ev = []
    for _ in range(3):
        ev += episode(("where am i", "Where  am I", " WHERE AM I ")[_], [("Bash", {"command": "pwd"})])
        ev += episode("what changed", [("Bash", {"command": "git status"}), ("Read", {"file_path": str(repo / "billing.py")})])
        ev += episode("tidy up", [("Bash", {"command": "rm -f junk.txt"})])
    for _ in range(2):
        ev += episode("show status", [("Bash", {"command": "git status"})])
    for prompt, command in [("clean the scratch dir", "find . -name '*.tmp' -delete"), ("run the finder", "find . -name x -exec rm {} ;"),
                            ("quoted flag", "find . '-delete'"), ("subst", "echo $(rm -f x)"), ("tick", "echo `rm -f x`"),
                            ("background", "ls & rm -f x"), ("make branch", "git branch newbranch"), ("write diff", "git diff --output=x"),
                            ("assign", "FOO=1 git status"), ("redirect", "ls > out.txt"), ("set clock", "date -s now"),
                            ("identify the blob", "file --comp magic"), ("watch the log", "tail --f app.log")]:
        for _ in range(3):
            ev += episode(prompt, [("Bash", {"command": command})])
    for _ in range(3):
        ev += episode("list the py files", [("Bash", {"command": "find . -name x.py -type f"})])
        ev += episode("count the py files", [("Bash", {"command": "cd /x && find . -name '*.py' | wc -l"})])     # a pipe, a quote, a cd: no reflex could run it
    write(reflex, "r.jsonl", ev)
    refl = with_store("reflexes", str(reflex)).stdout
    bad += [f"reflexes did not list 'where am i' -> $ pwd: {refl!r}"] * ("3 x  'where am i' -> $ pwd" not in refl)
    bad += [f"reflexes did not list the read-only find: {refl!r}"] * ("3 x  'list the py files' -> $ find ." not in refl)
    bad += [f"reflexes listed more than the two read-only reflexes (a command that writes, deletes or runs something is no reflex): {refl!r}"] * (len(refl.splitlines()) != 2)
    bad += [f"read_only_head accepts {c!r}" for c in ("find . -delete", "echo $(rm)", "ls & rm x", "git branch x", "git remote add a b", "rg --pre=sh x", "ls\nrm x",
                                                    "date -us 2020-01-01", "date 010112002020", "date", "tree -ofoo", "tree", "tail -f x", "tail -fn 5 x",
                                                    "tail --follow=name x", "rg --hostname-bin=X y", "rg --pre-glob=a --pre b c", "file -C x", "file -bC x", "tail -F x", "tail --retry x",
                                                    "file --compile x", "file --comp x", "file --co x", "tail --f x", "tail --fol x", "rg --pr sh x", "find . -fprint x",
                                                    "find . -exec rm {} +", "find . -okdir rm {} ;", "git log --output=x", "git log --outp=x", "git diff --ext-diff",
                                                    "git show --textconv", "ls --unknown", "sort -o x y", "cat --anything x", "grep --devices=x y", "ls -", "ls --",
                                                    "ls " + "x" * MAX_COMMAND, "git status -uno --output=x",
                                                    # round four: an option hidden from the list by the shell's own rewriting, and every other shell sign
                                                    "git diff {--output=PWNGIT,--no-color}", "find . -type f {-exec,touch,PWNED,{},+}", "rg {--pre,sh} x",
                                                    "cd a && ls -la | wc -l", "ls -la | wc -l", "ls;rm x", "ls ;rm x", "ls && pwd", "ls || pwd", "cat <(touch x)",
                                                    "find . \\-delete", "ls 'a b'", 'ls "a"', "ls *", "ls a?", "ls [ab]", "ls ~", "ls ~root", "ls !x", "ls #x", "ls a\tb",
                                                    "ls a\rb", "ls (a)", "ls a>b", "ls <a", "A=1 ls", "cd x", "\tls", "ls\t-la", "file -z x", "git diff HEAD~1", "ls a\\ b",
                                                    "ls \x00", "ls \u00e9", "", " ", "git", "git status;", "ls `pwd`")
                                                    if read_only_head(c)]
    bad += [f"read_only_head refuses {c!r}" for c in ("pwd", "git status", "git branch", "git branch -a", "find . -name x", "git log --oneline", " ls  -la ", "ls a_b@c%d+e=f:g,h.i/j-k")
                                                     if not read_only_head(c)]
    bad += [f"read_only_head refuses {c!r}" for c in ("tail -n 5 x", "rg foo src", "file x", "grep -rn foo .", "ls -la --color=auto", "head -20 x", "tail -n +3 x",
                                                     "file -b --mime-type x", "rg -n -g py foo", "grep -A3 -rn foo .", "find . -type f -name x.py -maxdepth 2",
                                                     "git log --oneline -5", "git diff --stat HEAD", "git show --stat HEAD", "du -sh .", "wc -l x", "stat -c %s x")
            if not read_only_head(c)]
    bad += [f"read_only_head({c!r}) is {read_only_head(c)!r}, wanted {want!r}" for c, want in (("git log --oneline -5", "git log"), (" ls  -la x", "ls -la"), ("pwd", "pwd"))
            if read_only_head(c) != want]
    bad += [f"bash_head({c!r}) is {bash_head(c)!r}, wanted {want!r}" for c, want in (("A=1 B=2 git status", "git status"), ("cd x && ls -la", "ls -la"),
            ("ls", "ls"), ("A=1", ""), ("printf \x1b[31m", ""), ("", ""), ("a=1 " * (MAX_COMMAND // 4) + "ls", ""), ("a=1 " * 900 + "ls -la", "ls -la"))
            if bash_head(c) != want]

    slow = tmp / "slow"                      # long input of every kind an attacker timed: the whole learn stays quick
    write(slow, "s.jsonl", episode("x", [("Bash", {"command": "a=1 " * 250_000 + "ls"})]) + episode("word " * 200_000, [("Read", {"file_path": str(repo / "auth.py")})])
          + episode("a/" * 300_000 + " " + "." * 500_000, [("Bash", {"command": ";" * 500_000}), ("Bash", {"command": "ls " + "| wc " * 100_000})]))
    began = datetime.now().timestamp()
    got = cli("--store", str(tmp / "slow.json"), "--root", str(repo), "learn", str(slow))
    bad += [f"learn took {datetime.now().timestamp() - began:.1f} s on 4 MB of long commands and prompts (a loop grows faster than its input): {got.stdout[:60]!r}"] * (
        datetime.now().timestamp() - began > 20 or not got.stdout.startswith("3 episodes,"))

    # promises of the spec that no case could fail before (each was a planted bug that passed)
    row = lambda name, inp: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}  # noqa: E731
    f = str(repo / "billing.py")
    for name, inp, want in (("Edit", {"file_path": f}, {"billing.py": 3}), ("Write", {"file_path": f}, {"billing.py": 3}),
                            ("MultiEdit", {"file_path": f}, {"billing.py": 3}), ("NotebookEdit", {"notebook_path": f}, {"billing.py": 3}),
                            ("Read", {"file_path": f}, {"billing.py": 1}), ("Grep", {"path": f, "pattern": "x"}, {"billing.py": 1}),
                            ("Glob", {"path": f, "pattern": "*"}, {"billing.py": 1}), ("Grep", {"path": str(repo), "pattern": "x"}, {}),
                            ("Bash", {"command": "cd x && git status"}, {"$ git status": 1})):
        got = calls_of(row(name, inp), (repo, repo))
        bad += [f"calls_of: {name} gave {got[0][1] if got else got}, the spec says {want}"] * (not got or got[0][1] != want)
    weigh = tmp / "weigh"
    write(weigh, "w.jsonl", episode("read then edit", [("Read", {"file_path": f}), ("Edit", {"file_path": f}), ("Read", {"file_path": f})])
          + episode("<local-command-stdout>not a prompt</local-command-stdout>", [("Read", {"file_path": f})]) + episode("no tools at all", []))
    eps = episodes_of(transcripts_in([weigh]), repo)
    bad += [f"episodes: {[(e['prompt'][:14], e['targets']) for e in eps]}; wanted 2 episodes, the first with billing.py at 3 (the highest weight, not the sum)"] * (
        len(eps) != 2 or eps[0]["targets"] != {"billing.py": 3} or eps[1]["targets"] != {})
    t = Table()
    for e in eps:
        t.learn(e)
    bad += [f"the table counted {t.n} episodes, wanted 2 (one without a target counts too)"] * (t.n != 2)
    t = Table()                              # idf: a word every episode holds says nothing; the rare word decides
    for i in range(12):
        t.learn({"terms": ["common"], "targets": {"always.py": 3}})
    for i in range(3):
        t.learn({"terms": ["common", "rare"], "targets": {"seldom.py": 1}})
    got = [x for _, x in t.ask(["common", "rare"], 3)]
    bad += [f"a word in every episode outranked a rare one (idf is not applied): {got}"] * (got != ["seldom.py"])
    t = Table()                              # the floor: a link that is real but weak is not offered
    for i in range(30):
        t.learn({"terms": ["shared"], "targets": {}})
    for i in range(3):
        t.learn({"terms": ["shared"], "targets": {"weak.py": 1}})
    bad += [f"a score under the floor was offered: {t.ask(['shared'], 3)}"] * bool(t.ask(["shared"], 3))
    bad += ["the floor case has no weak link to refuse (the case cannot fail)"] * (not t.ask(["shared"], 3, None, 0.0))
    t = Table()                              # equal scores: by name, so the answer does not depend on dict order
    for i in range(3):
        t.learn({"terms": ["tie"], "targets": {"b.py": 1, "a.py": 1, "c.py": 1, "d.py": 1, "e.py": 1}})
        t.learn({"terms": ["other"], "targets": {}})
    bad += [f"equal scores are not ordered by name: {[x for _, x in t.ask(['tie'], 5)]}"] * ([x for _, x in t.ask(["tie"], 5)] != ["a.py", "b.py", "c.py", "d.py", "e.py"])
    for name in ("a.py", "b.py", "c.py", "d.py", "e.py"):
        (repo / name).write_text("x = 1\n", encoding="utf-8")
    (repo / "pkg").mkdir()
    for i in range(3):                       # a folder, and a command name that carries a terminal escape (a damaged store)
        t.learn({"terms": ["tie"], "targets": {"pkg": 9, "$ bad\x1b[31m": 9}})
    save(t, tmp / "tie.json")
    got = cli("--store", str(tmp / "tie.json"), "--root", str(repo), "ask", "tie").stdout.splitlines()
    bad += [f"ask without -k printed {len(got)} lines, the spec says 3: {got}"] * (len(got) != 3)
    got = cli("--store", str(tmp / "tie.json"), "--root", str(repo), "ask", "tie", "-k", "9").stdout
    bad += [f"ask offered a folder or a name with a control character: {got!r}"] * ("pkg" in got or "bad" in got or got.count("\n") != 5)
    got = cli("--root", str(repo), "replay", str(weigh)).stdout
    bad += [f"replay without -k, 2 episodes (1 with a target): {got!r}"] * (
        "episodes scored: 1 (of 2 with a prompt; 1 touched no file or command)" not in got or "hit@3: 0.000 (0/1)" not in got)
    victim_dir = tmp / "store-is-a-folder"
    (victim_dir / "table.json").mkdir(parents=True)
    got = cli("--store", str(victim_dir / "table.json"), "--root", str(repo), "learn", str(weigh))
    bad += [f"a store that cannot be written left a temporary file or a traceback: {sorted(x.name for x in victim_dir.iterdir())} {got.stderr[-80:]!r}"] * (
        got.returncode == 0 or "Traceback" in got.stderr or len(list(victim_dir.iterdir())) != 1)

    away = tmp / "away"                      # targets: repo-relative only under the session's cwd, else kept absolute (spec)
    (repo / "sub").mkdir(exist_ok=True)
    (repo / "sub" / "inner.py").write_text("x = 1\n", encoding="utf-8")
    ev = []
    for _ in range(3):
        ev += episode("outside the cwd please", [("Edit", {"file_path": str(repo / "auth.py")}), ("Edit", {"file_path": str(repo / "sub" / "inner.py")})], cwd=repo / "sub")
    for _ in range(3):                       # other prompts, so that the words above are not in every episode (idf 0)
        ev += episode("something else entirely", [("Edit", {"file_path": str(repo / "billing.py")})], cwd=repo / "sub")
    write(away, "w.jsonl", ev)
    far = tmp / "away.json"
    cli("--store", str(far), "--root", str(repo), "learn", str(away))
    asked = cli("--store", str(far), "--root", str(repo), "ask", "outside the cwd please", "-k", "5").stdout.split("\n")
    asked = [part for line in asked for part in line.split(None, 1)[1:] or line.split()]     # "score path": a path may hold a space (a TMPDIR does)
    bad += [f"a file outside the cwd must stay absolute and one under it must be repo-relative: {asked}"] * ((repo / "auth.py").as_posix() not in asked or "sub/inner.py" not in asked or "auth.py" in asked)   # a target is written with /

    gone = tmp / "gone"                      # replay offers a file only if it still exists (ghost.py was never created)
    write(gone, "g.jsonl", [e for _ in range(5) for e in episode("ghost cleanup", [("Edit", {"file_path": str(repo / "ghost.py")})])
                            + episode("something else entirely", [("Edit", {"file_path": str(repo / "billing.py")})])])
    shown = with_store("replay", str(gone), "-k", "1").stdout
    bad += [f"replay offered or counted a deleted file: {shown!r}"] * ("hit@1: 0.200 (2/10)" not in shown or "no offer: 0.800 (8/10)" not in shown)

    for label, body in (("text", "this is not json"), ("a list", "[1, 2]"), ("wrong types", '{"n": "x", "df": 3}'),
                        ("a negative weight", '{"n": 9, "df": {"invoice": 1}, "w": {"invoice": {"billing.py": 9}}, "tw": {"billing.py": -5}, "seen": {"billing.py": 9}}'),
                        ("weight -1", '{"n": 9, "df": {"invoice": 1}, "w": {"invoice": {"billing.py": 9}}, "tw": {"billing.py": -1}, "seen": {"billing.py": 9}}'),
                        ("NaN", '{"n": 9, "df": {"invoice": NaN}, "w": {}, "tw": {}, "seen": {}}'), ("n below zero", '{"n": -3}'),
                        ("a number of 400 digits", '{"n": 1' + "0" * 400 + '}'), ("a weight of 1e308", '{"n": 9, "df": {}, "w": {"invoice": {"billing.py": 1e308}}, "tw": {}, "seen": {"billing.py": 9}}'),
                        ("100,000 open brackets", "[" * 100_000)):
        broken = tmp / "broken.json"
        broken.write_text(body, encoding="utf-8")
        run = cli("--store", str(broken), "--root", str(repo), "ask", "invoice")
        bad += [f"a broken table ({label}) must exit 2 with a one-line message and no traceback: {run.returncode} {run.stderr!r}"] * (
            run.returncode != 2 or "Traceback" in run.stderr or not run.stderr.startswith("synapse: ") or run.stdout != "")

    bad += [f"terms: {terms_of('Fix the invoice total in src/app/billing.py now')}"] * (terms_of("Fix the invoice total in src/app/billing.py now")
           != ["src/app/billing.py", "billing.py", "fix", "invoice", "total", "src", "app", "billing"])
    began = time.process_time()
    blob = terms_of("a" * 100_000) + terms_of("a/" * 50_000) + terms_of("x" * 300 + ".py")
    bad += [f"terms: a 100,000-character unbroken run took {time.process_time() - began:.1f} s or gave terms: {blob[:3]}"] * (time.process_time() - began > 2 or bool(blob))
    odd = tmp / "odd"                        # a Bash call whose command is null or a number is not a command
    write(odd, "o.jsonl", [e for _ in range(4) for e in episode("weird types here", [("Bash", {"command": None}), ("Bash", {"command": 7}), ("Edit", {"file_path": str(repo / "billing.py")})])
                           + episode("something else entirely", [("Edit", {"file_path": str(repo / "auth.py")})])])
    cli("--store", str(tmp / "odd.json"), "--root", str(repo), "learn", str(odd))
    weird = cli("--store", str(tmp / "odd.json"), "--root", str(repo), "ask", "weird types here", "-k", "5").stdout
    bad += [f"a non-string Bash command became a target: {weird!r}"] * ("$" in weird or "billing.py" not in weird)
    raw = tmp / "rawsep"                     # Claude Code writes U+2028 and U+0085 raw inside a prompt: the line must stay one line
    (raw / "p").mkdir(parents=True)
    rows = [e for _ in range(4) for e in episode("fix invoice\u2028total\u0085now", [("Edit", {"file_path": str(repo / "billing.py")})])
            + episode("something else entirely", [("Edit", {"file_path": str(repo / "auth.py")})])]
    rows.insert(2, {"type": "user", "message": {"content": [{"type": "tool_result", "content": "fine"}, {"type": "text", "text": "a tool result that also carries text is no prompt"}]}})
    (raw / "p" / "r.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in rows) + "\n" + "[" * 200_000 + "\n", encoding="utf-8")
    if hasattr(os, "mkfifo"):
        os.mkfifo(raw / "p" / "pipe.jsonl")                                # a pipe named like a transcript must not hang learn
    got = cli("--store", str(tmp / "raw.json"), "--root", str(repo), "learn", str(raw))
    bad += [f"learn lost prompts holding U+2028/U+0085, counted a tool result as a prompt, or died on a deep line: {got.stdout!r} {got.stderr[-200:]!r}"] * (not got.stdout.startswith("8 episodes,"))
    bad += ["a prompt with U+2028 in it was not learned"] * ("billing.py" not in cli("--store", str(tmp / "raw.json"), "--root", str(repo), "ask", "invoice total").stdout)
    global MAX_LINE
    kept, MAX_LINE = MAX_LINE, 2000                                          # a line over the cap is skipped whole, the next one is read
    (raw / "long.jsonl").write_text(json.dumps({"type": "user", "message": {"content": "x" * 5000}}) + "\n" + json.dumps({"type": "user", "message": {"content": "short prompt"}}) + "\n", encoding="utf-8")
    with open(raw / "long.jsonl", "a", encoding="utf-8") as fh:                # a row hidden far inside an over-long line is not a row
        fh.write("y" * 2001 + json.dumps({"type": "user", "message": {"content": "smuggled"}}) + "\n")
    seen = [e["prompt"] for e in episodes_of([raw / "long.jsonl"], repo)]
    MAX_LINE = kept
    bad += [f"a line over the cap was not skipped whole: {[x[:20] for x in seen]}"] * (seen != ["short prompt"])
    longname = tmp / "longname.json"                                         # a learned name the system cannot even look up
    longname.write_text(json.dumps({"version": 1, "law_at": LAW_AT, "n": 9, "df": {"invoice": 1}, "w": {"invoice": {"x" * 300 + ".py": 9, "billing.py": 9}}, "tw": {"x" * 300 + ".py": 9, "billing.py": 9},
                                    "seen": {"x" * 300 + ".py": 9, "billing.py": 9}}), encoding="utf-8")
    got = cli("--store", str(longname), "--root", str(repo), "ask", "invoice", "-k", "5")
    bad += [f"a 300-character file name in the table broke ask: {got.returncode} {got.stderr[-120:]!r}"] * (got.returncode != 0 or "billing.py" not in got.stdout or "Traceback" in got.stderr)
    for k in ("0", "-1", "x"):
        got = cli("--store", str(longname), "--root", str(repo), "ask", "invoice", "-k", k)
        bad += [f"-k {k} was accepted: {got.returncode} {got.stdout!r}"] * (got.returncode != 2 or "Traceback" in got.stderr)
    victim = tmp / "victim.txt"
    victim.write_text("mine", encoding="utf-8")
    try:
        os.symlink(victim, tmp / "linked.tmp")
    except (OSError, AttributeError):
        print("synapse selftest: NOT RUN here: a planted link beside the store (this account cannot make links: Windows without Developer Mode)")
    cli("--store", str(tmp / "linked.json"), "--root", str(repo), "learn", str(tmp / "four"))
    bad += ["learn wrote through a planted link beside the store"] * (victim.read_text(encoding="utf-8") != "mine")
    lead = tmp / "lead"                      # the "common" set must come from earlier episodes only: late.py is in every LATER episode
    ev = []
    for _ in range(4):
        ev += episode("early habit words", [("Edit", {"file_path": str(repo / "billing.py")})])
        ev += episode("other early words", [("Edit", {"file_path": str(repo / "auth.py")})])
    for _ in range(30):
        ev += episode("late habit words", [("Edit", {"file_path": str(repo / "rare.py")})])
    write(lead, "l.jsonl", ev)
    led = with_store("replay", str(lead), "-k", "1").stdout
    first_hits = re.search(r"touched: ([\d.]+) \((\d+)/38; (\d+) such", led)       # with the future known, only billing.py and auth.py (2) would count
    bad += [f"replay: the common-target count used the future (rare.py's first hits came before it was common, so more than 2 must count): {led!r}"] * (not first_hits or int(first_hits[2]) <= 2)
    many = " ".join("".join(chr(97 + j) for j in (i // 676, i // 26 % 26, i % 26)) for i in range(200))
    bad += [f"terms: {len(terms_of(many))} terms from 200 words, not 40"] * (len(terms_of(many)) != MAX_TERMS)
    bad += ["bash_head"] * (bash_head("cd /a && FOO=1 git status -s") != "git status")
    bad += ["is_search: ls, find, rg, grep, Grep, Glob are searches, git status and Read are not"] * (
        not all(is_search(n, i) for n, i in [("Grep", {}), ("Glob", {}), ("Bash", {"command": "ls -la"}), ("Bash", {"command": "cd x && rg foo"}),
                                             ("Bash", {"command": "find . -name a"}), ("Bash", {"command": "grep -r x ."})])
        or any(is_search(n, i) for n, i in [("Read", {}), ("Bash", {"command": "git status"}), ("Edit", {})]))

    work = tmp / "git_store"                 # the default store: git COMMON folder, so a worktree shares it, and untracked
    subprocess.run(["git", "init", "-q", str(work)], check=True, capture_output=True)
    stray = cli("learn", str(tmp / "four"), cwd=work)
    bad += [f"learn in a git repo failed: {stray.stderr.strip()}"] * (stray.returncode != 0)
    bad += ["the table was not written to .git/synapse.json"] * (not (work / ".git" / STORE).is_file())
    (repo / ".git" / STORE).unlink(missing_ok=True)
    mine = (work / ".git" / STORE).read_bytes()          # --root names the repo whose table it is: never the cwd's (an attacker's
    other = cli("--root", str(repo), "learn", str(tmp / "four"), cwd=work)     # learn --root B, run inside A, wrote over A's table)
    bad += [f"learn --root another repo: exit {other.returncode}, its table there: {(repo / '.git' / STORE).is_file()}, the cwd's changed: "
            f"{(work / '.git' / STORE).read_bytes() != mine}"] * (other.returncode != 0 or not (repo / ".git" / STORE).is_file()
                                                                 or (work / ".git" / STORE).read_bytes() != mine)
    (repo / ".git" / STORE).unlink(missing_ok=True)
    bad += ["the table shows up as an untracked file"] * (STORE in subprocess.run(["git", "status", "--short"], cwd=work, capture_output=True, encoding="utf-8").stdout)

    # ---- each limit at exactly-at and one-over, and each rule a planted bug (mutate.py) got past before
    words41 = ["".join(chr(97 + j) for j in (i // 676, i // 26 % 26, i % 26)) for i in range(41)]
    bad += [f"terms: 40 distinct words did not all stay: {terms_of(' '.join(words41[:40]))[-3:]}"] * (terms_of(" ".join(words41[:40])) != words41[:40])
    bad += [f"terms: of 41 distinct words the 41st was not the one dropped: {terms_of(' '.join(words41))[-3:]}"] * (terms_of(" ".join(words41)) != words41[:40])
    bad += [f"terms: a repeated word was kept twice: {terms_of('invoice Invoice invoice total')}"] * (terms_of("invoice Invoice invoice total") != ["invoice", "total"])
    at_token, over_token = "a" * 197 + ".py", "a" * 198 + ".py"                  # 200 and 201 characters
    bad += ["terms: a 200-character path token was not kept, or a 201-character one was"] * (terms_of(at_token) != [at_token] or terms_of(over_token) != [])
    bad += ["terms: a 40-letter word was not kept, or a 41-letter one was"] * (terms_of("b" * 40) != ["b" * 40] or terms_of("b" * 41) != [])
    for prompt, want in (("see src/app now", ["src/app", "app", "src"]), ("open notes.txt", ["notes.txt", "open", "notes", "txt"])):
        bad += [f"terms({prompt!r}) is {terms_of(prompt)}, wanted {want} (a path-like token, and a path's file name)"] * (terms_of(prompt) != want)
    bad += [f"read_only_head('rm x') is {read_only_head('rm x')!r}, wanted ''"] * (read_only_head("rm x") != "")
    bad += ["read_only_head: a 4,000-character command was refused, or a 4,001-character one accepted"] * (
        read_only_head("ls " + "x" * 3997) != "ls " + "x" * 3997 or read_only_head("ls " + "x" * 3998) != "")
    bad += [f"read_only_head refuses {c!r}" for c in (
        "ls --all x", "ls --almost-all", "ls --human-readable -l", "ls --recursive", "ls --reverse", "ls --directory x", "ls --color",
        "cat x.py", "pwd -P", "wc -l x", "which python3", "whoami", "head -n 5 x", "df -h", "du -d 1 .", "du --max-depth=1", "uname -a",
        "stat --format=%s x", "stat --printf=%s x", "file --brief x", "file --mime x", "file --mime-encoding x", "echo hello", "ps aux",
        "find . -iname x", "find . -ipath x", "find . -path x", "find . -mindepth 1", "find . -mmin 5", "find . -mtime 1", "find . -newer x",
        "find . -size 1k", "find . -empty", "find . -not -name x", "find . -name a -o -name b", "find . -name a -a -type f", "find . -print",
        "find . -print0", "find . -name x -prune", "grep -e x .", "grep --include=a x .", "grep --exclude=a x .", "grep --exclude-dir=a x .",
        "rg --files", "rg --hidden x", "rg --no-ignore x", "rg --max-count=1 x", "rg -t py x", "rg --type=py x", "rg --glob=a x",
        "git blame x.py", "git describe --tags", "git rev-parse --show-toplevel", "git remote -v", "git remote --verbose", "git branch --all",
        "git branch --list", "git branch --remotes", "git branch --show-current", "git branch -r", "git branch -v", "git branch -vv",
        "git log --format=%H", "git log --pretty=oneline", "git log --pretty=format:%h,%an,%s", "git log --format=%ad:%s%n%b", "git show --format=%cI",
        "git log --pretty=tformat:%H", "git log --format=100%%:%h", "git log --pretty=format:", "git log --pretty=fuller", "git log --format=%aN/%cE/%D")
        if not read_only_head(c)]
    bad += [f"read_only_head accepts {c!r}: a format placeholder or name that is on no list" for c in (
        "git log --format=%GG", "git log --pretty=format:%G?", "git show --format=%GS", "git log --format=%h%GK", "git log --pretty=%GG",
        "git log --format=mine", "git log --pretty=", "git log --format=%", "git log --format=%h%", "git log --pretty=format:%N",
        "git log --format=%gd", "git log --pretty=tformat:%Cred%h", "git log --format=%a", "git log --format=%aX", "git log --pretty=ONELINE",
        "git log --format=%x41", "git log --pretty=format:%h%G", "git log --format=%ae%GF", "git log --format") if read_only_head(c)]
    user = lambda content: {"type": "user", "message": {"content": content}}  # noqa: E731
    for content, want in (([{"type": "image", "text": "hidden"}, {"type": "text", "text": "real words"}], "real words"),
                          (["a bare string block", {"type": "text", "text": "ok then"}], "ok then"), ("fix it", "fix it"),
                          ("", None), ("   ", None), ([{"type": "text", "text": "  "}], None), ("<local-command-stdout>x", None),
                          ("[Request interrupted by user]", None), ("<system-reminder>x</system-reminder>", None), ("<system-reminder>never closed", None),
                          # round 7: only the line Claude Code writes, whole, is no prompt; a person's words that begin the same way are
                          ("[Request interrupted by user for tool use]", None), (" [Request interrupted by user]\n", None), (CAVEAT + " DO NOT respond to these messages.", None),
                          ("Caveat: fix the invoice total", "Caveat: fix the invoice total"), ("  Caveat: leading space", "Caveat: leading space"),
                          ("[Request interrupted by the build] fix it", "[Request interrupted by the build] fix it"),
                          ("<local-command-stdout>x</local-command-stdout>", None), ("<local-command-stdout>a</local-command-stdout>\n<local-command-stderr>b</local-command-stderr> ", None),
                          ("  <local-command-stdout>x</local-command-stdout> fix invoice", "fix invoice"), ("<local-command-stdout>x</local-command-stderr>", None),
                          ("<local-command is what I typed", "<local-command is what I typed"),
                          # round 15: the other blocks Claude Code writes at a line's start. A slash command with nothing after it is no
                          # prompt; with words after it, those words are; a `!` command and what it printed are not; a hook's words are cut
                          ("<command-name>/clear</command-name>\n            <command-message>clear</command-message>\n            <command-args></command-args>", None),
                          ("<command-message>fix is running</command-message>\n<command-name>/fix</command-name>\n<command-args>the invoice total in billing.py</command-args>",
                           "the invoice total in billing.py"),
                          ("<command-name>/fix</command-name><command-args>the invoice total</command-args>\nand the tax too", "the invoice total\nand the tax too"),
                          ("<command-name>/fix</command-name><command-args>never closed", None), ("<command-name>/fix never closed", None),
                          ("<bash-input>ls billing.py</bash-input>", None), ("<bash-stdout>billing.py</bash-stdout><bash-stderr></bash-stderr>", None),
                          ("<skill-format>true</skill-format>", None),
                          ("<command-message>review</command-message>\n<command-name>review</command-name>\n<command-args>the model's words on billing.py</command-args>\n<skill-format>true</skill-format>", None),
                          ("<skill-format>true</skill-format><command-args>the model's words</command-args> and a person's after", " and a person's after"[1:]),
                          ("fix the invoice\n<user-prompt-submit-hook>route.focus: these files: tax.py</user-prompt-submit-hook>", "fix the invoice\n"),
                          ("<user-prompt-submit-hook>tax.py</user-prompt-submit-hook>fix the invoice", "fix the invoice"),
                          ("fix <user-prompt-submit-hook>tax.py</user-prompt-submit-hook>the <user-prompt-submit-hook>x</user-prompt-submit-hook>invoice", "fix \nthe \ninvoice"),
                          ("fix the invoice <user-prompt-submit-hook>never closed tax.py", None), ("<user-prompt-submit-hook>only</user-prompt-submit-hook>", None),
                          ("<div> is never closed in index.html", "<div> is never closed in index.html"), ("<command-line> flags are wrong", "<command-line> flags are wrong"),
                          (SUMMARY + " that ran out of context. The summary below covers billing.py", None),
                          ("the note said: " + SUMMARY, "the note said: " + SUMMARY),
                          ("<task-notification>\n<task-id>b1</task-id> fix the billing bug</task-notification>", None),
                          ("[SYSTEM NOTIFICATION - NOT USER INPUT]\nfix the billing bug", None), (" \n[Subagent hand-back] fix it", None),
                          ("<system-reminder>be kind</system-reminder>fix the billing bug", "fix the billing bug"),
                          ("fix <wake reason=\"ci\">red</wake>it", "fix it"), ("<wakeup> call at nine", "<wakeup> call at nine"),
                          ([{"type": "text", "text": "<agent-message from=\"a1\">done</agent-message>"}], None),
                          ("<task-notification>saw </task-notification> in the log</task-notification>", None),
                          ("<task-notification>never closed: zebrafish", None), ("<TASK-NOTIFICATION>zebrafish</TASK-NOTIFICATION>", None),
                          ("fix the parser </wake>", None), ("wake me at nine", "wake me at nine")):
        bad += [f"prompt_of({content!r}) is {prompt_of(user(content))!r}, wanted {want!r}"] * (prompt_of(user(content)) != want)
    for event, want in (({"timestamp": "2024-01-01T00:00:00Z"}, 1704067200.0), ({"timestamp": "2024-01-01T01:00:00+01:00"}, 1704067200.0),
                        ({}, 7.0), ({"timestamp": "not a time"}, 7.0)):
        bad += [f"when_of({event}) is {when_of(event, 7.0)!r}, wanted {want}"] * (when_of(event, 7.0) != want)
    carrier = user([{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}])     # a user line is not an assistant line
    bad += ["a user line's tool_use blocks were read as calls"] * (calls_of(carrier, (repo, repo)) != [] or commands_of(carrier) != [])
    bad += ["commands_of lost an assistant line's command"] * (commands_of(row("Bash", {"command": "ls -la"})) != ["ls -la"])

    junk = tmp / "junk"                      # cwd missing / empty / not text -> the repo; junk lines after a call; out-of-order times
    junk.mkdir()
    lines = []
    for cwd, stamp in ((None, "2024-01-03T00:00:00Z"), ("", "2024-01-02T00:00:00+00:00"), (5, None)):
        u = {"type": "user", "message": {"content": f"cwd case {cwd!r}"}, **({"timestamp": stamp} if stamp else {}), **({} if cwd is None else {"cwd": cwd})}
        lines += [json.dumps(u), json.dumps(row("Edit", {"file_path": str(repo / "billing.py")})), "not json at all", "[1, 2]", "7", '"text"']
    (junk / "j.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        eps = episodes_of([tmp / "no-such.jsonl", junk / "j.jsonl", tmp / "no-such-either.jsonl"], repo)
        got = [(e["prompt"], e["targets"], len(e["calls"])) for e in eps]
    except Exception as err:                 # noqa: BLE001
        got = repr(err)
    bad += [f"episodes_of: missing files, cwd, junk lines or time order went wrong: {got}"] * (got != [
        ("cwd case ''", {"billing.py": 3}, 1), ("cwd case None", {"billing.py": 3}, 1), ("cwd case 5", {"billing.py": 3}, 1)])

    for depth, read in ((kit.MAX_NEST - 1, True), (kit.MAX_NEST, False)):      # a row too deep to read is no row, on every Python
        (junk / "deep.jsonl").write_bytes(('{"type": "user", "message": {"content": "deep row"}, "x": ' + "[" * depth + "]" * depth + "}\n").encode("utf-8"))
        got = [e["prompt"] for e in episodes_of([junk / "deep.jsonl"], repo)]
        bad += [f"a row with a field nested {depth:,} deep: {got}, wanted it {'read' if read else 'skipped'}"] * ((got == ["deep row"]) != read)
    (junk / "deep.jsonl").unlink()

    ml = 8 * 1024 * 1024                     # MAX_LINE, written out: a line of exactly that many bytes is read, one more is not
    pre, post = '{"type": "user", "message": {"content": "', '"}}'
    sized = lambda text, size: pre + text + " " * (size - len(pre) - len(text) - len(post)) + post  # noqa: E731
    (junk / "big.jsonl").write_bytes((sized("exact fit", ml) + "\n" + sized("one over", ml + 1) + "\n" + pre + "after over" + post + "\n"
                                      + sized("last exact", ml)).encode("utf-8"))      # bytes: as text, Windows adds one to every line
    got = [e["prompt"].strip() for e in episodes_of([junk / "big.jsonl"], repo)]
    bad += [f"8 MB lines: wanted the exact-size ones kept and the one-over dropped: {got}"] * (got != ["exact fit", "after over", "last exact"])
    (junk / "big.jsonl").unlink()

    reflex2 = tmp / "reflex2"                # junk after a call must not count it twice; reflexes cuts the prompt at 80 characters
    lines, long = [], ("where am i " * 10).strip()
    for _ in range(3):
        ev = episode("where is this", [("Bash", {"command": "pwd"})])
        lines += [json.dumps(ev[0]), json.dumps(ev[1]), "not json at all", "[1]", json.dumps(ev[2])]
        lines += [json.dumps(e) for e in episode(long, [("Bash", {"command": "pwd"})])]
    reflex2.mkdir()
    (reflex2 / "r.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    refl = with_store("reflexes", str(reflex2)).stdout
    bad += [f"reflexes: junk lines after a call, or the 80-character cut: {refl!r}"] * (
        sorted(refl.splitlines()) != sorted(["3 x  'where is this' -> $ pwd", f"3 x  {long[:80]!r} -> $ pwd"]))

    t = Table()                              # a target touched under a, then b, then c becomes a habit under all three
    for term in ("alpha", "beta", "gamma"):
        t.learn({"terms": [term], "targets": {"t.py": 1}})
    t.learn({"terms": ["other"], "targets": {}})
    bad += [f"a habit made over three episodes is not offered for its first term: {t.ask(['alpha'], 3)}"] * ([x for _, x in t.ask(["alpha"], 3)] != ["t.py"])
    t = Table({"n": 3, "df": {"alpha": 1, "beta": 1, "other": 1}, "w": {"alpha": {"t.py": 1}, "beta": {"t.py": 1}}, "tw": {"t.py": 2}, "seen": {"t.py": 2}})
    t.learn({"terms": ["gamma"], "targets": {"t.py": 1}})
    bad += [f"a habit begun in a loaded table is not offered for its first term: {t.ask(['alpha'], 3)}"] * ([x for _, x in t.ask(["alpha"], 3)] != ["t.py"])
    t = Table()                              # the score, exactly: idf * w / sqrt(1 + total weight)
    for i in range(3):
        t.learn({"terms": ["alpha", "beta"], "targets": {"x.py": 3}})
    for i in range(2):
        t.learn({"terms": ["beta"], "targets": {"y.py": 1}})
    want = math.log((5 + 1) / (3 + 1)) * 9 / math.sqrt(1 + 9)
    got = t.ask(["alpha"], 1)
    bad += [f"score is {got}, wanted {want} for x.py"] * (len(got) != 1 or got[0][1] != "x.py" or abs(got[0][0] - want) > 1e-9)
    data = json.loads(store.read_text(encoding="utf-8"))
    try:
        want = sum(math.log((data["n"] + 1) / (data["df"][w] + 1)) * data["w"][w]["billing.py"] for w in ("fix", "invoice", "total")) / math.sqrt(1 + data["tw"]["billing.py"])
    except KeyError as err:                  # the store names its targets some other way: say what it holds, and go on
        want = 0.0
        bad.append(f"the store has no {err} where billing.py was edited; its targets: {sorted(data.get('tw', {}))[:6]}")
    # a transcript names files the way ITS system does: every case below is text, so it is the same test on every system
    win, r = r"C:\Users\Max\repo", relative
    for path, bases, want_rel in (
            (win + r"\src\billing.py", (win, win), "src/billing.py"), (r"c:\users\max\REPO\a.py", (win, win), "a.py"),
            ("C:/Users/Max/repo/a.py", (win, win), "a.py"), (win + r"\src\..\a.py", (win, win), "a.py"), (win, (win, win), "."),
            (win + "\\", (win, win), "."), (r"C:\Windows\system.ini", (win, win), "C:/Windows/system.ini"),
            (win + r"2\a.py", (win, win), "C:/Users/Max/repo2/a.py"), (r"D:\Users\Max\repo\a.py", (win, win), "D:/Users/Max/repo/a.py"),
            (r"src\a.py", (win, win), "src/a.py"), (win + r"\a.py", (win + r"\sub", win), "C:/Users/Max/repo/a.py"),
            (win + r"\sub\a.py", (win + r"\sub", win), "sub/a.py"), (win + r"\A.py", ("C:/Users/Max/repo", "c:/users/max/repo"), "A.py"),
            (r"\\server\share\repo\a.py", (r"\\server\share\repo",) * 2, "a.py"), (r"\\server\share\other\a.py", (r"\\server\share\repo",) * 2, "//server/share/other/a.py"),
            (win + r"\a.py", ("/home/max/repo",) * 2, "C:/Users/Max/repo/a.py"),
            ("/r/a.py", ("/r", "/r"), "a.py"), ("/R/a.py", ("/r", "/r"), "/R/a.py"), ("/r/a\\b.py", ("/r", "/r"), "a\\b.py"), ("/r", ("/r", "/r"), "."),
            ("/r/x/../a.py", ("/r", "/r"), "a.py"), ("/r2/a.py", ("/r", "/r"), "/r2/a.py"), ("a.py", ("/r", "/r"), "a.py"), ("/a.py", ("/", "/"), "a.py"),
            # round six: a relative path is read from the cwd; //x is /x on POSIX; \\?\ is the same place; a POSIX name keeps its backslash
            ("a.py", ("/r/sub", "/r"), "sub/a.py"), ("../a.py", ("/r/sub", "/r"), "/r/a.py"), ("x/a.py", ("/r/sub", "/r"), "sub/x/a.py"),
            (r"a.py", (win + r"\sub", win), "sub/a.py"), ("//r/a.py", ("/r", "/r"), "a.py"), ("///r/a.py", ("/r", "/r"), "a.py"), ("/r//a.py", ("/r", "/r"), "a.py"),
            ("/r/a.py", ("//r", "//r"), "a.py"), ("\\\\?\\" + win + r"\a.py", (win, win), "a.py"),
            (r"\\?\UNC\server\share\repo\a.py", (r"\\server\share\repo",) * 2, "a.py"), (win + r"\a.py", ("\\\\?\\" + win, win), "a.py"),
            ("/tmp/a\\b.py", (r"C:\x", "/tmp"), "/tmp/a\\b.py"), ("/tmp/a\\b.py", ("/tmp", "/tmp"), "a\\b.py"),
            # the cwd as the system resolves it (a link, a Windows short name), given by the caller as bases[2]
            ("/lnk/a.py", ("/lnk", "/real", "/real"), "a.py"), ("/lnk/s/a.py", ("/lnk", "/real", "/real"), "s/a.py"), ("/lnk", ("/lnk", "/real", "/real"), "."),
            ("/lnk/a.py", ("/lnk", "/real", ""), "/lnk/a.py"), ("/other/a.py", ("/lnk", "/real", "/real"), "/other/a.py"),
            ("a.py", ("/lnk/s", "/real", "/real/s"), "s/a.py"), ("/lnk/a.py", ("/lnk", "/real", "/elsewhere"), "/elsewhere/a.py"),
            (r"C:\Users\RUNNER~1\repo\a.py", (r"C:\Users\RUNNER~1\repo", r"C:\Users\runneradmin\repo", r"C:\Users\runneradmin\repo"), "a.py"),
            # round 7: `..` never climbs above a drive or a share; a drive-relative name; the device spelling of a drive
            (r"C:\..\x", (r"C:\repo",) * 2, "C:/x"), ("C:/../x", (r"C:\repo",) * 2, "C:/x"), (r"C:\repo\..\..\a.py", (r"C:\repo",) * 2, "C:/a.py"),
            ("\\\\?\\C:\\..\\x", (r"C:\repo",) * 2, "C:/x"), (r"C:\repo\..\..\..\a.py", (r"C:\repo",) * 2, "C:/a.py"), (r"C:\repo\..\repo\a.py", (r"C:\repo",) * 2, "a.py"),
            (r"..\..\..\x", (r"C:\repo",) * 2, "C:/x"), (r"\\server\share\repo\..\..\..\x", (r"\\server\share\repo",) * 2, "//server/share/x"),
            (r"C:\a.py", ("C:\\", "C:\\"), "a.py"), ("C:\\", ("C:\\", "C:\\"), "."), (r"\\server\share", (r"\\server\share",) * 2, "."),
            ("D:foo.py", (r"D:\repo",) * 2, "foo.py"), (r"d:sub\foo.py", (r"D:\repo",) * 2, "sub/foo.py"), ("c:../x.py", (r"D:\repo",) * 2, "c:../x.py"),
            ("D:..\\x.py", (r"D:\repo",) * 2, "D:/x.py"), ("D:foo.py", ("/r", "/r"), "D:foo.py"),
            ("\\\\.\\C:\\repo\\a.py", (r"C:\repo",) * 2, "a.py"), (r"\\.\pipe\x", (r"C:\repo",) * 2, "//./pipe/x"), (r"\\?\Volume{1}\x", (r"C:\repo",) * 2, "//?/Volume{1}/x")):
        bad += [f"relative({path!r}, {bases}) is {r(path, bases)!r}, wanted {want_rel!r}"] * (r(path, bases) != want_rel)
    bad += [f"local({x!r}) is {local(x)}" for x, want_local in (("//server/share/a.py", False), ("\\\\server\\share", False), ("\\\\.\\pipe\\x", False),
                                                              ("/a", True), ("a/b.py", True), ("C:/x", True), ("", True)) if local(x) is not want_local]
    asked_fs, kept_isdir = [], os.path.isdir
    os.path.isdir = lambda x: asked_fs.append(x) or kept_isdir(x)
    try:                                     # resolved(): one lookup per different folder, none for a share, "" when nothing differs
        _REAL.clear()
        got = [resolved("//server/share"), resolved("\\\\server\\share"), resolved(str(tmp)), resolved(str(tmp)), resolved(str(tmp / "no-such-folder"))]
        bad += [f"resolved() asked the file system about a share, asked twice, or changed a plain folder: {got}, asked {asked_fs}"] * (
            got != ["", "", "", "", ""] or asked_fs != [str(tmp), str(tmp / "no-such-folder")])
        if hasattr(os, "symlink"):
            (tmp / "real-folder").mkdir()
            try:
                os.symlink(tmp / "real-folder", tmp / "lnk-folder", target_is_directory=True)
            except OSError:
                pass
            else:                            # a session whose cwd is a link to the repo: the same names as from the repo itself
                bad += [f"resolved() of a link to a folder is {resolved(str(tmp / 'lnk-folder'))!r}"] * (resolved(str(tmp / "lnk-folder")) != str(tmp / "real-folder"))
                (tmp / "lnk-t").mkdir()
                (tmp / "lnk-t" / "l.jsonl").write_text("\n".join(json.dumps(x) for x in (
                    {"type": "user", "message": {"content": "through a link"}, "cwd": str(tmp / "lnk-folder")},
                    row("Edit", {"file_path": str(tmp / "lnk-folder" / "a.py")}), row("Read", {"file_path": "b.py"}))) + "\n", encoding="utf-8")
                got = [e["targets"] for e in episodes_of([tmp / "lnk-t" / "l.jsonl"], tmp / "real-folder")]
                bad += [f"a cwd that is a link to the repo did not give repo-relative names: {got}"] * (got != [{"a.py": 3, "b.py": 1}])
    finally:
        os.path.isdir = kept_isdir
        _REAL.clear()
    grep = lambda path, cwd: calls_of(row("Grep", {"pattern": "x", "path": path}), (cwd, cwd))[0][1]      # noqa: E731
    bad += ["a Grep in a Windows folder with a dot in an earlier name was read as a file"] * (grep(win + r"\v1.2\src", win) != {})
    bad += ["a Grep in one Windows file was not read as that file"] * (grep(win + r"\src\a.py", win) != {"src/a.py": 1})
    bad += ["a Grep in a folder was read as a file, or one file was not"] * (grep("/r/v1.2/src", "/r") != {} or grep("/r/src/a.py", "/r") != {"src/a.py": 1})
    bad += [f"--json score is {as_json[:1]}, wanted {round(want, 4)}"] * (not as_json or as_json[0].get("score") != round(want, 4))
    bad += ["the --json score case cannot tell 3, 4 and 5 places apart"] * (len({round(want, 3), round(want, 4), round(want, 5)}) != 3)

    def fan(**sizes):                        # a table straight from data: term -> that many habits of its own
        w = {term: {f"{term}{i}.py": 1 for i in range(size)} for term, size in sizes.items()}
        names = [g for r in w.values() for g in r]
        return Table({"n": 10, "df": {term: 1 for term in sizes}, "w": w, "tw": dict.fromkeys(names, 3), "seen": dict.fromkeys(names, 3)})
    for sizes, terms, cut, first in (({"big": 2000}, ["big"], 0, "big"), ({"big": 2001}, ["big"], 1, None),
                                     ({"small": 1, "big": 2000}, ["big", "small"], 1, "small"), ({"one": 1000, "two": 1000}, ["two", "one"], 0, "one"),
                                     ({"one": 1000, "two": 1001}, ["two", "one"], 1, "one"), ({"mid": 1001}, ["mid", "mid"], 0, "mid")):
        t = fan(**sizes)
        got = t.ask(terms, 5000)
        heads = sorted({re.sub(r"\d+\.py$", "", x) for _, x in got})
        bad += [f"the {MAX_WALK}-link walk over {sizes} for {terms}: cut {t.cut}, offered from {heads}"] * (
            t.cut != cut or heads != (sorted(sizes) if not cut else [first] if first else []))

    # the files one ask looks for on disk: at most MAX_CHECK, best first, however many targets the walk scored
    looks, real = [], _is_file
    globals()["_is_file"] = lambda path: looks.append(os.path.basename(path)) or real(path)
    try:
        for there, k, want, lost in ((MAX_CHECK - 1, 1, 1, 0), (MAX_CHECK, 1, 0, 1), (None, 3, 0, 1), (0, 1, 1, 0), (2, 3, 1, 1)):
            rank = scratch = tmp / f"rank{there}-{k}"
            scratch.mkdir()
            t = Table({"n": 10, "df": {"word": 1}, "w": {"word": {f"f{i:03}.py": 500 - i for i in range(500)}},
                       "tw": {f"f{i:03}.py": 3 for i in range(500)}, "seen": {f"f{i:03}.py": 3 for i in range(500)}})
            if there is not None:
                (rank / f"f{there:03}.py").write_text("x", encoding="utf-8")     # the only offered file that exists is the there-th best
            del looks[:]
            got = t.ask(["word"], k, rank)
            bad += [f"ask with only the {there}-th best of 500 targets on disk: offered {got[:2]}, looked for {len(looks)} files, lost {t.lost}"] * (
                len(got) != want or t.lost != lost or len(looks) > MAX_CHECK or looks != sorted(looks) or (want and got[0][1] != f"f{there:03}.py"))
        del looks[:]
        t = Table({"n": 10, "df": {"word": 1}, "w": {"word": {"$ git log": 9, "gone.py": 8}}, "tw": {"$ git log": 3, "gone.py": 3}, "seen": {"$ git log": 3, "gone.py": 3}})
        got = [x for _, x in t.ask(["word"], 3, tmp)]
        bad += [f"ask looked on disk for a command, or lost it: {got}, looked for {looks}"] * (got != ["$ git log"] or looks != ["gone.py"])
        del looks[:]
        share = {"//server/share/x.py": 9, "\\\\server\\share\\y.py": 8}
        t = Table({"n": 10, "df": {"word": 1}, "w": {"word": share}, "tw": dict.fromkeys(share, 3), "seen": dict.fromkeys(share, 3)})
        got = [x for _, x in t.ask(["word"], 3, tmp)]
        bad += [f"ask offered a file on another machine's share, or asked the file system about it: {got}, looked for {looks}"] * (got != [] or looks != [])
    finally:
        globals()["_is_file"] = real
    import tracemalloc
    with open(tmp / "huge.json", "wb") as out:           # three times the bound (a hole where the system has them): refused, and
        out.seek(3 * MAX_STORE)                          # refused after reading the bound and one byte, not the whole file
        out.write(b" ")
    run = cli("--store", str(tmp / "huge.json"), "--root", str(repo), "ask", "invoice")
    bad += [f"a table over the size that is read: exit {run.returncode}, {run.stderr[:100]!r}"] * (run.returncode != 2 or "bytes" not in run.stderr)
    tracemalloc.start()
    try:
        load(tmp / "huge.json")
        bad.append("load() took a table three times the bound")
    except SystemExit:
        pass
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    bad += [f"load() held {peak:,} bytes of a table over the bound: it reads at most {MAX_STORE:,} and one more"] * (peak > 2 * MAX_STORE)
    (tmp / "huge.json").unlink()
    with open(tmp / "edge.json", "wb") as out:           # exactly the bound is still read (and then judged as a table: this one is not)
        out.write(b" " * MAX_STORE)
    run = cli("--store", str(tmp / "edge.json"), "--root", str(repo), "ask", "invoice")
    bad += [f"a table of exactly the bound was refused for its size: {run.stderr[:100]!r}"] * (run.returncode != 2 or "bytes" in run.stderr)
    (tmp / "edge.json").unlink()
    small = Table()                                      # the writer never writes what the reader refuses: over the bound, the old table stays
    for i in range(3):
        small.learn({"terms": ["keep"], "targets": {"habit.py": 1}})
    size = len(json.dumps(small.dump(), sort_keys=True).encode("utf-8"))
    (tmp / "kept.json").write_text("the table that was there", encoding="utf-8")
    try:
        save(small, tmp / "kept.json", most=size - 1)
        bad.append("save() wrote a table over the bound it was given")
    except SystemExit as stop:
        bad += [f"save() over the bound does not say the size and that nothing was written: {stop}"] * (f"{size:,} bytes" not in str(stop) or "nothing was written" not in str(stop))
    bad += ["save() over the bound changed the table that was there"] * ((tmp / "kept.json").read_text(encoding="utf-8") != "the table that was there")
    bad += ["save() left a temporary file after refusing"] * any(x.name.startswith("synapse-") for x in tmp.iterdir())
    save(small, tmp / "kept.json", most=size)
    bad += ["save() refused a table of exactly the bound"] * (load(tmp / "kept.json").n != 3)

    t = Table()                              # dump keeps no one-off; save makes a folder that does not exist yet
    for i in range(3):
        t.learn({"terms": ["keep", "shared"], "targets": {"habit.py": 1}})
    for i in range(2):
        t.learn({"terms": ["oneoff", "shared"], "targets": {"once.py": 1}})
    try:
        save(t, tmp / "new" / "deeper" / "t.json")
        text = (tmp / "new" / "deeper" / "t.json").read_text(encoding="utf-8")
    except SystemExit as err:
        text = str(err)
    saved = json.loads(text) if text.startswith("{") else {}
    bad += [f"dump kept a one-off or lost the habit, or save could not make its folder: {text[:200]}"] * (
        "once.py" in text or saved.get("seen") != {"habit.py": 3} or saved.get("tw") != {"habit.py": 3} or sorted(saved.get("w", {})) != ["keep", "shared"]
        or saved.get("n") != 5 or saved.get("df", {}).get("oneoff") != 2)
    valid = {"version": 1, "law_at": LAW_AT, "n": 9, "df": {"invoice": 1}, "w": {"invoice": {"billing.py": 9}}, "tw": {"billing.py": 9}, "seen": {"billing.py": 9}}
    zero = {"version": 1, "law_at": LAW_AT, "n": 0, "df": {"invoice": 0}, "w": {"invoice": {"billing.py": 0}}, "tw": {"billing.py": 0}, "seen": {"billing.py": 0}}
    top = {"version": 1, "law_at": LAW_AT, "n": 10 ** 12, "df": {"invoice": 10 ** 12}, "w": {"invoice": {"billing.py": 10 ** 12}}, "tw": {"billing.py": 10 ** 12},
           "seen": {"billing.py": 10 ** 12}}
    for label, table, ok in (("valid", valid, True), ("counts of 0", zero, True), ("counts of 10**12", top, True),
                             ("version 2", {**valid, "version": 2}, False), ("no version", {k: v for k, v in valid.items() if k != "version"}, False),
                             ("law_at + 1", {**valid, "law_at": LAW_AT + 1}, False), ("n of 10**12 + 1", {**top, "n": 10 ** 12 + 1}, False),
                             ("a count of 10**12 + 1", {**top, "seen": {"billing.py": 10 ** 12 + 1}}, False),
                             ("an n that is no whole number", {**valid, "n": 1.5}, False), ("version true", {**valid, "version": True}, False),
                             ("law_at as 3.0", {**valid, "law_at": float(LAW_AT)}, False), ("a weight that is no whole number", {**valid, "seen": {"billing.py": 9.5}}, True)):
        (tmp / "edge.json").write_text(json.dumps(table), encoding="utf-8")
        run = cli("--store", str(tmp / "edge.json"), "--root", str(repo), "ask", "invoice")
        bad += [f"a table with {label} gave exit {run.returncode} {run.stderr[:120]!r}"] * (
            (run.returncode == 2) == ok or (not ok and "unreadable" not in run.stderr) or (ok and run.stderr != ""))

    home = tmp / "home"                      # learn with no path: ~/.claude/projects/<repo path, each non-alphanumeric as ->
    proj = home / ".claude" / "projects" / "".join(c if c.isascii() and c.isalnum() else "-" for c in str(repo))
    ev = []
    for prompt, name, times in (("alpha", "billing.py", 3), ("beta", "auth.py", 2), ("gamma", "rare.py", 4)):
        for _ in range(times):
            ev += episode(prompt, [("Edit", {"file_path": str(repo / name)})])
    write(proj, "k.jsonl", ev)
    at_home = lambda h, *args: subprocess.run([*base, "--store", str(tmp / "home.json"), "--root", str(repo), "learn", *args], cwd=repo,  # noqa: E731
                                              capture_output=True, encoding="utf-8", env={**os.environ, "HOME": str(h), "USERPROFILE": str(h)})   # Windows asks USERPROFILE
    got = at_home(home).stdout.strip()
    bad += [f"learn with no path read the wrong folder or miscounted: {got!r}"] * (
        got != f"9 episodes, 3 terms, 3 targets seen, 2 kept (seen in 3+ episodes), from 1 transcripts: {tmp / 'home.json'}")
    (tmp / "empty").mkdir()
    got = at_home(home, str(tmp / "empty"))
    bad += [f"no transcripts: the message did not name the path given: {got.stderr!r}"] * (got.returncode != 2 or f"no transcripts under {tmp / 'empty'}\n" not in got.stderr)
    got = at_home(tmp / "nohome")
    bad += [f"no transcripts: the message did not name the default folder: {got.stderr!r}"] * (got.returncode != 2 or str(tmp / "nohome" / ".claude" / "projects") not in got.stderr)
    got = cli("--store", str(store), "ask", "fix the invoice total", cwd=repo / "sub").stdout.splitlines()
    bad += [f"ask from a subfolder with no --root did not use the git top level: {got}"] * (not got or not got[0].endswith(" billing.py"))

    def replay_of(name, eps):
        write(tmp / name, "r.jsonl", [e for ep in eps for e in ep])
        return with_store("replay", str(tmp / name), "-k", "1").stdout
    filler = lambda: episode("unrelated filler talk", [])  # noqa: E731
    grep, glob = ("Grep", {"pattern": "x", "path": str(repo)}), ("Glob", {"pattern": "*", "path": str(repo)})
    p1 = lambda before=(), after=(): episode("fix invoice", [*before, ("Edit", {"file_path": str(repo / "billing.py")}), *after])  # noqa: E731
    p2 = lambda: episode("login loop", [("Edit", {"file_path": str(repo / "auth.py")})])  # noqa: E731
    # billing.py is hit at its 4th episode (touched 3 of 3 earlier: over half, at exactly LAW_AT) and at its 5th (4 of 8: half, not over)
    got = replay_of("pinned", [filler(), filler(), filler(), p1(), p1(), p1(), p1([grep], [grep]), p2(), p2(), p2(),
                               episode("cleanup notes", [("Edit", {"file_path": str(repo / "rare.py")})]), p1([glob, ("Bash", {"command": "ls"})]),
                               episode("zeta quux", [("Edit", {"file_path": str(repo / "aaa_decoy.py")})])])
    want = ["episodes scored: 10 (of 13 with a prompt; 3 touched no file or command)", "hit@1: 0.200 (2/10)",
            "hit@1 not counting targets that over half the earlier episodes touched: 0.100 (1/10; 0 such targets by the end)", "no offer: 0.800 (8/10)",
            "asks that stopped at the 2,000-link budget (their most common words were not heard): 0",
            "asks that stopped after looking for 64 offered files (not all were there): 0",
            "search calls before the first hit target was touched: 3 in 2 hit episodes"]
    bad += [f"replay (pinned corpus): {got.splitlines()}, wanted {want}"] * (got.splitlines() != want)
    got = replay_of("pinned2", [filler(), filler(), filler(), p1(), p1(), p1(), p2(), p2()])    # by the end: 3 of 5, over half
    bad += [f"replay: a target touched in exactly LAW_AT of 5 earlier episodes is over half: {got!r}"] * (
        "touched: 0.000 (0/5; 1 such targets by the end)" not in got or "no offer: 1.000 (5/5)" not in got)
    # one episode teaches at most MAX_TARGETS files, so 2,008 habits of one word take 8 episodes of 251 files, each seen 3 times
    blocks = lambda g: [{"type": "tool_use", "name": "Read", "input": {"file_path": f"/nowhere/f{i}.py"}} for i in range(g * 251, g * 251 + 251)]  # noqa: E731
    write(tmp / "fanout", "f.jsonl", [r for _ in range(4) for g in range(8) for r in (user("huge fan"), {"type": "assistant", "message": {"content": blocks(g)}})])
    got = with_store("replay", str(tmp / "fanout"), "-k", "1").stdout
    bad += [f"replay: an ask over 2,001 habits was not counted as stopped: {got!r}"] * (
        "asks that stopped at the 2,000-link budget (their most common words were not heard): 12" not in got)   # two words share the budget: stopped from 1,004 habits each on,
                                                                                                         # so 4 asks of round three and all 8 of round four
    many = [{"type": "tool_use", "name": "Read", "input": {"file_path": str(repo / f"m{i:03}.py")}} for i in range(MAX_TARGETS + 44)]
    long_ok, long_no = str(repo / ("n" * (MAX_NAME - 3) + ".py")), "/" + "x" * MAX_NAME
    write(tmp / "caps", "c.jsonl", [user("many files at once"), {"type": "assistant", "message": {"content": many + [
        {"type": "tool_use", "name": "Edit", "input": {"file_path": f"m{MAX_TARGETS + 43:03}.py"}}, {"type": "tool_use", "name": "Read", "input": {"file_path": long_no}}]}},
        user("a long name"), {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": p_}} for p_ in (
            long_ok, long_no, str(repo / ("n" * (MAX_NAME - 2) + ".py")))]}}])
    caps = episodes_of([tmp / "caps" / "c.jsonl"], repo)
    got = [(len(e["targets"]), sorted(e["targets"])[-1][:8], max(map(len, e["targets"]))) for e in caps]
    bad += [f"an episode's files are not cut at MAX_TARGETS, or a name over MAX_NAME was kept: {got}"] * (
        got != [(MAX_TARGETS, f"m{MAX_TARGETS - 1:03}.py", 7), (1, "n" * 8, MAX_NAME)])

    victim2, link = tmp / "victim2.txt", tmp / "store-link.json"
    victim2.write_text("mine", encoding="utf-8")
    try:                                     # the store itself a link to someone's file: replaced, never written through
        os.symlink(victim2, link)
    except (OSError, AttributeError):
        print("synapse selftest: NOT RUN here: a store that is a link (this account cannot make links: Windows without Developer Mode)")
    else:
        cli("--store", str(link), "--root", str(repo), "learn", str(tmp / "four"))
        bad += ["learn wrote through a store that is a link"] * (victim2.read_text(encoding="utf-8") != "mine" or link.is_symlink() or not link.is_file())
    if hasattr(os, "mkfifo"):                # a pipe given as an explicit path is not a transcript
        os.mkfifo(tmp / "lone.jsonl")
        try:
            got = subprocess.run([*base, "--store", str(tmp / "fifo.json"), "--root", str(repo), "learn", str(tmp / "lone.jsonl")], cwd=repo,
                                 capture_output=True, encoding="utf-8", timeout=10)
            bad += [f"learn on a pipe: {got.returncode} {got.stderr!r}"] * (got.returncode != 2 or "no transcripts" not in got.stderr)
        except subprocess.TimeoutExpired:
            bad += ["learn hung on a pipe given as a path"]
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(work)]      # a linked worktree shares the main repo's store
    (work / "f.txt").write_text("x\n", encoding="utf-8")
    for step in (["add", "f.txt"], ["commit", "-q", "-m", "x"], ["worktree", "add", str(tmp / "linked-wt")]):
        subprocess.run([*g, *step], check=True, capture_output=True)
    (work / ".git" / STORE).unlink()
    got = cli("learn", str(tmp / "four"), cwd=tmp / "linked-wt")
    bad += [f"learn in a linked worktree did not write the main repo's .git/{STORE}: {got.stdout[-80:]!r} {got.stderr[-80:]!r}"] * (
        got.returncode != 0 or not (work / ".git" / STORE).is_file() or not got.stdout.strip().endswith(str((work / ".git" / STORE).resolve())))

    # ---- the ledger route.focus writes: a card that missed lowers its links, by 1, and nothing else changes. Every case
    # compares the WHOLE table of links with the table the same episodes give with no ledger, minus exactly what the case says.
    from datetime import timezone
    T, P = 1_800_000_000, "invoice refund flow"
    iso = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).isoformat()  # noqa: E731
    led = tmp / "led"

    def lep(sid, t, prompt, files, agent=None, tool="Edit"):
        head = {"type": "user", "timestamp": iso(t), "cwd": str(repo), "sessionId": sid, "message": {"content": prompt}}
        head.update({"agentId": agent} if agent else {})
        use = [{"type": "tool_use", "name": tool, "input": {"file_path": str(repo / f)}} for f in files]
        return [head, {"type": "assistant", "message": {"content": use}}]

    main_ev, help_ev = [], []
    for i in range(5):
        main_ev += lep("S0", T + 1000 * i, P, ["billing.py"])
    for sid, t, files in (("S1", T + 10000, ["auth.py"]), ("S1", T + 11000, ["billing.py"]), ("S1", T + 20000, ["auth.py"]), ("S1", T + 40000, ["auth.py"]),
                          ("S5", T + 60000, ["auth.py"]), ("S5", T + 60010, ["auth.py"]), ("S6", 0, ["auth.py"]), ("S7", 10 ** 10, ["auth.py"])):
        main_ev += lep(sid, t, P, files)
    help_ev += lep("S1", T + 20005, P, ["billing.py"], agent="A1") + lep("S1", T + 39990, P, ["billing.py"], agent="A2") + lep("S1", T + 20500, P, ["auth.py"], agent="A5")
    main_ev += lep("S" * 200, T + 70000, P, ["auth.py"])                       # a session id of exactly MAX_ID characters
    help_ev += lep("S3", T + 70500, P, ["billing.py"], agent="a" * 200)         # an agent id of exactly MAX_ID characters
    for sid, t, first in (("S10", T + 80000, 300), ("S11", T + 81000, 250)):      # reads, then an edit of the file a card names: 301 files cut at 256, 251 not
        main_ev += lep(sid, t, P, [f"m{i:03}.py" for i in range(first)], tool="Read") + lep(sid, t, P, ["cutme.py"])[1:]
    main_ev += lep("S12", T + 90000, P, ["auth.py"])
    help_ev += lep("S12", T + 90100, P, [f"m{i:03}.py" for i in range(300)], agent="A12", tool="Read")      # a helper whose files were cut
    main_ev += lep("S13", T + 100000, P, ["auth.py"]) + lep("S13", T + 100010, "walrus tusk", ["auth.py"])      # two prompts 10 s apart, of different words
    main_ev += lep("S14", T + 110000, P, ["auth.py"])[:1] + [{"type": "system", "subtype": "hook"}, {"type": "user", "isMeta": True, "message": {"content": "a hook said no"}}]
    # ^ a prompt no row of the MODEL follows (a hook blocked it, or it was cut off); rows that are not the model's do not answer it
    main_ev += lep("S15", T + 120000, P, [])[:1] + [{"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}]}}]      # answered, no file touched
    def sh(sid, t, command, also=()):        # an episode whose model ran one shell command (and touched `also` by whole paths)
        head = {"type": "user", "timestamp": iso(t), "cwd": str(repo), "sessionId": sid, "message": {"content": P}}
        use = [{"type": "tool_use", "name": "Bash", "input": {"command": command}}] + [{"type": "tool_use", "name": "Read", "input": {"file_path": f}} for f in also]
        return [head, {"type": "assistant", "message": {"content": use}}]
    # attack round 12: a card followed through the shell, or by a path this code cannot place, was a miss
    for n, (command, also) in enumerate((("cat billing.py", ()), ("sed -i s/x/y/ ./billing.py && echo ok", ()), ("python '" + str(repo / "billing.py").replace("'", "'\"'\"'") + "';", ()),
                                         ("cd src && cat billing.py", ()), ('cat "my billing.py"', ()), ("ls", ("/elsewhere/link/billing.py",)),
                                         ("cat billing.pyc other_billing.py.txt; ls", ()), ("ls", ("/elsewhere/auth.py",)),
                                         ("python " + str(repo / "billing.py").replace("/", "\\"), ()))):
        # ^ the whole path is QUOTED, as a person writes one for bash: on Windows it holds backslashes, and bash takes an
        #   unquoted backslash out of the word (CI on Windows, after round 12: the case wrote it bare and was no hit there).
        #   The last command is that bare form of the same path, on every system: the word bash makes of it is no file, so it is not known.
        main_ev += sh(f"S{20 + n}", T + 200000 + 1000 * n, command, also)
    main_ev += lep("S18", T + 140000, P + " the" * (MAX_ASKED // 4) + " walrus", ["far18.py"])      # a word past MAX_ASKED: the card never heard it
    for sid, others in (("S16", MAX_NEAR - 1), ("S17", MAX_NEAR)):              # MAX_NEAR prompts in one window, and one more
        for n in range(others):
            main_ev += lep(sid, T + 130000 + n, "walrus tusk", ["auth.py"])
        main_ev += lep(sid, T + 130000 + others, P, ["auth.py"])
    nostamp = lep("S8", 0, P, ["auth.py"])                                      # an episode with no time: no card can belong to it
    del nostamp[0]["timestamp"]
    main_ev += nostamp
    for j in range(3):
        main_ev += lep("S4", T + 50000 + 1000 * j, "zebra", ["aaa_decoy.py"], tool="Read")
    for j in range(5):
        main_ev += lep("S4", T + 53000 + 1000 * j, "zebra", ["auth.py"])
    write(led, "main.jsonl", main_ev)
    write(led, "sub/h.jsonl", help_ev)
    led_eps = episodes_of(transcripts_in([led]), repo.resolve())
    terms = terms_of(P)

    def ran(*lines):
        """(links, table, counts) after learning the made-up sessions and then the ledger of these lines."""
        table = Table()
        for ep in led_eps:
            table.learn(ep)
        cards = ledger_cards(b"".join(line + b"\n" for line in lines))
        counts = apply_ledger(table, led_eps, cards) if cards else (0, 0, 0, 0)
        return table.dump()["w"], table, counts

    def minus(links, cuts):
        out = {t: dict(r) for t, r in links.items()}
        for (t, f), n in cuts.items():
            if f in out.get(t, ()):
                out[t][f] -= n
                if out[t][f] <= 0:
                    del out[t][f]
                if not out[t]:
                    del out[t]
        return out

    def card(sid, t, files, agent="", p=None, **more):
        return json.dumps({"t": t, "sid": sid, "agent": agent, "files": files, "p": card_mark(P) if p is None else p, **more}).encode()

    def cut(f, n=1, words=terms):
        return {(t, f): n for t in words}

    base_w, _, none = ran()
    bad += [f"the made-up sessions do not give the links the ledger cases lower: {base_w.get('invoice')}"] * (
        none != (0, 0, 0, 0) or not (base_w.get("invoice", {}).get("billing.py", 0) >= 15 and base_w.get("invoice", {}).get("auth.py", 0) >= 3
                                     and base_w.get("zebra", {}).get("aaa_decoy.py") == 3))

    def case(label, lines, cuts, counts):
        got, _, said = ran(*lines)
        bad.extend([f"ledger, {label}: the links differ from the table without the ledger minus {cuts}"] * (got != minus(base_w, cuts)))
        bad.extend([f"ledger, {label}: (matched, hit, missed, links lowered) was {said}, wanted {counts}"] * (said != counts))

    case("a card that missed lowers each word -> file link by 1", [card("S1", T + 10000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card that hit changes nothing", [card("S1", T + 11000, ["billing.py"])], {}, (1, 1, 0, 0))
    for label, shift, lowered in (("30 s after the prompt", 30, 1), ("31 s after the prompt", 31, 0), ("30 s before the prompt", -30, 1), ("31 s before the prompt", -31, 0)):
        case(f"a card {label}" + (" belongs to it" if lowered else " belongs to no episode"), [card("S1", T + 10000 + shift, ["billing.py"])],
             cut("billing.py", lowered), (lowered, 0, lowered, 3 * lowered))
    case("two cards of one episode count once", [card("S1", T + 10000, ["billing.py"]), card("S1", T + 10001, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("the last card of an episode is the one counted", [card("S1", T + 10000, ["billing.py"]), card("S1", T + 10001, ["auth.py"])], {}, (1, 1, 0, 0))
    case("a card between two prompts 10 s apart belongs to neither", [card("S5", T + 60005, ["billing.py"])], {}, (0, 0, 0, 0))
    case("a card of another session belongs to no episode", [card("S9", T + 10000, ["billing.py"]), card("S0", T + 10000, ["billing.py"])], {}, (0, 0, 0, 0))
    for n, (label, counts) in enumerate((("`cat billing.py` is a hit", (1, 1, 0, 0)), ("`sed -i ... ./billing.py &&` is a hit", (1, 1, 0, 0)),
                                         ("`python <the whole path>;` is a hit", (1, 1, 0, 0)), ("`cd src && cat billing.py` is not known: not counted", (0, 0, 0, 0)),
                                         ("a quoted name that holds the file's name is not known: not counted", (0, 0, 0, 0)),
                                         ("a touched path outside the checkout that ends in the file's name is not known: not counted", (0, 0, 0, 0)),
                                         ("a command that holds the name inside other names is not known: not counted", (0, 0, 0, 0)))):
        case("a card followed through the shell: " + label, [card(f"S{20 + n}", T + 200000 + 1000 * n, ["billing.py"])], {}, counts)
    case("a card followed through the shell: a command and a path that name another file are a miss", [card("S27", T + 207000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card followed through the shell: a path with bare backslashes is not the word bash reads: not counted", [card("S28", T + 208000, ["billing.py"])], {}, (0, 0, 0, 0))
    win = {"cmds": [], "targets": {}, "bases": ("C:\\work\\repo", "C:\\work\\repo")}      # a checkout on Windows, read here on every system
    for command, want in (('python "C:\\work\\repo\\billing.py"', 2), ("python 'C:\\work\\repo\\billing.py';", 2), ("python C:/work/repo/billing.py", 2),
                          ("python C:\\work\\repo\\billing.py", 1)):
        got = named_apart({"billing.py"}, dict(win, cmds=[command]))
        bad.extend([f"named_apart of {command!r} in a checkout on Windows was {got}, wanted {want}: a quoted path and one with / are the file, "
                    "a bare backslash is taken out by bash and the word left is no file"] * (got != want))
    posix = {"cmds": [], "targets": {}, "bases": ("/work/repo", "/work/repo")}
    for want, commands in (
            (2, ("cat billing.py", "cat bill\\ing.py", 'cat bil"l"ing.py', "cat 'billing.py'", "wc -l < billing.py", "wc -l <billing.py", "echo x > billing.py",
                 "echo x >billing.py", "(cat billing.py)", "sed -i s/x/y/ ./billing.py && true", "cat /work/repo/billing.py", "sudo cat billing.py")),
            (1, ("cat billing.*", "cat billing.p[y]", "cat billing.p?", "cat bill*", "cat *.py", "wc -l *.py", "x=bill; cat ${x}ing.py", "cat ./*.py", "cat *",
                 "cat {billing,auth}.py", "for f in *.py; do cat $f; done", "cat /work/repo/b*", "cat $x.py", "# see billing.py", "cat x # billing.py",
                 "cat <<EOF\nbilling.py\nEOF", "cat <<EOF\nsee billing.py here\nEOF\nls", "echo billing.py", "printf '%s' billing.py", "cat <<< billing.py",
                 "git commit -m 'fix billing.py'", "cat billing.py 'never closed", "cat bill$$ing.py", "git commit -m \"$(cat <<'EOF'\nfix billing.py\nEOF\n)\"", "cd src && cat billing.py",
                 "cd src && cat bill\\ing.py", "cat 'billing.py", "cat xbilling.py", "cat other/billing.py", "bash <<EOF\ncat billing.py\nEOF",
                 "pushd src; cat *.py")),
            (0, ("cat *.js", "cat bill?.py", "cat b[xyz].py", "cat ${x}.js", "ls -la", "cat 'other.py'", "grep -rn foo --include=*.py .", "cd src && cat *.js",
                 "echo hi > other.py", "test $? -eq 0 && kill $! ; echo $# $$", "cat a\\*.py", "cat [", "cat {", "cat $", "cat x.p{y", "cat illing.py*",
                 "cat $f", "cat $1", "cat $@", "cat \"${file}\"", "cat $(ls)", "cat `ls`", "cat src/*.py", "cat /other/*.py", "awk '{print $6}' x", "cat $a$b",
                 "for f in a b; do cat $f; done", "git commit -m \"$(cat <<'EOF'\nfix it\nEOF\n)\"",
                 " ".join(["cat"] + ["z*"] * MAX_SPELT))),
            (1, ("cat billing.pyc*", " ".join(["cat"] + ["z*"] * (MAX_SPELT + 1))))):
        for command in commands:
            got = named_apart({"billing.py"}, dict(posix, cmds=[command]))
            bad.extend([f"named_apart of {command!r} was {got}, wanted {want}: 2 a command opened the file, 1 the name is there or could be filled in, "
                        "0 nothing names it"] * (got != want))
    # attack round 19, an attacker's strace beside real bash: the program is kit.program's (echo after `then`), a folder
    # a flag moves to, a script handed to a shell, a module's name, a word whose folder cannot be placed
    for want, commands in (
            (2, ("grep -C 3 foo billing.py", "bash -c 'cat billing.py'", "python3 -B -m billing", "ls billing.py", "find . -name billing.py",
                 "if (( n > 0 )); then cat billing.py; fi", "[[ -f billing.py ]] && echo y", "cat $'bill\\x69ng.py'", "sh -c \"sh -c 'cat billing.py'\"")),
            (1, ('if [ -f auth.py ]; then echo "billing.py"; fi', "{ echo billing.py; }", "for f in a; do echo billing.py; done", "time echo billing.py",
                 "env echo billing.py", "nice echo billing.py", "builtin echo billing.py", "/bin/echo billing.py", "env -C src cat billing.py",
                 "git -C src add billing.py", "make -C src -n billing.py", "tar -C src -cf a.tar billing.py", "git --git-dir=x/.git log -- billing.py",
                 "bash -c 'wc -l *.py'", "sh -c 'cat bill*'", 'bash -c "cat bill*"', "eval cat bill\\*", "python3 -B -c 'import billing'",
                 "python3 -B -c 'from billing import x'", "python3 -c 'import os, billing'", "cat $PWD/bill*", "cat $PWD/billing.py", "cat {a..c}illing.py",
                 "cat $DIR/*.py")),
            (0, ("bash -c 'cat other.js'", "python3 -m pytest", "python3 -c 'import os'", "python3 -m billingx", "cat $DIR/*.js", "rm -rf /tmp/x/*",
                 "grep -C 3 foo other.py", "cat {a..c}.js"))):
        for command in commands:
            got = named_apart({"billing.py"}, dict(posix, cmds=[command]))
            bad.extend([f"named_apart of {command!r} was {got}, wanted {want} (round 19)"] * (got != want))
    below = dict(posix, bases=("/work/repo/src", "/work/repo"))       # the session stands below the checkout's top
    for want, commands in ((1, ("cat ../*.py", "cat ../bill*", "cat ../b?lling.py", "cat ../billing.py")), (0, ("cat ../*.js", "cat *.py", "cat ../../*.py"))):
        for command in commands:
            got = named_apart({"billing.py"}, dict(below, cmds=[command]))
            bad.extend([f"named_apart of {command!r} from a folder below the top was {got}, wanted {want} (round 19)"] * (got != want))
    for word, want in (("*", True), ("b*g.py", True), ("*.py*", True), ("b*x*.py", False), ("?" * 10, True), ("?" * 9, False), ("*" * 2000 + "z", False),
                       ("${a}${b}", False), ("$f", False), ("${f}.py", True), ("$a*", True), ("[!a]illing.py", True), ("[]]illing.py", True), ("billing.py", False),
                       ("", False), ("{print}", False), ("{a,billing}.py", True), ("{a b,c}", False)):
        bad.extend([f"spelt({word!r}) for billing.py was {not want}"] * (bool(spelt(word, {"billing.py"})) != want))
    long_names = {"a" * 250 + ".py", "a" * 251 + ".py", "a" * 252 + ".py"}
    for label, command in (("100,000 words of stars that spell nothing", "cat " + "*a*a*a*a*b " * 100_000), ("250 words of 4,000 a's after a star", "cat " + ("*" + "a" * 4000 + "b ") * 250),
                           ("1 MB of quotes and backslashes", "cat " + "'a' \\b \"c\" " * 80_000), ("200,000 heredoc lines that hold the name", "cat <<EOF\n" + "billing.py\n" * 200_000 + "EOF"),
                           ("50,000 commands that hold the name", "cat x.py; " * 50_000 + "# " + "a" * 250 + ".py"),
                           ("40,000 scripts handed to a shell", "sh -c 'cat *.py' ; " * 40_000), ("30,000 Python one-liners that import", "python -c 'import billing' ; " * 30_000),
                           ("100,000 commands with a -C", "git -C src status; " * 100_000 + "cat bill*")):
        began = time.process_time()
        named_apart(long_names | {"billing.py"}, dict(posix, cmds=[command]))
        bad.extend([f"named_apart took {time.process_time() - began:.1f} s for {label} (0.5 s at most is measured): its work is not bound by the line's length"] * (
            time.process_time() - began > 4))
    case("a session's card is a hit when its helper touched the file", [card("S1", T + 20000, ["billing.py"])], {}, (1, 1, 0, 0))
    case("a helper that began before the session's prompt is not that prompt's", [card("S1", T + 40000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a helper's own card that missed (another helper touched the file: not counted for it)", [card("S1", T + 20005, ["auth.py"], agent="A1")], cut("auth.py"), (1, 0, 1, 3))
    case("a helper's own card that hit", [card("S1", T + 20005, ["billing.py"], agent="A1")], {}, (1, 1, 0, 0))
    case("a card of a helper no transcript has", [card("S1", T + 20005, ["auth.py"], agent="A9")], {}, (0, 0, 0, 0))
    case("a card at time 0 belongs to the episode at 0", [card("S6", 0, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card at time -1 is damage", [card("S6", -1, ["billing.py"])], {}, (0, 0, 0, 0))
    case("a card at time 10**10 belongs to the episode there", [card("S7", 10 ** 10, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card at time 10**10 + 1 is damage", [card("S7", 10 ** 10 + 1, ["billing.py"])], {}, (0, 0, 0, 0))
    case("a card at time 10**10 as a float", [card("S7", 10.0 ** 10, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card for an episode that has no time", [card("S8", 0, ["billing.py"])], {}, (0, 0, 0, 0))
    case("a card whose time is true (a bool is no number) beside an episode at 0", [json.dumps({"t": True, "sid": "S6", "agent": "", "files": ["billing.py"], "p": card_mark(P)}).encode()], {}, (0, 0, 0, 0))
    case("a card naming two files, the second touched", [card("S1", T + 11000, ["rare.py", "billing.py"])], {}, (1, 1, 0, 0))
    case("a session id of exactly 200 characters", [card("S" * 200, T + 70000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a helper id of exactly 200 characters", [card("S3", T + 70500, ["auth.py"], agent="a" * 200)], cut("auth.py"), (1, 0, 1, 3))
    for label, row in (("a session id of 201 characters", card("S" * 201, 5, ["a.py"])), ("a helper id of 201 characters", card("S", 5, ["a.py"], agent="a" * 201))):
        bad += [f"ledger_card took {label}"] * (ledger_card(row) is not None)
    for label, row in (("a session id of 200 characters", card("S" * 200, 5, ["a.py"])), ("a helper id of 200 characters", card("S", 5, ["a.py"], agent="a" * 200))):
        bad += [f"ledger_card refused {label}"] * (ledger_card(row) is None)
    bad += ["ledger_card took an empty session id"] * (ledger_card(card("", 5, ["a.py"])) is not None)     # (read_ledger's own bound; apply_ledger never matches one)
    case("a card naming one file 3 times is damage, skipped", [card("S1", T + 10000, ["billing.py"] * 3)], {}, (0, 0, 0, 0))
    bad += ["ledger_card took a line naming a file twice"] * (ledger_card(card("S", 5, ["a.py", "b.py", "a.py"])) is not None)
    bad += ["ledger_card refused two different names"] * (ledger_card(card("S", 5, ["a.py", "b.py"])) is None)
    case("a card on an episode that read 300 files then edited the named file: unknown, not a miss", [card("S10", T + 80000, ["cutme.py"])], {}, (0, 0, 0, 0))
    case("the same with 250 files first: the edit was read, a hit", [card("S11", T + 81000, ["cutme.py"])], {}, (1, 1, 0, 0))
    case("a card whose helper's files were cut, the file not touched: not counted", [card("S12", T + 90000, ["cutme.py"])], {}, (0, 0, 0, 0))
    case("a card on a cut episode whose named file WAS read is still a hit", [card("S10", T + 80000, ["m000.py"])], {}, (1, 1, 0, 0))
    walrus = card_mark("walrus tusk")
    case("a card with another prompt's mark belongs to no episode", [card("S1", T + 10000, ["billing.py"], p=walrus)], {}, (0, 0, 0, 0))
    case("a card between two prompts of different words belongs to the one it was made for", [card("S13", T + 100005, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("the same card with the second prompt's mark belongs to the second (no link of its words to lower)", [card("S13", T + 100005, ["billing.py"], p=walrus)], {}, (1, 0, 1, 0))
    case("a card on a prompt the model never answered is not counted", [card("S14", T + 110000, ["billing.py"])], {}, (0, 0, 0, 0))
    case("a card on a prompt answered with words alone, no file touched, is a miss", [card("S15", T + 120000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case(f"a card with {MAX_NEAR} prompts in its window is compared with each", [card("S16", T + 130000, ["billing.py"])], cut("billing.py"), (1, 0, 1, 3))
    case(f"a card with {MAX_NEAR + 1} prompts in its window is not counted", [card("S17", T + 130000, ["billing.py"])], {}, (0, 0, 0, 0))
    bad += ["the made-up sessions give no link walrus -> auth.py for the next case to leave alone"] * (base_w.get("walrus", {}).get("auth.py", 0) < 1)
    case("a miss lowers the links of the words the card was asked with, not of a word past them (attack round 11: it lowered every word of the prompt)",
         [card("S18", T + 140000, ["auth.py"])], cut("auth.py"), (1, 0, 1, 3))
    bad += ["card_mark is not 16 hex digits over the asked words"] * (
        card_mark(P) != hashlib.sha256("\n".join(terms_of(P)).encode()).hexdigest()[:16] or not MARK.fullmatch(card_mark(P)) or MAX_ASKED != 4000 or MAX_NEAR != 8)
    bad += ["card_mark read past MAX_ASKED characters, or not up to them"] * (
        card_mark("x" * 3989 + " invoice walrus") != card_mark("x" * 3989 + " invoice") or card_mark("x" * 3988 + " invoice walrus") == card_mark("x" * 3988 + " invoice"))
    bad += ["card_mark tells two spellings of the same words apart"] * (card_mark("Fix  the INVOICE total\n") != card_mark("fix the invoice total"))
    zeb = [card("S4", T + 53000 + 1000 * j, ["aaa_decoy.py"], p=card_mark("zebra")) for j in range(5)]
    case("2 misses take 2 off a link of 3", zeb[:2], cut("aaa_decoy.py", 2, ["zebra"]), (2, 0, 2, 2))
    got, table, said = ran(*zeb[:2])
    bad += ["ledger: a link at 1 left the habits (ask would stop offering it)"] * ("aaa_decoy.py" not in table.habits.get("zebra", ()))
    got, table, said = ran(*zeb)
    bad += [f"ledger: 5 misses on a link of 3 did not remove it, or went below 0: {got.get('zebra')}"] * (
        "aaa_decoy.py" in got.get("zebra", {}) or any(v < 0 for row in got.values() for v in row.values()) or said != (5, 0, 5, 3))
    bad += ["ledger: a link at 0 stays in the habits, where ask would still walk it"] * ("aaa_decoy.py" in table.habits.get("zebra", ()))
    bad += ["ledger: a link at 0 is still in the table's links"] * ("aaa_decoy.py" in table.w.get("zebra", {}))

    # a damaged line is skipped, never an error: each is the miss card of the first prompt of S1 with ONE thing wrong
    good = {"t": T + 10000, "sid": "S1", "agent": "", "files": ["billing.py"], "p": card_mark(P)}
    wrong = {"sid empty": {"sid": ""}, "sid a number": {"sid": 5}, "sid of 201 characters": {"sid": "s" * 201}, "agent a number": {"agent": 5},
             "agent of 201 characters": {"agent": "a" * 201}, "t a string": {"t": str(T + 10000)}, "t true": {"t": True}, "t NaN": {"t": float("nan")},
             "t infinity": {"t": float("inf")}, "files a string": {"files": "billing.py"}, "files empty": {"files": []},
             "files of 4": {"files": ["billing.py", "a.py", "b.py", "c.py"]}, "files hold a number": {"files": [5]}, "a file name empty": {"files": [""]},
             "a file name of 301 characters": {"files": ["n" * 301]}, "files null": {"files": None}, "no files": {"files": ...},
             "a command target for a file": {"files": ["$ git status"]}, "no mark": {"p": ...}, "a mark that is a number": {"p": 5}, "a mark of 15 digits": {"p": "a" * 15},
             "a mark of 17 digits": {"p": "a" * 17}, "a mark in capitals": {"p": "A" * 16}, "a mark that is no hex": {"p": "g" * 16}, "a mark with a line end": {"p": "a" * 16 + "\n"}}
    junk = {"not json": b"not json", "bytes that are no text": b'\xff\xfe{"t": 1}', "a list": b"[]", "a number": b"5", "an empty line": b"", "cut short": card("S1", T + 10000, ["billing.py"])[:-9]}
    for label, change in wrong.items():
        row = {**good, **change}
        row = {k: v for k, v in row.items() if v is not ...}
        case("a line with " + label, [json.dumps(row).encode()], {}, (0, 0, 0, 0))
        bad += [f"ledger_card took a line with {label}"] * (ledger_card(json.dumps(row).encode()) is not None)      # asked directly too: a line with no usable mark meets no episode either way
    for label, line in junk.items():
        case("a line that is " + label, [line], {}, (0, 0, 0, 0))
    case("damaged lines all round one good line change only the good line", [*(b"not json" for _ in range(3)), card("S1", T + 10000, ["billing.py"]), b"[]"], cut("billing.py"), (1, 0, 1, 3))

    def sized(n, **more):                      # a good line of exactly n bytes: the extra key "pad" holds the rest
        short = json.dumps({**good, "pad": "", **more}).encode()
        return json.dumps({**good, "pad": "p" * (n - len(short)), **more}).encode()
    for n, took in ((2048, 1), (2049, 0)):
        bad += [f"a line of {n} bytes was built as {len(sized(n))}"] * (len(sized(n)) != n)
        case(f"a line of {n} bytes", [sized(n)], cut("billing.py", took), (took, 0, took, 3 * took))
    case("a card naming 3 files", [card("S1", T + 10000, ["billing.py", "rare.py", "ghost.py"])], cut("billing.py"), (1, 0, 1, 3))
    case("a card naming a file of 300 characters", [card("S1", T + 10000, ["billing.py", "n" * 300])], cut("billing.py"), (1, 0, 1, 3))
    for depth, took in ((899, 1), (900, 0)):   # the row is level 1, so 899 + 1 = 900 levels is the kit's bound
        deep = ('{"t": %d, "sid": "S1", "agent": "", "files": ["billing.py"], "p": "%s", "deep": ' % (T + 10000, card_mark(P)) + "[" * depth + "]" * depth + "}").encode()
        case(f"a line nested {depth + 1} levels deep", [deep], cut("billing.py", took), (took, 0, took, 3 * took))
    other = card("S9", T, ["other.py"])        # a good line that belongs to no episode
    for count, took in ((1000, 1), (1001, 0)):
        case(f"{count} lines, the damaged one first", [card("S1", T + 10000, ["billing.py"])] + [other] * (count - 1), cut("billing.py", took), (took, 0, took, 3 * took))

    # the file: a regular file inside the git folder, read up to 2,097,152 bytes and no more; anything else is no ledger
    ledger_file = repo / ".git" / LEDGER
    first = card("S1", T + 10000, ["billing.py"])

    def ledger_read_how(data=None, how="file"):
        """What read_ledger gives for the ledger as `how` made it."""
        if ledger_file.is_symlink() or ledger_file.is_file():
            ledger_file.unlink()
        elif ledger_file.is_dir():
            shutil.rmtree(ledger_file)
        elif ledger_file.exists():
            ledger_file.unlink()
        away = tmp / "away.jsonl"
        away.write_bytes(first + b"\n")
        try:
            if how == "file":
                ledger_file.write_bytes(data)
            elif how == "link":
                ledger_file.symlink_to(away)
            elif how == "folder":
                ledger_file.mkdir()
            elif how == "pipe":
                os.mkfifo(ledger_file)
        except (OSError, NotImplementedError, AttributeError):
            return "NOT MADE"
        return read_ledger(repo)
    for pad, want in ((2_097_152 - len(first) - 2, True), (2_097_152 - len(first) - 1, False)):
        raw = b"x" * pad + b"\n" + first + b"\n"
        got = ledger_read_how(raw)
        bad += [f"a ledger of {len(raw):,} bytes (the bound is 2,097,152): read {None if got is None else len(got)} bytes"] * (
            (got is None) == want or (want and len(ledger_cards(got)) != 1))
    bad += ["a ledger that is a regular file was not read"] * (ledger_read_how(first + b"\n") != first + b"\n")
    for how in ("link", "folder", "pipe"):
        try:
            got = ledger_read_how(how=how)
        except OSError as err:
            got = "NOT MADE"
            print(f"synapse: NOT TRIED here: a ledger that is {how} ({err})", file=sys.stderr)
        bad += [f"a ledger that is a {how} was read: {got!r}"] * (got is not None and got != "NOT MADE")
    ledger_read_how(first + b"\n")
    done = with_store("learn", str(led))
    store_w = json.loads(store.read_text(encoding="utf-8"))["w"]
    bad += [f"learn with a ledger said {done.stdout!r} {done.stderr[-120:]!r}"] * (
        done.returncode != 0 or done.stdout.splitlines()[-1:] != ["ledger: 1 cards read, 1 matched to an episode, 0 hit, 1 missed (3 links lowered by 1)"])
    bad += ["learn with a ledger did not write the table minus the lowered links"] * (store_w != minus(base_w, cut("billing.py")))
    ledger_file.write_bytes(b"\n".join([card("S1", T + 10000, ["billing.py"]), card("S1", T + 11000, ["billing.py"]), card("S9", T, ["x.py"])]) + b"\n")
    done = with_store("learn", str(led))
    bad += [f"learn's ledger line: {done.stdout.splitlines()[-1:]}"] * (done.stdout.splitlines()[-1:] != [
        "ledger: 3 cards read, 2 matched to an episode, 1 hit, 1 missed (3 links lowered by 1)"])
    ledger_file.unlink()
    done = with_store("learn", str(led))
    bad += [f"learn with no ledger printed {done.stdout!r}"] * (done.returncode != 0 or "ledger" in done.stdout)
    nogit = tmp / "nogit"                      # no git folder: the fallback .claude, and a link there is no state
    (tmp / "outside").mkdir()
    (tmp / "outside" / LEDGER).write_bytes(first + b"\n")
    (nogit / ".claude").mkdir(parents=True)
    (nogit / ".claude" / LEDGER).write_bytes(first + b"\n")
    bad += ["a ledger in .claude, where git names no folder, was not read"] * (read_ledger(nogit) != first + b"\n")
    shutil.rmtree(nogit / ".claude")
    try:
        (nogit / ".claude").symlink_to(tmp / "outside", target_is_directory=True)
        bad += ["a ledger was read through a .claude that is a link"] * (read_ledger(nogit) is not None)
    except OSError:
        print("synapse: NOT TRIED here: a .claude that is a link", file=sys.stderr)

    for asked in ("\u043f\u043e\u0447\u0438\u043d\u0438 \u0440\u0430\u0441\u0447\u0451\u0442 \u0441\u0447\u0451\u0442\u0430", "\u4fee\u590d\u53d1\u7968\u603b\u989d"):
        bad += [f"no words were read from a prompt in another script: {asked!r}"] * (not terms_of(asked))
    bad += ["two Chinese prompts about one thing share no word"] * (not set(terms_of("\u4fee\u590d\u53d1\u7968\u603b\u989d")) & set(terms_of("\u53d1\u7968\u603b\u989d\u9519\u4e86")))
    for item in bad:
        print("  " + item)
    print("SYNAPSE FAILED" if bad else "SYNAPSE OK (106 made-up episodes: billing.py first, auth.py and the decoy not, unseen/rare/deleted offered nothing, "
          "no future leaked, replay hit@1 above 0.8, store in .git; the ledger: a missed card lowers its links by 1, a hit and a damaged line change nothing)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        sys.exit(main())
    except SystemExit as stop:
        if not isinstance(stop.code, str):
            raise
        print(stop.code, file=sys.stderr)
        sys.exit(2)
