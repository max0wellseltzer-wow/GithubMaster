"""seed - start a repo that needs nothing afterwards.

    python C:/GithubMaster/starts/seed/seed.base/seed.py C:/<folder> --purpose "<one sentence>"
    python C:/GithubMaster/starts/seed/seed.base/seed.py C:/<folder> --update      # refresh the guard only
    python C:/GithubMaster/starts/seed/seed.base/seed.py --selftest                # prove it, in a temp folder

One file, by design. Every byte a new repo gets is in this file, so there is no
skeleton directory to drift out of step with the script that copies it, and no way to
half-install. Seventeen files land, all of them stdlib-only, and none of them refers
to this preset again: once a repo is seeded it does not care whether C:/GithubMaster
still exists, moved, or changed. That is the only honest way to stop depending on a
future version of a preset - do not depend on the present one either.

What it refuses to do: commit, push, create a GitHub repo, install anything, or reach
the network. It writes files and runs `git init`.

Studied first: C:/GithubMaster/repo-kit (the tool setup) and C:/GithubMaster/project-kit
(the layout). What is kept from them: the layout numbering, the one-plan rule, the
handoff note, the proof-of-done rule, the protected-path list, the startup-cost budget
and the stray-file sweep. What is dropped: the second hook file, the skeleton directory,
the Obsidian and graphify wiring (ask for it with --tools, and the seed works without
it), and every absolute path that pointed outside the repo.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SEED_VERSION = "seed/1"

# --------------------------------------------------------------------------- guard
# The whole protection, in one file, in the repo it protects. Stdlib only. No import
# from this preset, so it keeps working if the preset is deleted.

GUARD = '''"""The repo's one hook. Installed by seed (''' + SEED_VERSION + ''').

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
                           cannot be read from the command (patch, git apply). Still a
                           speed bump: `python script.py` can write anything, and is
                           allowed because forbidding it would forbid the work.
  Stop           sweep for new files outside the layout AND audit every tracked file
                 against it, then refuse to let the session end while either exists.
                 This is the half that holds: it looks at the filesystem afterwards, so
                 it does not care how a file arrived, and a stray that got committed is
                 not invisible to it.
"""

from __future__ import annotations

import fnmatch
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # .claude/guard.py -> the repo root
BIG = 40_000              # a Read over this must be searched or ranged instead
CAP = 3_000               # how much of README / the handoff is printed at startup
CLAUDE_MD_BUDGET = 2_400
STARTUP_BUDGET = 9_000    # everything a session reads before anyone types
HANDOFFS = "docs/80-sessions/handoffs"
WHOLE_OK = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ipynb")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

# Where a file may be. A closed list on purpose: the root names exactly the files other
# programs look for there, so a session cannot leave anything else lying at the top.
LAYOUT = (
    "README.md", "CLAUDE.md", "AGENTS.md", "LICENSE", "pyproject.toml",
    ".gitignore", ".gitattributes", ".mcp.json",
    "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
    "docs/README.md", "docs/*/**", "docs/*/*/**",
    "scratch/**", "data/**", ".claude/*", ".git/**",
)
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
)
OPAQUE_SHELL = (("patch", "patch -p1 < x.patch"), ("git apply", "git apply x.patch"))
INSIDE = ("src/pkg/core.py", "tests/test_pkg.py", "tools/check.py", "config/x.toml",
          "docs/30-reference/terms.md", "scratch/anything", "data/raw/f.csv",
          "README.md", "CLAUDE.md", ".gitattributes")
OUTSIDE = ("NOTES.md", "junk/x.py", "docs/loose.md", "src", "x/y/z.txt")
READS = (  # (path, size, ranged, must refuse)
    (".claude/guard.py", 21_000, False, True),
    (".claude/guard.py", 21_000, True, False),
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
    return any(matches(relative, pattern) for pattern in layout())


def deny(reason: str) -> int:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    return 0


# ------------------------------------------------------------------ session start


def newest_handoff():
    folder = ROOT / HANDOFFS
    notes = sorted(folder.glob("*.md")) if folder.is_dir() else []
    return notes[-1] if notes else None


def clip(path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text.encode("utf-8")) <= CAP:
        return text
    return text[:CAP] + "\\n[cut at " + str(CAP) + " bytes; the rest is in " + path.name + "]"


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
        out.append("\\n--- README.md ---\\n" + clip(readme))
    note = newest_handoff()
    if note is not None:
        out.append("--- newest handoff: " + note.relative_to(ROOT).as_posix() + " ---\\n" + clip(note))
    print("\\n".join(out))
    return 0


# ------------------------------------------------------------------------ shell
# Strip what is not code before looking, and treat a word as a command only where a
# command can start. Without both, a commit message mentioning "cp, mv, mkdir" is read
# as three commands - and a guard that fires on a commit message teaches a session to
# work around it.

HEREDOC = re.compile(r"<<-?\\s*['\\"]?(\\w+)['\\"]?")
SPLIT = re.compile(r"\\|\\||&&|[;|\\n]")
MAKERS = {"touch", "tee", "mkdir", "cp", "mv", "install", "unzip", "curl", "wget", "dd"}
TAKES_LAST = {"cp", "mv", "install"}
DOWNLOAD_FLAGS = {"-o", "-O", "--output", "--output-document"}
# Writers whose target cannot be known from the command text. Refused outright: use the
# editing tools, which the guard can see. The alternative is pretending to check them.
OPAQUE = {"patch", "dd"}
OPAQUE_GIT = {"apply", "checkout-index"}
NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}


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


def tokens(segment: str) -> list:
    """Shell-aware split. shlex unquotes, so a quoted redirect target survives and a
    quoted sentence stays one token - which can never start a command."""
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def redirect_targets(words: list) -> list:
    """Targets of > >> >| . Only an operator token counts, never a quoted sentence."""
    found = []
    for index, word in enumerate(words):
        if word in (">", ">>", ">|"):
            if index + 1 < len(words):
                found.append(words[index + 1])
        elif re.fullmatch(r"\\d?>>?\\|?", word) and index + 1 < len(words):
            found.append(words[index + 1])
        elif re.match(r"^\\d?>>?\\|?[^>|]", word):
            found.append(re.sub(r"^\\d?>>?\\|?", "", word))
    return [target for target in found if target not in NOWHERE]


def shell_targets(command: str) -> list:
    """Paths this command would create, as far as the text can say."""
    found = []
    # `>|` is a redirect, not a pipe. Normalise it first or the splitter below cuts the
    # command in half and the target is lost.
    text = strip_heredocs(command or "").replace(">|", ">")
    for segment in SPLIT.split(text):
        words = tokens(segment.strip())
        if not words:
            continue
        found.extend(redirect_targets(words))
        name = words[0].rsplit("/", 1)[-1].rsplit("\\\\", 1)[-1]
        if name not in MAKERS:
            continue
        plain = [word for word in words[1:] if not word.startswith("-")]
        if name == "dd":
            found.extend(word[3:] for word in words if word.startswith("of="))
        elif name in TAKES_LAST:
            if len(plain) >= 2:
                found.append(plain[-1])
        elif name in ("curl", "wget"):
            for flag, value in zip(words[1:], words[2:]):
                if flag in DOWNLOAD_FLAGS:
                    found.append(value)
        elif name in ("touch", "mkdir"):
            found.extend(plain)
        elif plain:
            found.append(plain[0])
    return found


def opaque_writer(command: str) -> str:
    """The command name if it can write anywhere without saying where, else ""."""
    for segment in SPLIT.split(strip_heredocs(command or "").replace(">|", ">")):
        words = tokens(segment.strip())
        if not words:
            continue
        name = words[0].rsplit("/", 1)[-1].rsplit("\\\\", 1)[-1]
        if name in OPAQUE:
            return name
        if name == "git" and len(words) > 1 and words[1] in OPAQUE_GIT:
            return "git " + words[1]
    return ""


def target_relative(target: str):
    """A shell target as a repo-relative path, or None if it is not in this repo.

    guard_bash and self_check both go through here, so the corpus tests the path the
    guard actually takes rather than the raw text.
    """
    candidate = Path(target)
    if not candidate.is_absolute():
        candidate = ROOT / target
    try:
        return candidate.resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return None


def guard_bash(command: str) -> int:
    opaque = opaque_writer(command)
    if opaque:
        return deny("`" + opaque + "` can write anywhere without saying where, so the guard "
                    "cannot check it. Use the editing tools, which it can see, or put the "
                    "output in scratch/ with an explicit path.")
    for target in shell_targets(command or ""):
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
    if relative.startswith(HANDOFFS + "/") and relative.endswith(".md"):
        if note is None or relative >= note.relative_to(ROOT).as_posix():
            return CAP
    return None


def guard_edit(tool: str, tool_input: dict, path, relative: str) -> int:
    for pattern in globs(PROTECTED_LIST):
        if matches(relative, pattern):
            return deny(relative + " is in " + PROTECTED_LIST + " and may not be edited. If it "
                        "is genuinely wrong, say so and stop; the owner changes that list.")
    if not path.exists() and not inside_layout(relative):
        return deny(relative + " is a new file outside the layout this repo allows. Put it in "
                    "scratch/, or a folder the layout already names; a new top-level folder is "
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
        listed = "\\n".join("  " + path for path in stray[:20])
        print(str(len(stray)) + " new file(s) outside the layout this repo allows:\\n" + listed
              + "\\nMove each one where it belongs, put it in scratch/, or delete it. A new "
              "top-level folder is the owner's call. The session cannot end while they are "
              "there.", file=sys.stderr)
        return 2
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    done = subprocess.run([sys.executable, "-B", "tools/check.py"], cwd=ROOT,
                          capture_output=True, text=True)
    if done.returncode != 0:
        tail = "\\n".join((done.stdout + done.stderr).strip().splitlines()[-30:])
        print("tools/check.py failed (exit " + str(done.returncode) + "). Fix it before "
              "finishing, or say plainly in your final message that it still fails and why.\\n"
              + tail, file=sys.stderr)
        return 2
    return 0


def read_refusal(relative: str, size: int, ranged: bool):
    """Why a Read is refused, or None. The guard is refused whole at any size: it is the
    largest file in the repo, a session never needs it, and its refusals explain themselves."""
    if ranged:
        return None
    if relative.lower() == ".claude/guard.py":
        return ("this is the hook, about " + str(size // 4000 + 1) + "k tokens, and no task "
                "needs it whole: its refusals say what it wants. Search it, or read it with "
                "offset and limit.")
    if size > BIG and not relative.lower().endswith(WHOLE_OK):
        return (relative + " is " + str(size // 1000) + " KB, about " + str(size // 4000)
                + "k tokens. Search it, or read it with offset and limit.")
    return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--start" in sys.argv:
        return start()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    if "--stop" in sys.argv:
        return stop()
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool == "Bash":
        return guard_bash(tool_input.get("command") or "")
    try:
        path = Path(tool_input.get("file_path") or "").resolve()
        relative = path.relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0                      # not a file in this repo
    if tool in EDITING:
        return guard_edit(tool, tool_input, path, relative)
    size = path.stat().st_size if path.is_file() else 0
    reason = read_refusal(relative, size, bool(tool_input.get("limit")))
    return deny(reason) if reason else 0


if __name__ == "__main__":
    sys.exit(main())
'''

