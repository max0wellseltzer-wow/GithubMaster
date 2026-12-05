"""The layout guard. One file for every workspace, because two copies of a guard drift apart: the fixes one
gets, the other never does. Which layout applies is decided by where the file was installed:

    .claude/guard.py                 profile "seed"      installed by starts/seed/seed.base
    .claude/hooks/session_guard.py   profile "project"   installed by guards/layout/layout.project
    loadout/guards/layout/guard.py   profile "master"    GithubMaster itself, run where it lives (edits only)

Another layout is another entry in LAYOUTS and HANDOFF_DIRS below, never another guard.

Claude Code runs this on four events. Nothing here is advice; each branch either
allows the tool call or refuses it, because a printed warning is not a protection.

  SessionStart   print the house rules, README.md and the newest handoff, so a session
                 has read them without a tool call and without any file existing for
                 the rules alone.
  PreToolUse Read          refuse reading a file over BIG bytes whole, and this file
                           whole at any size.
  PreToolUse Edit/Write    refuse a protected path, a new file outside the layout, and
                           any edit that grows what the next session reads at startup.
  PreToolUse Bash          refuse the shell routes to a new file outside the layout -
                           redirects (quoted or not), tee, touch, cp, mv, mkdir, dd,
                           downloads - and refuse outright the writers whose target
                           cannot be read from the command (patch, git apply). A relative
                           path is judged where it will land: under the folder the shell
                           is in, which a `cd` moves. Still a speed bump: `python
                           script.py` can write anything, and is allowed because
                           forbidding it would forbid the work.
  PreToolUse Bash, names freeze
                 also refuse `git mv`, `mv`, `rm -r` and `git rm` on a tracked path under loadout/,
                 workshop/ or .claude/ unless the pair `old -> new` (or `old -> (deleted)`) is in
                 config/renames.txt. scratch/ and untracked files stay free. `--names-staged` is
                 the same rule at commit time, on the renames and deletes that are staged;
                 benchGHM --selftests runs it, so the pre-commit gate does. `--selftest` tests both.
  Stop           sweep for new files outside the layout AND audit every tracked file
                 against it, then refuse to let the session end while either exists.
                 This is the half that holds: it looks at the filesystem afterwards, so
                 it does not care how a file arrived, and a stray that got committed is
                 not invisible to it.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
MASTER = HERE.parent.name == "layout"      # run where it lives, in GithubMaster: loadout/guards/layout/guard.py
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()),   # a worktree's .git is a file
            HERE.parents[3] if MASTER else HERE.parent)
SELF = HERE.relative_to(ROOT).as_posix()
PROFILE = "master" if MASTER else "project" if HERE.parent.name == "hooks" else "seed"
BIG = 40_000              # a Read over this must be searched or ranged instead
CAP = 3_000               # how much of README / the handoff is printed at startup
CLAUDE_MD_BUDGET = 2_400
STARTUP_BUDGET = 9_000    # everything a session reads before anyone types
HANDOFF_DIRS = {"seed": ("docs/80-sessions/handoffs",), "master": (),     # GithubMaster holds no handoffs
                "project": ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")}
HANDOFFS = HANDOFF_DIRS[PROFILE]     # the first folder that has a note wins
WHOLE_OK = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ipynb")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

# Where a file may be. A closed list on purpose: the root names exactly the files other
# programs look for there, so a session cannot leave anything else lying at the top.
# "seed" says where any file may be (its Stop also audits tracked files against it);
# "project" says where a NEW file may go, so it names no root file at all.
LAYOUTS = {
    "seed": (
        "README.md", "CLAUDE.md", "AGENTS.md", "LICENSE", "pyproject.toml",
        ".gitignore", ".gitattributes", ".mcp.json",
        "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
        "docs/README.md", "docs/*/**", "docs/*/*/**",
        "scratch/**", "data/**", ".claude/*", ".git/**",
    ),
    "project": (
        "scratch/**", "data/derived/**", "data/raw/**", "data/records/**", "data/witness/**",
        "docs/*/**", "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
        "brain/**", ".claude/hooks/*", ".obsidian/*", "graphify-out/**", ".git/**",
    ),
    # GithubMaster: where a NEW file may go. Nothing at the root. Code and lists anywhere under loadout/
    # and in the bench; a new page (.md) only where pages are kept: note templates, a start's skeleton, a vault.
    "master": (
        "loadout/*.py", "loadout/*.txt", "loadout/*.json", "loadout/*/.gitkeep", "loadout/*/.gitignore",
        "loadout/kits/remember/templates/**", "loadout/starts/*/*/skeleton/**",
        "workshop/bench/*.py", "workshop/bench/*.txt", "workshop/vaults/**", ".git/**",
    ),
}
LAYOUT = LAYOUTS[PROFILE]
PROTECTED_LIST = "config/do-not-edit.txt"
EXTRA_LAYOUT = "config/allowed-new.txt"
STAMP = ".claude/guard.sha256"     # this file's own hash, written when the repo was seeded

RULES = (
    "House rules, refused by a hook and not left to your memory: "
    "a folder's README.md lists what is in it, so read that, then only the file you need; "
    "search before opening files; read a big file in parts; run the checks once, at the end. "
    "A new file goes where the layout already allows one - src/, tests/, tools/, config/, "
    "docs/<numbered>/, scratch/, data/ - and nowhere else; a new top-level folder is the "
    "owner's call. Nothing you write may grow what the next session reads at startup. "
    "One commit per concern. The session cannot end with a stray file, so do not make one."
)


NL = chr(10)     # a newline that survives being written into this file

# The corpus. Kept here, in the repo, so the protection is tested by the thing it
# protects - in its own test suite and at its own gate, with no preset anywhere. Every
# line is something that got through at some point.
REFUSE_SHELL = (
    ("quoted redirect", 'echo hi > "NOTES.md"', "NOTES.md"),
    ("single-quoted redirect", "echo hi > 'NOTES.md'", "NOTES.md"),
    ("clobber redirect", "echo hi >| NOTES.md", "NOTES.md"),
    ("append to a new root file", "echo hi >> NOTES.md", "NOTES.md"),
    ("tee", "echo hi | tee NOTES.md", "NOTES.md"),
    ("tee append", "echo hi | tee -a NOTES.md", "NOTES.md"),
    ("touch", "touch NOTES.md", "NOTES.md"),
    ("mkdir", "mkdir -p junk", "junk"),
    ("quoted maker argument", 'mkdir "junk"', "junk"),
    ("cp to a new folder", "cp src/x.py junk/x.py", "junk/x.py"),
    ("mv to the root", "mv src/x.py CORE.py", "CORE.py"),
    ("dd of=", "dd if=/dev/zero of=NOTES.md bs=1 count=1", "NOTES.md"),
    ("download", "curl -s http://x -o got.json", "got.json"),
    ("second segment", "git status && touch NOTES.md", "NOTES.md"),
    ("newline separated", "git status" + NL + "touch NOTES.md", "NOTES.md"),
    ("traversal out of scratch", "echo hi > scratch/../NOTES.md", "NOTES.md"),
    # attack round 11: a redirect sign with no space before it, and a command whose output is sent somewhere
    ("a redirect glued to a word", "echo hi>NOTES.md", "NOTES.md"),
    ("an append glued to a word", "echo hi>>NOTES.md", "NOTES.md"),
    ("a redirect glued to a quoted word", '"echo" "hi">NOTES.md', "NOTES.md"),
    ("a redirect after an escaped space", "echo a" + chr(92) + " >NOTES.md", "NOTES.md"),
    ("both outputs glued to a word", "echo hi&>NOTES.md", "NOTES.md"),
    ("cp whose output goes to a file", "cp src/x.py CORE.py > scratch/log", "CORE.py"),
    ("mv whose errors go to a file", "mv src/x.py CORE.py 2>scratch/log", "CORE.py"),
)
ALLOW_SHELL = (
    ("ordinary work", "git status --porcelain"),
    ("to /dev/null", "python tools/check.py > /dev/null"),
    ("into scratch", "echo hi > scratch/notes.txt"),
    ("a redirect sign inside quotes", 'echo "see>NOTES.md" > scratch/notes.txt'),
    ("an escaped redirect sign", "echo see" + chr(92) + ">NOTES.md > scratch/notes.txt"),
    ("errors sent to the output, glued", "python tools/check.py 2>&1"),
    ("output sent to the errors, glued", "echo hi>&2"),
    ("a pipeline", "grep -rn mkdir src/ | head -3"),
    ("a commit message naming cp and mv", "git commit -m 'stop cp and mv making a mess'"),
    ("a heredoc body naming makers",
     "git commit -F - <<'MSG'" + NL + "fix: mkdir junk, touch X" + NL + "MSG"),
    ("sed on a file", "sed -i 's|a|b|' README.md"),
)
OPAQUE_SHELL = (("patch", "patch -p1 < x.patch"), ("git apply", "git apply x.patch"))
# A relative path lands under the folder the shell is in, and a `cd` in the command moves it. Judged from the
# repo root instead, `touch a.txt` in scratch/ was refused and `touch ../NOTES.md` from there was let through.
FOLDER_SHELL = (   # (what, the shell's folder, the command, where it lands: None = not in this repo, or not known)
    ("a new file in the folder the shell is in", "src/pkg", "touch part.py", "src/pkg/part.py"),
    ("a redirect in the folder the shell is in", "scratch", "echo hi > a.txt", "scratch/a.txt"),
    ("a new folder in the folder the shell is in", "src", "mkdir -p pkg2", "src/pkg2"),
    ("up and out of scratch to the root", "scratch", "touch ../NOTES.md", "NOTES.md"),
    ("two levels up to the root", "src/pkg", "echo hi > ../../NOTES.md", "NOTES.md"),
    ("cd, then a new file there", "", "cd src/pkg && touch part.py", "src/pkg/part.py"),
    ("cd into scratch, then up to the root", "", "cd scratch && touch ../NOTES.md", "NOTES.md"),
    ("cd twice", "", "cd src; cd pkg; mkdir deep", "src/pkg/deep"),
    ("a cd in brackets ends with them", "", "(cd scratch && touch a.txt); touch NOTES.md", "NOTES.md"),
    ("cd -, back where the shell was", "", "cd scratch && cd - && touch NOTES.md", "NOTES.md"),
    ("pushd, then popd back", "", "pushd scratch && touch a.txt && popd && touch NOTES.md", "NOTES.md"),
    ("cd to somewhere the text does not say", "", 'cd "$ELSEWHERE" && touch NOTES.md', None),
    ("a full path, whatever folder the shell is in", "scratch", "touch " + ROOT.as_posix() + "/NOTES.md", "NOTES.md"),
) + ((("a drive written the Git Bash way", "scratch",
       "touch /" + ROOT.drive[:1].lower() + ROOT.as_posix()[2:] + "/NOTES.md", "NOTES.md"),) if ROOT.drive[1:] == ":" else ())
INSIDE = ("src/pkg/core.py", "tests/test_pkg.py", "tools/check.py", "config/x.toml",
          "docs/30-reference/terms.md", "scratch/anything", "data/raw/f.csv") + (
          ("README.md", "CLAUDE.md", ".gitattributes") if PROFILE == "seed" else ())
OUTSIDE = ("NOTES.md", "junk/x.py", "docs/loose.md", "src", "x/y/z.txt")
READS = (  # (path, size, ranged, must refuse)
    (SELF, 21_000, False, True),
    (SELF, 21_000, True, False),
    ("src/pkg/big.py", 50_000, False, True),
    ("src/pkg/big.py", 50_000, True, False),
    ("README.md", 3_000, False, False),
    ("docs/scan.pdf", 90_000, False, False),
)


def self_check() -> list:
    """Run the corpus against this guard's own logic. Empty list means it still works."""
    problems = []
    for label, command, expected in REFUSE_SHELL:
        landed = [target_relative(target) for target in shell_targets(command)]
        if expected not in landed:
            problems.append("shell no longer catches " + label)
    for label, command in ALLOW_SHELL:
        caught = [relative for relative in
                  (target_relative(target) for target in shell_targets(command))
                  if relative is not None and not inside_layout(relative)]
        if caught or opaque_writer(command):
            problems.append("false positive on " + label + ": " + str(caught))
    for label, command in OPAQUE_SHELL:
        if not opaque_writer(command):
            problems.append("no longer refuses the opaque writer " + label)
    for label, folder, command, lands in FOLDER_SHELL:
        if lands not in [target_relative(target) for target in shell_targets(command, ROOT / folder)]:
            problems.append("shell no longer follows the folder a command runs in: " + label)
    for relative in INSIDE:
        if not inside_layout(relative):
            problems.append("layout now rejects " + relative)
    for relative in OUTSIDE:
        if inside_layout(relative):
            problems.append("layout now allows " + relative)
    if startup_allowance("CLAUDE.md") is None or startup_allowance("src/pkg/x.py") is not None:
        problems.append("the startup budget no longer applies to the right files")
    for relative, size, ranged, refuse in READS:
        if (read_refusal(relative, size, ranged) is not None) != refuse:
            problems.append(("read no longer refused: " if refuse else "read now refused: ")
                            + relative + (" ranged" if ranged else " whole"))
    return problems


