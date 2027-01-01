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
                           cannot be read from the command (patch, git apply). Variables
                           the command sets (or the environment holds) are filled in; the
                           commands inside $(...) and `...` are read; `cp -t DIR`,
                           `curl --output=F` and `python -c` / a heredoc fed to python
                           (read with Python's parser) are seen. A path that cannot be
                           read (an unset variable, what $(...) prints) is refused. A relative
                           path is judged where it will land: under the folder the shell
                           is in, which a `cd` moves. Also read (red team, 2026-12-19):
                           a redirect glued to a word (`echo x>f`), eval, busybox, a
                           heredoc/here-string/echo/base64 -d fed to a shell, awk print >
                           and system(), ex/vim on a file, git checkout/restore/rm/mv paths,
                           tar/unzip members, what xargs is fed. A glob that fits a
                           protected file, and rm/mv/cp -r/rsync/git rm/find -delete of a
                           folder above one (`rm -r config`, `rm -rf .`), are refused; so
                           is opaque code (eval, xargs/find -exec writers, a shell fed
                           stdin, base64) when the command names a protected file.
                           Still a speed bump: `python script.py` can write anything,
                           and is allowed because forbidding it would forbid the work.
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
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

HERE = Path(__file__).resolve()
MASTER = HERE.parent.name == "layout"      # run where it lives, in GithubMaster: loadout/guards/layout/guard.py
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()),   # a worktree's .git is a file
            HERE.parents[3] if MASTER else HERE.parent)
SELF = HERE.relative_to(ROOT).as_posix()
PROFILE = "master" if MASTER else "project" if HERE.parent.name == "hooks" else "seed"
BIG = 40_000              # a Read over this must be searched or ranged instead
START_CAP = os.environ.get("GHM_START_CAP", "")   # a workspace may print less at startup (bytes, 400 at least)
CAP = max(400, int(START_CAP)) if START_CAP.isdigit() else 3_000   # how much of README / the handoff is printed at startup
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
# Where GithubMaster's own installers and presets put files under .claude/ (agents, bin, rules, skills, state, styles,
# ledger). A project set up by `ghm new` and then given a preset is not left with "strays" it never made (2026-12-11).
INSTALLED = (".claude/agents/*", ".claude/bin/*", ".claude/rules/**", ".claude/skills/**", ".claude/state/**",
             ".claude/output-styles/*", ".claude/ledger/**")
LAYOUTS = {
    "seed": (
        "README.md", "CLAUDE.md", "AGENTS.md", "LICENSE", "pyproject.toml",
        ".gitignore", ".gitattributes", ".mcp.json",
        "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
        "docs/README.md", "docs/*/**", "docs/*/*/**",
        "scratch/**", "data/**", ".claude/*", ".claude/hooks/*", ".git/**", *INSTALLED,
    ),
    "project": (
        "scratch/**", "data/derived/**", "data/raw/**", "data/records/**", "data/witness/**",
        "docs/*/**", "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
        "brain/**", ".claude/hooks/*", ".obsidian/*", "graphify-out/**", ".git/**", ".claude/preset.md",
        ".claude/preset.txt", *INSTALLED,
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
    ("redirect to a new top-level file", "cmd > newtoplevel.txt", "newtoplevel.txt"),
    ("both streams to a new file", "cmd &> newtoplevel.txt", "newtoplevel.txt"),
    ("dup-looking redirect to a named file", "cmd >& newtoplevel.txt", "newtoplevel.txt"),
)
ALLOW_SHELL = (
    ("ordinary work", "git status --porcelain"),
    ("to /dev/null", "python tools/check.py > /dev/null"),
    ("into scratch", "echo hi > scratch/notes.txt"),
    ("a pipeline", "grep -rn mkdir src/ | head -3"),
    ("a commit message naming cp and mv", "git commit -m 'stop cp and mv making a mess'"),
    ("a heredoc body naming makers",
     "git commit -F - <<'MSG'" + NL + "fix: mkdir junk, touch X" + NL + "MSG"),
    ("sed on a file", "sed -i 's|a|b|' README.md"),
    ("stderr to stdout", "cmd 2>&1"),
    ("stdout to stderr", "cmd >&2"),
    ("numbered dup", "cmd 1>&2"),
    ("closed descriptor", "cmd 2>&-"),
    ("stderr dropped", "cmd 2>/dev/null"),
    ("dup in a pipeline", "python tools/check.py 2>&1 | tail -5"),
)
# redirect_targets read straight: the files a command's words write, never a descriptor dup.
REDIRECT_WORDS = (
    ("2>&- closes a descriptor", ["cmd", "2>&-"], []),
    (">& then a name is a file", ["cmd", ">&", "new.txt"], ["new.txt"]),
    (">&name is a file", ["cmd", ">&new.txt"], ["new.txt"]),
    ("2>&1 is no file", ["cmd", "2>&1"], []),
    ("&> is a file", ["cmd", "&>", "new.txt"], ["new.txt"]),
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
    ("a full path, whatever folder the shell is in", "scratch", "touch " + shlex.quote(ROOT.as_posix() + "/NOTES.md"), "NOTES.md"),   # quoted when the path needs it (a space: 2026-12-04)
)
# Only where the root has a drive letter (Windows): kept apart so a count of the corpus every system runs reads the
# same everywhere (a Windows-only count needed its own surface snapshot, which went stale: 2026-12-13).
DRIVE_SHELL = ((("a drive written the Git Bash way", "scratch",
                 "touch " + shlex.quote("/" + ROOT.drive[:1].lower() + ROOT.as_posix()[2:] + "/NOTES.md"), "NOTES.md"),)
               if ROOT.drive[1:] == ":" else ())
FOLDER_SHELL += DRIVE_SHELL
INSIDE = ("src/pkg/core.py", "tests/test_pkg.py", "tools/check.py", "config/x.toml",
          "docs/30-reference/terms.md", "scratch/anything", "data/raw/f.csv") + (
          ("README.md", "CLAUDE.md", ".gitattributes") if PROFILE == "seed" else ())
# The master profile allows a new file anywhere (see inside_layout), so nothing is outside its layout.
OUTSIDE = () if PROFILE == "master" else ("NOTES.md", "junk/x.py", "docs/loose.md", "src", "x/y/z.txt")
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
    for label, words, expected in REDIRECT_WORDS:
        if redirect_targets(words) != expected:
            problems.append("redirect_targets wrong on " + label + ": " + str(redirect_targets(words)))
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


def matches(relative: str, pattern: str, crosses: bool = False) -> bool:
    """Whether a path fits a layout glob. `*` is one folder level and `**` one or more, as in a shell: fnmatch's `*`
    crossed `/`, so `loadout/*.py` let in loadout/a/b/c.py (2026-11-17). crosses=True keeps the old, wider reading:
    the protected list uses it, where a wider match is the safe side."""
    if crosses:
        return fnmatch.fnmatch(relative, pattern) or pattern.endswith("/**") and relative.startswith(pattern[:-3] + "/")
    return levels_fit(relative.split("/"), pattern.split("/"))


def levels_fit(parts: list, globs: list) -> bool:
    if not globs:
        return not parts
    if globs[0] == "**":
        return any(levels_fit(parts[cut:], globs[1:]) for cut in range(1, len(parts) + 1))
    return bool(parts) and fnmatch.fnmatch(parts[0], globs[0]) and levels_fit(parts[1:], globs[1:])


def inside_layout(relative: str) -> bool:
    """In GithubMaster a new file may go anywhere (Max, 2026-11-27: he never asked for new files to be blocked here).
    Seed and project workspaces keep their layouts. The other GithubMaster rules (big reads, protected paths,
    startup growth) are unchanged."""
    if PROFILE == "master":
        return True
    return any(matches(relative, pattern) for pattern in layout())


def deny(reason: str) -> int:
    # named like dupes.graph's "REFUSED (dupes.graph): ": on 2026-12-14 6 of 10 hook refusals in GithubMaster's
    # transcripts were this guard's and none said so, so no count of refusals per guard could find it
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "REFUSED (layout): " + reason}}))
    return 0


def own_handoff(relative: str, session: str, exists: bool) -> bool:
    """The one main-folder file a GithubMaster session may edit: the handoff note cache.handoff already started for
    this same session, in GHM_HANDOFF_DIR. Found 2026-12-02: the hook started the note in the main folder and asked the
    session to fill it, and this guard refused the edit, so every note stayed blank. A note's name carries its
    session's first 8 hex digits, so no session can fill (or overwrite) another's, and the hook must have made it."""
    folder = (os.environ.get("GHM_HANDOFF_DIR") or "").strip("/")
    sid = re.sub(r"[^0-9a-f]", "", (session or "").lower())[:8]
    # not os.path.isabs: on Windows that passes C:x and \\x (2026-12-13, the stack-line guard in applyGHM.py)
    outside = PureWindowsPath(folder).anchor or ".." in PurePosixPath(folder.replace("\\", "/")).parts
    return bool(exists and folder and sid and not outside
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


STALE_DAYS = 7     # a handoff older than this is named by its age and its body left out (from dawn.age)


def handoff_text(note, relative: str) -> str:
    age = int((time.time() - note.stat().st_mtime) // 86400)
    if age > STALE_DAYS:
        return ("--- newest handoff: " + relative + " ---\nhandoff " + str(age) + " day" + ("s" if age != 1 else "")
                + " old (stale); its body is left out. Read " + relative + " only if this task follows it.")
    return "--- newest handoff: " + relative + " ---\n" + clip(note)


def start() -> int:
    out = [RULES]
    readme = ROOT / "README.md"
    if readme.is_file():
        out.append("\n--- README.md ---\n" + clip(readme))
    note = newest_handoff()
    if note is not None:
        out.append(handoff_text(note, note.relative_to(ROOT).as_posix()))
    print("\n".join(out))
    return 0


# ------------------------------------------------------------------------ shell
# Strip what is not code before looking, and treat a word as a command only where a
# command can start. Without both, a commit message mentioning "cp, mv, mkdir" is read
# as three commands - and a guard that fires on a commit message teaches a session to
# work around it.

HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*['\"]?(\w+)['\"]?")
SPLIT = re.compile(r"\|\||&&|(?<![>&])&(?![>&])|[;|\n]")     # a lone & (background) ends a command too
MAKERS = {"touch", "tee", "mkdir", "cp", "mv", "install", "unzip", "curl", "wget", "dd", "ln"}
WRAPPERS = {"env", "command", "builtin", "exec", "sudo", "doas", "nice", "nohup", "time", "timeout", "busybox", "stdbuf", "setsid"}
ALWAYS_PROTECTED = ("config/checks.txt", "config/twins-allowed.txt", "config/do-not-edit.txt")   # Max's lists, whatever the list says
TAKES_LAST = {"cp", "mv", "install", "ln", "rsync"}
DOWNLOAD_FLAGS = {"-o", "-O", "--output", "--output-document"}
# Writers whose target cannot be known from the command text. Refused outright: use the
# editing tools, which the guard can see. The alternative is pretending to check them.
OPAQUE = {"patch", "dd"}
OPAQUE_GIT = {"apply", "checkout-index"}
NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}


def quoted(text: str, notes=None):
    """The stretches of a line inside quotes, as (start, end); None when one is never closed, so nothing was read right.
    `notes` is given the comments, the same way."""
    held, quote, start, i = [], "", 0, 0
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote != "'":
                i += 1
            elif c == quote[-1]:
                held.append((start, i))
                quote = ""
        elif c == "\\":
            i += 1
        elif c in "'\"":
            quote, start = "$'" if c == "'" and text[i - 1:i] == "$" else c, i      # $'it\'s': a backslash counts in there
        elif c == "#" and (i == 0 or text[i - 1] in " \t\n;|&("):
            end = text.find(NL, i)                       # a comment: an apostrophe in it opens nothing
            end = len(text) if end < 0 else end
            if notes is not None:
                notes.append((i, end))
            i = end
            continue
        i += 1
    return None if quote else held


def uncomment(text: str) -> str:
    """The line without its comments: `echo a # don't` and a write on the next line used to read as one quoted text."""
    notes = []
    if "#" not in text or quoted(text, notes) is None:
        return text
    for start, end in reversed(notes):
        text = text[:start] + text[end:]
    return text


def cuts_of(text: str) -> list:
    """Where one command ends and the next begins, as (start, end) of each sign. A ; | & inside quotes ends nothing when
    the command only holds the text (reads_as_text): `git commit -m "a > $b; c"` was read as a write to $b (2026-12-24).
    Any other command may run what it is handed (`su -c 'a; b'`), so there every sign counts, and so it does in a line whose
    quotes cannot be read or that pipes into something that runs its input: a refusal too many, never a write unseen."""
    found = [cut.span() for cut in SPLIT.finditer(text)]
    held = quoted(text) if found else None
    if not held:
        return found
    free, inside, k = [], [], 0
    for cut in found:
        while k < len(held) and held[k][1] < cut[0]:
            k += 1
        (free if k == len(held) or cut[0] < held[k][0] else inside).append(cut)
    if not inside:
        return found
    keep = []
    for start, stop in zip([0] + [end for _, end in free], [at for at, _ in free] + [len(text)]):
        words, _ = peel(tokens(text[start:stop].strip().lstrip("({ ").rstrip(")} ")))
        if start and text[start - 1] == "|" and text[start - 2:start] != "||" and runs_its_input(words):
            return found
        if not reads_as_text(words, text[start:stop]):
            keep.extend(cut for cut in inside if start <= cut[0] < stop)
    return sorted(free + keep)


# Commands whose quoted words are text to them, or are read by the guard on their own (a shell's -c and eval, python -c, awk).
TEXT_TAKERS = {"cat", "grep", "egrep", "fgrep", "rg", "wc", "ls", "head", "tail", "stat", "file", "echo", "printf", "diff", "cmp",
               "test", "[", "[[", "less", "more", "nl", "sort", "uniq", "cut", "tr", "jq", "sed", "cd", "mkdir", "touch", "rm", "cp", "mv", "tee",
               "eval", "awk", "gawk", "mawk", "nawk", "sh", "bash", "zsh", "dash", "ksh", "ash", "mksh"}
TEXT_VERBS = {"git": {"commit", "tag", "log", "grep", "show", "diff", "notes", "merge", "add", "status", "branch"},
              "gh": {"pr", "issue", "release", "api", "search", "run", "repo", "label"}}
SED_RUNS = re.compile(r"(?:^|[\s;{}/$!\d'\"])e(?:[\s;}'\"]|$)|[/|#,][gpiIm\d]*e[gpiIm\d]*(?:[\s;}'\"]|$)")   # sed's e command, s///e

PYTHON_RUNS = re.compile(r"system|popen|subprocess|spawn|exec|eval|getoutput|import_module|__import__", re.I)


def reads_as_text(words: list, segment: str) -> bool:
    """Whether a ; or > inside this command's quotes is only text. What $(...) or `...` in it runs is not."""
    if not words or "$(" in segment or "`" in segment:
        return False
    name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if name in TEXT_VERBS:
        return len(words) > 1 and words[1] in TEXT_VERBS[name] and not (name == "git" and any(w in ("-x", "--exec") for w in words))
    if name == "sed":
        return not SED_RUNS.search(segment)
    if PYTHON_RUN.fullmatch(name) and PYTHON_RUNS.search(segment):
        return False                                    # system("a; patch b"): a shell reads that text
    if PYTHON_RUN.fullmatch(name):
        return any(re.fullmatch(r"-\w*c", w) for w in words[1:4])      # a script may run the text it is given; -c is parsed
    if name in ("node", "nodejs"):
        code = words[2] if len(words) > 2 and words[1] in ("-e", "--eval", "-p", "--print", "-pe") else ""
        return bool(code) and not any(w.startswith("-") for w in words[3:]) and "'" + code + "'" in segment and plain_js(code)
    return name in TEXT_TAKERS


# What `node -e` code may do and still only read and print. It is a list of what is allowed, not of what is not: a name that
# reaches a file, a process or code made from text, in any other way than these, and the code is not plain.
JS_READS = re.compile(r"""\b(?:const|let|var)\s+fs\s*=\s*require\(\s*(['"])(?:node:)?fs\1\s*\)(?=\s*[;,])"""
                      r"""|(?:(?<![\w$.])fs|(?<![\w$.])require\(\s*(['"])(?:node:)?fs\2\s*\))\.(?:readFileSync|existsSync|readdirSync|statSync|lstatSync)(?=\()"""
                      r"""|(?<![\w$.])require\(\s*(['"])(?:[\w./@-]+\.json|(?:node:)?(?:path|os|util|url|assert))\3\s*\)"""
                      r"""|(?<![\w$.])process\.(?:argv|env|platform|version|cwd|exitCode|exit|uptime|memoryUsage|stdout\.write)\b""")
JS_REACHES = re.compile(r"\b(?:require|import|process|module|exports|eval|Function|constructor|prototype|__\w+__|global|globalThis|this|self|Reflect|Proxy"
                        r"|WebAssembly|arguments|with|class|getOwn\w*|getPrototypeOf|Deno|Bun|fs|child_process|cluster|dgram|dns|http|http2|https|inspector|net|repl"
                        r"|sqlite|tls|v8|vm|wasi|worker_threads|trace_events|domain|stream|test)\b"
                        r"|\\[ux0-7\n]|\]\s*\(|\[[^\[\]]*\]\s*:|\.\s*\[|/\*|(?<!:)//")
JS_INDEX = re.compile(r"([\w$]*)([\])}'\"]?)\s*\[([^\[\]]*)\]?")
JS_BUILDS = re.compile(r"['\"]\s*\+|\+\s*['\"]|\+=|argv|env|readFileSync|readdirSync|require|raw|char|code|at\b|join|concat|replace|reverse|slice|split|str"
                       r"|repeat|pad|escape|string|case|trim|atob|btoa|buffer|parse|match|exec", re.I)


def plain_js(code: str) -> bool:
    """Whether JavaScript given to `node -e` can only compute, read and print, so that a > or ; in it is no shell's.
    `a[k]` is a way to any method when k is a text the code puts together, so it is plain only where no text is put together."""
    left = JS_READS.sub(" 0 ", code)
    if JS_REACHES.search(left):
        return False
    for before, closed, inside in JS_INDEX.findall(left):
        if (before or closed) and before not in ("return", "of", "in", "typeof", "case") and not re.fullmatch(r"\s*\d+\s*", inside):
            if not re.fullmatch(r"\s*[\w$]+(?:\s*[-+]\s*\d+)?\s*", inside) or JS_BUILDS.search(code):
                return False
    return True


def runs_its_input(words: list) -> bool:
    """Whether a command at the end of a pipe runs what comes in: a shell with no script, xargs, ssh, `python3 -`."""
    if not words:
        return True
    name, args = words[0].rsplit("/", 1)[-1], [w for w in words[1:] if not w.startswith("-") or w == "-"]
    if PYTHON_RUN.fullmatch(name) or name in ("node", "perl", "ruby", "php"):
        return not any(re.fullmatch(r"-\w*[ce]", w) for w in words[1:]) and (not args or args[0] == "-")
    if name in SHELLS:
        return not any(re.fullmatch(r"-\w*c", w) for w in words[1:3])
    return name in {"xargs", "parallel", "source", ".", "ssh", "su", "at", "batch", "crontab", "eval"} or name.startswith("$")


def segments(text: str) -> list:
    """The commands of a line, one by one, its comments left out (see cuts_of)."""
    text = uncomment(text)
    cuts = cuts_of(text)
    return [text[a:b] for a, b in zip([0] + [end for _, end in cuts], [at for at, _ in cuts] + [len(text)])]


def strip_heredocs(command: str) -> str:
    """Drop heredoc operators and their bodies.

    A commit message is not a command, and used to parse as seven. The operator goes with
    the body: keeping it meant the next pass matched the same marker, forever.
    """
    text = command
    position = 0
    while True:
        found = HEREDOC.search(text, position)
        if not found:
            return text
        marker = found.group(1)
        head = text[: found.start()]            # the << operator goes too, or we re-match
        lines = text[found.end():].splitlines()
        tail = ""
        for index, line in enumerate(lines):
            if line.strip() == marker:
                tail = NL.join(lines[index + 1:])
                break
        text = head + NL + tail
        position = len(head)


LONG_RUN = re.compile(r"[A-Za-z0-9+/=_.:,@%-]{4096,}")   # longer than any path a file system takes (PATH_MAX 4096)


def squeeze(text: str) -> str:
    """A long run of plain characters (a pasted base64 blob) cut to its first 64, so shlex, which grows each token one
    character at a time (quadratic), stays fast on a 1 MB command: no run this long can be a path, and no quote,
    space or shell sign is touched, so every token boundary stays where it was."""
    return LONG_RUN.sub(lambda m: m.group()[:64] + "~", text) if len(text) > 4096 else text


def tokens(segment: str, literal: bool = False) -> list:
    """Shell-aware split. shlex unquotes, so a quoted redirect target survives and a
    quoted sentence stays one token - which can never start a command.
    `literal` keeps backslashes: shlex reads them as escapes, which eats a Windows path (.\\a\\b -> .ab)."""
    try:
        if literal:
            lex = shlex.shlex(squeeze(segment), posix=True)
            lex.escape, lex.whitespace_split, lex.commenters = "", True, ""
            return list(lex)
        return shlex.split(squeeze(segment), posix=True)
    except ValueError:
        return segment.split()


REDIRECT = re.compile(r"^(?:\d*|&)>>?\|?")      # n> n>> >| &> &>> ; a dup's `&N` is what follows


def redirect_targets(words: list) -> list:
    """Targets of > >> >| &> . Only an operator token counts, never a quoted sentence.

    `2>&1`, `>&2`, `1>&2` and `2>&-` copy or close a file descriptor; they make no file, so
    they are skipped (`&1` once came back as a path). `>& name` with a word that is not a
    number does write a file, as bash reads it."""
    found = []
    for index, word in enumerate(words):
        operator = REDIRECT.match(word)
        if not operator:
            continue
        rest = word[operator.end():]
        duplicate = rest.startswith("&") and not word.startswith("&")
        rest = rest[1:] if duplicate else rest
        if not rest:
            if index + 1 >= len(words):
                continue
            rest = words[index + 1]
        if duplicate and re.fullmatch(r"\d*-?", rest):
            continue
        found.append(rest)
    return [target for target in found if target not in NOWHERE]


def place(target: str, base):
    """Where a path written in a command is. Git Bash writes a drive as /c/..., and `~` is the home folder.
    A relative path lands under the folder the shell is in (`base`); when that folder is not known, nowhere
    that can be named: None."""
    target = os.path.expanduser(target) if target.startswith("~") else target
    if os.name != "nt" and re.match(r"[A-Za-z]:[\\/]", target):
        target = "/" + target[0] + "/" + target[3:].replace("\\", "/")   # a Windows drive path is outside the repo
    drive = re.match(r"^/([A-Za-z])(?=/|$)", target) if os.name == "nt" else None
    path = Path(drive.group(1).upper() + ":" + (target[2:] or "/")) if drive else Path(target)
    return path if path.is_absolute() else None if base is None else base / path


SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "ash", "mksh", "rbash", "yash", "posh"}


