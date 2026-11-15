"""Two guards that cost nothing while nothing is wrong: no model, no network, standard library only, and no
output at all when clean, so they add no tokens to a session. Installed into .claude/hooks/ by setup_repo.py,
or on its own by `python rule_guard.py --install <repo>`.

1. Rule files (Max, 2026-11-14). Claude Code reads CLAUDE.md-type files into sessions, and they cannot enforce
   anything. So none may be added to the repo:
   - PreToolUse (Edit|Write|MultiEdit|NotebookEdit): refuses to create or edit one.
   - SessionStart and Stop: a rule file that was not on disk when the guard was installed is moved to
     .git/rule-quarantine/<time>/, whatever route made it, committed or not. Recoverable from there; .git is
     never read as instructions. Rule files already on disk at install (listed in .git/rule-guard/) stay.

2. Protected files (config/do-not-edit.txt). At SessionStart the guard notes the content (git blob hash) of every
   file the list names, plus the list itself, this hook and .claude/settings.json. At Stop it hashes them again.
   Any file changed, deleted or added during the session, by any route (an edit, cp, mv, sed, rm, a script, a
   commit), and the session may not finish (exit 2). The list used is the one as it stood at session start, so
   editing it mid-session changes nothing. Changes made outside sessions (by Max) are never blocked.

Limits, said plainly: the snapshot is kept in .git/rule-guard/; a session that rewrites it, or edits this hook
before its Stop runs, can get past the check. Only a file Windows refuses to write (the admin folder) cannot be
got past. Claude Code stops re-running a Stop hook after several blocks in a row; the session then ends unfixed.
"""

from __future__ import annotations

import fnmatch
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTE_DIR = ".git/rule-guard"
EXISTING = NOTE_DIR + "/existing.txt"
QUARANTINE = ".git/rule-quarantine"
DO_NOT_EDIT = "config/do-not-edit.txt"
SELF = ".claude/hooks/rule_guard.py"
ALWAYS_PROTECTED = (DO_NOT_EDIT, SELF, ".claude/settings.json")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GONE = "-"

# Files coding agents read as standing instructions. Matched without case (Windows).
RULE_NAMES = {"claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md", ".cursorrules",
              ".windsurfrules", ".clinerules", "copilot-instructions.md"}
RULE_DIRS = (".claude/rules/", ".cursor/rules/", ".github/instructions/", ".clinerules/")


def is_rule_file(rel: str) -> bool:
    rel = rel.replace("\\", "/").lower()
    name = rel.rsplit("/", 1)[-1]
    return name in RULE_NAMES or any(rel.startswith(d) or ("/" + d) in rel for d in RULE_DIRS)


def git(root: Path, *args: str, stdin: str | None = None) -> tuple[int, str]:
    res = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", input=stdin)
    return res.returncode, res.stdout


def head(root: Path) -> str | None:
    code, out = git(root, "rev-parse", "--verify", "-q", "HEAD")
    return out.strip() if code == 0 and out.strip() else None


def files(root: Path, *which: str) -> list[str]:
    code, out = git(root, "ls-files", "-z", *which, "--exclude-standard")
    return sorted({p for p in out.split("\0") if p}) if code == 0 else []


def note_path(root: Path, session: str) -> Path:
    safe = "".join(c for c in session if c.isalnum() or c in "-_") or "unknown"
    return root / NOTE_DIR / f"start-{safe}.json"


# ------------------------------------------------------------------------------------------- rule files


def new_rule_files(root: Path, base: str | None = None) -> list[str]:
    """Rule files on disk that were not on disk when the guard was installed. A committed one is not spared:
    a deleted CLAUDE.md stays in the last commit until Max commits the deletion."""
    present = [p for p in files(root, "--cached", "--others") if is_rule_file(p) and (root / p).is_file()]
    if not present:
        return []
    had: set[str] = set()
    existing = root / EXISTING
    if existing.is_file():
        had |= set(existing.read_text(encoding="utf-8").splitlines())
    return [p for p in present if p not in had]


def quarantine(root: Path, paths: list[str]) -> None:
    if not paths:
        return
    dest = root / QUARANTINE / time.strftime("%Y-%m-%d_%H%M%S")
    for rel in paths:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if git(root, "ls-files", "--error-unmatch", "--", rel)[0] == 0:
            git(root, "rm", "-q", "--cached", "--", rel)
        shutil.move(str(root / rel), str(target))
    with (root / QUARANTINE / "log.txt").open("a", encoding="utf-8") as log:
        for rel in paths:
            log.write(f"{dest.name}\t{rel}\n")


# ------------------------------------------------------------------------------------- protected files


def matches(rel: str, pattern: str) -> bool:
    pattern = pattern.replace("\\", "/")
    if pattern.startswith("./"):
        pattern = pattern[2:]
    if fnmatch.fnmatch(rel, pattern):
        return True
    return pattern.endswith("/**") and rel.startswith(pattern[:-3] + "/")


