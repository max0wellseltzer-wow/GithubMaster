"""The one Claude Code hook every repo made from this preset gets. Installed by setup_repo.py into
.claude/hooks/. One file on purpose: a repo with three hook files is a repo where a preset re-run silently
drops two of them.

SessionStart (`--start`): prints the house rules, the root README.md and the newest handoff note, so every
  session has read them without spending a tool call and without any file existing for the rules alone.
  README and handoff are each cut at CAP bytes.
PreToolUse (Read): refuses to read a file over BIG bytes whole; the session searches it or reads a part.
PreToolUse (Bash): refuses the common ways a shell makes a file outside the layout - a redirect, tee, touch,
  cp, mv, mkdir, a download. Not a wall: a script can always write a file some other way. That is what the Stop
  sweep is for, and the two together are the point - deny what is cheap to catch, and refuse to let the session
  END while anything got through.
PreToolUse (Edit|Write|MultiEdit|NotebookEdit): refuses three things outright, because a printed warning is
  not a protection:
    - a path listed in config/do-not-edit.txt
    - an edit that grows what every session reads at startup past STARTUP_BUDGET
    - a new file outside the repo's declared layout (ALLOWED_NEW), which is how a tidy repo becomes a mess
"""

from __future__ import annotations

import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIG = 40_000
CAP = 3_000
HANDOFF_DIRS = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")
WHOLE_OK = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ipynb")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
DO_NOT_EDIT = "config/do-not-edit.txt"

# What a session reads before anyone types. CLAUDE.md is injected whole; the README and the
# newest handoff are printed by this hook, cut at CAP, so only the cap is charged.
STARTUP_BUDGET = 9_000
CLAUDE_MD_BUDGET = 2_400

# Where a NEW file may be created. Everything else needs the owner's say-so. Globs, posix.
ALLOWED_NEW_BUILTIN = (
    "scratch/**", "data/derived/**", "data/raw/**", "data/records/**", "data/witness/**",
    "docs/*/**", "src/**", "tests/**", "tools/*", "config/*", "config/*/*",
    "brain/**", ".claude/hooks/*", ".obsidian/*", "graphify-out/**", ".git/**",
)
ALLOWED_EXTRA = "config/allowed-new.txt"   # optional, one glob per line, # for comments

RULES = ("House rules, enforced in code and not by your memory: "
         "a folder's README.md lists what is in it, so read that, then only the file you need; "
         "search (Grep, or the graphify graph) before opening files; read a big file in parts; "
         "run the checks once, when the work is done. "
         "A new file goes where the layout already allows one, and nowhere else. "
         "Nothing you write may grow what the next session reads at startup. "
         "Commit by concern, not by session: one commit per package or coherent change. "
         "These are refused by the hook, so do not spend tokens arguing with them.")


# --------------------------------------------------------------------- session start


def clip(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    return text if len(text.encode("utf-8")) <= CAP else text[:CAP] + f"\n[cut at {CAP} bytes; the rest is in {path.name}]"


def newest_handoff() -> Path | None:
    for folder in HANDOFF_DIRS:
        notes = sorted((ROOT / folder).glob("*.md")) if (ROOT / folder).is_dir() else []
        if notes:
            return notes[-1]
    return None


def start() -> int:
    out = [RULES]
    if (ROOT / "README.md").is_file():
        out.append("\n--- README.md ---\n" + clip(ROOT / "README.md"))
    note = newest_handoff()
    if note is not None:
        out.append(f"--- newest handoff: {note.relative_to(ROOT).as_posix()} ---\n" + clip(note))
    print("\n".join(out))
    return 0


# ------------------------------------------------------------------------ the guards


def deny(reason: str) -> int:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    return 0


def globs(relative_file: str) -> list:
    path = ROOT / relative_file
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]


def protected() -> list:
    return globs(DO_NOT_EDIT)


def allowed_new() -> tuple:
    """Where a new file may go: the built-in layout plus whatever this repo adds."""
    return tuple(ALLOWED_NEW_BUILTIN) + tuple(globs(ALLOWED_EXTRA))


def matches(relative: str, pattern: str) -> bool:
    if fnmatch.fnmatch(relative, pattern):
        return True
    return pattern.endswith("/**") and relative.startswith(pattern[:-3] + "/")


def startup_load(sizes: dict | None = None) -> int:
    """Bytes a session reads before anyone types. `sizes` overrides one path's size."""
    sizes = sizes or {}
    total = 0
    for name, capped in (("CLAUDE.md", False), ("README.md", True)):
        path = ROOT / name
        size = sizes.get(name, path.stat().st_size if path.is_file() else 0)
        total += min(size, CAP) if capped else size
    note = newest_handoff()
    if note is not None:
        key = note.relative_to(ROOT).as_posix()
        total += min(sizes.get(key, note.stat().st_size), CAP)
    return total


def startup_allowance(relative: str) -> int | None:
    if relative == "CLAUDE.md":
        return CLAUDE_MD_BUDGET
    if relative == "README.md":
        return CAP
    note = newest_handoff()
    if relative.startswith(HANDOFF_DIRS[0] + "/") and relative.endswith(".md"):
        if note is None or relative >= note.relative_to(ROOT).as_posix():
            return CAP
    return None