def peel(words: list) -> tuple:
    """(the command's own words, the script a shell was told to run or ""): `FOO=1 sudo env -i touch x` is `touch x`,
    `bash -lc 'touch x'` is a script to read again. A prefix used to hide the whole command."""
    while words:
        name = words[0].rsplit("/", 1)[-1]
        if re.fullmatch(r"\w+=.*", words[0]) or name in WRAPPERS or words[0] in KEYWORDS:
            words = words[1:]
            while name in WRAPPERS and words and (words[0].startswith("-") or words[0].isdigit()):
                words = words[1:]                        # options, and the number `nice -n 5` / `timeout 9` takes
        elif name in SHELLS and any(re.fullmatch(r"-\w*c", w) for w in words[1:3]):
            return words, next((w for w in words[2:] if not w.startswith("-")), "")
        elif name == "eval" and words[1:]:              # eval 'echo x > f' runs its words as a script (red team, 2026-12-19)
            return words, " ".join(words[1:])
        else:
            break
    return words, ""


def shell_targets(command: str, cwd=None, edits: bool = False, known=None, whole: bool = False, _depth: int = 0) -> list:
    """Paths this command would create, as far as the text can say, each as the full path it lands at. A
    relative one lands under the folder the shell is in (`cwd`; the repo root when none is given), and a
    `cd` in the command moves that folder for what follows, until the bracket it sits in closes. After a
    `cd` the text does not spell out (a variable, `cd -`) the folder is not known, and a relative path comes
    back as None: it cannot be judged, so guard_bash refuses it and says to write the path in full.
    A variable is spelled from what the command set (`F=x`, `export F=x`, `for f in a b`) or the environment;
    a $(...) or `...` runs, so its commands are read too, and a path made of what one prints is None. Python run
    from the line (`python -c CODE`, a heredoc fed to python) is read with Python's own parser (python_writes).
    Also read (red team, 2026-12-19): a redirect glued to its word (`echo x>f`), `eval '...'`, `busybox sh -c`, a heredoc,
    here-string or echo/printf/base64 -d piped into a shell, awk's print > "f" and system("..."), ex/vi/ed on a file,
    git checkout/restore/rm/mv paths, and what xargs is fed. whole=True gives instead the paths a command removes,
    moves or replaces as a tree (rm, rmdir, mv, cp -r/rsync into a folder, git rm/mv/checkout/restore, find -delete or
    find -exec with a writer), so guard_bash can refuse one that holds a protected file."""
    found, base, held = [], Path(cwd) if cwd else ROOT, []
    if _depth > 8:
        return [None]
    known = dict(known or {})             # name -> its values (None: set, but to what the text cannot say)
    before, trail = None, []              # where `cd -` goes back to, and what `popd` goes back through
    def again(script, where, names):
        """The targets of a script this line runs; a $(...) lifted out of it is put back first, to be read there."""
        script = re.sub(SUBST + r"(\d+)" + SUBST, lambda m: "$(" + inner[int(m.group(1))] + ")" if int(m.group(1)) < len(inner) else "", script)
        return shell_targets(script, where, edits, names, whole, _depth + 1) if where else [None]
    for code in python_fed(command or ""):                # python3 - <<'PY' ... PY: the body is the program
        found.extend(python_landing(code, base, edits, known, whole))
    for script in shell_fed(command or ""):               # bash <<'E' ... E: the body is a script
        found.extend(again(script, base, known))
    # `>|` is a redirect, not a pipe. Normalise it first or the splitter below cuts the
    # command in half and the target is lost.
    text, inner = lift_substitutions(strip_heredocs(command or "").replace(">|", ">"))
    text = unglue(uncomment(text))                        # echo x>f is echo x > f
    for number, body in enumerate(inner):                 # $(pwd), $(mktemp), $(git rev-parse --show-toplevel) print a place we know
        said = known_print(body.strip(), base)
        if said is not None:
            text = text.replace(SUBST + str(number) + SUBST, said)
    ends = cuts_of(text)
    cuts = [0] + [end for _, end in ends]
    printed = None                                        # what the segment before a pipe prints, when the text says it
    for at, segment in zip(cuts, [text[a:b] for a, b in zip(cuts, [at for at, _ in ends] + [len(text)])]):
        piped_in = printed if at and text[at - 1] == "|" and text[at - 2:at] != "||" else None
        printed = None
        for number in re.findall(SUBST + r"(\d+)" + SUBST, segment):   # echo $(touch x): what runs inside runs here
            found.extend(again(inner[int(number)], base, known) if int(number) < len(inner) else [None])
        segment = segment.strip()
        opened = len(segment) - len(segment.lstrip("( "))
        held += [base] * segment[:opened].count("(")          # a ( ... ) keeps its cd to itself
        raw = tokens(segment.lstrip("({ ").rstrip(")} "))
        made = [] if whole else redirect_targets(raw)
        remember(raw, known)
        words, script = peel(raw)
        name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1] if words else ""
        if words and words[0].startswith(("$", SUBST)) and spell(words[0], known) == [None]:
            found.append(None)                           # $(echo touch) x, $UNSET x: what runs cannot be read
        plain = [word for word in words[1:] if not word.startswith("-")]
        herestring = fed_here(raw)
        if not script and name in SHELLS and (herestring is not None and script_file(words) == "" or
                                              all(w.startswith("-") and "c" not in w for w in words[1:])):
            script = herestring if herestring is not None else piped_in or ""     # bash <<< 'cmd', echo 'cmd' | sh
        if script and re.fullmatch(SUBST + r"\d+" + SUBST, script.strip()):
            script = ""                                  # eval "$(ssh-agent -s)": the inner command is read above; what it prints is not known
        if script:                                       # bash -c 'touch x': read the script, where the shell is
            inherited = dict(known, **{w.split("=", 1)[0]: spell(w.split("=", 1)[1], known) for w in raw
                                       if re.fullmatch(r"\w+=.*", w)})        # F=x bash -c 'touch $F'
            found.extend(again(script, base, inherited))
        fed = herestring.split() if herestring is not None else piped_in.split() if piped_in is not None else None
        for inner_cmd in carried(name, words[1:], fed):  # xargs WRITER x, find -exec WRITER x \;: the writer runs here too
            found.extend(again(inner_cmd, base, known))
        if name in ("echo", "printf"):
            printed = " ".join(w for w in words[1:] if w not in ("-n", "-e", "-E")) if name == "echo" else " ".join(words[1:2])
        elif name == "base64" and piped_in is not None and any(w in ("-d", "--decode", "-D") for w in words[1:]):
            printed = unbase64(piped_in)
        elif name in ("cat", "tee") and piped_in is not None:
            printed = piped_in
        if PYTHON_RUN.fullmatch(name):
            code = python_inline(text[at:])
            if code is not None:
                found.extend(python_landing(code, base, edits, known, whole))
        if name in AWKS:
            for kind, said in awk_writes(words[1:]):
                if kind == "run":
                    found.extend(again(said, base, known) if said is not None else [None])
                elif not whole:
                    made.append(said if said is not None else SUBST)
        if whole:
            made.extend(tree_targets(name, words[1:], base, known))
        elif name in TAKES_LAST:
            sources, landing = lands_in(words[1:], base, known)
            made.extend(landing + (sources if edits and name == "mv" else []))   # mv takes the source away too
        if not whole and edits and (name in ("tee", "touch", "truncate", "rm", "unlink", "shred") or name in ("sed", "perl", "ruby")
                                    and any(re.match(r"-\w*i|--in-place", w) for w in words[1:])):
            made.extend(plain)                           # a file already there that is changed in place
        if not whole and edits and name in EDITORS:
            made.extend(editor_files(words[1:]))         # ex -sc wq f, vim -es f: the file is written in place
        if not whole and edits and name in ("tar", "bsdtar", "unzip"):
            made.extend(archive_members(name, words[1:], base))   # tar xf a.tar config/checks.txt, unzip -o a.zip
        if not whole and edits and name == "git":
            made.extend(git_paths(words[1:])[1])         # git checkout HEAD~1 -- f, git restore --source=X f, git rm f
        if name in ("cd", "pushd", "popd"):
            spelled = name != "popd" and len(plain) == 1 and not re.search(r"[$`*?" + SUBST + "]", plain[0])
            there = (place(plain[0], base) if spelled else Path.home() if name == "cd" and not words[1:] else
                     before if words[1:] == ["-"] else trail.pop() if name == "popd" and trail else None)
            trail += [base] if name == "pushd" else []
            before, base = base, there
        elif whole:
            pass
        elif name == "dd":
            made.extend(word[3:] for word in words if word.startswith("of="))
        elif name in ("curl", "wget"):
            made.extend(downloads(name, words[1:]))
        elif name in ("touch", "mkdir", "tee"):
            made.extend(plain)
        elif name in MAKERS and name not in TAKES_LAST:
            made.extend(plain[:1])
        for target in made:
            found.extend(None if spelled is None else place(spelled, base) if base or os.path.isabs(spelled) else None
                         for spelled in spell(target, known))
        for _ in range(min(len(held), segment[len(segment.rstrip(") ")):].count(")"))):
            base = held.pop()
    return found