# --------------------------------------------------------------------------- check

CHECK = '''"""The one gate. Run it before finishing; the Stop hook runs it too.

    python tools/check.py

Three checks, cheapest first: the layout, the startup cost, and the tests. Each one
prints a line and the exit code is what matters. Nothing here trusts a claim: "done"
means a test ran.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str = "guard"):
    """Import the guard. A module that exits on import is a dead guard, not a success."""
    hook = ROOT / ".claude" / "guard.py"
    spec = importlib.util.spec_from_file_location(name, hook)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except SystemExit:
        raise RuntimeError("the guard exits on import - it has been replaced or disabled")
    return module


def stamp_matches() -> tuple:
    """Hash the guard here, with no import. Catches a guard that cannot even be imported."""
    hook = ROOT / ".claude" / "guard.py"
    stamp = ROOT / ".claude" / "guard.sha256"
    if not hook.is_file():
        return False, "there is no .claude/guard.py: nothing refuses anything"
    if not stamp.is_file():
        return False, "there is no .claude/guard.sha256, so the guard could be swapped unseen"
    want = stamp.read_text(encoding="utf-8").strip()
    got = hashlib.sha256(hook.read_bytes()).hexdigest()
    if want != got:
        return False, ("the guard does not match its stamp. If you changed it on purpose, "
                       "re-stamp with seed.py --update; if not, restore it.")
    return True, "the guard is byte-for-byte the one that was stamped"


def check_layout(hook) -> tuple:
    stray, misplaced = hook.sweep(), hook.audit()
    if stray or misplaced:
        parts = []
        if stray:
            parts.append(str(len(stray)) + " new: " + ", ".join(stray[:5]))
        if misplaced:
            parts.append(str(len(misplaced)) + " committed: " + ", ".join(misplaced[:5]))
        return False, "outside the layout - " + "; ".join(parts)
    return True, "nothing outside the layout, new or committed"


# A guard that crashes or has been neutered fails OPEN: every protection silently
# disappears and nothing says so. The corpus below checks the guard's logic in-process;
# these two payloads answer the one thing it cannot - whether the hook really runs and
# really emits a refusal. Two is enough; more would be spawns proving the same point.
BATTERY = (
    ("a file at the root", {"tool_name": "Write", "tool_input": {
        "file_path": "NOTES.md", "content": "x"}}),
)
ALLOWED = (
    ("a module in src", {"tool_name": "Write", "tool_input": {
        "file_path": "src/PKG/thing.py", "content": "x"}}),
)


def check_guard() -> tuple:
    """Is it the guard that was stamped, does its logic hold, and does the hook run?

    In that order, and the first question is answered without importing anything, so a
    guard that cannot be imported is caught rather than mistaken for a pass.
    """
    ok, detail = stamp_matches()
    if not ok:
        return False, detail
    try:
        live = load("guard_live")
    except RuntimeError as exc:
        return False, str(exc)
    except Exception as exc:
        return False, "the guard will not import: " + type(exc).__name__ + ": " + str(exc)[:70]
    broken = live.self_check()
    if broken:
        return False, "the guard's own corpus fails: " + "; ".join(broken[:3])
    hook = ROOT / ".claude" / "guard.py"
    package = sorted(p.name for p in (ROOT / "src").iterdir() if p.is_dir()) if (ROOT / "src").is_dir() else []
    wrong = []
    for label, payload in BATTERY + ALLOWED:
        body = json.loads(json.dumps(payload).replace("PKG", package[0] if package else "pkg"))
        target = body["tool_input"].get("file_path")
        if target:
            body["tool_input"]["file_path"] = str(ROOT / target)
        done = subprocess.run([sys.executable, "-B", str(hook)], cwd=ROOT,
                              input=json.dumps(body), capture_output=True, text=True)
        if done.returncode != 0:
            return False, "the guard crashed on " + label + ": " + done.stderr.strip()[-90:]
        refused = "deny" in done.stdout
        should = any(label == name for name, _ in BATTERY)
        if refused != should:
            wrong.append(("allowed " if should else "refused ") + label)
    if wrong:
        return False, "the guard is not working: " + "; ".join(wrong)
    return True, ("stamp matches, corpus of " + str(len(live.REFUSE_SHELL) + len(live.ALLOW_SHELL))
                  + " holds, and it refuses " + str(len(BATTERY)) + " live payloads")


def check_startup(hook) -> tuple:
    total, allowed = hook.startup_load(), hook.STARTUP_BUDGET
    line = str(total) + " of " + str(allowed) + " bytes read before a session starts"
    return total <= allowed, line if total <= allowed else line + " - OVER"


def check_tests() -> tuple:
    script = sorted((ROOT / "tests").glob("test_*.py"))
    if not script:
        return False, "no tests/test_*.py to run"
    done = subprocess.run([sys.executable, "-B", str(script[0])], cwd=ROOT,
                          capture_output=True, text=True)
    tail = (done.stdout + done.stderr).strip().splitlines()
    return done.returncode == 0, (tail[-1] if tail else "no output")


def main() -> int:
    # The guard first: every other check calls into it, so a gate that leans on an
    # untrustworthy guard is not a gate.
    verdict = check_guard()
    results = [("guard", *verdict)]
    if verdict[0]:
        hook = load()
        results += [("layout", *check_layout(hook)),
                    ("startup", *check_startup(hook)),
                    ("tests", *check_tests())]
    bad = []
    for name, ok, detail in results:
        print("== " + name + ": " + ("OK" if ok else "FAILED"))
        print("   " + detail)
        if not ok:
            bad.append(name)
    if bad:
        print("\\nCHECK FAILED: " + ", ".join(bad))
        return 1
    print("\\nALL CHECKS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

# ---------------------------------------------------------------------- the files

FILES = {
    "README.md": '''# PROJNAME