def read_globs(root: Path) -> list[str]:
    path = root / DO_NOT_EDIT
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return [*ALWAYS_PROTECTED, *(ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#"))]


def hashes(root: Path, paths: list[str]) -> dict[str, str]:
    """Git blob hash of each path; GONE for a path that is not there."""
    there = [p for p in paths if (root / p).is_file()]
    out = {p: GONE for p in paths}
    if there:
        code, text = git(root, "hash-object", "--stdin-paths", stdin="\n".join(there) + "\n")
        if code == 0:
            out.update(zip(there, text.split()))
    return out


def protected_paths(root: Path, globs: list[str]) -> list[str]:
    """Every file on disk the globs name: tracked, untracked and gitignored alike."""
    every = set(files(root, "--cached", "--others")) | set(files(root, "--others", "--ignored"))
    return sorted(p for p in every if any(matches(p, g) for g in globs))


def snapshot(root: Path) -> dict:
    globs = read_globs(root)
    return {"globs": globs, "files": hashes(root, protected_paths(root, globs))}


def protected_changes(root: Path, snap: dict) -> list[str]:
    paths = sorted(set(snap["files"]) | set(protected_paths(root, snap["globs"])))
    now = hashes(root, paths)
    return [p for p in paths if now[p] != snap["files"].get(p, GONE)]


# ---------------------------------------------------------------------------------------------- events


def on_start(event: dict) -> int:
    if not (ROOT / ".git").is_dir():
        return 0
    note = note_path(ROOT, event.get("session_id", ""))
    if not note.is_file():                         # a resumed session keeps the snapshot it first took
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(json.dumps({"head": head(ROOT), **snapshot(ROOT)}), encoding="utf-8")
    quarantine(ROOT, new_rule_files(ROOT, json.loads(note.read_text(encoding="utf-8")).get("head")))
    return 0


def on_stop(event: dict) -> int:
    if not (ROOT / ".git").is_dir():
        return 0
    note = note_path(ROOT, event.get("session_id", ""))
    try:
        snap = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        snap = None                                # no SessionStart seen: start counting from here
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(json.dumps({"head": head(ROOT), **snapshot(ROOT)}), encoding="utf-8")
    quarantine(ROOT, new_rule_files(ROOT, snap.get("head") if snap else head(ROOT)))
    if snap is None:
        return 0
    hits = protected_changes(ROOT, snap)
    if not hits:
        return 0
    listed = "\n".join("  " + p for p in hits[:20])
    base = (snap.get("head") or "")[:12]
    how = (f"git restore --source={base} --staged --worktree -- <path>" if base else "undo the change")
    print(f"Protected (config/do-not-edit.txt) and changed during this session:\n{listed}\n"
          f"Put each back as it was at session start ({how}; a file that did not exist then: delete it). "
          "Only Max changes these.", file=sys.stderr)
    return 2


def on_edit(event: dict) -> int:
    tool_input = event.get("tool_input") or {}
    try:
        rel = Path(tool_input.get("file_path") or "").resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0
    if not is_rule_file(rel):
        return 0
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"{rel} is a rule file (CLAUDE.md type). This repo has none, by Max's choice; "
                                    "put the fact in the folder's README.md instead."}}))
    return 0


# --------------------------------------------------------------------------------------------- install

HOOK = 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rule_guard.py"'


def wire(settings: dict) -> dict:
    """Add this guard's three hooks to a settings dict, after removing any earlier copy of them."""
    hooks = settings.get("hooks", {})
    for event in list(hooks):
        groups = [g for g in hooks[event] if "rule_guard.py" not in json.dumps(g)]
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    hooks.setdefault("SessionStart", []).append({"hooks": [{"type": "command", "command": HOOK + " --start"}]})
    hooks.setdefault("PreToolUse", []).append({"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                                               "hooks": [{"type": "command", "command": HOOK}]})
    hooks.setdefault("Stop", []).append({"hooks": [{"type": "command", "command": HOOK + " --stop"}]})
    settings["hooks"] = hooks
    return settings


def install(repo: Path) -> None:
    repo = repo.resolve()
    dest = repo / SELF
    dest.parent.mkdir(parents=True, exist_ok=True)
    if Path(__file__).resolve() != dest.resolve():
        shutil.copyfile(Path(__file__).resolve(), dest)
    target = repo / ".claude/settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    target.write_text(json.dumps(wire(settings), indent=2) + "\n", encoding="utf-8")
    if (repo / ".git").is_dir():                   # rule files already here at install time are left alone
        note = repo / EXISTING
        note.parent.mkdir(parents=True, exist_ok=True)
        have = {p for p in files(repo, "--cached", "--others") if is_rule_file(p) and (repo / p).is_file()}
        note.write_text("".join(p + "\n" for p in sorted(have)), encoding="utf-8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--install" in sys.argv:
        install(Path(sys.argv[sys.argv.index("--install") + 1]))
        return 0
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    if "--start" in sys.argv:
        return on_start(event)
    if "--stop" in sys.argv:
        return on_stop(event)
    if event.get("tool_name") in EDITING:
        return on_edit(event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
