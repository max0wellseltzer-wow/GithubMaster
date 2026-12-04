"""Two guards that cost nothing while nothing is wrong: no model, no network, standard library only, and no
output at all when clean, so they add no tokens to a session. Installed into .claude/hooks/ by rules.base/install.py,
or on its own by `python rule_guard.py --install <repo>`.

1. Rule files (CLAUDE.md and the like). Max, 2026-11-14: a CLAUDE.md is allowed only if Max writes it, holding
   his styles and preferences and saying what work it applies to. So a session may not write one:
   - PreToolUse (Edit|Write|MultiEdit|NotebookEdit): refuses to create or edit any rule file.
   - Stop: a rule file that was not on disk when the session started is reported, like a protected change
     below, whatever route made it. It is never moved or deleted: Max may have made it himself while the
     session was open, and the hook cannot tell his file from a session's.
   - Rule files on disk at session start are protected like the files below.

2. Protected files (config/do-not-edit.txt). At SessionStart the guard notes the content (git blob hash) of every
   file the list names, plus the list itself, this hook, .claude/settings.json and the rule files present. At Stop
   it hashes them again. A file changed, deleted or added while the session was open, by any route (an edit,
   cp, mv, sed, rm, a script, a commit), blocks the Stop once (exit 2) with an order to report it to Max, never
   to undo it. The list used is the one as it stood at session start, so editing it mid-session changes nothing.
   Stop runs after every reply, so each change is reported once (recorded in the snapshot), and a Stop that
   Claude Code marks stop_hook_active is never blocked again.

Limits, said plainly: the hook sees the disk, not who wrote to it, so a change by Max or by another session open
at the same time is reported too; that is why it orders a report and not an undo. The snapshot is kept in
.git/rule-guard/; a session that rewrites it, or edits this hook before its Stop runs, can get past the check.
Only a file Windows refuses to write (the admin folder) cannot be got past. A Stop that runs with no
SessionStart before it cannot tell who made a rule file, so it leaves them alone.
"""

from __future__ import annotations

import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()      # the root, whether this was copied into .claude/hooks/ or runs where it lives
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
# A copy installed as <repo>/.claude/hooks/ guards that repo (a git repo: a user-level ~/.claude/hooks/ install still
# follows CLAUDE_PROJECT_DIR). Folder names compared without case, for Windows.
_COPY = ([p.name.lower() for p in HERE.parents[:2]] == ["hooks", ".claude"] and (HERE.parents[2] / ".git").exists())
if (_SESSION and not _COPY and Path(_SESSION).is_dir()
        and Path(_SESSION).resolve() not in (ROOT, *HERE.parents)):
    ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
NOTE_DIR = "rule-guard"                 # inside git_dir(): .git/rule-guard, or a worktree's own folder
DO_NOT_EDIT = "config/do-not-edit.txt"
SELF = ".claude/hooks/rule_guard.py"
ALWAYS_PROTECTED = (DO_NOT_EDIT, SELF, ".claude/settings.json")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GONE = "-"

# Files coding agents read as standing instructions. Matched without case (Windows).
RULE_NAMES = {"claude.md", "claude.local.md", "agents.md", "agent.md", "agents.override.md", "gemini.md",
              ".cursorrules", ".windsurfrules", ".clinerules", ".roorules", "copilot-instructions.md"}
RULE_DIRS = (".claude/rules/", ".cursor/rules/", ".github/instructions/", ".clinerules/", ".windsurf/rules/",
             ".kiro/steering/")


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


def git_dir(root: Path) -> Path | None:
    """The folder git keeps this checkout's state in, or None outside a repo. In a git worktree `.git` is
    a file that points at it, and each worktree has its own, so two sessions never share a snapshot."""
    dot = root / ".git"
    if dot.is_file():
        text = dot.read_text(encoding="utf-8", errors="replace").strip()
        return Path(text[len("gitdir:"):].strip()) if text.startswith("gitdir:") else None
    return dot if dot.is_dir() else None


def note_path(root: Path, session: str) -> Path:
    safe = "".join(c for c in session if c.isalnum() or c in "-_") or "unknown"
    return git_dir(root) / NOTE_DIR / f"start-{safe}.json"


# ------------------------------------------------------------------------------------------- rule files


def rule_files(root: Path) -> list[str]:
    """Rule files on disk now (a deleted one still in git's index does not count)."""
    return [p for p in files(root, "--cached", "--others") if is_rule_file(p) and (root / p).is_file()]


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
    rules = rule_files(root)
    return {"head": head(root), "globs": globs, "rules": rules,
            "files": hashes(root, sorted(set(protected_paths(root, globs)) | set(rules)))}