PROJPURPOSE

## Start here
1. Before finishing, `python tools/check.py` must print ALL CHECKS PASS (the Stop hook runs it). A plan
   item is done only when marked `[x]` with the test that proves it. A CLAUDE.md, if any, is Max's own;
   `.claude/hooks/rule_guard.py` keeps sessions from writing one.
2. `docs/60-plans/ACTIVE.md` - the one plan.
3. The newest file in `docs/80-sessions/handoffs/` - what the last session did.
4. A folder's own `README.md` names what is in it. Read that before opening files.

## Layout
| folder | holds |
|---|---|
| `src/PROJNAME/` | the code, one package |
| `tests/` | `test_PROJNAME.py` - one stdlib script, prints `PROJUPPER TESTS PASS` |
| `tools/` | `check.py`, the one gate |
| `config/` | settings; `do-not-edit.txt` and `allowed-new.txt` bind the guard |
| `data/` | `raw/` never edited, `derived/` rebuildable (both out of git), `results/` kept |
| `docs/` | numbered by kind; the one plan is `docs/60-plans/ACTIVE.md` |
| `scratch/` | the messy place: any name, no rules, never required reading |

## Commands
```
python tools/check.py
python tests/test_PROJNAME.py
```

Seeded PROJDATE by SEEDVERSION. Nothing in this repo refers to the preset that made it.
''',

    ".gitattributes": '''# One line, and no diff ever churns on line endings again.