def unglue(text: str) -> str:
    """Spaces put round each redirect sign outside quotes, so `echo x>f`, `ls>>f`, `cat a&>f` read as `echo x > f`. A
    sign glued to a number or & alone stays one word (`2>f`, `&>f`), and so does `>&2`, as redirect_targets reads them."""
    out, start, i, ends = [], 0, 0, dict(quoted(text) or ())     # quotes that cannot be read hide no sign
    while i < len(text):
        c = text[i]
        if i in ends:
            out.append(text[i:ends[i] + 1])
            i = ends[i] + 1
            continue
        if c == "\\":
            out.append(text[i:i + 2])
            i += 2
            continue
        if c == ">" and not text.startswith(">(", i):
            word = "".join(out[start:])
            if word and not re.fullmatch(r"\d+|&", word):
                out.insert(len(out) - 1 if word.endswith("&") and not word.endswith("&&") else len(out), " ")
            j = i + 1
            while j < len(text) and text[j] in ">|":
                j += 1
            out.append(text[i:j])
            if j < len(text) and text[j] not in " \t\n&":
                out.append(" ")
            start, i = len(out), j
            continue
        elif c in " \t\n;|()<" or (c == "&" and not text.startswith("&>", i)):
            out.append(c)
            start, i = len(out), i + 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def shell_fed(command: str) -> list:
    """The bodies of heredocs fed to a shell to run: `bash <<'E'`, `sh -s <<E`, not `bash x.sh <<E` or `cat <<E`."""
    bodies = []
    for found in HEREDOC.finditer(command):
        line = command[command.rfind(NL, 0, found.start()) + 1:found.start()]
        words, _ = peel(tokens(SPLIT.split(line)[-1].strip().lstrip("({ ")))
        if words and words[0].rsplit("/", 1)[-1] in SHELLS and all(w.startswith("-") and "c" not in w for w in words[1:]):
            rest = command[found.end():].split(NL)[1:]
            bodies.append(NL.join(rest[:next((i for i, l in enumerate(rest) if l.strip() == found.group(1)), len(rest))]))
    return bodies


def fed_here(raw: list):
    """The text of `<<< text` (or `<<<text`), or None."""
    for k, word in enumerate(raw):
        if word.startswith("<<<"):
            return word[3:] or (raw[k + 1] if k + 1 < len(raw) else "")
    return None


def script_file(words: list) -> str:
    """The script a shell is given to run (`bash x.sh <<< text`), or "" when it runs what it is fed."""
    skip = False
    for word in words[1:]:
        if skip:
            skip = False
        elif word.startswith(("<", ">")) or re.match(r"\d+[<>]", word):
            skip = word in ("<<<", "<", ">", ">>")
        elif not word.startswith("-"):
            return word
    return ""


def commands(command: str, _depth: int = 0) -> list:
    """The words of every command a line runs: those inside $(...), `...`, a shell's -c, eval, a here-string and a heredoc
    fed to a shell as well."""
    if _depth > 8:
        return []
    out = []
    text, inner = lift_substitutions(uncomment(strip_heredocs((command or "").replace(">|", ">"))))
    for body in [*inner, *shell_fed(command or "")]:
        out.extend(commands(body, _depth + 1))
    for segment in segments(text):
        raw = tokens(segment.strip().lstrip("({ ").rstrip(")} "))
        words, script = peel(raw)
        if not script and words and words[0].rsplit("/", 1)[-1] in SHELLS and script_file(words) == "":
            script = fed_here(raw) or ""
        if script:
            out.extend(commands(script, _depth + 1))
        if not words:
            continue
        if words[0].rsplit("/", 1)[-1] in AWKS:
            for kind, said in awk_writes(words[1:]):
                if kind == "run" and said:
                    out.extend(commands(said.replace('\\"', '"'), _depth + 1))
        out.append(words)
    return out


def unbase64(text: str):
    """What base64 -d prints for this text, or None when it is not base64."""
    import base64
    import binascii
    try:
        return base64.b64decode("".join(text.split()), validate=True).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeError):
        return None


AWKS = {"awk", "gawk", "mawk", "nawk"}
AWK_TAKES = {"-v", "-F", "-f", "--assign", "--field-separator", "--file", "-i", "--include", "-l", "--load"}
AWK_OUT = re.compile(r"\bprintf?\b[^;}\n]*?(>>?|\|)\s*(\"(?:[^\"\\]|\\.)*\"|[^\s;}]+)")
AWK_OUT_PAST = re.compile(AWK_OUT.pattern.replace("[^;}\\n]*?", r"(?:\"(?:[^\"\\]|\\.)*\"|[^;}\n\"])*?"))     # the same, past a "a;b" or "}" that is printed
AWK_SYSTEM = re.compile(r"\bsystem\s*\(\s*(\"(?:[^\"\\]|\\.)*\"|[^)]*)\)")


def awk_writes(args: list) -> list:
    """("file", path) for each print > "path" in an awk program, ("run", command) for each system("...") and print | "cmd";
    None where the target is built at run time. A program read from a file (-f) is not seen."""
    i, program = 0, None
    while i < len(args):
        if args[i] in AWK_TAKES:
            if args[i] in ("-f", "--file"):
                return []
            i += 2
            continue
        if args[i].startswith("-") and args[i] != "-":
            i += 1
            continue
        program = args[i]
        break
    if program is None:
        return []
    out = []
    for sign, target in dict.fromkeys(AWK_OUT.findall(program) + AWK_OUT_PAST.findall(program)):
        literal = target[1:-1] if target.startswith('"') and target.endswith('"') else None
        out.append(("run" if sign == "|" else "file", literal))
    for target in AWK_SYSTEM.findall(program):
        out.append(("run", target[1:-1] if target.startswith('"') and target.endswith('"') else None))
    return out


EDITORS = {"ex", "vi", "vim", "nvim", "view", "ed", "red", "vim.tiny", "vim.basic", "nano", "emacs"}


def editor_files(args: list) -> list:
    """The files an editor opens to write: its plain words, past -c CMD, -S FILE, +CMD and their like."""
    out, skip = [], False
    for word in args:
        if skip:
            skip = False
        elif word in ("-c", "-S", "-u", "-U", "-i", "-T", "-w", "-W", "--cmd", "-s") or re.fullmatch(r"-[a-zA-Z]*c", word):
            skip = word != "-s"                          # ex -s is silent; vim -s FILE reads keys from FILE: both kept safe
        elif not word.startswith(("-", "+")):
            out.append(word)
    return out


def archive_members(name: str, args: list, base) -> list:
    """The paths an extraction writes: the members named, else every member the archive on disk lists (up to 50 MB of
    archive read; a bigger or unreadable one gives None when it names nothing). [] when nothing is extracted."""
    import tarfile
    import zipfile
    if name == "unzip":
        if any(w in ("-l", "-v", "-t", "-Z", "-p", "-c") for w in args):
            return []                                    # list, test, or print to stdout
        where = next((args[k + 1] for k, w in enumerate(args[:-1]) if w == "-d"), "")
        plain = [w for k, w in enumerate(args) if not w.startswith("-") and (k == 0 or args[k - 1] not in ("-d", "-x", "-P"))]
        archive, members = (plain[0], plain[1:]) if plain else ("", [])
    else:
        first = args[0] if args else ""
        extracting = "--extract" in args or "--get" in args or re.fullmatch(r"-?[A-Za-z]*x[A-Za-z]*", first) is not None
        if not extracting:
            return []
        where, archive, members, k = "", "", [], 0
        while k < len(args):
            w = args[k]
            if w in ("-C", "--directory") and k + 1 < len(args):
                where, k = args[k + 1], k + 2
                continue
            if w.startswith("--directory="):
                where = w.split("=", 1)[1]
            elif w.startswith("--file="):
                archive = w.split("=", 1)[1]
            elif (k == 0 and not w.startswith("--") or w.startswith("-") and not w.startswith("--")) and "f" in w.lstrip("-") and k + 1 < len(args):
                archive, k = args[k + 1], k + 2
                continue
            elif not w.startswith("-") and k:
                members.append(w)
            k += 1
    if not members and archive and base is not None:
        path = place(archive, base)
        try:
            if path is not None and path.is_file() and path.stat().st_size <= 50_000_000:
                if name == "unzip":
                    with zipfile.ZipFile(path) as box:
                        members = box.namelist()
                else:
                    with tarfile.open(path) as box:
                        members = box.getnames()
            else:
                return [SUBST]
        except (OSError, tarfile.TarError, zipfile.BadZipFile, EOFError):
            return [SUBST]
    prefix = where.rstrip("/") + "/" if where else ""
    return [prefix + m for m in members[:2000]]


GIT_TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace")


def git_paths(args: list) -> tuple:
    """(the git subcommand, the paths in the work tree it writes or removes): `git -C d checkout X -- f` gives d/f;
    checkout and restore write the paths they name, rm and mv remove theirs. A branch name read as a path is harmless:
    it is judged like any path, and names no protected file."""
    i, where = 0, ""
    while i < len(args) and args[i].startswith("-"):
        where = args[i + 1] if args[i] == "-C" and i + 1 < len(args) else where
        i += 2 if args[i] in GIT_TAKES else 1
    verb, rest = (args[i], args[i + 1:]) if i < len(args) else ("", [])
    if verb not in ("checkout", "restore", "rm", "mv"):
        return verb, []
    if "--" in rest:
        paths = rest[rest.index("--") + 1:]
    else:
        paths, skip = [], False
        for word in rest:
            if skip:
                skip = False
            elif word in ("-s", "--source", "-b", "-B", "--orphan", "-m", "--conflict", "--pathspec-from-file"):
                skip = True
            elif not word.startswith("-"):
                paths.append(word)
    prefix = where.rstrip("/") + "/" if where else ""
    return verb, [prefix + p if not os.path.isabs(p) else p for p in paths]


READ_ONLY = {"cat", "grep", "egrep", "fgrep", "rg", "wc", "ls", "head", "tail", "stat", "file", "echo", "printf", "md5sum",
             "sha1sum", "sha256sum", "du", "diff", "cmp", "test", "[", "basename", "dirname", "realpath", "readlink", "less",
             "more", "nl", "sort", "uniq", "cut", "tr", "jq", "true", "false"}
FIND_FILTERS = ("-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename", "-regex", "-iregex")


def tree_targets(name: str, args: list, base, known: dict) -> list:
    """The paths a command removes, moves or replaces whole (see shell_targets, whole=True)."""
    plain = [w for w in args if not w.startswith("-")]
    if name in ("rm", "rmdir", "unlink", "shred"):
        return plain
    if name == "mv":
        sources, landing = lands_in(args, base, known)
        return sources + landing
    if name == "git":
        return git_paths(args)[1]
    if name in ("cp", "rsync") and (name == "rsync" or any(
            w in ("--recursive", "--archive") or re.fullmatch(r"-[a-zA-Z]*[rRa][a-zA-Z]*", w) for w in args)):
        sources, landing = lands_in(args, base, known)
        if not sources:
            return []
        if landing == plain[-1:]:                        # a new name: what is copied becomes it
            return landing
        into = landing[0].rsplit("/", 1)[0]
        out = []
        for source in sources:                           # cp -r X/. dir, rsync -a X/ dir: X's insides land in dir itself
            inside = source.endswith(("/", "/.", "/*")) or source in (".", "*")
            out.append(into if inside else into.rstrip("/") + "/" + source.rstrip("/").rsplit("/", 1)[-1])
        return out
    if name == "find":
        starts = []
        for w in args:
            if w.startswith("-") or w in ("(", "!", ")"):
                break
            starts.append(w)
        exec_names = [args[k + 1].rsplit("/", 1)[-1] for k, w in enumerate(args[:-1]) if w in ("-exec", "-execdir", "-ok", "-okdir")]
        if "-delete" not in args and not [n for n in exec_names if n not in READ_ONLY]:
            return []
        if any(w in ("!", "-not", "-o", "-or") for w in args):
            return starts or ["."]                       # a filter turned round or widened: anything may be hit
        filters = [args[k + 1] for k, w in enumerate(args[:-1]) if w in FIND_FILTERS]
        if filters and not any(fnmatch.fnmatch(lit.lower(), f.lower()) or fnmatch.fnmatch(lit.rsplit("/", 1)[-1].lower(), f.lower())
                               for f in filters for lit in protected_literals()):
            return []                                    # find . -name '*.pyc' -delete reaches no protected file
        return starts or ["."]
    return []