def protected_changes(root: Path, snap: dict) -> list[str]:
    paths = sorted(set(snap["files"]) | set(protected_paths(root, snap["globs"])))
    now = hashes(root, paths)
    return [p for p in paths if now[p] != snap["files"].get(p, GONE)]


# ---------------------------------------------------------------------------------------------- events


def take_snapshot(note: Path) -> None:
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(json.dumps(snapshot(ROOT)), encoding="utf-8")


def on_start(event: dict) -> int:
    if git_dir(ROOT) is None:
        return 0
    note = note_path(ROOT, event.get("session_id", ""))
    if not note.is_file():                         # a resumed session keeps the snapshot it first took
        take_snapshot(note)
    return 0


def on_stop(event: dict) -> int:
    if git_dir(ROOT) is None:
        return 0
    if event.get("stop_hook_active"):              # already blocked once this turn: never loop
        return 0
    note = note_path(ROOT, event.get("session_id", ""))
    try:
        snap = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        take_snapshot(note)                        # no SessionStart seen: start counting from here
        return 0
    spared = set(snap.get("rules", []))
    new_rules = {p for p in rule_files(ROOT) if p not in spared}
    hits = sorted(set(protected_changes(ROOT, snap)) | new_rules)
    # The hook sees the disk, not who wrote it: Max or another session may have made the change. So each
    # change is reported once, for Max to decide, and never ordered undone - undoing could destroy his work.
    current = hashes(ROOT, hits)
    reported = snap.get("reported", {})
    new = [p for p in hits if reported.get(p) != current[p]]
    if not new:
        return 0
    snap["reported"] = {**reported, **{p: current[p] for p in new}}
    note.write_text(json.dumps(snap), encoding="utf-8")
    listed = "\n".join("  " + p + ("  (new rule file)" if p in new_rules else "") for p in new[:20])
    print(f"Protected (config/do-not-edit.txt, or {OWNER}'s own CLAUDE.md-type file) and changed while this "
          f"session was open, by this session, another session or {OWNER}:\n{listed}\nDo not undo, restore or "
          "delete any of them. In your final message, list each one and say whether this session changed it "
          f"and why. Whether it stays is for {OWNER} to decide. Each change is reported once.", file=sys.stderr)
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
        "permissionDecisionReason": f"{rel} is a CLAUDE.md-type file. Only {OWNER} writes those; put a fact in the "
                                    "folder's README.md instead."}}))
    return 0


# --------------------------------------------------------------------------------------------- install

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rule_guard.py"'