def projected(tool: str, tool_input: dict, path: Path) -> int:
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


def guard_edit(tool: str, tool_input: dict, path: Path, relative: str) -> int:
    for pattern in protected():
        if matches(relative, pattern):
            return deny(f"{relative} is in {DO_NOT_EDIT} and may not be edited. If it is genuinely "
                        "wrong, say so and stop; the owner changes that list.")

    is_new = not path.exists()
    if is_new and not any(matches(relative, pattern) for pattern in allowed_new()):
        return deny(f"{relative} is a new file outside the layout this repo allows. A new file goes in "
                    "scratch/, or in a folder the layout already names, and a new top-level folder is the "
                    "owner's call. Put it in scratch/ or ask.")

    allowance = startup_allowance(relative)
    if allowance is None:
        return 0
    was = path.stat().st_size if path.is_file() else 0
    will_be = projected(tool, tool_input, path)
    if will_be <= was:
        return 0
    before = min(was, CAP) if relative != "CLAUDE.md" else was
    after = min(will_be, CAP) if relative != "CLAUDE.md" else will_be
    if after <= before:
        return 0
    if after > allowance:
        return deny(f"{relative} is read into every session, and this takes it from {was} to {will_be} "
                    f"bytes, past its {allowance}-byte budget. Every byte here is paid on every startup, "
                    "forever. Cut something else in the file, or ask the owner.")
    total = startup_load({relative: will_be})
    if total > STARTUP_BUDGET:
        return deny(f"{relative} would take everything a session reads at startup to {total} bytes, past "
                    f"the {STARTUP_BUDGET}-byte budget. Cut a startup file first, or ask the owner.")
    return 0


# Shell forms that make a file. Anything not here is caught by the Stop sweep instead.
REDIRECT = re.compile(r"(?<![0-9&])>>?\s*([^\s|&;<>]+)")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?")
QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")
SPLIT = re.compile(r"\|\||&&|[;|\n]")
MAKERS = {"touch", "tee", "mkdir", "cp", "mv", "install", "unzip", "curl", "wget"}
TAKES_LAST = {"cp", "mv", "install"}
DOWNLOAD_FLAGS = {"-o", "-O", "--output", "--output-document"}


def strip_noise(command: str) -> str:
    """Drop what is not code: heredoc bodies and quoted spans.

    A commit message is not a command, and the guard used to read one as seven.
    """
    found = HEREDOC.search(command)
    if found:
        marker = found.group(1)
        head = command[: found.end()]
        rest = command[found.end():]
        lines = rest.splitlines()
        for index, line in enumerate(lines):
            if line.strip() == marker:
                rest = "\n".join(lines[index + 1:])
                break
        else:
            rest = ""
        command = head + "\n" + rest
    return QUOTED.sub(" ", command)


def shell_targets(command: str) -> list:
    """Paths this command would create. Only words where a command can start count."""
    found = []
    for segment in SPLIT.split(strip_noise(command)):
        segment = segment.strip()
        if not segment:
            continue
        for raw in REDIRECT.findall(segment):
            if raw not in ("/dev/null", "NUL", "nul"):
                found.append(raw)
        words = segment.split()
        if not words:
            continue
        name = words[0].rsplit("/", 1)[-1]
        if name not in MAKERS:
            continue
        plain = [word for word in words[1:] if not word.startswith("-")]
        if name in TAKES_LAST:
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


def guard_bash(command: str) -> int:
    if not command:
        return 0
    for target in shell_targets(command):
        candidate = Path(target)
        if not candidate.is_absolute():
            candidate = ROOT / target
        try:
            relative = candidate.resolve().relative_to(ROOT).as_posix()
        except (ValueError, OSError):
            continue                      # outside this repo: not ours to police
        if candidate.exists():
            continue                      # an existing path is a different question
        if any(matches(relative, pattern) for pattern in allowed_new()):
            continue
        return deny(f"this command would make {relative}, outside the layout this repo allows. A new file "
                    "goes in scratch/, or a folder the layout already names; a new top-level folder is the "
                    "owner's call.")
    return 0


def guard_read(tool_input: dict, path: Path, relative: str) -> int:
    size = path.stat().st_size if path.is_file() else 0
    if size <= BIG or tool_input.get("limit") or relative.lower().endswith(WHOLE_OK):
        return 0
    return deny(f"{relative} is {size // 1000} KB, about {size // 4000}k tokens. Search it with Grep, "
                "or Read it with offset and limit.")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    if "--start" in sys.argv:
        return start()
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool == "Bash":
        return guard_bash(tool_input.get("command") or "")
    try:
        path = Path(tool_input.get("file_path") or "").resolve()
        relative = path.relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0  # not a file in this repo
    if tool in EDITING:
        return guard_edit(tool, tool_input, path, relative)
    return guard_read(tool_input, path, relative)


if __name__ == "__main__":
    sys.exit(main())