def stamped() -> str:
    path = ROOT / STAMP
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


def actual_hash() -> str:
    import hashlib

    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def globs(relative: str) -> list:
    path = ROOT / relative
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]


def layout() -> tuple:
    return tuple(LAYOUT) + tuple(globs(EXTRA_LAYOUT))


def matches(relative: str, pattern: str) -> bool:
    if fnmatch.fnmatch(relative, pattern):
        return True
    return pattern.endswith("/**") and relative.startswith(pattern[:-3] + "/")


def inside_layout(relative: str) -> bool:
    """In GithubMaster a new file may go anywhere (Max, 2026-11-27: he never asked for new files to be blocked here).
    Seed and project workspaces keep their layouts. The other GithubMaster rules (big reads, protected paths,
    startup growth) are unchanged."""
    if PROFILE == "master":
        return True
    return any(matches(relative, pattern) for pattern in layout())


def deny(reason: str) -> int:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    return 0


def own_handoff(relative: str, session: str, exists: bool) -> bool:
    """The one main-folder file a GithubMaster session may edit: the handoff note cache.handoff already started for
    this same session, in GHM_HANDOFF_DIR. Found 2026-12-02: the hook started the note in the main folder and asked the
    session to fill it, and this guard refused the edit, so every note stayed blank. A note's name carries its
    session's first 8 hex digits, so no session can fill (or overwrite) another's, and the hook must have made it."""
    folder = (os.environ.get("GHM_HANDOFF_DIR") or "").strip("/")
    sid = re.sub(r"[^0-9a-f]", "", (session or "").lower())[:8]
    return bool(exists and folder and sid and not os.path.isabs(folder)
                and re.fullmatch(re.escape(folder) + r"/\d{4}-\d{2}-\d{2}_\d{4}_" + sid + r"_handoff\.md", relative))