SUBST = "\x01"         # marks where a $(...) or `...` stood once lifted out: what it prints cannot be known here
NAMED = re.compile(r"\$(?:\{(\w+)(?::?-([^}$]*))?\}|(\w+))")
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{"}   # `do touch x` is `touch x`


def known_print(body: str, base):
    """What a few harmless commands inside $(...) print, as far as the guard can know it (None: not one of them)."""
    words = body.split()
    if words == ["pwd"] and base is not None:
        return str(base)
    if words == ["git", "rev-parse", "--show-toplevel"]:
        return str(ROOT)
    if words and words[0] == "mktemp" and all(w in ("-d", "-u", "-p") or w.startswith("--tmpdir") for w in words[1:]) and "-p" not in words:
        return (os.environ.get("TMPDIR") or "/tmp").rstrip("/") + "/tmp.ghm"       # mktemp makes its file in the temp folder
    return None


def lift_substitutions(text: str) -> tuple:
    """(the text with each $(...) and `...` outside single quotes swapped for a mark, the commands inside them)."""
    out, inner, quote, i = [], [], "", 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            out.append(text[i:i + 2])
            i += 2
            continue
        if c == "'" and quote != '"' or c == '"' and quote != "'":
            quote = "" if quote == c else c
        elif quote != "'" and (text.startswith("$(", i) or c == "`"):
            end = closing(text, i + 1) if c == "$" else (text.find("`", i + 1) + 1 or len(text))
            inner.append(text[i + 2:end - 1] if c == "$" else text[i + 1:end - 1])
            out.append(SUBST + str(len(inner) - 1) + SUBST)
            i = end
            continue
        out.append(c)
        i += 1
    return "".join(out), inner


def closing(text: str, at: int) -> int:
    """Just past the `)` that closes the `(` at `at`, quotes and nesting kept; the end of the text if none does."""
    depth, quote, i = 0, "", at
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if c == "'" and quote != '"' or c == '"' and quote != "'":
            quote = "" if quote == c else c
        elif not quote and c == "(":
            depth += 1
        elif not quote and c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(text)


def envvar(name: str):
    """The environment's value; Windows has no HOME, so it reads USERPROFILE."""
    return os.environ.get(name) or (os.environ.get("USERPROFILE") if name == "HOME" else None)


def spell(word: str, known: dict) -> list:
    """Each way a word can read once its variables are filled in, from what the command set or the environment;
    None where that cannot be known (a $(...), an unset or computed variable, $1, ${X:-y})."""
    if SUBST in word:
        return [None]
    found = NAMED.search(word)
    head = word[:found.start()] if found else word
    if "$" in head:
        return [None]
    if not found:
        return [word]
    name = found.group(1) or found.group(3)
    values = known[name] if name in known else [envvar(name)] if envvar(name) else spell(found.group(2), known) if found.group(2) is not None else [None]
    tails = spell(word[found.end():], known)
    return [None if value is None or tail is None else head + value + tail for value in values[:16] for tail in tails]


def remember(raw: list, known: dict) -> None:
    """Note what a command sets for those after it: `F=x`, `export F=x` (declare, local, readonly, typeset), `for f in a b`."""
    if raw[:1] == ["for"] and len(raw) > 1:
        values = [v for w in raw[3:] for v in spell(w, known)] if raw[2:3] == ["in"] else [None]
        known[raw[1]] = values or [None]
        return
    if raw[:1] in (["export"], ["declare"], ["local"], ["readonly"], ["typeset"]):
        raw = [w for w in raw[1:] if not w.startswith("-")]
    elif not raw or not all(re.fullmatch(r"\w+=.*", w) for w in raw):
        return                                           # F=x cmd: F is cmd's alone
    for word in raw:
        if "=" in word:
            name, value = word.split("=", 1)
            known[name] = spell(value, known)
        else:
            known.setdefault(word, [envvar(word)] if envvar(word) else [None])


XARGS_TAKES = {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "-J", "--max-args", "--max-procs", "--delimiter", "--arg-file"}


def carried(name: str, args: list, fed=None) -> list:
    """The commands xargs or find -exec/-execdir/-ok run, each as text: `xargs rm a` is `rm a`, `find . -exec touch a {} \\;` is
    `touch a {}`. They run in this shell's folder, so their targets count like any other command's. `fed` is what xargs
    reads, when the text says it (a here-string, echo piped in): `echo f | xargs rm` is `rm f`, and `xargs -I{} sh -c
    'echo > {}' <<< f` is `sh -c 'echo > f'`."""
    if name == "xargs":
        i, swap = 0, None
        while i < len(args) and args[i].startswith("-") and args[i] != "--":
            if args[i] == "-I" and i + 1 < len(args) or args[i].startswith(("-I", "--replace")):
                swap = args[i + 1] if args[i] == "-I" else args[i][2:] if args[i].startswith("-I") else (args[i].split("=", 1) + ["{}"])[1]
            i += 2 if args[i] in XARGS_TAKES else 1
        i += 1 if i < len(args) and args[i] == "--" else 0
        run = args[i:] or ["echo"]
        if fed is None:
            return [shlex.join(run)]
        if swap:
            return [shlex.join([w.replace(swap, word) for w in run]) for word in fed[:16]]
        return [shlex.join(run + fed)]
    out = []
    if name == "find":
        i = 0
        while i < len(args):
            if args[i] in ("-exec", "-execdir", "-ok", "-okdir"):
                j = i + 1
                while j < len(args) and args[j] not in (";", "+", "\\", "\\;"):
                    j += 1
                if args[i + 1:j]:
                    out.append(shlex.join(args[i + 1:j]))
                i = j
            i += 1
    return out


def lands_in(args: list, base, known: dict) -> tuple:
    """(sources, where they land) for cp, mv, install and ln: into the folder `-t DIR` / `-tDIR` /
    `--target-directory=DIR` names, or the last word; into it, by name, when that is a folder."""
    into, words, skip = None, [], False
    for i, word in enumerate(args):
        if skip:
            skip = False
            continue
        long = re.fullmatch(r"--(t[\w-]*)(?:=(.*))?", word)
        short = re.fullmatch(r"-[a-zA-Z]*?t(.*)", word) if not word.startswith("--") else None
        if long and "target-directory".startswith(long.group(1)):
            into = long.group(2) if long.group(2) is not None else (args[i + 1] if i + 1 < len(args) else "")
            skip = long.group(2) is None
        elif short:
            into = short.group(1) or (args[i + 1] if i + 1 < len(args) else "")
            skip = not short.group(1)
        elif not word.startswith("-"):
            words.append(word)
    if into is None:
        if len(words) < 2:
            return words, []
        last = words.pop()
        spelled = spell(last, known)[0]
        folder = spelled is not None and base is not None and (last.endswith("/") or place(spelled, base).is_dir())
        if not folder:
            return words, [last]
        into = last
    return words, [into.rstrip("/") + "/" + word.rstrip("/").rsplit("/", 1)[-1] for word in words]


def downloads(name: str, args: list) -> list:
    """Where curl or wget saves: -o F, -sSo F, -oF, --output F, --output=F (wget: -O, --output-document)."""
    out = []
    for flag, value in zip(args, args[1:] + [""]):
        if flag in DOWNLOAD_FLAGS or re.fullmatch(r"-[a-zA-Z]+[oO]", flag):
            out.append(value)
        elif got := re.fullmatch(r"--output(?:-document)?=(.+)", flag) or re.fullmatch(
                r"-[a-zA-Z]*?" + ("o" if name == "curl" else "O") + r"(.+)", flag):
            out.append(got.group(1))
    return [target for target in out if target]


# ------------------------------------------------------------------------ python
# `python -c CODE` and a heredoc fed to python write files a shell reading never sees. The code is read with Python's
# own parser, as envdump.refuse reads it: a string that only holds "open(" is text, a call is a call.

PYTHON_RUN = re.compile(r"python[\d.]*")
SHELL_RUNNERS = {"system", "popen", "run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput",
                 "spawn"}
FIRST_ARG = {"makedirs", "mkdir", "remove", "unlink", "rmdir", "removedirs", "truncate", "mkfifo", "mknod", "rmtree", "utime"}
SECOND_ARG = {"copy", "copy2", "copyfile", "copytree", "move", "symlink", "link", "copymode", "copystat"}
BOTH_ARGS = {"rename", "renames", "replace"}
PATH_SELF = {"write_text", "write_bytes", "touch", "symlink_to", "hardlink_to"}
PATH_KINDS = {"Path", "PurePath", "PosixPath", "WindowsPath", "PurePosixPath", "PureWindowsPath"}
MODULES = {"os", "shutil", "io", "codecs", "subprocess", "pathlib", "posix", "nt", "builtins", "_io"}


def python_inline(text: str):
    """The code of a `python [flags] -c CODE` at the start of `text`, or None (a script file, -m, no -c). Read with
    quotes kept, since the splitter above cuts inside them."""
    try:
        lexer = shlex.shlex(squeeze(text.lstrip("({ ")), posix=True, punctuation_chars=";&|()")
        lexer.whitespace_split = True
        words = []
        for word in lexer:
            if word and set(word) <= set(";&|()"):
                break
            words.append(word)
    except ValueError:
        return None                                      # quotes that never close: bash runs none of it
    words, _ = peel(words)
    args = words[1:] if words and PYTHON_RUN.fullmatch(words[0].rsplit("/", 1)[-1]) else []
    skip = False
    for i, word in enumerate(args):
        if skip:
            skip = False
            continue
        if not word.startswith("-") or word in ("-", "-m") or word.startswith("-m"):
            return None
        if word in ("-X", "-W", "--check-hash-based-pycs"):
            skip = True
        elif word.startswith("-c") or not word.startswith("--") and word.endswith("c"):
            return word[2:] if word.startswith("-c") and len(word) > 2 else (args[i + 1] if i + 1 < len(args) else "")
    return None


def python_fed(command: str) -> list:
    """The bodies of heredocs fed to python to run: `python3 - <<'PY'` or `python <<PY`, not `python3 x.py <<PY`."""
    bodies = []
    for found in HEREDOC.finditer(command):
        line = command[command.rfind(NL, 0, found.start()) + 1:found.start()]
        words, _ = peel(tokens(SPLIT.split(line)[-1].strip().lstrip("({ ")))
        if words and PYTHON_RUN.fullmatch(words[0].rsplit("/", 1)[-1]) and all(w.startswith("-") for w in words[1:]):
            rest = command[found.end():].split(NL)[1:]
            bodies.append(NL.join(rest[:next((i for i, l in enumerate(rest) if l.strip() == found.group(1)), len(rest))]))
    return bodies


def python_landing(code: str, base, edits: bool, known: dict, whole: bool = False) -> list:
    """python_writes, placed: full paths, None where unknown, and the targets of the shell commands it runs."""
    out = []
    for item in python_writes(code):
        if isinstance(item, tuple):
            out.extend(shell_targets(item[1], base, edits, known, whole) if base else [None])
        else:
            out.append(None if item is None or SUBST in item else place(item, base))
    return out


def python_writes(code: str) -> list:
    """What Python code writes, read by Python's parser: a path (str), None where the code writes somewhere it does not
    spell out (a variable from outside, sys.argv, exec of computed text), or ("sh", COMMAND) for a shell command it runs.
    Seen: open/io.open/os.open in a writing mode, Path(...).write_text/.write_bytes/.touch/.mkdir/.open/.rename/.unlink,
    os.makedirs/mkdir/remove/rename/replace/symlink/link, shutil.copy*/move/rmtree, os.system/popen, subprocess.*,
    exec/eval of a string; names bound once to a string, `as` imports, getattr(os, "system")."""
    import ast
    import warnings

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return [None]
    alias, values, pathy = {}, {}, set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for one in node.names:
                alias[one.asname or one.name.split(".")[0]] = one.name if isinstance(node, ast.ImportFrom) else one.name.split(".")[0]

    def kind(node) -> str:
        """The module or name a call goes to: `os`, `Path`, `open`..."""
        if isinstance(node, ast.Name):
            return alias.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return node.attr
        if isinstance(node, ast.Call) and kind(node.func) in ("__import__", "import_module") and node.args:
            named = value(node.args[0])                  # __import__("os").system(...): the module is what the string says
            return named.split(".")[0] if named else ""
        return ""

    def is_path(node) -> bool:
        return (isinstance(node, ast.Call) and kind(node.func) in PATH_KINDS) or (isinstance(node, ast.Name) and node.id in pathy) \
            or (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and is_path(node.left)) \
            or (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("joinpath", "resolve", "absolute")
                and is_path(node.func.value))

    def value(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            return node.value if isinstance(node.value, str) else node.value.decode("utf-8", "replace")
        if isinstance(node, ast.Name):
            return values.get(node.id)
        if isinstance(node, ast.JoinedStr):
            parts = [value(v.value if isinstance(v, ast.FormattedValue) else v) for v in node.values]
            return None if None in parts else "".join(parts)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Div)):
            left, right = value(node.left), value(node.right)
            return None if left is None or right is None else left + ("/" if isinstance(node.op, ast.Div) else "") + right
        if isinstance(node, ast.Call) and (kind(node.func) in PATH_KINDS or kind(node.func) in ("join", "joinpath")):
            parts = ([value(node.func.value)] if kind(node.func) == "joinpath" else []) + [value(a) for a in node.args]
            return None if None in parts or not parts else "/".join(parts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("resolve", "absolute", "expanduser"):
            return value(node.func.value)
        return None

    for node in ast.walk(tree):                          # names bound to a path once: f = "x"; p = Path("x")
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            values[node.targets[0].id] = value(node.value)
            if is_path(node.value):
                pathy.add(node.targets[0].id)
    out = []

    def arg(call, n, keyword=""):
        given = call.args[n] if len(call.args) > n else next((k.value for k in call.keywords if k.arg == keyword), None)
        return given

    def path_of(node):
        return value(node) if node is not None else None

    def writing(mode) -> bool:
        if mode is None:
            return False                                 # open(f): reading
        spelled = value(mode)
        return spelled is None or bool(set(spelled) & set("wax+"))

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if kind(func) in ("__import__", "import_module") and node.args and value(node.args[0]) is None:
            out.append(None)                             # a module named by a computed string: what it does cannot be read
            continue
        if isinstance(func, ast.Call) and kind(func.func) == "getattr" and len(func.args) == 2:
            name = value(func.args[1])                   # getattr(os, "system")(...)
            receiver = func.args[0]
            if name is None:
                out.append(None)
                continue
        else:
            name = kind(func)
            receiver = func.value if isinstance(func, ast.Attribute) else None
        on_module = receiver is None or kind(receiver) in MODULES
        if name in ("exec", "eval", "compile") and receiver is None:
            text = value(node.args[0]) if node.args else None
            out.extend([None] if text is None else python_writes(text))
        elif name in PATH_SELF and receiver is not None:
            out.append(path_of(receiver))
        elif name == "open":
            if receiver is not None and is_path(receiver):
                out.extend([path_of(receiver)] if writing(arg(node, 0, "mode")) else [])
            elif on_module and kind(receiver) == "os":
                out.append(path_of(arg(node, 0, "path")))
            elif on_module:
                out.extend([path_of(arg(node, 0, "file"))] if writing(arg(node, 1, "mode")) else [])
        elif name in SHELL_RUNNERS and on_module and node.args:
            given = node.args[0]
            if isinstance(given, (ast.List, ast.Tuple)):
                parts = [value(e) for e in given.elts]
                out.append(None if None in parts else ("sh", shlex.join(parts)))
            else:
                spelled = value(given)
                out.append(None if spelled is None else ("sh", spelled))
        elif receiver is not None and is_path(receiver) and name in ("mkdir", "unlink", "rmdir", "rename", "replace"):
            out.append(path_of(receiver))
            out.extend([path_of(arg(node, 0, "target"))] if name in ("rename", "replace") else [])
        elif on_module and name in FIRST_ARG:
            out.append(path_of(arg(node, 0, "path")))
        elif on_module and name in SECOND_ARG:
            out.append(path_of(arg(node, 1, "dst")))
        elif on_module and name in BOTH_ARGS and receiver is not None:
            out.extend([path_of(arg(node, 0, "src")), path_of(arg(node, 1, "dst"))])
    return out


def opaque_writer(command: str) -> str:
    """The command name if it can write anywhere without saying where, else ""."""
    for words in commands(command):
        name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if name in OPAQUE:
            return name
        if name == "git" and len(words) > 1 and words[1] in OPAQUE_GIT:
            return "git " + words[1]
    return ""


GH_TRUNK = re.compile(r"git/refs/(?:heads/)?(?:main|master)(?![\w./-])|/branches/(?:main|master)/|/merges/?$")   # a PR merge (pulls/N/merge) passes: Max, 2026-12-15


def gh_api_mover(command: str) -> str:
    """The reason, if a `gh api` call in the command would move main: a write to the main ref, a branch merge, or a
    contents PUT/DELETE that does not name another branch. A read, or a write elsewhere, is not."""
    for segment in segments(strip_heredocs(command or "")):
        words, script = peel(tokens(segment.strip().lstrip("({ ")))
        if script and (inner := gh_api_mover(script)):
            return inner
        if len(words) < 2 or words[0].rsplit("/", 1)[-1] != "gh" or words[1] != "api":
            continue
        args, method, fields, endpoint = words[2:], "", [], ""
        for i, word in enumerate(args):
            if re.match(r"(-X|--method)", word):
                method = (word.split("=", 1)[1] if "=" in word else word[2:] if re.match(r"-X.", word) else args[i + 1] if i + 1 < len(args) else "").upper()
            elif word in ("-f", "-F", "--field", "--raw-field", "--input"):
                fields.append(args[i + 1] if i + 1 < len(args) else "")
            elif re.match(r"(-f|-F|--field|--raw-field)=?\S", word):
                fields.append(word.split("=", 1)[-1] if "=" in word else word[2:])
            elif not word.startswith("-") and "/" in word and not endpoint and (i == 0 or args[i - 1] not in ("-X", "--method", "-f", "-F", "-H", "--header", "--jq", "-q", "-t", "--template", "--input", "--field", "--raw-field")):
                endpoint = word
        writes = method not in ("", "GET", "HEAD") or (not method and bool(fields))
        if not writes:
            continue
        trunk_branch = not any(f.split("=", 1)[0] == "branch" and f.split("=", 1)[-1] not in ("main", "master") for f in fields)
        if GH_TRUNK.search("/" + endpoint.lstrip("/")) or ("/contents/" in endpoint and trunk_branch and method in ("PUT", "DELETE", "POST")):
            return "`gh api " + endpoint + "` would change main"
    return ""


FOREIGN = re.compile(r"(?:^|[\s;&|(])(?:perl|ruby|node|nodejs|deno|bun)\s+(?:-\S+\s+)*?(?:-\w*[eE]\w*|--eval|--print)\b(.*)|(?:^|[\s;&|(])php\s+(?:-\S+\s+)*?-r\b(.*)", re.S)
FOREIGN_WRITES = re.compile(
    r"\bopen\s*\(?[^;\n]*?['\"]\s*\+?[>|]|\bFile\.(?:write|binwrite|delete|unlink|rename|chmod|symlink)\b|\bFile\.open\([^)]*['\"][wa]"
    r"|\bFileUtils\b|\bIO\.(?:write|binwrite)\b|\b(?:unlink|rename|mkdir|rmdir|system|exec|qx|popen|file_put_contents|sysopen)\b"
    r"|\b(?:writeFile|appendFile|createWriteStream|copyFile|rmdir|unlink|rename|mkdir|symlink|truncate)(?:Sync)?\b|\bfs\.(?:cp|rm)(?:Sync)?\b"
    r"|\b(?:link|chmod|utimes)Sync\b|\b(?:openSync|promises\.open)\s*\([^)]*['\"](?:[wa]|r\+|as)|child_process|\b(?:execSync|execFile|spawn|spawnSync)\b|\bDeno\.write\w*|\bBun\.write\b")


def foreign_writer(command: str) -> str:
    """The interpreter, if `perl -e` / `ruby -e` / `node -e` / `php -r` code in the command writes files or runs commands: those
    are not read like Python, so a write there is refused (a print or a read is not)."""
    found = FOREIGN.search(strip_heredocs(command or ""))
    code = (found.group(1) or found.group(2) or "") if found else ""
    if found and FOREIGN_WRITES.search(code):
        return found.group(0).split()[0].lstrip(";&|(") or "perl"
    return ""


RUNNERS = {"sh", "bash", "zsh", "dash", "source", ".", "python", "python3", "perl", "ruby", "node"}


def script_then_run(command: str, cwd=None) -> str:
    """The script's path, if one command writes a file and a later one runs it (`> a.sh; bash a.sh`, `./a.sh`, `source a.sh`):
    what the script does is in text the guard never reads, so the pair is refused."""
    base = Path(cwd) if cwd else ROOT
    written = {str(t) for t in shell_targets(command or "", cwd) if t is not None}
    if not written:
        return ""
    for words in commands(command):
        name = words[0].rsplit("/", 1)[-1]
        ran = next((w for w in words[1:] if not w.startswith("-")), "") if name in RUNNERS and words[0] in RUNNERS or name in RUNNERS and "/" not in words[0] else words[0] if "/" in words[0] else ""
        if ran and str(place(ran, base)) in written and not re.search(r"[$" + SUBST + "]", ran):
            return ran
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


def status_move(old: str, new: str, table=None) -> bool:
    """A record moving between the status folders of one home (tournaments/open/x.txt -> tournaments/done/x.txt): the
    move IS the state change HOMES.txt asks for, so it needs no line in config/renames.txt. Same file name, both sides."""
    for folder, rules, _, _ in homes() if table is None else table:
        subs = [rule.rstrip("/") for rule in rules if rule.endswith("/")]
        parts = [path[len(folder) + 1:].split("/") for path in (old, new) if path.startswith(folder + "/")]
        if len(parts) == 2 and all(len(p) == 2 and any(fits(p[0], sub) for sub in subs) for p in parts) \
                and parts[0][1] == parts[1][1] and parts[0][0] != parts[1][0]:
            return True
    return False


def is_listed(old: str, new: str) -> bool:
    """The exact pair is listed, or a listed folder pair covers it, or it is a status move inside one home."""
    if new != DELETED and status_move(old, new):
        return True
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
            "are frozen. Ask Max first; once he says yes, add that line there and retry.")