* text=auto eol=lf
''',

    ".gitignore": '''__pycache__/
*.pyc
.pytest_cache/
.venv/
graphify-out/
data/raw/*
!data/raw/.gitkeep
data/derived/*
!data/derived/.gitkeep
''',

    "config/do-not-edit.txt": '''# One glob per line, relative to the repo root. .claude/guard.py refuses any edit to a
# path listed here, and the owner is the only one who changes this list.
config/do-not-edit.txt
.claude/guard.py
.claude/settings.json
''',

    "config/allowed-new.txt": '''# Extra places a new file may go, one glob per line, on top of the layout the guard
# already allows. Leave it empty unless this repo is shaped differently.
''',

    "config/README.md": '''# config

Settings. Data, never code.

| file | what it binds |
|---|---|
| `do-not-edit.txt` | paths `.claude/guard.py` refuses to edit. The owner's list |
| `allowed-new.txt` | extra places a new file may go, on top of the built-in layout |
''',

    "src/PROJNAME/__init__.py": '''"""PROJNAME - PROJPURPOSE"""

__version__ = "0.1.0"
''',

    "src/PROJNAME/core.py": '''"""The first real module. Replace this; it exists so the tests have something to run."""

from __future__ import annotations


def ready() -> bool:
    """True when the package imports and runs. The thinnest working path there is."""
    return True
''',

    "src/PROJNAME/README.md": '''# PROJNAME

| file | what it is |
|---|---|
| `__init__.py` | the package and its version |
| `core.py` | the first module; `ready()` is the thin working path the tests check |

This table names every module in the folder. Keep it that way: `tools/check.py` is the
gate, and a session that cannot find a module here will open ten files looking for it.
''',

    "tests/test_PROJNAME.py": '''"""Every test, one stdlib script. Prints PROJUPPER TESTS PASS and exits 0, or fails loudly.

    python tests/test_PROJNAME.py

No framework on purpose: a test suite that needs an install is a test suite that does not
run on a fresh machine. Add a function, add it to CASES, keep each one a single claim.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PROJNAME import core                                            # noqa: E402


def the_package_imports_and_runs():
    assert core.ready() is True


def load_guard():
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("guard", root / ".claude" / "guard.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return guard


def the_guard_knows_the_layout():
    guard = load_guard()
    assert guard.inside_layout("src/PROJNAME/core.py")
    assert guard.inside_layout("scratch/anything.txt")
    assert not guard.inside_layout("NOTES.md")
    assert not guard.inside_layout("junk/thing.py")


def the_guards_own_corpus_holds():
    """Every way a file has ever got past the guard, checked in this repo's own suite.

    The corpus lives in .claude/guard.py, so this keeps working with no preset present.
    """
    problems = load_guard().self_check()
    assert not problems, "; ".join(problems)


def the_guard_has_not_been_quietly_changed():
    guard = load_guard()
    stamp = guard.stamped()
    assert stamp, "no .claude/guard.sha256 - the guard could be swapped unnoticed"
    assert stamp == guard.actual_hash(), (
        "the guard does not match its stamp; re-stamp with seed.py --update if deliberate")


CASES = (the_package_imports_and_runs, the_guard_knows_the_layout,
         the_guards_own_corpus_holds, the_guard_has_not_been_quietly_changed)


def main() -> int:
    failed = []
    for case in CASES:
        try:
            case()
        except AssertionError as exc:
            failed.append(case.__name__ + ": " + (str(exc) or "assertion failed"))
        except Exception as exc:
            failed.append(case.__name__ + ": " + type(exc).__name__ + ": " + str(exc))
    for line in failed:
        print("FAIL " + line, file=sys.stderr)
    if failed:
        print(str(len(failed)) + " of " + str(len(CASES)) + " failed", file=sys.stderr)
        return 1
    print("PROJUPPER TESTS PASS (" + str(len(CASES)) + " cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
''',

    "tests/README.md": '''# tests

One script, `test_PROJNAME.py`, standard library only. It prints `PROJUPPER TESTS PASS`
and exits 0, or prints each failure and exits 1. `tools/check.py` runs it.

No framework on purpose: a suite that needs an install is a suite that does not run on a
fresh machine. Add a function, add it to `CASES`, keep each case to a single claim.
''',

    "tools/README.md": '''# tools

Scripts. None of them is imported by the package.

| file | what it does |
|---|---|
| `check.py` | the one gate: the layout, the startup cost, the tests |

Run `python tools/check.py` before finishing. The Stop hook runs it too, and exits 2 until
it passes.
''',

    "docs/README.md": '''# docs

The map. Numbered by kind. A new numbered folder is the owner's call.

Two folders exist because they are in use. The rest are made the first time something
belongs in one - an empty folder is a promise, not a file.

| folder | holds |
|---|---|
| `50-decisions/` | the owner's rulings, in their words, one line each in that folder's README |
| `60-plans/` | `ACTIVE.md`, the one plan. A second plan file is a mistake |
| `80-sessions/handoffs/` | what a session did, `YYYY-MM-DD_HHMM_title.md`, under 3 KB |
| `20-how-to/` | steps for one task |
| `30-reference/` | exact facts to look up |
| `40-explanation/` | why something is the way it is |
| `70-research/` | `ideas/`, `preregistrations/`, `findings/` |
| `90-archive/` | a replaced file, under `YYYY-MM/` |

The newest handoff is printed at session start, so keep it short and keep it true.
''',

    "docs/60-plans/ACTIVE.md": '''# The plan

One plan, one file. A line is done only when it is marked `[x]` and names the test that
proves it. `python tools/check.py` runs the tests; nothing is done because a session says
it is.

## Done
- [x] The repo stands up: the package imports, the guard knows the layout, and a commit
  message is not read as a command. proof: tests/test_PROJNAME.py

## Next, in order
- [ ] Say what this is for in one paragraph in `README.md`, replacing the seeded line.
- [ ] Replace `src/PROJNAME/core.py` with the first real thing, and add its test case.
- [ ] Write the first ruling in `docs/50-decisions/` the first time a choice is made that
      a later session would otherwise reopen.

## Not doing
- Building a second feature before the first one works end to end.
''',

    "docs/50-decisions/README.md": '''# Decisions

The owner's rulings, in their words. One line each, here.

| file | the ruling |
|---|---|

Nothing in this folder is a session's to write. Quote, do not paraphrase, and add the path
to `config/do-not-edit.txt` once a ruling is settled.
''',

    "docs/80-sessions/handoffs/PROJSTAMP_seeded.md": '''# Seeded

PROJNAME was seeded PROJDATE PROJTIME by SEEDVERSION. Nothing has been built yet.

`python tools/check.py` passes: the layout is clean, startup cost is inside its budget, and
`tests/test_PROJNAME.py` prints `PROJUPPER TESTS PASS`.

## What is here
Seventeen files and nothing else. The package is `src/PROJNAME/` with `core.ready()` as the
thin working path. Tests are one stdlib script. `.claude/guard.py` is the whole protection
in one file and refers to no preset, so this repo does not care whether the preset that
made it still exists.

## What is not done
Everything. `README.md` still carries the seeded purpose line, `core.py` is a placeholder,
and `docs/50-decisions/` is empty.

## Traps
- A new file outside `src/`, `tests/`, `tools/`, `config/`, `docs/<numbered>/`, `scratch/`
  or `data/` is refused by the hook. Put working files in `scratch/`.
- `README.md` and this handoff are read into every session. The hook refuses an
  edit that grows them past their budget; shrinking is always allowed.
- The session cannot end with a stray file. The Stop hook sweeps and exits 2.
''',

    "scratch/README.md": '''# scratch

The messy place. Any name, any depth, no rules, never required reading. Nothing in the
package may depend on anything here.

A file moves out of scratch when a later session will need it: a result that changes what
is done, a fact that keeps being looked up, or code something imports.
''',

    "data/README.md": '''# data

| folder | rule |
|---|---|
| `raw/` | arrives from outside, never edited, not in git |
| `derived/` | anything code can rebuild, not in git |
| `results/` | what a run produced and is worth keeping, in git |
''',
}

# Only the folders .gitignore needs a keeper in. Every other folder in the layout is made
# the first time something belongs in it: an empty folder is a promise, not a file.
EMPTY_DIRS = ("data/raw", "data/derived", "data/results")

# Things that cannot be taken back, refused before auto mode's classifier sees them.
DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)",
    "Bash(git push * -f*)", "Bash(git push --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .*)",
    "Bash(git restore .*)", "Bash(git stash drop*)", "Bash(git stash clear*)",
    "Bash(git filter-branch*)", "Bash(git filter-repo*)", "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
    "Bash(git add -A*)", "Bash(git add --all*)",
    # The guard and its lists are the owner's. A protection a session can rewrite is a
    # preference, and the hook that denies this cannot be the only thing denying it.
    "Edit(.claude/guard.py)", "Write(.claude/guard.py)",
    "Edit(.claude/settings.json)", "Write(.claude/settings.json)",
    "Edit(config/do-not-edit.txt)", "Write(config/do-not-edit.txt)",
]


def settings() -> dict:
    hook = 'python -B "$CLAUDE_PROJECT_DIR/.claude/guard.py"'
    return {
        "$schema": "https://json.schemastore.org/claude-code-settings.json",
        "permissions": {"deny": DENY},
        "hooks": {
            "SessionStart": [{"hooks": [{"type": "command", "command": hook + " --start"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": hook + " --stop"}]}],
            "PreToolUse": [
                {"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                 "hooks": [{"type": "command", "command": hook}]},
                {"matcher": "Bash", "hooks": [{"type": "command", "command": hook}]},
                {"matcher": "Read", "hooks": [{"type": "command", "command": hook}]},
            ],
        },
    }


# ------------------------------------------------------------------------- seeding

NAME_OK = re.compile(r"^[a-z][a-z0-9_]*$")


def fill(text: str, values: dict) -> str:
    for key in ("PROJUPPER", "PROJNAME", "PROJPURPOSE", "PROJDATE", "PROJTIME",
                "PROJSTAMP", "SEEDVERSION"):
        text = text.replace(key, values[key])
    return text


def values_for(package: str, purpose: str) -> dict:
    now = dt.datetime.now()
    return {"PROJNAME": package, "PROJUPPER": package.upper(), "PROJPURPOSE": purpose,
            "PROJDATE": now.strftime("%Y-%m-%d"), "PROJTIME": now.strftime("%H:%M"),
            "PROJSTAMP": now.strftime("%Y-%m-%d_%H%M"), "SEEDVERSION": SEED_VERSION}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def install_guard(repo: Path) -> None:
    """The guard, its stamp, the settings, the gate. Also the whole of --update."""
    import hashlib

    guard = repo / ".claude" / "guard.py"
    write(guard, GUARD)
    write(repo / ".claude" / "guard.sha256",
          hashlib.sha256(guard.read_bytes()).hexdigest() + "\n")
    wanted = settings()
    sibling("settings_merge", "kits/settings/settings.base").merge(
        repo, wanted["hooks"], wanted["permissions"]["deny"])   # adds; never drops a stacked piece's hooks
    write(repo / "tools" / "check.py", CHECK)
    rule_guard().install(repo)   # no rule files; protected files checked by git each Stop (Max, 2026-11-14)


def rule_guard():
    """rule_guard.py from C:/GithubMaster/guards/rules/rules.base/rule_guard.py. Copied into the repo, so the
    seeded repo still needs no preset afterwards."""
    return sibling("rule_guard", "guards/rules/rules.base")


def sibling(name: str, folder: str):
    """A piece from elsewhere in GithubMaster, used while seeding. The seeded repo never imports it."""
    import importlib.util

    source = Path(__file__).resolve().parents[3] / folder / (name + ".py")
    if not source.is_file():
        raise SystemExit("REFUSED: " + str(source) + " is missing; seed installs from there.")
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seed(folder: Path, purpose: str, package: str, run_git: bool = True) -> list:
    values = values_for(package, purpose)
    made = []
    for relative, text in FILES.items():
        target = repo_path = folder / fill(relative, values)
        write(target, fill(text, values))
        made.append(repo_path.relative_to(folder).as_posix())
    for relative in EMPTY_DIRS:
        write(folder / relative / ".gitkeep", "")
        made.append(relative + "/.gitkeep")
    install_guard(folder)
    made += [".claude/guard.py", ".claude/settings.json", "tools/check.py", ".claude/hooks/rule_guard.py"]
    if run_git and not (folder / ".git").exists():
        # -b main because every GitHub default is main, and renaming later is friction.
        done = subprocess.run(["git", "init", "-q", "-b", "main"], cwd=folder,
                              capture_output=True, text=True)
        if done.returncode != 0:                       # git older than 2.28
            subprocess.run(["git", "init", "-q"], cwd=folder, check=False)
    return sorted(made)


def check(folder: Path) -> int:
    done = subprocess.run([sys.executable, "-B", "tools/check.py"], cwd=folder,
                          capture_output=True, text=True)
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def doctor(folder: Path) -> int:
    """Read-only. Works on any repo, seeded or not: what is out of place, and what it costs.

    Nothing here writes, so it is safe to point at a repo that was never seeded - which is
    the point, because the repos that need looking at are the ones that grew without this.
    """
    import hashlib
    import importlib.util

    print("doctor: " + str(folder))
    if not folder.is_dir():
        print("  there is no such folder")
        return 1
    guard = folder / ".claude" / "guard.py"
    if not guard.is_file():
        print("  no .claude/guard.py: this repo is not seeded, so nothing refuses anything.")
        print("  Seed a new one, or copy the guard in with --update after seeding.")
        return 1
    spec = importlib.util.spec_from_file_location("guard_doctor", guard)
    live = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(live)
    except Exception as exc:
        print("  the guard will not import: " + type(exc).__name__ + ": " + str(exc))
        return 1
    stamp = live.stamped()
    now = hashlib.sha256(guard.read_bytes()).hexdigest()
    print("  stamp        " + ("matches" if stamp == now else
                               ("MISSING" if not stamp else "DOES NOT MATCH - the guard changed")))
    problems = live.self_check()
    print("  corpus       " + ("holds (" + str(len(live.REFUSE_SHELL) + len(live.ALLOW_SHELL))
                               + " cases)" if not problems else
                               str(len(problems)) + " FAILING: " + "; ".join(problems[:3])))
    stray, misplaced = live.sweep(), live.audit()
    print("  new files    " + (str(len(stray)) + " outside the layout: " + ", ".join(stray[:6])
                               if stray else "none outside the layout"))
    print("  tracked      " + (str(len(misplaced)) + " outside the layout: "
                               + ", ".join(misplaced[:6]) if misplaced
                               else "none outside the layout"))
    load = live.startup_load()
    print("  startup      " + str(load) + " of " + str(live.STARTUP_BUDGET)
          + " bytes read before a session starts"
          + ("" if load <= live.STARTUP_BUDGET else "  OVER"))
    bad = bool(problems or stray or misplaced or stamp != now or load > live.STARTUP_BUDGET)
    print("  verdict      " + ("something needs attention" if bad else "healthy"))
    return 1 if bad else 0


# ------------------------------------------------------------------------ selftest


def selftest() -> int:
    """Build a repo in a temp folder, try to make a mess in it, and report."""
    import importlib.util

    base = Path(tempfile.mkdtemp(prefix="seed-selftest-"))
    repo = base / "widget"
    problems = []
    try:
        made = seed(repo, "a seed self-test", "widget")
        if check(repo) != 0:
            problems.append("tools/check.py did not pass on a fresh repo")

        spec = importlib.util.spec_from_file_location("guard", repo / ".claude" / "guard.py")
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)

        def refused(payload) -> bool:
            done = subprocess.run([sys.executable, "-B", str(repo / ".claude" / "guard.py")],
                                  cwd=repo, input=json.dumps(payload), capture_output=True,
                                  text=True)
            if done.returncode != 0:
                problems.append("the guard CRASHED: " + done.stderr.strip()[-100:])
                return False
            return "deny" in done.stdout

        def write_event(relative):
            return {"tool_name": "Write",
                    "tool_input": {"file_path": str(repo / relative), "content": "x"}}

        def bash_event(command):
            return {"tool_name": "Bash", "tool_input": {"command": command}}

        must_refuse = [
            ("a file at the root", write_event("NOTES.md")),
            ("a new top-level folder", write_event("junk/x.py")),
            ("a protected path", {"tool_name": "Edit", "tool_input": {
                "file_path": str(repo / "config" / "do-not-edit.txt"),
                "old_string": "config", "new_string": "x"}}),
            ("the guard itself", {"tool_name": "Edit", "tool_input": {
                "file_path": str(repo / ".claude" / "guard.py"),
                "old_string": "BIG", "new_string": "x"}}),
            ("a shell redirect to the root", bash_event("echo hi > NOTES.md")),
            ("a shell mkdir of a new folder", bash_event("mkdir -p junk")),
            ("a download into the root", bash_event("curl -s http://x -o got.json")),
        ]
        must_allow = [
            ("a module in src", write_event("src/widget/thing.py")),
            ("a file in scratch", write_event("scratch/notes.md")),
            ("a doc in a numbered folder", write_event("docs/30-reference/terms.md")),
            ("shrinking README.md",
             {"tool_name": "Write", "tool_input": {"file_path": str(repo / "README.md"),
                                                   "content": "small"}}),
            ("a commit whose message mentions cp and mv",
             bash_event("git commit -m 'stop cp and mv making a mess'")),
            ("a redirect to /dev/null", bash_event("python tools/check.py > /dev/null")),
            ("plain work", bash_event("git status --porcelain")),
        ]
        for label, payload in must_refuse:
            if not refused(payload):
                problems.append("ALLOWED but must refuse: " + label)
        for label, payload in must_allow:
            if refused(payload):
                problems.append("REFUSED but must allow: " + label)

        spec2 = importlib.util.spec_from_file_location("g2", repo / ".claude" / "guard.py")
        live = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(live)
        corpus = live.self_check()
        if corpus:
            problems.append("the guard's own corpus fails: " + "; ".join(corpus[:3]))
        if live.stamped() != live.actual_hash():
            problems.append("the integrity stamp does not match a freshly written guard")
        if doctor(repo) != 0:
            problems.append("--doctor is unhappy with a freshly seeded repo")

        (repo / "LEFTOVER.md").write_text("no hook saw this\n", encoding="utf-8")
        (repo / "scratch" / "fine.md").write_text("allowed\n", encoding="utf-8")
        stray = guard.sweep()
        if "LEFTOVER.md" not in stray:
            problems.append("the sweep missed a file a script wrote at the root")
        if "scratch/fine.md" in stray:
            problems.append("the sweep flagged an allowed file")
        (repo / "LEFTOVER.md").unlink()
        if guard.sweep():
            problems.append("the sweep still complains after the stray file is gone")

        rule_hook = repo / ".claude" / "hooks" / "rule_guard.py"
        if (repo / "CLAUDE.md").exists():
            problems.append("a seeded repo has a CLAUDE.md")
        wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if not all("rule_guard.py" in json.dumps(wired["hooks"].get(e, []))
                   for e in ("SessionStart", "PreToolUse", "Stop")):
            problems.append("rule_guard.py is not wired for SessionStart, PreToolUse and Stop")

        def rule_run(mode, payload):
            return subprocess.run([sys.executable, "-B", str(rule_hook)] + mode, cwd=repo,
                                  input=json.dumps(payload), capture_output=True, text=True)

        if "deny" not in rule_run([], write_event("CLAUDE.md")).stdout:
            problems.append("the rule guard let the editing tools write a CLAUDE.md")
        session = {"session_id": "selftest"}
        rule_run(["--start"], session)
        (repo / "src" / "widget" / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        done = rule_run(["--stop"], session)
        if done.returncode != 2 or "AGENTS.md" not in done.stderr:
            problems.append("the rule guard did not report a shell-made AGENTS.md")
        if not (repo / "src" / "widget" / "AGENTS.md").exists():
            problems.append("the rule guard moved or deleted a rule file it cannot attribute")
        if rule_run(["--stop"], session).returncode != 0:
            problems.append("the rule guard blocked twice on one change")

        print("\nseeded " + str(len(made)) + " files")
        print("refusals checked: " + str(len(must_refuse)) + "   allowances checked: "
              + str(len(must_allow)) + "   sweep checked: 3   rule guard checked: 6")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SELFTEST " + ("FAILED: " + str(len(problems)) + " problem(s)" if problems else "OK"))
    return 1 if problems else 0


# ---------------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="seed", description="Start a repo that needs nothing afterwards.")
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--purpose", default="", help="one sentence: what this is")
    parser.add_argument("--name", default="", help="python package name; default the folder's")
    parser.add_argument("--update", action="store_true",
                        help="refresh the guard, the settings and tools/check.py only")
    parser.add_argument("--remote", default="", help="set origin to this URL; never pushes")
    parser.add_argument("--doctor", action="store_true",
                        help="read-only: report on any repo, seeded or not")
    parser.add_argument("--force", action="store_true",
                        help="with --update, overwrite a guard that has been edited")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        return selftest()
    if args.folder is None:
        parser.error("a folder is required (or --selftest)")
    folder = args.folder.resolve()

    if args.doctor:
        return doctor(folder)

    if args.update:
        if not (folder / ".claude").is_dir():
            parser.error(str(folder) + " has no .claude/ - seed it first")
        guard = folder / ".claude" / "guard.py"
        stamp = folder / ".claude" / "guard.sha256"
        if guard.is_file() and stamp.is_file() and not args.force:
            import hashlib

            if hashlib.sha256(guard.read_bytes()).hexdigest() != stamp.read_text(
                    encoding="utf-8").strip():
                parser.error("the guard has been edited since it was stamped. Overwriting it "
                             "would throw that away - pass --force if that is what you want.")
        install_guard(folder)
        print("UPDATED " + str(folder) + "  (guard, settings, tools/check.py)")
        return check(folder)

    if folder.exists() and any(folder.iterdir()):
        parser.error(str(folder) + " is not empty. --update refreshes an existing repo.")
    if not args.purpose.strip():
        parser.error("--purpose is required: one sentence saying what this is")
    package = (args.name or folder.name).lower().replace("-", "_").replace(".", "_")
    if not NAME_OK.match(package):
        parser.error("package name " + package + " must match [a-z][a-z0-9_]*; pass --name")

    folder.mkdir(parents=True, exist_ok=True)
    made = seed(folder, args.purpose.strip(), package)
    if args.remote:
        subprocess.run(["git", "remote", "add", "origin", args.remote], cwd=folder, check=False)
    print("seeded " + str(len(made)) + " files in " + str(folder))
    code = check(folder)
    print("\nSEEDED " + str(folder) + "  (nothing committed, nothing pushed)")
    print("first read: README.md, then docs/60-plans/ACTIVE.md")
    return code


if __name__ == "__main__":
    sys.exit(main())