# ------------------------------------------------------------------ session start


def newest_handoff():
    for folder in HANDOFFS:
        notes = sorted((ROOT / folder).glob("*.md")) if (ROOT / folder).is_dir() else []
        if notes:
            return notes[-1]
    return None


def clip(path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text.encode("utf-8")) <= CAP:
        return text
    return text[:CAP] + "\n[cut at " + str(CAP) + " bytes; the rest is in " + path.name + "]"


def startup_load(override=None) -> int:
    override = override or {}
    total = 0
    claude = ROOT / "CLAUDE.md"
    total += override.get("CLAUDE.md", claude.stat().st_size if claude.is_file() else 0)
    readme = ROOT / "README.md"
    total += min(override.get("README.md", readme.stat().st_size if readme.is_file() else 0), CAP)
    note = newest_handoff()
    if note is not None:
        key = note.relative_to(ROOT).as_posix()
        total += min(override.get(key, note.stat().st_size), CAP)
    return total


def start() -> int:
    out = [RULES]
    readme = ROOT / "README.md"
    if readme.is_file():
        out.append("\n--- README.md ---\n" + clip(readme))
    note = newest_handoff()
    if note is not None:
        out.append("--- newest handoff: " + note.relative_to(ROOT).as_posix() + " ---\n" + clip(note))
    print("\n".join(out))
    return 0


# ------------------------------------------------------------------------ shell
# Strip what is not code before looking, and treat a word as a command only where a
# command can start. Without both, a commit message mentioning "cp, mv, mkdir" is read
# as three commands - and a guard that fires on a commit message teaches a session to
# work around it.

HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*['\"]?(\w+)['\"]?")      # never a here-string (<<<) (attack round 10)
WORD_BREAK = " \t\r\n;&|()<>"                    # what may come before a # that starts a comment
# where a scan of a heredoc stops, by the innermost open construct (see strip_heredocs)
HEREDOC_STOPS = {"": re.compile(r"[\\'\"`$()<#\n]"), "(": re.compile(r"[\\'\"`$()<#\n]"),
                 '"': re.compile(r"[\\\"`$]"), "((": re.compile(r"[()'\"`\\]"), "a(": re.compile(r"[()'\"`\\]"),
                 "{": re.compile(r"[{}()'\"`\\]")}
SPLIT = re.compile(r"\|\||&&|[;|\n]|(?<![>&])&(?![>&])")        # a lone & ends a command too: `serve & touch x` (attack round 11)
MAKERS = {"touch", "tee", "mkdir", "cp", "mv", "install", "unzip", "curl", "wget", "dd"}
TAKES_LAST = {"cp", "mv", "install"}
DOWNLOAD_FLAGS = {"-o", "-O", "--output", "--output-document"}
# Writers whose target cannot be known from the command text. Refused outright: use the
# editing tools, which the guard can see. The alternative is pretending to check them.
OPAQUE = {"patch", "dd"}
OPAQUE_GIT = {"apply", "checkout-index"}
NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}
SAME_LINE_WORD = re.compile(r"[^\S\n]*(\w+)[^\S\n]*(?=\n|\Z)")   # the rest of a line that is one word (attack round 10)


def strip_heredocs(command: str) -> str:
    """Drop heredoc operators and their bodies, where the shell reads them as heredocs.

    A commit message is not a command, and used to parse as seven. The operator goes with its body, and the rest of
    the operator's line is kept (`cat <<E > out.txt` keeps its redirect: attack round 11). The text is read
    once from its start, and a stack keeps the constructs still open: double quotes, `$(`, `((` and `$((`, `${`. A
    `<<` inside single quotes, double quotes, a comment (a # that starts a word), `(( ))`, `$(( ))` or `${ }` is text,
    and so is a here-string (`<<<`). Outside those, the operator is a heredoc when a line after it is the word alone:
    the body runs from the next line outside quotes to that line, and the search goes on after it. The state after a
    body is the state before it. `cat <<E "` is a heredoc whose body follows the quote's close. "The word alone" is
    the shell's rule: the line is the word and nothing else, only `<<-` lets tabs stand before it, and a CR before
    the line end belongs to the line end. Until attack
    round 19 a line that was the word once its blanks were cut closed a body, so an indented `  EOF` inside a body
    ended it early, and a quote on the body's next lines hid the commands after the real end.
    Anything the scan does not model (a backtick, `$'`, a `)` with nothing open, a quote inside `(( ))`) stops it: the
    rest of the text is returned as it is, so a body can be seen as text but never hidden (attack round 11: `echo
    "a <<EOF"` and a `# see <<EOF` hid the writes on the lines after them). An operator with no closing line is no
    heredoc, and nothing after it is hidden (attack round 10). A word on the operator's own line closes it with an
    empty body, as it always did. Each character is looked at once: the scan jumps between the characters that
    matter, and a body is read once. Splitting what was left again for each heredoc held the guard 13 s on a command
    of 240,000 characters with 20,000 heredocs.
    """
    size = len(command)
    ends, last, start = [], ({}, {}), 0     # where each line ends; where the last line that is each word starts:
    for whole in command.split(NL):          # the line as it is (for `<<`), and with its leading tabs gone (for `<<-`)
        line = whole[:-1] if whole.endswith("\r") else whole       # a line end of CR LF is a line end
        last[0][line] = start
        last[1][line.lstrip("\t")] = start
        start += len(whole) + 1
        ends.append(start - 1)              # the last line's entry is the end of the text: no newline after it
    kept, at, cursor, taken, i = [], 0, 0, False, 0
    stack, pending = [""], None         # the open constructs, innermost last; the operator whose body comes next
    while i < size:
        top = stack[-1]
        found = HEREDOC_STOPS[top].search(command, i)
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
            if top in ("", "(") and (j == 0 or command[j - 1] in WORD_BREAK):
                end = command.find(NL, j)
                i = size if end < 0 else end
        elif char == "<":
            if top not in ("", "(") or nxt != "<" or pending is not None or command[j + 2:j + 3] == "<" or \
                    (j and command[j - 1] == "<"):
                continue
            operator = HEREDOC.match(command, j)
            if operator is None:
                continue
            while ends[cursor] < operator.end():            # the searches only move on, so the cursor does too
                cursor += 1
            word, quotes, line_end = operator.group(1), operator.group(0)[2:], ends[cursor]
            dash = quotes[:1] == "-"
            rest = SAME_LINE_WORD.match(command, operator.end())      # anchored: no copy of the rest of a long line
            if rest and rest.group(1) == word:                       # the word on the operator's own line closes it
                kept += [command[at:j], NL]
                taken, at = True, min(size, line_end + 1)
                i = at
                continue
            if last[dash].get(word, -1) <= line_end or quotes.count("'") % 2 or quotes.count('"') % 2:
                continue                                    # no line after it is the word alone, or a quote is open
            pending, i = (j, operator.end(), word, dash), operator.end()
        elif char == NL and pending is not None:           # the operator's line is over: its body starts here
            op_start, op_stop, word, dash = pending
            pending = None
            begin = j + 1
            if last[dash].get(word, -1) < begin:
                continue
            close = begin
            while True:
                stop = command.find(NL, close)
                stop = size if stop < 0 else stop
                text = command[close:stop - 1] if stop > close and command[stop - 1] == "\r" else command[close:stop]
                if (text.lstrip("\t") if dash else text) == word:
                    break
                close = stop + 1
            kept += [command[at:op_start], command[op_stop:j], NL]
            taken, at = True, min(size, stop + 1)
            i = at
    tail = command[at:]
    return "".join(kept) + (tail.rstrip(NL) if taken else tail)      # the old splitlines dropped these