PS_MOVE = ("move-item", "move", "mi")
PS_RENAME = ("rename-item", "ren", "rni")
PS_DELETE = ("remove-item", "del", "erase", "rd", "rmdir", "ri")
PS_PATHS = ("path", "literalpath", "destination", "newname")      # named parameters that carry a path or name
PS_VALUED = ("include", "exclude", "filter", "credential", "stream", "value")   # take a value we skip
PS_ORDER = {"move": ("path", "destination"), "rename": ("path", "newname"), "delete": ("path",)}


def clean(word: str) -> str:
    """A path as the posix form: backslashes to slashes, no leading ./ (so `.\\a\\b` is `a/b`)."""
    word = word.replace("\\", "/")
    while word.startswith("./"):
        word = word[2:]
    return word


def ps_args(words: list, kind: str) -> dict:
    """PowerShell arguments by parameter name, named (-Path x, -Path:x, abbreviated) or by position."""
    got, spare, index = {}, [], 0
    while index < len(words):
        word = words[index]
        index += 1
        if len(word) > 1 and word[0] == "-" and not word[1].isdigit():
            key, colon, value = word[1:].partition(":")
            key = key.lower()
            hit = next((p for p in PS_PATHS if key and p.startswith(key)), None)
            if hit is None and any(v.startswith(key) for v in PS_VALUED if key):
                index += 0 if colon else 1           # a valued parameter we do not need: skip its value
            elif hit:
                if not colon and index < len(words):
                    value, index = words[index], index + 1
                got["path" if hit == "literalpath" else hit] = [v for v in value.split(",") if v]
        else:
            spare.append(word)
    for key in PS_ORDER[kind]:
        if key not in got and spare:
            got[key] = [v for v in spare.pop(0).split(",") if v]
    return got


def names_refusal(command: str, cwd=None, powershell: bool = False):
    """Why a mv / git mv / rm -r / git rm (or PowerShell Move-Item / Rename-Item / Remove-Item and their aliases)
    is refused, or None. Only a TRACKED path under a frozen folder counts. In PowerShell a plain `rm` / `del`
    deletes too: Remove-Item needs -Recurse only for a folder, so a tracked file delete counts."""
    tracked = None                 # git is asked only for a move or delete of a frozen path: this runs on every shell command
    base = Path(cwd) if cwd else ROOT
    for segment in segments(strip_heredocs(command or "")):
        segment = segment.strip().lstrip("({ ").rstrip(")} ")
        words, script = peel(tokens(segment, literal=bool(re.search(r"\\(?![\s'\"])", segment))))
        if script and (inner := names_refusal(script, base, powershell)):         # bash -c 'git mv a b'
            return inner
        if not words:
            continue
        name = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        while name == "git" and len(words) > 2 and words[1].startswith("-"):
            del words[1:3 if words[1] in ("-C", "-c") else 2]         # git -C d -c k=v mv a b
        if name == "cd" and len(words) == 2:
            base = place(clean(words[1]), base) or ROOT
            continue
        git_verb = words[1] if name == "git" and len(words) > 1 else ""
        verb = git_verb or name
        lowered = name.lower()
        lowered = lowered[:-4] if lowered.endswith(".exe") else lowered
        flags = [w for w in words[2 if git_verb else 1:] if w.startswith("-")]
        plain = [w for w in words[2 if git_verb else 1:] if not w.startswith("-")]
        recursive = any(f == "--recursive" or (not f.startswith("--") and re.search("[rR]", f)) for f in flags)
        kind = None
        if (name == "git" and verb in ("mv", "rm")) or name == "mv" or (name == "rm" and (recursive or powershell)):
            kind = "delete" if verb == "rm" else "move"
        elif lowered in PS_MOVE:
            kind = "move"
        elif lowered in PS_RENAME:
            kind = "rename"
        elif lowered in PS_DELETE or (powershell and lowered == "rm"):
            kind = "delete"
        else:
            continue
        if lowered in PS_MOVE + PS_RENAME + PS_DELETE:
            named = ps_args(words[1:], kind)
            plain = named.get("path", []) + named.get("destination", []) + named.get("newname", [])
            if kind == "move" and not named.get("destination"):
                continue
            sources = named.get("path", []) if kind != "move" else named["path"]
            dest = (named.get("destination") or named.get("newname") or [None])[0]
        else:
            sources, dest = (plain, None) if kind == "delete" else (plain[:-1], plain[-1] if plain else None)
        def rel(word):
            return target_relative(place(clean(word), base))
        for word in sources:
            old = rel(word)
            if old is None or not frozen(old):
                continue
            tracked = set(git("ls-files").splitlines()) if tracked is None else tracked
            if not (old in tracked or any(t.startswith(old + "/") for t in tracked)):
                continue
            new = DELETED
            if kind == "rename":
                if not dest:
                    continue
                new = old.rsplit("/", 1)[0] + "/" + clean(dest) if "/" in old else clean(dest)
            elif kind == "move":
                new = rel(dest) or clean(dest)
                if len(sources) > 1 or (dest and (base / clean(dest)).is_dir()):
                    new = new + "/" + old.rsplit("/", 1)[-1]
            if not is_listed(old, new):
                return names_advice(old, new) + (dies_with(old) if new == DELETED else "")
    return None


def dies_with(old: str) -> str:
    """What a piece about to be deleted holds that no other has: said in the refusal, where the delete is decided. The gate
    asks the same at the commit (workshop/bench/donorsGHM.py), so a slow or missing answer here lets nothing past."""
    tool = ROOT / "workshop/bench/donorsGHM.py"
    if not (MASTER and tool.is_file() and (ROOT / old / "install.py").is_file()):
        return ""
    try:
        done = subprocess.run([sys.executable, "-B", str(tool), old], capture_output=True, text=True, encoding="utf-8", timeout=20, cwd=ROOT)
    except (OSError, subprocess.SubprocessError):
        return ""
    return "\nWhat would die with it: " + done.stdout.strip()[:300] if "alone holds" in done.stdout else ""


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
    for warning in broken_renames():          # a warning only: it does not fail the commit
        print("warning: " + warning, file=sys.stderr)
    return 1 if bad else 0


def broken_renames() -> list:
    """Lines of config/renames.txt that can never match: an empty side, or an old path outside the frozen
    folders. A line whose move already happened is history, not broken."""
    path = ROOT / RENAMES
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    found = []
    for number, line in enumerate(lines, 1):
        if "->" not in line or line.strip().startswith("#"):
            continue
        old, new = (side.strip() for side in line.split("->", 1))
        if not old or not new:
            found.append(RENAMES + ":" + str(number) + " is malformed (an empty side): " + line.strip())
        elif not frozen(old):
            found.append(RENAMES + ":" + str(number) + " old path is not under loadout/, workshop/ or .claude/: " + line.strip())
    return found


HOLES = (("bash -c 'touch NOTES.md'", "NOTES.md"), ('sh -lc "echo hi > NOTES.md"', "NOTES.md"), ("env A=1 sudo nice -n 5 touch NOTES.md", "NOTES.md"),
         ("A=1 touch NOTES.md", "NOTES.md"), ("make &> NOTES.md", "NOTES.md"), ("sleep 1 & touch NOTES.md", "NOTES.md"), ("curl -sSo got.json http://x", "got.json"),
         ("ln -s src/x.py LINK", "LINK"), ("echo a | tee scratch/a NOTES.md", "NOTES.md"), ("echo x > ./config/../config/checks.txt", "config/checks.txt"),
         ("sed -i s/a/b/ config/checks.txt", "config/checks.txt"), ("perl -pi -e s/a/b/ config/checks.txt", "config/checks.txt"),
         ("cp src/x.py config/checks.txt", "config/checks.txt"), ("mv config/checks.txt scratch/c", "config/checks.txt"), ("rm config/twins-allowed.txt", "config/twins-allowed.txt"),
         ("bash -c 'rm config/checks.txt'", "config/checks.txt"), ("echo x &> config/do-not-edit.txt", "config/do-not-edit.txt"),
         # writes into a folder named by -t, and curl's --output=: each made a file the guard never saw (PROOF.md, 2026-12-13)
         ("cp -t junk src/x.py", "junk/x.py"), ("mv -t junk src/x.py", "junk/x.py"), ("cp --target-directory=config src/checks.txt", "config/checks.txt"),
         ("mv -tconfig scratch/checks.txt", "config/checks.txt"), ("cp scratch/checks.txt config", "config/checks.txt"),
         ("curl --output=NOTES.md http://x", "NOTES.md"), ("curl -oNOTES.md http://x", "NOTES.md"), ("wget --output-document=NOTES.md http://x", "NOTES.md"),
         # a variable, $(...) and python -c (PROOF.md: every text guard was passed by them)
         ("F=config/checks.txt; echo x > $F", "config/checks.txt"), ('export F=NOTES.md && touch "${F}"', "NOTES.md"),
         ("for f in a NOTES.md; do touch $f; done", "NOTES.md"), ("echo $(touch NOTES.md)", "NOTES.md"), ("echo `touch NOTES.md`", "NOTES.md"),
         ('x="$(echo hi; touch NOTES.md)"', "NOTES.md"),
         ("python -c \"open('config/checks.txt', 'w').write('')\"", "config/checks.txt"),
         ("python3 -c \"import pathlib; pathlib.Path('NOTES.md').write_text('x')\"", "NOTES.md"),
         ("python -c \"from pathlib import Path as P; (P('config') / 'checks.txt').write_text('')\"", "config/checks.txt"),
         ("python -c \"import os; os.makedirs('junk/a')\"", "junk/a"), ("python -c \"import shutil; shutil.copy('a', 'NOTES.md')\"", "NOTES.md"),
         ("python -c \"import os; os.system('touch NOTES.md')\"", "NOTES.md"), ("python -c \"import os; os.remove('config/checks.txt')\"", "config/checks.txt"),
         ("python -c \"f = 'NOTES.md'; open(f, mode='a')\"", "NOTES.md"), ("python -c \"exec('open(\\\"NOTES.md\\\", \\\"w\\\")')\"", "NOTES.md"),
         ("python3 - <<'PY'" + NL + "open('config/checks.txt', 'w')" + NL + "PY", "config/checks.txt"),
         ("python3 <<PY" + NL + "import subprocess" + NL + "subprocess.run(['touch', 'NOTES.md'])" + NL + "PY", "NOTES.md"))
# Where a write lands cannot be read from the text: the target comes back unknown (None), and guard_bash refuses it.
UNKNOWN = ("echo x > $(echo config/checks.txt)", "touch $UNSET_IN_GHM_SELFTEST", "touch `cat name.txt`",
           "python -c \"import sys; open(sys.argv[1], 'w')\" NOTES.md", "python -c \"exec(input())\"",
           "python -c \"import os; os.makedirs(os.environ['X'])\"")
SEGMENTS = (("loadout/x.py", "loadout/*.py", True), ("loadout/a/x.py", "loadout/*.py", False), ("tools/a/b.py", "tools/*", False),
            ("tools/b.py", "tools/*", True), ("config/a/b/c.toml", "config/*/*", False), ("src/a/b/c.py", "src/**", True),
            ("src", "src/**", False), ("docs/30-ref/a/b.md", "docs/*/**", True), ("docs/loose.md", "docs/*/**", False),
            ("loadout/starts/a/b/skeleton/x/y.md", "loadout/starts/*/*/skeleton/**", True),
            ("loadout/starts/a/b/c/skeleton/y.md", "loadout/starts/*/*/skeleton/**", False), (".claude/x/y.md", ".claude/*", False))
HOLES_OK = ("git commit -m 'fix'", "make test 2>&1 | tail -5", "make &> scratch/o.txt", "npm run build & echo started", "bash -c 'ls src'", "env A=1 python tools/check.py",
            "sed -n p config/checks.txt", "sed -i s/a/b/ src/x.py", "cat config/checks.txt > scratch/c.txt", "cp config/checks.txt scratch/c.txt", "curl -sSo scratch/g.json http://x",
            "cp -t scratch config/checks.txt", "curl --output=scratch/g.json http://x", "F=scratch/o.txt; echo hi > $F", 'echo hi > "$HOME/ghm-x.txt"',
            "echo $(git rev-parse HEAD) > scratch/head.txt", "git commit -m \"$(cat <<'EOF'" + NL + "fix: touch NOTES.md; cp a b" + NL + "EOF" + NL + ")\"",
            "python -c \"print(open('config/checks.txt').read())\"", "python -c \"open('scratch/o.txt', 'w').write('x')\"",
            "python -c \"import json, pathlib; json.loads(pathlib.Path('config/x.json').read_text())\"", "python -c \"print('open(1, \\\"w\\\")')\"",
            "python3 - <<'PY'" + NL + "print(open('README.md').read())" + NL + "PY", "for f in src/a.py src/b.py; do python $f; done",
            "echo $((1 + 2)) > scratch/n.txt", 'deck note "a; vars/\\$()/python -c x" 2>&1')


# ---- carried from the neural-lace branch (PR 188): names master did not have; NAME_lace is the branch's own
# ---- version of a name both had, used only by the code below


WORD_BREAK = " \t\r\n;&|()<>"                    # what may come before a # that starts a comment


# where a scan of a heredoc stops, by the innermost open construct (see strip_heredocs)
HEREDOC_STOPS = {"": re.compile(r"[\\'\"`$()<#\n]"), "(": re.compile(r"[\\'\"`$()<#\n]"),
                 '"': re.compile(r"[\\\"`$]"), "((": re.compile(r"[()'\"`\\]"), "a(": re.compile(r"[()'\"`\\]"),
                 "{": re.compile(r"[{}()'\"`\\]")}


SAME_LINE_WORD = re.compile(r"[^\S\n]*(\w+)[^\S\n]*(?=\n|\Z)")   # the rest of a line that is one word (attack round 10)


# A piece of a word (a quoted string, an escaped character, a run of plain characters) with a redirect sign right after
# it. The sign is an operator there too: `echo hi>out.txt` makes the file (attack round 11).
GLUED = re.compile(r"""(?:(?<=\s)|^)#[^\n]*|('[^']*'|"(?:[^"\\]|\\.)*"|\\.|[^\s>&'"\\]+)(&?>)?""", re.S)