def wire(settings: dict) -> dict:
    """Add this guard's three hooks to a settings dict. An earlier copy is replaced where it stands, so a
    second install changes nothing and no other piece's hook moves (bench: rules.base then layout.project)."""
    limit = {"type": "command", "timeout": 1800}     # three times Claude Code's 600 seconds, as settings_merge.LIMIT
    mine = {"SessionStart": {"hooks": [{**limit, "command": HOOK + " --start"}]},
            "PreToolUse": {"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [{**limit, "command": HOOK}]},
            "Stop": {"hooks": [{**limit, "command": HOOK + " --stop"}]}}
    hooks = settings.get("hooks", {})
    for event in list(hooks):
        groups = []
        for group in hooks[event]:
            if "rule_guard.py" not in json.dumps(group):
                groups.append(group)
            elif event in mine and mine[event] not in groups:
                groups.append(mine[event])
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    for event, group in mine.items():
        if group not in hooks.setdefault(event, []):
            hooks[event].append(group)
    settings["hooks"] = hooks
    return settings


def install(repo: Path) -> None:
    repo = repo.resolve()
    dest = repo / SELF
    target = repo / ".claude/settings.json"
    try:   # read it first: a file that does not parse (a BOM, a comment) is left alone, not crashed on or rewritten
        settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    except ValueError:
        raise SystemExit("REFUSED: .claude/settings.json does not parse, so nothing was installed or changed")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if Path(__file__).resolve() != dest.resolve():
        shutil.copyfile(Path(__file__).resolve(), dest)
    target.write_text(json.dumps(wire(settings), indent=2) + "\n", encoding="utf-8")
    (repo / ".git" / NOTE_DIR / "existing.txt").unlink(missing_ok=True)   # from an earlier version; no longer used


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    for name in ("agents.override.md", ".roorules", "AGENTS.md", ".windsurf/rules/a.md", ".kiro/steering/b.md"):
        bad += ["a standing-instruction file was not treated as one: " + name] * (not is_rule_file(name))
    bad += ["an ordinary file was treated as a rule file"] * is_rule_file("src/app.py")
    (home / ".claude").mkdir()
    settings = home / ".claude" / "settings.json"
    settings.write_bytes(b'\xef\xbb\xbf{"permissions": {"allow": []}}')           # a BOM, as Windows editors write it
    try:
        install(home)
        bad += ["a settings.json with a BOM was not wired"] * ("hooks" not in json.loads(settings.read_text(encoding="utf-8-sig")))
    except Exception as crash:                                               # the traceback this used to die with
        bad += ["a settings.json with a BOM crashed the installer: " + type(crash).__name__]
    broken = b'{"permissions": {"allow": [  // not JSON'
    settings.write_bytes(broken)
    hook = home / SELF
    hook.unlink(missing_ok=True)
    try:
        install(home)
        bad += ["a settings.json that does not parse was installed over"]
    except SystemExit as refused:
        bad += ["a refused install changed settings.json"] * (settings.read_bytes() != broken)
        bad += ["a refused install did not say why"] * ("does not parse" not in str(refused))
        bad += ["a refused install still copied the hook"] * hook.exists()
    # Run as a plugin runs it: from where it lies, for a repo it is not in, named by CLAUDE_PROJECT_DIR.
    repo = Path(tempfile.mkdtemp(prefix="rule-guard-")).resolve()
    other = None
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}

    def run_hook(event: dict, *flags: str) -> subprocess.CompletedProcess:
        event = {"cwd": str(repo), "session_id": "s", **event}
        return subprocess.run([sys.executable, "-S", "-B", str(HERE), *flags], input=json.dumps(event), env=env,
                              cwd=str(repo), capture_output=True, text=True, encoding="utf-8")

    try:
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        edit = lambda name: run_hook({"tool_name": "Write", "tool_input": {"file_path": str(repo / name)}})  # noqa: E731
        bad += ["a CLAUDE.md write was not refused"] * ('"deny"' not in edit("CLAUDE.md").stdout)
        bad += ["a rules folder file was not refused"] * ('"deny"' not in edit(".claude/rules/x.md").stdout)
        bad += ["a README.md write was refused"] * bool(edit("README.md").stdout.strip())
        run_hook({}, "--start")
        (repo / "AGENTS.md").write_text("made mid-session\n", encoding="utf-8")
        stop = run_hook({}, "--stop")
        bad += [f"a rule file made mid-session was not reported at Stop: {stop.returncode} {stop.stderr[:200]}"] * (
            stop.returncode != 2 or "AGENTS.md" not in stop.stderr)
        # A copy installed in another repo guards that repo, whatever CLAUDE_PROJECT_DIR names (a seed run from a
        # GithubMaster session guarded GithubMaster instead of the seeded repo, 2026-12-04).
        other = Path(tempfile.mkdtemp(prefix="rule-guard-other-")).resolve()   # a sibling, not under the session dir
        (other / ".claude" / "hooks").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(other)], capture_output=True)
        copy = other / ".claude" / "hooks" / HERE.name
        shutil.copy(HERE, copy)
        mine = subprocess.run([sys.executable, "-S", "-B", str(copy)], cwd=str(other), env=env, capture_output=True,
                              text=True, encoding="utf-8", input=json.dumps(
                                  {"cwd": str(other), "session_id": "s", "tool_name": "Write",
                                   "tool_input": {"file_path": str(other / "CLAUDE.md")}}))
        bad += ["an installed copy guarded CLAUDE_PROJECT_DIR's repo, not its own"] * ('"deny"' not in mine.stdout)
        user = other / "user" / ".claude" / "hooks"           # a user-level install: no git repo above it
        user.mkdir(parents=True)
        shutil.copy(HERE, user / HERE.name)
        theirs = subprocess.run([sys.executable, "-S", "-B", str(user / HERE.name)], cwd=str(repo), env=env,
                                capture_output=True, text=True, encoding="utf-8", input=json.dumps(
                                    {"cwd": str(repo), "session_id": "s", "tool_name": "Write",
                                     "tool_input": {"file_path": str(repo / "CLAUDE.md")}}))
        bad += ["a user-level copy did not guard CLAUDE_PROJECT_DIR's repo"] * ('"deny"' not in theirs.stdout)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
        if other:
            shutil.rmtree(other, ignore_errors=True)
        shutil.rmtree(home, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("RULE GUARD FAILED" if bad else "RULE GUARD OK")
    return 1 if bad else 0


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    if "--install" in sys.argv:
        install(Path(sys.argv[sys.argv.index("--install") + 1]))
        return 0
    try:
        event = json.load(sys.stdin)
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
        return on_start(event)
    if "--stop" in sys.argv:
        return on_stop(event)
    if event.get("tool_name") in EDITING:
        return on_edit(event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