# A piece of a word (a quoted string, an escaped character, a run of plain characters) with a redirect sign right after
# it. The sign is an operator there too: `echo hi>out.txt` makes the file (attack round 11).
GLUED = re.compile(r"""(?:(?<=\s)|^)#[^\n]*|('[^']*'|"(?:[^"\\]|\\.)*"|\\.|[^\s>&'"\\]+)(&?>)?""", re.S)


def tokens(segment: str) -> list:
    """Shell-aware split. shlex unquotes, so a quoted redirect target survives and a
    quoted sentence stays one token - which can never start a command.
    A redirect sign glued to the word before it is set apart first (`echo hi>f`, `a\\ >f`, `"a">f`): the shell reads
    an operator there, and shlex alone gave one word, so the guard never saw the file. Quoted text is taken whole, so a
    sign inside quotes stays text; a digit alone before the sign is the sign's own (`2>err`). One pass.
    shlex builds a word one character at a time: one word of 400,000 characters takes 2 s here (measured in attack
    round 10's fixes). hookkit.shell_words is the one-pass splitter with the same answers; this file is installed
    alone, so it cannot call it, and a copy here is a twin only the owner allows (config/twins-allowed.txt)."""
    if ">" in segment or "#" in segment:    # and a # where a word can start is a comment: `cp a b  # keep it` copied to "it"
        segment = GLUED.sub(lambda m: "" if m.group(1) is None else m.group(0) if not m.group(2) or (
            m.group(1).isdigit() and len(m.group(1)) == 1 and (m.start() == 0 or m.string[m.start() - 1].isspace()))
            else m.group(1) + " " + m.group(2), segment)
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def redirect_targets(words: list, own=None) -> list:
    """Targets of > >> >| &> >& . Only an operator token counts, never a quoted sentence. `own`, when given, is filled
    with the command's own words: every word but the signs and what they take, wherever those stand (`cp a b > log`
    and `> log cp a b` copy to b: with `log` counted as an argument, b was never judged). `>&f` makes f; `2>&1` and
    `>&-` make nothing; what a `<` or a `<<<` takes is read, not made, and is no argument either."""
    found, takes = [], None                 # takes: what the next word is to the sign before it (">", ">&" or "<")
    for word in words:
        sign = re.fullmatch(r"[\d&]?>>?\|?(&?)(.*)", word, re.S)
        reads = re.fullmatch(r"\d?<{1,3}(.*)", word, re.S)
        if takes is not None or (sign and sign.group(2)):
            both, target = (takes == ">&", word) if takes is not None else (bool(sign.group(1)), sign.group(2))
            if takes != "<" and target not in NOWHERE and not (both and re.fullmatch(r"\d+-?|-", target)):
                found.append(target)
            takes = None
        elif sign:
            takes = ">" + sign.group(1)
        elif reads:
            takes = None if reads.group(1) else "<"
        elif own is not None:
            own.append(word)
    return found


def place(target: str, base):
    """Where a path written in a command is. Git Bash writes a drive as /c/..., and `~` is the home folder.
    A relative path lands under the folder the shell is in (`base`); when that folder is not known, nowhere
    that can be named: None."""
    target = os.path.expanduser(target) if target.startswith("~") else target
    drive = re.match(r"^/([A-Za-z])(?=/|$)", target) if os.name == "nt" else None
    path = Path(drive.group(1).upper() + ":" + (target[2:] or "/")) if drive else Path(target)
    return path if path.is_absolute() else None if base is None else base / path


def shell_targets(command: str, cwd=None) -> list:
    """Paths this command would create, as far as the text can say, each as the full path it lands at. A
    relative one lands under the folder the shell is in (`cwd`; the repo root when none is given), and a
    `cd` in the command moves that folder for what follows, until the bracket it sits in closes. After a
    `cd` the text does not spell out (a variable, `cd -`) the folder is not known, and a relative path comes
    back as None: it cannot be judged, so guard_bash refuses it and says to write the path in full.
    It reads commands as people and models write them; it is not a shell. A redirect sign counts where the shell
    reads one (glued to a word too, never inside quotes), a lone & ends a command, a # where a word can start is a
    comment, and a sign and its file are no arguments of the command (attack round 11, found by running real bash
    beside this function: of about 2,340 files bash made from 2,000 made-up commands, 125 were not named before
    these rules and 44 after). Not read, or named wrongly: a name the shell makes while it runs (a substitution, a
    variable, a glob), a quoted string that runs over a line with a sign glued to its end, a > written as text right
    before a real sign, and text built to hide a write. Where it cannot tell, it names more, not less."""
    found, base, held = [], Path(cwd) if cwd else ROOT, []
    before, trail = None, []              # where `cd -` goes back to, and what `popd` goes back through
    # `>|` is a redirect, not a pipe. Normalise it first or the splitter below cuts the
    # command in half and the target is lost.
    text = strip_heredocs(command or "").replace(">|", ">")
    for segment in SPLIT.split(text):
        segment = segment.strip()
        opened = len(segment) - len(segment.lstrip("( "))
        held += [base] * segment[:opened].count("(")          # a ( ... ) keeps its cd to itself
        words = []
        made = redirect_targets(tokens(segment.lstrip("({ ").rstrip(")} ")), words)     # words: the command's own, no sign and no file of one
        name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1] if words else ""
        plain = [word for word in words[1:] if not word.startswith("-")]
        if name in ("cd", "pushd", "popd"):
            spelled = name != "popd" and len(plain) == 1 and not re.search(r"[$`*?]", plain[0])
            there = (place(plain[0], base) if spelled else Path.home() if name == "cd" and not words[1:] else
                     before if words[1:] == ["-"] else trail.pop() if name == "popd" and trail else None)
            trail += [base] if name == "pushd" else []
            before, base = base, there
        elif name == "dd":
            made.extend(word[3:] for word in words if word.startswith("of="))
        elif name in TAKES_LAST:
            made.extend(plain[-1:] if len(plain) >= 2 else [])
        elif name in ("curl", "wget"):
            made.extend(value for flag, value in zip(words[1:], words[2:]) if flag in DOWNLOAD_FLAGS)
        elif name in ("touch", "mkdir", "tee"):         # tee writes every file it is given (only the first was judged)
            made.extend(plain)
        elif name in MAKERS:
            made.extend(plain[:1])
        found.extend(place(target, base) for target in made)
        for _ in range(min(len(held), segment[len(segment.rstrip(") ")):].count(")"))):
            base = held.pop()
    return found