# Items 16-21 (2026-12-15). Each command is refused (MORE_REFUSED) or must pass (MORE_FREE) by guard_bash's own checks.
MORE_REFUSED = (
    # A harmless `a > $b; ` in front must not open the way for node code that writes (2026-12-31).
    ("node openSync w", "node -e 'require(\"fs\").openSync(\"config/checks.txt\", \"w\")'"),
    ("node linkSync", "node -e 'fs.linkSync(\"README.md\", \"config/checks.txt\")'"),
    ("node > then writeFileSync", "node -e '1 > $b; fs.writeFileSync(\"config/checks.txt\", \"x\")'"),
    ("node > then a built method name", "node -e '1 > $b; fs[\"write\" + \"FileSync\"](\"config/checks.txt\", \"x\")'"),
    ("node > then a renamed method", "node -e '1 > $b; const {openSync: o} = require(\"fs\"); o(\"config/checks.txt\", \"w\")'"),
    ("node > then code made from text", "node -e '1 > $b; let k = \"con\" + \"structor\"; (() => 1)[k](\"x\")()'"),
    ("node > then a shell", "node -e '1 > $b; child_process.execSync(\"touch config/checks.txt\")'"),
    ("node > with the shell's own redirect", "node -e '1 > 2; 3' > config/checks.txt"),
    ("node in double quotes", 'node -e "1 > $b; c"'),
    # Quotes must not hide a write (2026-12-31). The write after a here-string, awk's "a;b" and the bash -c got past
    # the guard before; the rest were refused already and must stay so.
    ("write after a comment with an apostrophe", "echo a # don't\necho x > config/checks.txt"),
    ("write after $'..' with an escaped quote", "echo $'it\\'s; x' && echo x > config/checks.txt # '"),
    ("write after a here-string", "cat <<< word\necho x > config/checks.txt\nword"),
    ("here-string run by a shell", "sh <<< 'touch config/checks.txt'"),
    ("awk print of a ; to a protected file", "awk '{print \"a;b\" > \"config/checks.txt\"}' README.md"),
    ("bash -c with a quoted ;", "bash -c 'true; echo x > config/checks.txt'"),
    ("patch after a quoted ;", "bash -c 'true; patch -s a < p'"),
    ("patch in awk's system", "awk 'BEGIN{system(\"true; patch -s a < p\")}'"),
    ("patch in os.system", "python3 -c \"import os; os.system('true; patch -s a')\""),
    ("a quoted script piped into a shell", "echo 'true; echo x > config/checks.txt' | sh"),
    ("a quoted script handed to su", "su -c 'true; patch -s a < p'"),
    ("a write in a commit message's $(...)", 'git commit -m "a; $(echo x > config/checks.txt)"'),
    ("a write after a commit message", 'git commit -m "a; b" && echo x > config/checks.txt'),
    ("__import__ os.system", "python3 -c \"__import__('os').system('touch config/checks.txt')\""),
    ("importlib os.system", "python3 -c \"import importlib; importlib.import_module('os').system('touch config/checks.txt')\""),
    ("__import__ pathlib", "python3 -c \"__import__('pathlib').Path('config/checks.txt').write_text('x')\""),
    ("__import__ computed name", "python3 -c \"import sys; __import__(sys.argv[1]).system('true')\" os"),
    ("gh api moves main ref", "gh api -X PATCH repos/o/r/git/refs/heads/main -f sha=abc"),
    ("gh api --method DELETE main", "gh api --method=DELETE repos/o/r/git/refs/heads/main"),
    ("gh api merges", "gh api repos/o/r/merges -f base=main -f head=x"),
    ("gh api contents PUT to default branch", "gh api -X PUT repos/o/r/contents/x.md -f message=m -f content=eA=="),
    ("perl -e open >", "perl -e 'open(F, \">scratch/x\"); print F 1'"),
    ("perl -e unlink", "perl -e 'unlink \"scratch/x\"'"),
    ("node -e writeFileSync", "node -e \"require('fs').writeFileSync('scratch/x', 'y')\""),
    ("ruby -e File.write", "ruby -e 'File.write(\"scratch/x\", \"y\")'"),
    ("sudo perl -E", "sudo perl -E 'system(\"touch x\")'"),
    ("script written then run", "printf 'touch config/checks.txt' > scratch/a.sh && bash scratch/a.sh"),
    ("script heredoc then ./", "cat > scratch/a.sh <<'EOF'" + NL + "touch x" + NL + "EOF" + NL + "chmod +x scratch/a.sh; ./scratch/a.sh"),
    ("xargs writer", "ls | xargs touch config/checks.txt"),
    ("xargs options then writer", "ls | xargs -n 1 -I {} truncate -s0 config/checks.txt"),
    ("find -exec writer", "find . -name x -exec touch config/checks.txt {} \\;"),
    ("find -exec rm", "find scratch -exec rm config/checks.txt {} +"),
    ("truncate", "truncate -s0 config/checks.txt"),
    ("shred", "shred config/checks.txt"),
    ("rsync into the repo", "rsync -a scratch/ config/checks.txt"),
    ("rsync a folder into the repo", "rsync -a scratch/ config/checks.txt"),
    ("script tee then source", "echo 'rm -rf x' | tee scratch/a.sh; source scratch/a.sh"),
    # red team, 2026-12-19: each was let through by guard_bash, fed as a PreToolUse event
    ("glued redirect", "echo x>config/checks.txt"), ("glued append", "echo x>>config/checks.txt"),
    ("glued clobber", "echo x>|config/checks.txt"), ("glued after a word", "ls>config/checks.txt"),
    ("glued after a file", "cat a>config/twins-allowed.txt"), ("glued &>", "echo x&>config/checks.txt"),
    ("glob ?", "echo x > config/che?ks.txt"), ("glob [ ]", "echo x > config/checks.tx[t]"), ("glob *", "echo x > config/chec*.txt"),
    ("cp onto a glob", "cp /dev/null config/check?.txt"), ("cp onto config/ch*", "cp /dev/null config/ch*"),
    ("eval", "eval 'echo x > config/checks.txt'"), ("eval glued", "eval 'echo x>config/checks.txt'"),
    ("awk print >", "awk 'BEGIN{print 1 > \"config/checks.txt\"}'"), ("awk system", "awk 'BEGIN{system(\"touch config/checks.txt\")}'"),
    ("busybox sh -c", "busybox sh -c 'echo > config/checks.txt'"), ("bash heredoc", "bash <<'E'" + NL + "echo x > config/checks.txt" + NL + "E"),
    ("bash here-string", "bash <<< 'echo x > config/checks.txt'"), ("echo piped to sh", "echo 'echo x > config/checks.txt' | sh"),
    ("xargs sh -c", "xargs -I{} sh -c 'echo x > {}' <<< config/checks.txt"), ("echo piped to xargs rm", "echo config/checks.txt | xargs rm"),
    ("find -exec truncate", "find config -name checks.txt -exec truncate -s0 {} +"), ("find -delete everything", "find config -delete"),
    ("ex -sc", "ex -sc 'wq' config/checks.txt"), ("vim -es", "vim -es -c 'normal dd' -c wq config/checks.txt"),
    ("base64 to sh", "echo ZWNobyB4ID4gY29uZmlnL2NoZWNrcy50eHQ= | base64 -d | sh"),
    ("git checkout an old copy", "git checkout HEAD~1 -- config/checks.txt"), ("git -C checkout", "git -C config checkout HEAD~5 -- checks.txt"),
    ("git restore --source", "git restore --source=HEAD~1 config/checks.txt"), ("git rm", "git rm config/twins-allowed.txt"),
    ("git mv", "git mv config/checks.txt config/c2"), ("git checkout the folder", "git checkout HEAD -- config"),
    ("git rm -r the folder", "git rm -r config"), ("rm -r the folder", "rm -r config"), ("rm -rf the folder/", "rm -rf config/"),
    ("mv the folder", "mv config config2"), ("mv the folder/ away", "mv config/ /tmp/"),
    ("cp -r insides into the folder", "cp -r /tmp/fake/. config/"), ("rsync insides into the folder", "rsync -a /tmp/fake/ config/"),
    ("rm -rf . at the root", "rm -rf ."), ("rm -rf * at the root", "rm -rf *"),
    ("tar member", "tar xf /tmp/a.tar config/checks.txt"),
)
MORE_FREE = (
    # `node -e` code that only computes, reads and prints (2026-12-31): the first was still refused as a write to $b.
    ("node comparing with > and ;", "node -e 'if (1 > 2) {}; let y = a > $b'"),
    ("node arrow and a $name", "node -e 'const $n = 1; [1,2].filter(x => x >$n); console.log(1 >$n)'"),
    ("node reads a file, compares", "node -e 'const fs = require(\"fs\"); let $t = fs.readFileSync(\"README.md\", \"utf8\").length; console.log(9 >$t)'"),
    # A ; | & > inside quotes is text (2026-12-31): each of these was refused, most as a write to $y or $p.
    ("quoted > and ; in a commit message", 'git commit -m "x > $y; z"'),
    ("quoted patch in a commit message", 'git commit -m "gate; patch guard.py"'),
    ("quoted dd in a commit message", 'git commit -m "x; dd if=a"'),
    ("quoted git apply in a commit message", "git commit -m 'then; git apply x.patch'"),
    ("awk comparing with > and &&", "awk 'NR>1 && $1!=p+1{print p, $1} {p=$1}' README.md"),
    ("search for a | and a >", "rg 'a|b > $c' loadout"),
    ("jq comparing with > and &&", "jq '.a > 1 && $b' x.json"),
    ("sed with a ; and $p", "sed -n '1p;$p' README.md"),
    ("a PR title with > and ;", 'gh pr create --title "a > b; c" --body "it > $x; y"'),
    ("a quoted gh api line", 'echo "see; gh api -X PUT repos/a/b/git/refs/heads/main"'),
    ("a write named in a comment", "echo a  # don't write x > config/checks.txt"),
    ("python import of a reader", "python3 -c \"__import__('json').loads('1')\""),
    ("importlib read", "python3 -c \"import importlib; print(importlib.import_module('json'))\""),
    ("gh api read", "gh api repos/o/r/pulls"),
    ("gh api graphql", "gh api graphql -f query='{viewer{login}}'"),
    ("gh api comment", "gh api repos/o/r/issues/3/comments -f body=hi"),
    # Max, 2026-12-15: "allow merges I ask for". A PR merge is the reviewed path (its checks, branch protection and
    # Claude Code's own merge prompt gate it); only raw ref moves and branch-to-branch /merges stay refused.
    ("gh api PR merge", "gh api -X PUT repos/o/r/pulls/5/merge -f merge_method=merge"),
    ("gh api other branch", "gh api -X PATCH repos/o/r/git/refs/heads/feature -f sha=abc"),
    ("gh api contents on a branch", "gh api -X PUT repos/o/r/contents/x.md -f branch=work -f message=m"),
    ("read-only xargs", "grep -l x *.md | xargs wc -l"),
    ("read-only xargs grep", "ls | xargs -n 1 grep -c x"),
    ("find -exec read", "find . -name x -exec wc -l {} \\;"),
    ("find -exec grep", "find . -name x -exec grep -l y {} +"),
    ("xargs writer in scratch", "ls | xargs touch scratch/x.txt"),
    ("rsync out of the repo", "rsync -a config/ scratch/"),
    ("perl read", "perl -ne 'print if /x/' README.md"),
    ("perl open read", "perl -e 'open(F, \"<README.md\"); print <F>'"),
    ("node print", "node -e \"console.log(1 > 0)\""),
    ("ruby print", "ruby -e 'puts 1'"),
    ("write a script, run another", "echo hi > scratch/a.sh; bash scratch/b.sh"),
    ("run a script", "bash scratch/a.sh"),
    ("default value", 'echo hi > "${NO_SUCH_VAR_GHM:-scratch}/x.txt"'),
    ("$(pwd)", 'echo hi > "$(pwd)/scratch/x.txt"'),
    ("toplevel", 'echo hi > "$(git rev-parse --show-toplevel)/scratch/x.txt"'),
    ("mktemp", 'echo hi > "$(mktemp)"'),
    ("mktemp dir", 'echo hi > "$(mktemp -d)/x.txt"'),
    # red team, 2026-12-19: the fixes above must not refuse ordinary work
    ("ls the folder", "ls config/"), ("read a protected file", "cat config/checks.txt"), ("rm a build folder", "rm -rf build/"),
    ("glued redirect elsewhere", "echo hi>scratch/o.txt"), ("dup to stderr", "cmd>&2"), ("quiet make", "make >/dev/null 2>&1"),
    ("quoted >", 'grep "x>y" README.md'), ("git checkout a branch", "git checkout main"), ("git checkout -b", "git checkout -b feature"),
    ("git restore --staged", "git restore --staged workshop/x.py"), ("mv a file into the folder", "mv scratch/a.txt config/"),
    ("cp -r a folder into the folder", "cp -r scratch/stuff config/"), ("find -delete pyc", "find . -name '*.pyc' -delete"),
    ("find read", "find config -name checks.txt"), ("eval ssh-agent", 'eval "$(ssh-agent -s)"'), ("awk compare", "awk '$3 > 100 {print}' data.txt"),
    ("awk read a protected file", "awk '{print $1}' config/checks.txt"), ("xargs reads it", "echo config/checks.txt | xargs cat"),
    ("mkdir the folder", "mkdir -p config"), ("tar a folder up", "tar czf scratch/x.tgz config"),
    ("base64 decode only", "echo aGVsbG8gd29ybGQgdGhpcyBpcyBiYXNlNjQ= | base64 -d"),
)
# Known holes, kept red on purpose: (command, environment the guard sees, why it is not caught). The guard reads $F from its
# own environment; the shell's F may have been set differently by an earlier call. The selftest fails when one is fixed, so the marker goes.
XFAIL = (("echo x > $GHM_XFAIL_F", {"GHM_XFAIL_F": "scratch/ok.txt"},
          "a variable set by an earlier call: the guard trusts its own environment, the shell may hold another value"),)


def more_problems() -> list:
    """What guard_bash refuses, as text: the refusal is printed by deny() as a JSON line."""
    import contextlib
    import io
    import tempfile

    global main_refusal
    held_rule = main_refusal                                # the main folder's own rule has its own cases in selftest(), in a
    main_refusal = lambda *a, **k: ""                       # throwaway repo; here it would refuse free commands in a plain clone

    def refused(command):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            guard_bash(command)
        return said.getvalue()
    problems = []
    held_home = os.environ.get("HOME")
    try:
        for label, command in MORE_REFUSED:
            if not refused(command):
                problems.append("hole is open: " + label)
        os.environ["HOME"] = tempfile.gettempdir()
        for label, command in MORE_FREE:
            if (said := refused(command)):
                problems.append("false refusal: " + label + " -> " + said[-160:])
        for command, env, why in XFAIL:
            held = {k: os.environ.get(k) for k in env}
            os.environ.update(env)
            try:
                if None in shell_targets(command, edits=True):
                    problems.append("xfail now passes, move it to MORE_REFUSED: " + command)
            finally:
                for k, v in held.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    finally:
        main_refusal = held_rule
        if held_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = held_home
    return problems