def opaque_writer(command: str) -> str:
    """The command name if it can write anywhere without saying where, else ""."""
    for segment in SPLIT.split(strip_heredocs(command or "").replace(">|", ">")):
        words = []
        redirect_targets(tokens(segment.strip()), words)     # the command's own words: `> log patch -p1` is patch
        if not words:
            continue
        name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if name in OPAQUE:
            return name
        if name == "git" and len(words) > 1 and words[1] in OPAQUE_GIT:
            return "git " + words[1]
    return ""


def target_relative(target):
    """A shell target as a repo-relative path, or None if it is not in this repo, or where
    it lands is not known.

    guard_bash and self_check both go through here, so the corpus tests the path the
    guard actually takes rather than the raw text.
    """
    if target is None:
        return None
    candidate = Path(target)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    try:
        return candidate.resolve().relative_to(ROOT.resolve()).as_posix()   # both resolved: macOS /var is /private/var
    except (ValueError, OSError):
        return None


# ------------------------------------------------------------------ names freeze

RENAMES = "config/renames.txt"
FROZEN = ("loadout/", "workshop/", ".claude/")
DELETED = "(deleted)"


def listed_renames() -> set:
    path = ROOT / RENAMES
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    pairs = (line.split("->", 1) for line in lines if "->" in line and not line.strip().startswith("#"))
    return {(old.strip(), new.strip()) for old, new in pairs}


def is_listed(old: str, new: str) -> bool:
    """The exact pair is listed, or a listed folder pair covers it."""
    for was, now in listed_renames():
        if (was, now) == (old, new):
            return True
        if old.startswith(was + "/") and (now == DELETED and new == DELETED or new == now + old[len(was):]):
            return True
    return False


def frozen(relative: str) -> bool:
    return relative.startswith(FROZEN)


def names_advice(old: str, new: str) -> str:
    return ("`" + old + " -> " + new + "` is not in " + RENAMES + ": names under loadout/, workshop/ and .claude/ "
            "are frozen. Add `" + old + " -> " + new + "` to " + RENAMES + " (Max must agree to the name), then retry.")


def names_refusal(command: str, cwd=None):
    """Why a mv / git mv / rm -r / git rm is refused, or None. Only a TRACKED path under a frozen folder counts."""
    tracked = set(git("ls-files").splitlines())
    base = Path(cwd) if cwd else ROOT
    for segment in SPLIT.split(strip_heredocs(command or "")):
        words = []
        redirect_targets(tokens(segment.strip().lstrip("({ ").rstrip(")} ")), words)     # the command's own words
        if not words:
            continue
        name = words[0].rsplit("/", 1)[-1]
        if name == "cd" and len(words) == 2:
            base = place(words[1], base) or ROOT
            continue
        git_verb = words[1] if name == "git" and len(words) > 1 else ""
        verb = git_verb or name
        flags = [w for w in words[2 if git_verb else 1:] if w.startswith("-")]
        plain = [w for w in words[2 if git_verb else 1:] if not w.startswith("-")]
        recursive = any(f == "--recursive" or (not f.startswith("--") and re.search("[rR]", f)) for f in flags)
        if (name == "git" and verb in ("mv", "rm")) or name == "mv" or (name == "rm" and recursive):
            deleting = verb == "rm"
        else:
            continue
        def rel(word):
            return target_relative(place(word, base))
        sources, dest = (plain, None) if deleting else (plain[:-1], plain[-1] if plain else None)
        for word in sources:
            old = rel(word)
            if old is None or not frozen(old) or not (old in tracked or any(t.startswith(old + "/") for t in tracked)):
                continue
            new = DELETED
            if not deleting:
                new = rel(dest) or dest
                if len(sources) > 1 or (dest and (base / dest).is_dir()):
                    new = new + "/" + old.rsplit("/", 1)[-1]
            if not is_listed(old, new):
                return names_advice(old, new)
    return None


def names_staged():
    """Staged renames and deletes of frozen paths that are not listed: a list of (old, new).

    In a merge, a move the merged-in branch already made (its tree lacks the old name and holds the
    new one) is that branch's, checked when it was made: it is not counted again here."""
    out = git("diff", "--cached", "--name-status", "-M")
    theirs = set(git("ls-tree", "-r", "--name-only", "MERGE_HEAD").splitlines()) if git("rev-parse", "-q", "--verify", "MERGE_HEAD") else set()
    bad = []
    for line in out.splitlines():
        cols = line.split("\t")
        if cols[0].startswith("R") and len(cols) == 3:
            old, new = cols[1], cols[2]
        elif cols[0] == "D" and len(cols) == 2:
            old, new = cols[1], DELETED
        else:
            continue
        if theirs and old not in theirs and (new == DELETED or new in theirs):
            continue
        if frozen(old) and not is_listed(old, new):
            bad.append((old, new))
    return bad


def names_check() -> int:
    bad = names_staged()
    for old, new in bad:
        print(names_advice(old, new), file=sys.stderr)
    return 1 if bad else 0


def selftest() -> int:
    """The names freeze, in a throwaway git repo."""
    import shutil
    import tempfile

    global ROOT
    held, tmp, problems = ROOT, Path(tempfile.mkdtemp()), []
    def run(*args):
        return subprocess.run(("git",) + args, cwd=tmp, capture_output=True, text=True)
    def expect(label, got, want):
        if got != want:
            problems.append(label + ": got " + repr(got) + ", wanted " + repr(want))
    stripped = {
        'cat <<A\nx\nA\nls':
            'cat \nls',
        "a <<-'E'\n b\n\tE\nc <<E\nd\nE\ne\n\n":
            'a \nc \ne',
        "a <<-'E'\n b\n E \nc <<E\nd\nE\ne\n\n":        # blanks beside the word do not close a body (attack round 19): the
            'a \ne',                                    # first body runs to the next line that is E alone
        "cat <<E\n  E\nit's\nE\ngit mv loadout/a loadout/b":     # an indented word inside a body is body
            'cat \ngit mv loadout/a loadout/b',
        "cat <<E\n\tE\nx\nE\ny":                        # tabs before the word close only a `<<-`
            'cat \ny',
        "x <<-E\n\tb\n\tE\ny":                          # and there they do, with no bare E anywhere
            'x \ny',
        'x <<\nE\nbody\nE\ny':
            'x \ny',
        'x <<E\nnever closed':                  # no closing line: no heredoc, and nothing after it is hidden (round 10)
            'x <<E\nnever closed',
        'no heredoc here\n':
            'no heredoc here\n',
        'a <<A\nA\n\n\nb <<B\nB\n\nc <<A\nA\n\n':
            'a \n\n\nb \n\nc \n',
        'a <<A b <<B\nA\nB\nc':                         # the rest of the operator's line is kept (attack round 11)
            'a  b <<B\nB\nc',
        'a <<A\r\nx\r\nA\r\nb\r\nc <<B\r\nB\r\nd':      # the text keeps its CRs now (the old splitlines dropped them)
            'a \r\nb\r\nc \r\nd',
        'cat <<E > loadout/a.py\nbody\nE\n':            # the redirect on the operator's line is kept (attack round 11)
            'cat  > loadout/a.py\n',
        '(cat <<E )\nbody\nE\necho x':
            '(cat  )\necho x',
        # attack round 11: a `<<` in quotes, in a comment, in arithmetic or after a quote is text, so the lines after it stay
        'echo "a <<EOF"\necho pwned > out.txt\nEOF':
            'echo "a <<EOF"\necho pwned > out.txt\nEOF',
        "echo '<<EOF'\nmv loadout/a.py loadout/b.py\nEOF\n":
            "echo '<<EOF'\nmv loadout/a.py loadout/b.py\nEOF\n",
        '# see <<EOF\ntee /etc/shadow\nEOF':
            '# see <<EOF\ntee /etc/shadow\nEOF',
        'echo $((1<<N))\ncp a b\nN\n':
            'echo $((1<<N))\ncp a b\nN\n',
        '((x = 1<<2))\ncp a b\n2\n':
            '((x = 1<<2))\ncp a b\n2\n',
        'cat <<"EOF"\nbody\nEOF\necho x > o':           # a quoted delimiter is a real heredoc
            'cat \necho x > o',
        'echo a#b <<EOF\nbody\nEOF\necho x':            # a # inside a word is no comment: a real heredoc
            'echo a#b \necho x',
        'echo \\" <<EOF\nbody\nEOF\necho x':            # an escaped quote does not open quotes: a real heredoc
            'echo \\" \necho x',
        'echo "x" | cat <<EOF\nbody\nEOF\necho x':      # a closed quoted string before the operator: a real heredoc
            'echo "x" | cat \necho x',
        'x="$(cat <<\'EOF\'\nbody\nEOF\necho x > out\n)"':   # a heredoc inside $( ) inside double quotes
            'x="$(cat \necho x > out\n)"',
        'echo "$(echo "a <<E")" ; echo z\nmv a b':     # a quoted `<<` inside a substitution: nothing taken out
            'echo "$(echo "a <<E")" ; echo z\nmv a b',
        'echo `date`\ncat <<E > loadout/x\nbody\nE':   # a backtick is not modelled: the rest is kept as it is
            'echo `date`\ncat <<E > loadout/x\nbody\nE',
        "echo $'a' <<EOF\nmv x y\nEOF":                # `$'` is not modelled: the rest is kept as it is
            "echo $'a' <<EOF\nmv x y\nEOF",
        'echo ${x:-1<<E}\nmv a b\nE':                  # a `<<` in ${ } is text
            'echo ${x:-1<<E}\nmv a b\nE',
        'x <<E\nE\ny <<A A \nz':
            'x \ny \nz',
        'x <<E\nE\ny <<A\nA\nz <<B\nB':
            'x \ny \nz \n',
        'x <<E\nE\ny <<A\n A \nz <<B\nB':                # ` A ` is not A alone: no heredoc there, and nothing hidden
            'x \ny <<A\n A \nz \n',
        'cat <<< hi\ngit mv loadout/a loadout/b':      # a here-string is no heredoc (attack round 10)
            'cat <<< hi\ngit mv loadout/a loadout/b',
        'cat <<< hi\nx\nhi\ngit mv loadout/a loadout/b':
            'cat <<< hi\nx\nhi\ngit mv loadout/a loadout/b',
        'cat <<E\nnever closed\ngit mv loadout/a loadout/b':
            'cat <<E\nnever closed\ngit mv loadout/a loadout/b',
        'echo $((1 << n))\ncp a b':
            'echo $((1 << n))\ncp a b',
    }
    for command, want in stripped.items():       # what the first version of strip_heredocs gave for each, written out
        expect("strip_heredocs " + repr(command), strip_heredocs(command), want)
    # attack round 11: a redirect sign glued to a word is an operator; inside quotes it is text; the sign and its
    # target are not the command's own arguments (`cp a b > log` copies to b). What real bash wrote is wanted here.
    back = chr(92)
    for command, want in (("echo hi>f", ["f"]), ("echo hi>>f", ["f"]), ('"echo" "hi">f', ["f"]), ("echo a" + back + " >f", ["f"]),
                          ("echo hi&>f", ["f"]), ("echo $(date)>f", ["f"]), ("echo a->f", ["f"]), ("echo hi 2>f", ["f"]),
                          ('echo "a>f"', []), ("echo 'a>f' c", []), ("echo a" + back + ">f", []), ("echo hi 2>&1", []), ("echo hi>&2", []),
                          ("echo hi>/dev/null", []), ("cp a b > log", ["log", "b"]), ("cp a b>log", ["log", "b"]),
                          ("mv a b 2>log", ["log", "b"]), ("mv > log a b", ["log", "b"]), ("touch a > log b", ["log", "a", "b"]),
                          ("tee a > log", ["log", "a"]), ("tee a b", ["a", "b"]), ("> log cp a b", ["log", "b"]), ("cp a b < in", ["b"]),
                          ("tee a b <<< w", ["a", "b"]), ("sort <in >out", ["out"]), ("serve & touch x", ["x"]),
                          ("echo a && touch b & touch c", ["b", "c"]), ("echo >f 2>&1 &", ["f"]), ("echo x >&f", ["f"]),
                          ("echo x >& f", ["f"]), ("echo x >&-", []), ("echo x 2>&1 >&2", []),
                          ("cp a b  # keep it", ["b"]), ("cp a b#c", ["b#c"]), ("echo x > f # > g", ["f"]), ("# > f", []),
                          ("echo '# not' > f", ["f"]), ('cp a "b"#c', ["b#c"]), ("echo a#b > f", ["f"])):
        expect("the files made by " + repr(command), [made.name for made in shell_targets(command, tmp)], want)
    expect("patch behind a redirect is still the writer that cannot be judged", opaque_writer("> log patch -p1 < x.patch"), "patch")
    import time

    def seconds(call):
        began = time.process_time()
        call()
        return time.process_time() - began
    for call, piece in ((strip_heredocs, "cat <<A" + NL + "x" + NL + "A" + NL), (strip_heredocs, "A" + NL + "<<A "),
                        (strip_heredocs, "<<A" + NL + NL + NL), (strip_heredocs, "<<A" + NL), (strip_heredocs, "<<A "),
                        (strip_heredocs, "<<A" + NL + "x" + NL),
                        # attack round 11: quotes, comments, arithmetic and a substitution in quotes, each over the whole text
                        (strip_heredocs, '"a"' + NL), (strip_heredocs, '"' + NL), (strip_heredocs, "'" + NL),
                        (strip_heredocs, "# <<A" + NL), (strip_heredocs, "$(( 1 << 2 ))" + NL), (strip_heredocs, "((" + NL),
                        (strip_heredocs, "$(" + NL), (strip_heredocs, "$(cat <<A" + NL + "x" + NL + "A" + NL + ")" + NL),
                        (strip_heredocs, '"$(cat <<A' + NL + "x" + NL + "A" + NL + ')"' + NL), (strip_heredocs, "${" + NL),
                        (strip_heredocs, "(" + NL), (strip_heredocs, "x <<A " + "'" + NL + "A" + NL),
                        # attack round 11: a redirect sign glued to a word, a quoted word, an escape (many short words:
                        # shlex is slow by the long word only, and that cost is written in tokens())
                        (tokens, "a>b "), (tokens, "'a'>b "), (tokens, chr(92) + "a>b "), (tokens, "2>b "), (tokens, "a "),
                        (tokens, '"' + chr(92) + '" '), (tokens, "a #b" + NL), (tokens, "# ")):
        long_text = piece * (400_000 // len(piece))         # growth, not seconds (attack round 10): 400,000 against 100,000
        took = seconds(lambda: call(long_text))
        if took > 0.3:
            short_text = piece * (100_000 // len(piece))
            short = seconds(lambda: call(short_text))
            if took > 8 * short:
                took = min(took, seconds(lambda: call(long_text)))
                if took > 0.3 and took > 8 * short:
                    problems.append(f"{call.__name__} took {took:.2f} s on 400,000 characters of {piece[:12]!r} and "
                                    f"{short:.3f} s on 100,000: the cost is not in step with the text")
    try:
        run("init", "-q")
        for relative in ("loadout/a.py", "loadout/old/b.py", "workshop/w.py"):
            (tmp / relative).parent.mkdir(parents=True, exist_ok=True)
            (tmp / relative).write_text(relative + "\n")       # each its own text: git pairs renames by content
        run("add", "-A")
        run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")
        (tmp / "scratch").mkdir()
        (tmp / "scratch/s.txt").write_text("x\n")
        (tmp / "loadout/new.py").write_text("x\n")          # untracked
        (tmp / "config").mkdir()
        ROOT = tmp
        expect("git mv of a tracked file", names_refusal("git mv loadout/a.py loadout/z.py") is not None, True)
        expect("a here-string does not hide a move", names_refusal("cat <<< hi\ngit mv loadout/a.py loadout/z.py") is not None, True)
        expect("an unclosed heredoc does not hide a move", names_refusal("cat <<E\nx\ngit mv loadout/a.py loadout/z.py") is not None, True)
        expect("mv of a tracked file", names_refusal("mv workshop/w.py workshop/v.py") is not None, True)
        expect("rm -r refused", names_refusal("rm -r loadout/old") is not None, True)
        expect("rm -rf refused", names_refusal("rm -rf loadout/old") is not None, True)
        expect("git rm refused", names_refusal("git rm loadout/a.py") is not None, True)
        expect("untracked free", names_refusal("mv loadout/new.py loadout/n2.py"), None)
        expect("scratch free", names_refusal("rm -rf scratch"), None)
        expect("plain rm of a tracked file is not this guard's", names_refusal("rm loadout/a.py"), None)
        expect("the advice names config/renames.txt", RENAMES in (names_refusal("git mv loadout/a.py loadout/z.py") or ""), True)
        (tmp / RENAMES).write_text("loadout/a.py -> loadout/z.py\nloadout/old -> (deleted)\n")
        expect("listed move allowed", names_refusal("git mv loadout/a.py loadout/z.py"), None)
        expect("listed move allowed with its output sent to a file (the file was taken for where the move goes)",
               names_refusal("git mv loadout/a.py loadout/z.py > scratch/log"), None)
        expect("listed move allowed with its errors sent to a file, glued", names_refusal("git mv loadout/a.py loadout/z.py 2>scratch/log"), None)
        expect("other target still refused", names_refusal("git mv loadout/a.py loadout/q.py") is not None, True)
        expect("listed folder delete allowed", names_refusal("rm -rf loadout/old"), None)
        (tmp / RENAMES).unlink()
        run("mv", "loadout/a.py", "loadout/z.py")
        run("rm", "-q", "workshop/w.py")
        expect("staged unlisted fails", sorted(names_staged()), [("loadout/a.py", "loadout/z.py"), ("workshop/w.py", DELETED)])
        (tmp / RENAMES).write_text("loadout/a.py -> loadout/z.py\nworkshop/w.py -> (deleted)\n")
        expect("staged listed passes", names_staged(), [])
        expect("names_check exit", names_check(), 0)
        (tmp / RENAMES).unlink()
        commit = ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m")
        run(*commit, "moves")
        run("branch", "-f", "moved")
        run("checkout", "-q", "-b", "side", "HEAD~1")
        (tmp / "workshop/side.txt").write_text("x\n")
        run("add", "-A")
        run(*commit, "side")
        run("merge", "-q", "--no-commit", "--no-ff", "moved")
        expect("merge: in a merge", bool(git("rev-parse", "-q", "--verify", "MERGE_HEAD")), True)
        expect("merge: the other branch's moves are not counted", names_staged(), [])
        run("mv", "loadout/old/b.py", "loadout/old/c.py")
        expect("merge: a move of our own still fails", names_staged(), [("loadout/old/b.py", "loadout/old/c.py")])
    finally:
        ROOT = held
        shutil.rmtree(tmp, ignore_errors=True)
    # the session's own handoff note is the one main-folder edit allowed; another session's, or one not yet made, is not
    held_dir = os.environ.get("GHM_HANDOFF_DIR")
    os.environ["GHM_HANDOFF_DIR"] = "workshop/vaults/perm handoffs"
    note = "workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md"
    expect("own handoff note", own_handoff(note, "8bb5a5b4-8e5d-5735", True), True)
    expect("another session's note", own_handoff(note, "11111111-2222", True), False)
    expect("a note the hook never made", own_handoff(note, "8bb5a5b4-8e5d-5735", False), False)
    expect("a note in another folder", own_handoff("loadout/2026-12-02_0250_8bb5a5b4_handoff.md", "8bb5a5b4", True), False)
    expect("another file in the folder", own_handoff("workshop/vaults/perm handoffs/x.md", "8bb5a5b4", True), False)
    os.environ.pop("GHM_HANDOFF_DIR")
    expect("no handoff folder set", own_handoff(note, "8bb5a5b4", True), False)
    if held_dir is not None:
        os.environ["GHM_HANDOFF_DIR"] = held_dir
    for problem in problems:
        print("FAIL " + problem)
    print("guard selftest: " + ("FAILED, " + str(len(problems)) + " problem(s)" if problems else "ok"))
    return 1 if problems else 0


def guard_bash(command: str, cwd=None) -> int:
    """`cwd` is the folder the shell is in, which Claude Code hands over and a `cd` moves: a relative path
    is judged where it will really land, not as if every command ran at the repo root."""
    opaque = opaque_writer(command)
    if opaque:
        return deny("`" + opaque + "` can write anywhere without saying where, so the guard "
                    "cannot check it. Use the editing tools, which it can see, or put the "
                    "output in scratch/ with an explicit path.")
    frozen_reason = names_refusal(command, cwd)
    if frozen_reason:
        return deny(frozen_reason)
    for target in shell_targets(command or "", cwd):
        if target is None:                # like the opaque writers: what cannot be read is not waved through
            return deny("this command makes a file by a relative path after a `cd` whose folder the "
                        "guard cannot read from the text (a variable, `cd -`), so it cannot tell where "
                        "the file lands. Write that path in full, or `cd` to a folder that is spelled out.")
        relative = target_relative(target)
        if relative is None:
            continue                      # outside this repo: not ours to police
        if (ROOT / relative).exists() or inside_layout(relative):
            continue
        return deny("this command would make " + relative + ", outside the layout this repo "
                    "allows. A new file goes in scratch/, or a folder the layout already names; "
                    "a new top-level folder is the owner's call.")
    return 0


# ------------------------------------------------------------------------ edits


def projected(tool: str, tool_input: dict, path) -> int:
    if tool == "Write":
        return len((tool_input.get("content") or "").encode("utf-8"))
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    edits = tool_input.get("edits") or [{"old_string": tool_input.get("old_string", ""),
                                         "new_string": tool_input.get("new_string", "")}]
    for edit in edits:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        if not old:
            text += new
        elif edit.get("replace_all"):
            text = text.replace(old, new)
        else:
            text = text.replace(old, new, 1)
    return len(text.encode("utf-8"))


def startup_allowance(relative: str):
    if relative == "CLAUDE.md":
        return CLAUDE_MD_BUDGET
    if relative == "README.md":
        return CAP
    note = newest_handoff()
    if HANDOFFS and relative.startswith(HANDOFFS[0] + "/") and relative.endswith(".md"):
        if note is None or relative >= note.relative_to(ROOT).as_posix():
            return CAP
    return None


def guard_edit(tool: str, tool_input: dict, path, relative: str, copy: bool = False, session: str = "") -> int:
    for pattern in globs(PROTECTED_LIST):
        if matches(relative, pattern):
            return deny(relative + " is in " + PROTECTED_LIST + " and may not be edited. If it "
                        "is genuinely wrong, say so and stop; the owner changes that list.")
    if MASTER and not copy and not own_handoff(relative, session, path.exists()) and subprocess.run(
            ["git", "-C", str(ROOT), "check-ignore", "-q", relative], capture_output=True).returncode != 0:
        # No lock and no "is another session live": those go stale. The main folder is simply never a session's to edit.
        return deny(relative + " is in GithubMaster's main folder, which no session edits (on 2026-11-17 sessions "
                    "writing in one folder overwrote each other). Work in your own copy. In " + ROOT.as_posix() + " run "
                    "`git worktree add .claude/worktrees/<name> -b <name>`, edit .claude/worktrees/<name>/" + relative
                    + " instead, commit there, then in " + ROOT.as_posix() + " run `git merge <name>`.")
    if not path.exists() and not inside_layout(relative):
        return deny(relative + " is a new file outside the layout this repo allows. Put it in "
                    + ("" if MASTER else "scratch/, or ") + "a folder the layout already names; a new top-level folder is "
                    "the owner's call.")
    allowance = startup_allowance(relative)
    if allowance is None:
        return 0
    was = path.stat().st_size if path.is_file() else 0
    will_be = projected(tool, tool_input, path)
    if will_be <= was:
        return 0
    before = was if relative == "CLAUDE.md" else min(was, CAP)
    after = will_be if relative == "CLAUDE.md" else min(will_be, CAP)
    if after <= before:
        return 0
    if after > allowance:
        return deny(relative + " is read into every session, and this takes it from " + str(was)
                    + " to " + str(will_be) + " bytes, past its " + str(allowance)
                    + "-byte budget. Every byte here is paid on every startup, forever. Cut "
                    "something else in the file, or ask the owner.")
    total = startup_load({relative: will_be})
    if total > STARTUP_BUDGET:
        return deny(relative + " would take what a session reads at startup to " + str(total)
                    + " bytes, past the " + str(STARTUP_BUDGET) + "-byte budget. Cut a startup "
                    "file first, or ask the owner.")
    return 0


# ------------------------------------------------------------------------- stop


def git(*args: str) -> str:
    done = subprocess.run(("git",) + args, cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def audit() -> list:
    """TRACKED files outside the layout.

    The sweep only sees new files, so a stray that got committed used to be invisible -
    and a repo's real mess is not one loose file, it is two hundred committed ones.
    """
    return sorted(path for path in git("ls-files").splitlines()
                  if path and not inside_layout(path.strip().strip('"')))


def sweep() -> list:
    """New files outside the layout. Ignored files never appear here."""
    stray = []
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        state, path = line[:2].strip(), line[3:].strip().strip('"')
        if state not in ("??", "A", "AM") or not path or path.endswith("/"):
            continue
        if not inside_layout(path):
            stray.append(path)
    return stray


def stop() -> int:
    stray = sweep() + audit()
    if stray:
        listed = "\n".join("  " + path for path in stray[:20])
        print(str(len(stray)) + " new file(s) outside the layout this repo allows:\n" + listed
              + "\nMove each one where it belongs, put it in scratch/, or delete it. A new "
              "top-level folder is the owner's call. The session cannot end while they are "
              "there.", file=sys.stderr)
        return 2
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    done = subprocess.run([sys.executable, "-B", "tools/check.py"], cwd=ROOT,
                          capture_output=True, text=True)
    if done.returncode != 0:
        tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-30:])
        print("tools/check.py failed (exit " + str(done.returncode) + "). Fix it before "
              "finishing, or say plainly in your final message that it still fails and why.\n"
              + tail, file=sys.stderr)
        return 2
    return 0


def read_refusal(relative: str, size: int, ranged: bool):
    """Why a Read is refused, or None. The guard is refused whole at any size: it is the
    largest file in the repo, a session never needs it, and its refusals explain themselves."""
    if ranged:
        return None
    if relative.lower() == SELF.lower():
        return ("this is the hook, about " + str(size // 4000 + 1) + "k tokens, and no task "
                "needs it whole: its refusals say what it wants. Search it, or read it with "
                "offset and limit.")
    if size > BIG and not relative.lower().endswith(WHOLE_OK):
        return (relative + " is " + str(size // 1000) + " KB, about " + str(size // 4000)
                + "k tokens. Search it, or read it with offset and limit.")
    return None


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    if "--names-staged" in sys.argv:
        return names_check()
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
    if "--start" in sys.argv:
        return start()
    if "--stop" in sys.argv:
        return stop()
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool == "Bash":
        return guard_bash(str(tool_input.get("command") or ""),     # a command that is not text crashed the guard: exit 1, guard off
                          event.get("cwd") if isinstance(event.get("cwd"), str) else None)
    try:
        path = Path(tool_input.get("file_path") or "").resolve()
        relative = path.relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0                      # not a file in this repo
    if tool in EDITING:               # ROOT is already the checkout that holds the file; a worktree's .git is a file
        return guard_edit(tool, tool_input, path, relative, copy=(ROOT / ".git").is_file(),
                          session=str(event.get("session_id") or ""))
    size = path.stat().st_size if path.is_file() else 0
    reason = read_refusal(relative, size, bool(tool_input.get("limit")))
    return deny(reason) if reason else 0


if __name__ == "__main__":
    sys.exit(main())