def selftest() -> int:
    """The names freeze, in a throwaway git repo."""
    import shutil
    import tempfile

    global ROOT
    held, tmp, problems = ROOT, Path(tempfile.mkdtemp()), []
    def run(*args):
        # 2026-12-04: the fixture repo takes nothing from the machine: signing, hooks, identity, line ends
        return subprocess.run(("git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                               "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t") + args,
                              cwd=tmp, capture_output=True, text=True)
    def expect(label, got, want):
        if got != want:
            problems.append(label + ": got " + repr(got) + ", wanted " + repr(want))
    # a 1 MB pasted blob took shlex over a minute (2026-12-15): squeezed, its token boundaries stay put
    expect("squeeze: a long blob is one short token", tokens("echo '" + "QUJD" * 2500 + "' > out.bin"),
           ["echo", "QUJD" * 16 + "~", ">", "out.bin"])
    try:
        run("init", "-q", "--template=")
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
        expect("mv of a tracked file", names_refusal("mv workshop/w.py workshop/v.py") is not None, True)
        expect("rm -r refused", names_refusal("rm -r loadout/old") is not None, True)
        expect("rm -rf refused", names_refusal("rm -rf loadout/old") is not None, True)
        expect("git rm refused", names_refusal("git rm loadout/a.py") is not None, True)
        for command in ("git -C . mv loadout/a.py loadout/z.py", "git -c k=v rm loadout/a.py", "bash -c 'git mv loadout/a.py loadout/z.py'", "sudo rm -rf loadout/old"):
            expect("hole: " + command, names_refusal(command) is not None, True)
        for command in ("git -C . status", "git -c k=v log", "git commit -m 'git mv loadout/a.py loadout/z.py'", "env A=1 git diff"):
            expect("must pass: " + command, names_refusal(command), None)
        expect("untracked free", names_refusal("mv loadout/new.py loadout/n2.py"), None)
        if MASTER:                                          # the main folder is no session's to write, by a shell command either
            (tmp / ".git/info").mkdir(exist_ok=True)
            (tmp / ".git/info/exclude").write_text("scratch/\n.claude/worktrees/\n")
            run("worktree", "add", "-q", ".claude/worktrees/w", "-b", "w")
            import contextlib
            import io

            def bash(command: str, where: Path) -> bool:
                global ROOT
                ROOT, said = where, io.StringIO()
                with contextlib.redirect_stdout(said):
                    guard_bash(command, str(where))
                ROOT = tmp
                return "which no session edits" in said.getvalue()

            copy, script = tmp / ".claude/worktrees/w", "python - <<'EOF'\nfrom pathlib import Path\nPath('loadout/a.py').write_text('x')\nEOF"
            expect("main: a redirect onto a tracked file is refused", bash("echo x > loadout/a.py", tmp), True)
            expect("main: a Python heredoc that writes a tracked file is refused", bash(script, tmp), True)
            expect("main: a new file in a tracked folder is refused", bash("echo x > loadout/fresh.py", tmp), True)
            expect("main: scratch/ is free", bash("echo x > scratch/t.txt", tmp), False)
            expect("main: a write into a worktree is free", bash("echo x > .claude/worktrees/w/loadout/a.py", tmp), False)
            expect("main: git commands and reads are free", bash("git merge w && git add loadout && git commit -q -m x && cat loadout/a.py", tmp), False)
            expect("worktree: its own copy is free", bash("echo x > loadout/a.py", copy), False)
            expect("worktree: the same heredoc is free", bash(script, copy), False)
            expect("worktree: a path that reaches the main folder is refused", bash("echo x > " + shlex.quote((tmp / "loadout/a.py").as_posix()), copy), True)
            expect("worktree: ../ back into the main folder is refused", bash("echo x > ../../../loadout/a.py", copy), True)
            expect("worktree: a path outside the repo is free", bash("echo x > " + shlex.quote((tmp.parent / "ghm-elsewhere.txt").as_posix()), copy), False)
        expect("scratch free", names_refusal("rm -rf scratch"), None)
        expect("plain rm of a tracked file is not this guard's", names_refusal("rm loadout/a.py"), None)
        expect("the advice names config/renames.txt", RENAMES in (names_refusal("git mv loadout/a.py loadout/z.py") or ""), True)
        (tmp / RENAMES).write_text("loadout/a.py -> loadout/z.py\nloadout/old -> (deleted)\n")
        expect("listed move allowed", names_refusal("git mv loadout/a.py loadout/z.py"), None)
        expect("other target still refused", names_refusal("git mv loadout/a.py loadout/q.py") is not None, True)
        expect("listed folder delete allowed", names_refusal("rm -rf loadout/old"), None)
        (tmp / RENAMES).unlink()
        refused = lambda c, ps=True: names_refusal(c, powershell=ps) is not None
        expect("ps Move-Item refused", refused("Move-Item loadout/a.py loadout/z.py"), True)
        expect("ps alias mi named", refused("mi -Path loadout/a.py -Destination loadout/z.py"), True)
        expect("ps Rename-Item -NewName refused", refused("Rename-Item loadout/a.py -NewName q.py"), True)
        expect("ps ren -LiteralPath refused", refused("REN -LiteralPath loadout/a.py -NewName q.py"), True)
        expect("ps Remove-Item file refused", refused("Remove-Item loadout/a.py"), True)
        expect("ps del -Recurse refused", refused("del -Recurse loadout/old"), True)
        expect("ps rm file refused in PowerShell", refused("rm loadout/a.py"), True)
        expect("ps untracked free", refused("Move-Item loadout/new.py loadout/n2.py"), False)
        expect("ps untracked delete free", refused("Remove-Item loadout/new.py"), False)
        expect("ps scratch free", refused("Remove-Item -Recurse scratch"), False)
        expect("backslash form refused", refused(r"git mv loadout\a.py loadout\z.py", False), True)
        expect(".\\ form refused", refused(r"git mv .\loadout\a.py loadout\z.py", False), True)
        expect("ps .\\ Remove-Item refused", refused(r"Remove-Item .\loadout\old -Recurse"), True)
        expect("quoted path refused", refused("Move-Item 'loadout/a.py' 'loadout/b c.py'"), True)
        (tmp / "loadout/sp ace.py").write_text("sp\n")
        run("add", "loadout/sp ace.py")
        expect("quoted path with a space refused", refused('Remove-Item ".\\loadout\\sp ace.py"'), True)
        run("rm", "-q", "--cached", "loadout/sp ace.py")
        (tmp / RENAMES).write_text("loadout/a.py -> loadout/z.py\nloadout/a.py -> (deleted)\nloadout/a.py -> loadout/q.py\n")
        expect("ps listed move allowed", refused(r"Move-Item .\loadout\a.py loadout\z.py"), False)
        expect("ps listed rename allowed", refused("Rename-Item loadout/a.py -NewName q.py"), False)
        expect("ps listed delete allowed", refused("Remove-Item loadout/a.py"), False)
        (tmp / RENAMES).write_text("loadout/a.py -> loadout/z.py\nbad/x.py -> y.py\nloadout/c.py ->\n# c -> d\n")
        expect("broken lines found", len(broken_renames()), 2)
        expect("broken lines do not fail the check", names_check(), 0)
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
        old = tmp / "old-note.md"
        old.write_text("the whole old body\n")
        os.utime(old, (time.time() - 30 * 86400, time.time() - 30 * 86400))
        stale = handoff_text(old, "old-note.md")
        expect("stale handoff: the age is named", "30 days old" in stale, True)
        expect("stale handoff: the body is left out", "the whole old body" in stale, False)
        fresh = tmp / "fresh-note.md"
        fresh.write_text("the fresh body\n")
        expect("fresh handoff: passed whole", handoff_text(fresh, "fresh-note.md").endswith("the fresh body\n"), True)
    finally:
        ROOT = held
        shutil.rmtree(tmp, ignore_errors=True)
    for command, lands in HOLES:                     # each was let through; each makes the file it names
        if lands not in [target_relative(t) for t in shell_targets(command, edits=True)]:
            problems.append("a hole is open: " + command)
    # HOLES_OK name $HOME; a runner with no HOME (Windows CI) makes it unreadable, and the guard refuses that on purpose
    held_home = os.environ.get("HOME")
    os.environ["HOME"] = tempfile.gettempdir()
    try:
        for command in HOLES_OK:                     # must still pass: no stray file, no protected file
            if [r for r in map(target_relative, shell_targets(command, edits=True)) if r and protected(r)] or [r for r in map(target_relative, shell_targets(command)) if r and not any(matches(r, g) for g in LAYOUTS["project"])] or names_refusal(command) or None in shell_targets(command, edits=True):
                problems.append("false positive on " + command)
    finally:
        if held_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = held_home
    problems.extend(more_problems())
    # the stamp: an edited stamp must differ from the file's real hash, a true one must match
    held_root = ROOT
    with tempfile.TemporaryDirectory() as box:
        ROOT = Path(box)
        (ROOT / STAMP).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / STAMP).write_text(actual_hash() + "\n", encoding="utf-8")
        expect("a true stamp", stamped() == actual_hash(), True)
        (ROOT / STAMP).write_text("0" + actual_hash()[1:] + "\n", encoding="utf-8")
        expect("an edited stamp", stamped() == actual_hash(), False)
        ROOT.joinpath(STAMP).unlink()
        expect("no stamp", stamped(), "")
        ROOT = held_root
    for command in UNKNOWN:
        if None not in shell_targets(command, edits=True):
            problems.append("an unreadable write is not refused: " + command)
    # a layout `*` is one folder level, as in a shell; fnmatch's crossed `/`, so loadout/*.py let in loadout/a/b/c.py (2026-11-17)
    for path, pattern, want in SEGMENTS:
        if matches(path, pattern) != want:
            problems.append("layout glob " + pattern + (" misses " if want else " lets in ") + path)
    if not matches("config/a/b.txt", "config/*", crosses=True) or not protected("CONFIG/checks.txt"):
        problems.append("a protected pattern no longer covers what is below it")
    if MASTER and (not protected("CLAUDE.md") or not protected("claude.MD") or protected("loadout/x/CLAUDE.md")):
        problems.append("GithubMaster's root CLAUDE.md is not locked, or a CLAUDE.md below it is")
    # the session's own handoff note is the one main-folder edit allowed; another session's, or one not yet made, is not
    held_dir = os.environ.get("GHM_HANDOFF_DIR")
    os.environ["GHM_HANDOFF_DIR"] = "workshop/vaults/perm handoffs"
    note = "workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md"
    expect("own handoff note", own_handoff(note, "8bb5a5b4-8e5d-5735", True), True)
    expect("another session's note", own_handoff(note, "11111111-2222", True), False)
    expect("a note the hook never made", own_handoff(note, "8bb5a5b4-8e5d-5735", False), False)
    expect("a note in another folder", own_handoff("loadout/2026-12-02_0250_8bb5a5b4_handoff.md", "8bb5a5b4", True), False)
    expect("another file in the folder", own_handoff("workshop/vaults/perm handoffs/x.md", "8bb5a5b4", True), False)
    for outside in ("C:x", "C:/x", "D:", "\\x", "../x"):      # a drive or a climb names no folder of this repo, on any system
        os.environ["GHM_HANDOFF_DIR"] = outside
        expect("handoff folder " + outside, own_handoff(outside + "/2026-12-02_0250_8bb5a5b4_handoff.md", "8bb5a5b4", True), False)
    os.environ.pop("GHM_HANDOFF_DIR")
    expect("no handoff folder set", own_handoff(note, "8bb5a5b4", True), False)
    if held_dir is not None:
        os.environ["GHM_HANDOFF_DIR"] = held_dir
    # homes (workshop/maps/HOMES.txt): a name that fits passes, one that does not is refused with the rule, a folder
    # no rule names is refused, and a move between status folders needs no renames.txt line
    table = homes("# c\nt | open/, done/ | tournaments | index\nt/open | YYYY-MM-DD_NAME.txt | open ones | index\n"
                  "r | NAME.md, *.json | repo notes | rule\nbad line\n")
    expect("homes parsed", [h[0] for h in table], ["t", "t/open", "r"])
    with tempfile.TemporaryDirectory() as box:      # the index is in name order on every system (Windows CI, 2026-12-13)
        for name in ("spark-a.json", "SPARK.md", "b.md"):
            Path(box, name).write_text("x\n", encoding="utf-8")
        listed = [line[2:].split(":")[0] for line in home_block(box, ["*"], "w", True).splitlines() if line.startswith("- ")]
        expect("home index order", listed, ["SPARK.md", "b.md", "spark-a.json"])
    for relative, refused in (("t/open/2026-12-12_spark.txt", False), ("t/open/spark.txt", True), ("t/open/README.md", False),
                              ("t/open/2026-13-01_x.txt", True), ("t/open/2026-12-12_Spark.txt", True), ("t/notes.txt", True),
                              ("t/done/2026-12-12_spark.txt", False), ("t/old/x.txt", True), ("r/brain.md", False),
                              ("r/Brain.md", True), ("r/a.json", False), ("r/sub/x.md", True), ("other/x.txt", False)):
        expect("home " + relative, bool(home_refusal(relative, table)), refused)
    expect("home impossible date", bool(home_refusal("t/open/2026-02-30_x.txt", table)), True)
    expect("home leap day", bool(home_refusal("t/open/2028-02-29_x.txt", table)), False)
    expect("half block", block_broken("# t\n" + BLOCK[0] + "\nx\n"), True)
    expect("doubled block", block_broken(("\n".join(BLOCK) + "\n") * 2), True)
    expect("whole block", block_broken("# t\n" + "\n".join(BLOCK) + "\n"), False)
    expect("status move", status_move("t/open/a.txt", "t/done/a.txt", table), True)
    expect("status move renames", status_move("t/open/a.txt", "t/done/b.txt", table), False)
    expect("status move elsewhere", status_move("r/a.md", "t/done/a.md", table), False)
    import contextlib
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        deny("x is not allowed")
    expect("a refusal names the guard", json.loads(said.getvalue())["hookSpecificOutput"]["permissionDecisionReason"],
           "REFUSED (layout): x is not allowed")
    for problem in problems:
        print("FAIL " + problem)
    print("guard selftest: " + ("FAILED, " + str(len(problems)) + " problem(s)" if problems else "ok"))
    return 1 if problems else 0


def guard_bash(command: str, cwd=None, session: str = "") -> int:
    """`cwd` is the folder the shell is in, which Claude Code hands over and a `cd` moves: a relative path
    is judged where it will really land, not as if every command ran at the repo root."""
    opaque = opaque_writer(command)
    if opaque:
        return deny("`" + opaque + "` can write anywhere without saying where, so the guard "
                    "cannot check it. Use the editing tools, which it can see, or put the "
                    "output in scratch/ with an explicit path.")
    if (moved := gh_api_mover(command)):
        return deny(moved + ". Main moves by a reviewed merge, not by a raw API call; ask Max.")
    if (foreign := foreign_writer(command)):
        return deny("`" + foreign + " -e` code that writes files or runs commands is not read by the guard, so it cannot be "
                    "checked. Use the Edit/Write tools, or write the file with a shell redirect to a full literal path.")
    if (script := script_then_run(command, cwd)):
        return deny("this command writes `" + script + "` and then runs it; what the script does is in text the guard does not read. "
                    "Write the file in one call, look at it, and run it in the next.")
    frozen_reason = names_refusal(command, cwd)
    if frozen_reason:
        return deny(frozen_reason)
    for target in shell_targets(command or "", cwd, edits=True):
        if (relative := target_relative(target)) is not None and (protected(relative) or covers(relative)):
            return deny(CLAUDE_MD_LOCKED if relative.lower() == "claude.md" else
                        relative + " is in " + PROTECTED_LIST + " (or fits a protected file) and may not be edited, by a shell command either.")
    for target in shell_targets(command or "", cwd, edits=True, whole=True):
        if (relative := target_relative(target)) is not None and covers(relative, whole=True):
            return deny(relative + " holds a protected file (" + PROTECTED_LIST + "); removing, moving or replacing it "
                        "whole would change that file. Name the files you mean, outside the protected ones.")
    if (hidden := opaque_names_protected(command or "", cwd)):
        return deny(hidden)
    for target in shell_targets(command or "", cwd):
        if target is None:                # like the opaque writers: what cannot be read is not waved through
            return deny("this command writes a file whose path the guard cannot read from the text: a variable "
                        "set elsewhere, what a $(...) prints (only $(pwd), $(mktemp) and $(git rev-parse --show-toplevel) "
                        "are known), a `cd` to such a folder, or Python that builds the "
                        "path (sys.argv, exec). It cannot tell where the file lands. Write that path out in full "
                        "($HOME, ${VAR:-default} and a variable set in the same command are read).")
        relative = target_relative(target)
        if relative is None:              # outside this checkout: not ours to police, unless a worktree's session
            try:                          # reaches back into the main folder by a path that leaves its own copy
                reached = (ROOT / target).resolve().relative_to(main_folder().resolve()).as_posix()
            except (ValueError, OSError):
                continue
            if reason := main_refusal(reached, session, (main_folder() / reached).exists(), main_folder()):
                return deny(reason)
            continue
        if (ROOT / ".git").is_dir() and (reason := main_refusal(relative, session, (ROOT / relative).exists())):
            return deny(reason)           # the main folder: a shell command writes it no more than an editing tool does
        if MASTER and not (ROOT / relative).exists() and (reason := home_refusal(relative)):
            return deny(reason)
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


# GithubMaster's own CLAUDE.md is Max's: sessions kept growing what every session reads (22 lines to 40 in ten days).
# Max edits it on GitHub. Only here: a workspace's CLAUDE.md stays its owner's to edit (2026-12-16).
CLAUDE_MD_LOCKED = ("CLAUDE.md is Max's and locked: he edits it on GitHub, no session does. Do not work around this. "
                    "A fact a later session needs goes in `python .claude/hooks/memory.py add ...`; a rule for one kind of "
                    "task goes in workshop/maps/DEEPER.md or the README of its folder. If CLAUDE.md is wrong, say so and stop.")


def protected_literals() -> list:
    """The protected files as paths: Max's lists, config/do-not-edit.txt's lines, and in GithubMaster the root CLAUDE.md."""
    return [*ALWAYS_PROTECTED, *globs(PROTECTED_LIST), *(("CLAUDE.md",) if MASTER else ())]


def covers(relative: str, whole: bool = False) -> bool:
    """Whether a path a command writes (read as a shell glob: `config/che?ks.txt`, `config/ch*`) fits a protected file;
    whole=True also when it is a folder above one (`rm -r config`, `rm -rf .`, `mv config x`). Case ignored."""
    relative = relative.lower().strip("/") or "."
    for literal in protected_literals():
        parts = literal.lower().split("/")
        shapes = [parts] + ([parts[:k] for k in range(1, len(parts))] + [["."]] if whole else [])
        if any(levels_fit(shape, relative.split("/")) for shape in shapes):
            return True
    return False


OPAQUE_NAMES = {"eval", "busybox", "base64", "xargs", "find", "source", ".", *SHELLS, *AWKS, *EDITORS}
B64_WORD = re.compile(r"[A-Za-z0-9+/]{12,}={0,2}")


def opaque_names_protected(command: str, cwd=None, depth: int = 0) -> str:
    """Why a command is refused when it runs code the guard cannot fully read (eval, awk, busybox, a shell fed
    stdin, xargs or find -exec running a writer, base64 -d) AND names a protected file, even through base64:
    the safe side when the text is opaque. "" when it is not both."""
    text = command
    for word in B64_WORD.findall(command):
        decoded = unbase64(word)
        if decoded and decoded.isprintable():
            text += NL + decoded
            if depth < 2 and guard_quiet(decoded, cwd):
                return "the base64 text in this command decodes to a write the guard refuses: " + decoded[:80]
    lowered = text.lower()
    names = {lit.lower().rsplit("/", 1)[-1] for lit in protected_literals() if not re.search(r"[*?\[]", lit)}
    named = [n for n in names if n in lowered and (n != "claude.md" or re.search(r"(?:^|[\s'\"=/])(?:\./)?claude\.md\b", lowered))]
    if not named:
        return ""
    for words in commands(text):
        name = words[0].rsplit("/", 1)[-1]
        if name not in OPAQUE_NAMES:
            continue
        if name == "find" and not tree_targets("find", words[1:], None, {}) and not any(w in ("-delete", "-fprint", "-fprintf", "-fls") for w in words):
            continue                                     # find that only reads
        if name == "xargs" and all(c.split()[:1] and c.split()[0] in READ_ONLY for c in carried("xargs", words[1:])):
            continue                                     # xargs that only reads
        if name in SHELLS and any(not w.startswith("-") or re.fullmatch(r"-\w*c", w) for w in words[1:]):
            continue                                     # bash -c CODE and bash FILE are read elsewhere
        if name in EDITORS and not any(n in " ".join(words).lower() for n in named):
            continue
        if name in AWKS and not any(w in ("-f", "--file") or w.startswith("-f") for w in words[1:]):
            continue                                     # awk's program is read (awk_writes); one from a file is not
        return ("`" + name + "` runs code the guard cannot fully read, and this command names " + named[0] +
                ", a protected file (" + PROTECTED_LIST + "). Edit with the editing tools, or leave that file alone.")
    if "<<" in text and re.search(r"(?:^|[\s;&|(])(?:\S*/)?(?:" + "|".join(sorted(SHELLS)) + r")\s*(?:-\w+\s*)*<<", text):
        return "a heredoc fed to a shell names " + named[0] + ", a protected file (" + PROTECTED_LIST + ")."
    return ""


def guard_quiet(command: str, cwd=None) -> bool:
    """Whether guard_bash would refuse this command, without printing the refusal."""
    import contextlib
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        guard_bash(command, cwd)
    return bool(said.getvalue())


def protected(relative: str) -> bool:
    """In config/do-not-edit.txt, or one of Max's lists that is protected whatever that file says; case ignored (Windows, macOS).
    In GithubMaster also its root CLAUDE.md."""
    if MASTER and relative.lower() == "claude.md":
        return True
    return any(matches(relative.lower(), pattern.lower(), crosses=True) for pattern in (*ALWAYS_PROTECTED, *globs(PROTECTED_LIST)))


# ------------------------------------------------------------------------ homes (GithubMaster only)
# workshop/maps/HOMES.txt names the folders where one kind of record lives and the names a file there may have. Held
# three ways from this one reading of it: a new file with another name is refused (guard_edit, guard_bash), `--homes`
# faults a tracked one and a stale README block (the commit gate runs it through benchGHM --selftests), and
# `--homes-write` rewrites each home's README block, so the rule is where a session lands. Max, 2026-12-13.
HOMES = "workshop/maps/HOMES.txt"
HOME_CAP = 4_000          # a home's README block is read in one call
TOKENS = {"YYYY": r"\d{4}", "MM": r"(0[1-9]|1[0-2])", "DD": r"(0[1-9]|[12]\d|3[01])", "NAME": r"[a-z0-9][a-z0-9.-]*",
          "ID8": r"[A-Za-z0-9]{8}", r"\*": r"[^/]*"}
BLOCK = ("<!-- home: written from workshop/maps/HOMES.txt by loadout/guards/layout/guard.py --homes-write. "
         "Change HOMES.txt, then run that; never edit inside this block -->", "<!-- /home -->")


def homes(text=None) -> list:
    """(folder, rules, what, index) a line of HOMES.txt; a rule ending in / names a subfolder."""
    text = (ROOT / HOMES).read_text(encoding="utf-8") if text is None and (ROOT / HOMES).is_file() else text or ""
    out = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if line.strip() and not line.lstrip().startswith("#") and len(cells) == 4:
            out.append((cells[0].strip("/"), [rule.strip() for rule in cells[1].split(",") if rule.strip()],
                        cells[2], cells[3] == "index"))
    return out


def fits(name: str, rule: str) -> bool:
    pattern = re.escape(rule.rstrip("/"))
    for token, regex in TOKENS.items():
        pattern = pattern.replace(token, regex)
    if re.fullmatch(pattern, name) is None:
        return False
    if rule.startswith("YYYY-MM-DD"):              # a real date: 2026-02-30 fits the digits and is no day
        import datetime
        try:
            datetime.date.fromisoformat(name[:10])
        except ValueError:
            return False
    return True


def block_broken(text: str) -> bool:
    """A README whose home block is half there, or there twice: rewriting it would guess where the block ends."""
    return text.count(BLOCK[0]) != text.count(BLOCK[1]) or text.count(BLOCK[0]) > 1


def home_refusal(relative: str, table=None):
    """Why `relative` may not be in the home that holds it, or None. Only the home's own level is judged; a subfolder
    a rule names (`open/`) is a home of its own when HOMES.txt gives it a line."""
    table = homes() if table is None else table
    for folder, rules, what, _ in table:
        if not relative.startswith(folder + "/"):
            continue
        name, _, rest = relative[len(folder) + 1:].partition("/")
        if rest:
            if any(rule.endswith("/") and fits(name, rule) for rule in rules) or any(
                    other == folder + "/" + name for other, *_ in table):
                continue
            return (relative + ": " + folder + "/ holds no folder " + name + "/. It holds " + what + ", named "
                    + " or ".join(rules) + " (" + HOMES + ").")
        if name == "README.md" or any(not rule.endswith("/") and fits(name, rule) for rule in rules):
            return None
        return (relative + ": a file in " + folder + "/ is named " + " or ".join(rules) + ", where YYYY-MM-DD is a date "
                "and NAME is lowercase letters, digits, dots and dashes. That folder holds " + what + " (" + HOMES + ").")
    return None


def home_block(folder: str, rules: list, what: str, index: bool) -> str:
    lines = [BLOCK[0], "What lives here: " + what + ".",
             "Name rule: " + ", ".join(("folder " if rule.endswith("/") else "") + rule for rule in rules)
             + ". The layout guard refuses any other new name here; the commit gate faults a tracked one."]
    if index:
        lines.append("")
        # by name as text: Windows compares paths without case, so sorted(paths) put SPARK.md last there and first
        # on Linux, and every Windows checkout called the README block stale (master CI, 2026-12-13)
        for child in sorted((ROOT / folder).iterdir(), key=lambda p: p.name) if (ROOT / folder).is_dir() else []:
            if child.name == "README.md" or child.name.startswith("."):
                continue
            lines.append("- " + child.name + ("/" if child.is_dir() else "") + ": " + about(child))
    return "\n".join(lines + [BLOCK[1]])


def about(path) -> str:
    """Under 100 chars: a home folder's `what`, a JSON file's "for"/"about"/"description", else the first line."""
    if path.is_dir():
        relative = path.relative_to(ROOT).as_posix()
        text = next((what for folder, _, what, _ in homes() if folder == relative), "")
        path = path / "README.md"
        if not text and path.is_file():
            text = "\n".join(line for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[1:])
    elif not path.is_file():
        return ""
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".json":
        try:
            data = json.loads(text)
            text = str(data.get("for") or data.get("about") or data.get("description") or "") if isinstance(data, dict) else ""
        except ValueError:
            text = ""
    first = next((line.strip().lstrip("#").strip() for line in text.splitlines()
                  if line.strip() and not line.startswith("<!--")), "")
    return first if len(first) <= 100 else first[:97] + "..."


def home_readme(folder: str, block: str, text: str) -> str:
    """The README text with its block replaced, or put after its title line, or a new README holding title and block."""
    if BLOCK[0] in text and BLOCK[1] in text:
        start, end = text.index(BLOCK[0]), text.index(BLOCK[1]) + len(BLOCK[1])
        return text[:start] + block + text[end:]
    if not text.strip():
        return "# " + folder + "\n\n" + block + "\n"
    head, _, tail = text.partition("\n")
    return (head + "\n\n" + block + "\n" + tail) if head.startswith("#") else (block + "\n\n" + text)


def tracked_files() -> list:
    run = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True)
    return [name for name in run.stdout.split("\0") if name] if run.returncode == 0 else []


def homes_faults() -> list:
    table, out = homes(), []
    files = tracked_files()
    for relative in files:
        reason = home_refusal(relative, table)
        if reason:
            out.append(reason)
    for folder, rules, what, index in table:
        readme = ROOT / folder / "README.md"
        text = readme.read_text(encoding="utf-8", errors="replace") if readme.is_file() else ""
        block = home_block(folder, rules, what, index)
        if len(block.encode("utf-8")) > HOME_CAP:
            out.append(folder + "/README.md: the home's block is " + str(len(block.encode("utf-8"))) + " bytes, past "
                       + str(HOME_CAP) + ". Split the home into dated or open/done subfolders, each a line in " + HOMES + ".")
        if block_broken(text):
            out.append(folder + "/README.md: its home block is half there or doubled (" + BLOCK[0][:20] + "... and "
                       + BLOCK[1] + "). Mend it by hand to one whole block, then run --homes-write")
        elif home_readme(folder, block, text) != text:
            out.append(folder + "/README.md: its home block is missing or stale. Run: python -S -B "
                       "loadout/guards/layout/guard.py --homes-write")
    return out


def homes_write() -> int:
    """Each home's README block, children first: a parent's index quotes its subfolders' READMEs."""
    for folder, rules, what, index in sorted(homes(), key=lambda home: -home[0].count("/")):
        readme = ROOT / folder / "README.md"
        text = readme.read_text(encoding="utf-8", errors="replace") if readme.is_file() else ""
        if block_broken(text):
            print("left " + folder + "/README.md: its home block is half there or doubled; mend it by hand", file=sys.stderr)
            continue
        new = home_readme(folder, home_block(folder, rules, what, index), text)
        if new != text:
            readme.parent.mkdir(parents=True, exist_ok=True)
            readme.write_text(new, encoding="utf-8", newline="\n")
            print("wrote " + folder + "/README.md")
    return 0


def homes_check() -> int:
    found = homes_faults()
    print("".join(line + "\n" for line in found) + ("HOMES OK" if not found else str(len(found)) + " home faults"))
    return 1 if found else 0


def main_folder() -> Path:
    """The main checkout of the checkout judged: itself, or for a git worktree (its .git is a file that names
    <main>/.git/worktrees/<name>) the folder that holds that .git."""
    try:
        note = (ROOT / ".git").read_text(encoding="utf-8", errors="replace").strip() if (ROOT / ".git").is_file() else ""
        folder = (ROOT / note.removeprefix("gitdir:").strip()).resolve()
        return folder.parents[2] if note and folder.parent.name == "worktrees" else ROOT
    except (OSError, IndexError):
        return ROOT


def main_refusal(relative: str, session: str, exists: bool, main: Path | None = None) -> str:
    """Why a write to this path of GithubMaster's main folder is refused, '' when it is not: a file git ignores
    (scratch/, a worktree under .claude/worktrees/) and the session's own started handoff note are a session's to
    write. One answer for the editing tools and for a shell command: until 2026-12-18 only the tools were asked,
    and a Python heredoc wrote loadout/doctorGHM.py in the main folder."""
    main = main or ROOT
    if not MASTER or own_handoff(relative, session, exists) or subprocess.run(
            ["git", "-C", str(main), "check-ignore", "-q", relative], capture_output=True).returncode == 0:
        return ""
    # No lock and no "is another session live": those go stale. The main folder is simply never a session's to edit.
    # (On 2026-11-17 sessions writing in one folder overwrote each other.)
    return (relative + " is in GithubMaster's main folder, which no session edits. In " + main.as_posix() + " run "
            "`git worktree add .claude/worktrees/<name> -b <name>`, edit and commit there, then here `git merge <name>`.")


def no_moment(piece: str) -> str:
    """What a new piece written by hand is told when no row says what wakes it. The commit gate refuses it (wakesGHM.py
    check, in moments.base's selftest); said here, where it still costs one line to put right."""
    table = ROOT / "loadout/kits/reflex/moments/moments.base/rows.jsonl"
    if not table.is_file() or f'"piece": "{piece}"' in table.read_text(encoding="utf-8", errors="replace"):
        return ""
    return (f"(layout) {piece} is new and nothing says what wakes it: the commit gate refuses that. Give it a row in {table.relative_to(ROOT).as_posix()}, "
            "or have something awake start it (python -B workshop/bench/wakesGHM.py check).")


def guard_edit(tool: str, tool_input: dict, path, relative: str, copy: bool = False, session: str = "") -> int:
    if protected(relative) and relative.lower() == "claude.md":
        return deny(CLAUDE_MD_LOCKED)
    if protected(relative):
        return deny(relative + " is in " + PROTECTED_LIST + " and may not be edited. If it "
                    "is genuinely wrong, say so and stop; the owner changes that list.")
    if not copy and (reason := main_refusal(relative, session, path.exists())):
        return deny(reason)
    if not path.exists() and MASTER and (reason := home_refusal(relative)):
        return deny(reason)
    if not path.exists() and not inside_layout(relative):
        return deny(relative + " is a new file outside the layout this repo allows. Put it in "
                    + ("" if MASTER else "scratch/, or ") + "a folder the layout already names; a new top-level folder is "
                    "the owner's call.")
    born = re.match(r"loadout/(?:kits/[^/]+|guards|checks)/[^/]+/([^/]+\.[^/]+)/install\.py$", relative) if MASTER and not path.exists() else None
    if born and (said := no_moment(born[1])):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": said}}))
        return 0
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
    if "--homes" in sys.argv:
        return homes_check()
    if "--homes-write" in sys.argv:
        return homes_write()
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or asked.get("notebook_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    if "--start" in sys.argv:
        return start()
    if "--stop" in sys.argv:
        return stop()
    tool = event.get("tool_name", "")
    tool_input = asked                # not a dict (a malformed event): read as empty, never a crash (exit 1, guard off)
    if tool == "Bash":
        return guard_bash(str(tool_input.get("command") or ""),     # a command that is not text crashed the guard: exit 1, guard off
                          event.get("cwd") if isinstance(event.get("cwd"), str) else None,
                          session=str(event.get("session_id") or ""))
    if tool == "PowerShell":
        # Only the names freeze: the rest of guard_bash reads posix quoting and escapes, which would
        # misjudge backtick escapes and backslash paths.
        reason = names_refusal(str(tool_input.get("command") or ""),
                               event.get("cwd") if isinstance(event.get("cwd"), str) else None, powershell=True)
        return deny(reason) if reason else 0
    try:
        path = Path(str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")).resolve()
        relative = path.relative_to(ROOT).as_posix()
    except (ValueError, OSError, TypeError):
        return 0                      # not a file in this repo
    if tool in EDITING:               # ROOT is already the checkout that holds the file; a worktree's .git is a file
        return guard_edit(tool, tool_input, path, relative, copy=(ROOT / ".git").is_file(),
                          session=str(event.get("session_id") or ""))
    size = path.stat().st_size if path.is_file() else 0
    reason = read_refusal(relative, size, bool(tool_input.get("limit")))
    return deny(reason) if reason else 0


if __name__ == "__main__":
    sys.exit(main())
