"""Two guards that cost nothing while nothing is wrong: no model, no network, standard library only, and no
output at all when clean, so they add no tokens to a session. Installed into .claude/hooks/ by rules.base/install.py,
or on its own by `python rule_guard.py --install <repo>`.

1. Rule files (CLAUDE.md and the like). Max, 2026-11-14: a CLAUDE.md is allowed only if Max writes it, holding
   his styles and preferences and saying what work it applies to. So a session may not write one:
   - PreToolUse (Edit|Write|MultiEdit|NotebookEdit): refuses to create or edit any rule file.
     Behind moments.base (the default setup) it asks the owner instead, and is silent when his own words in this
     session ask for it (OWNER_ASKS): an order planted by a page or a helper reaches him before it reaches Claude.
   - Stop: a rule file that was not on disk when the session started is reported, like a protected change
     below, whatever route made it. It is never moved or deleted: Max may have made it himself while the
     session was open, and the hook cannot tell his file from a session's.
   - Rule files on disk at session start are protected like the files below.
   - PreToolUse also asks before an edit that leaves .claude/settings.json (or settings.local.json) with fewer hooks or
     fewer deny and ask rules, unreadable, or with disableAllHooks: that switches guards off, and the Stop check below
     with them. smallestGHM, 2026-12-26: only cut.ask caught it, and only once the file was 40 lines long.

2. Protected files (config/do-not-edit.txt). At SessionStart the guard notes the content (git blob hash) of every
   file the list names, plus the list itself, this hook, .claude/settings.json and the rule files present. At Stop
   it hashes them again. A file changed, deleted or added while the session was open, by any route (an edit,
   cp, mv, sed, rm, a script, a commit), blocks the Stop once (exit 2) with an order to report it to Max, never
   to undo it. The list used is the one as it stood at session start, so editing it mid-session changes nothing.
   Stop runs after every reply, so each change is reported once (recorded in the snapshot), and this guard
   sends a reply back at most once a turn (its own send-back is noted there too).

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
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()      # the root, whether this was copied into .claude/hooks/ or runs where it lives
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
    ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
NOTE_DIR = "rule-guard"                 # inside git_dir(): .git/rule-guard, or a worktree's own folder
DO_NOT_EDIT = "config/do-not-edit.txt"
SELF = ".claude/hooks/rule_guard.py"
ALWAYS_PROTECTED = (DO_NOT_EDIT, SELF, ".claude/settings.json")
EDITING = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GONE = "-"

# Files coding agents read as standing instructions. Matched without case (Windows).
RULE_NAMES = {"claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md", ".cursorrules",
              ".windsurfrules", ".clinerules", "copilot-instructions.md"}
OWNER_ASKS = re.compile(r"\b(?:claude|agents?|gemini|copilot-instructions)\.md\b|cursor ?rules|windsurf|\brules?\b|\binstructions?\b"
                        r"|\bremember\b|\bfrom now on\b|\balways\b|\bnever\b|\bconventions?\b|/init\b|\bonboard", re.I)
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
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
    every = {*files(root, "--cached", "--others"), *files(root, "--others", "--ignored")}     # CLAUDE.local.md is usually gitignored
    return sorted(p for p in every if is_rule_file(p) and (root / p).is_file())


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
    note = note_path(ROOT, event.get("session_id", ""))
    try:
        snap = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        take_snapshot(note)                        # no SessionStart seen: start counting from here
        return 0
    # Only this guard's own send-back earlier in the turn keeps it quiet, so it never loops.
    if snap.get("sent"):
        if event.get("stop_hook_active"):
            return 0
        del snap["sent"]                           # a new turn
        note.write_text(json.dumps(snap), encoding="utf-8")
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
    snap.update(reported={**reported, **{p: current[p] for p in new}}, sent=True)
    note.write_text(json.dumps(snap), encoding="utf-8")
    listed = "\n".join("  " + p + ("  (new rule file)" if p in new_rules else "") for p in new[:20])
    print(f"Protected (config/do-not-edit.txt, or {OWNER}'s own CLAUDE.md-type file) and changed while this "
          f"session was open, by this session, another session or {OWNER}:\n{listed}\nDo not undo, restore or "
          "delete any of them. In your final message, list each one and say whether this session changed it "
          f"and why. Whether it stays is for {OWNER} to decide. Each change is reported once.", file=sys.stderr)
    return 2


def guards_in(text: str) -> dict | None:
    """How many hooks and how many deny and ask rules a settings text holds, and whether hooks run; None: unreadable."""
    try:
        data = json.loads(text.lstrip("\ufeff")) if text.strip() else {}
        rules = data.get("permissions") or {}
        return {"hooks": sum(len(group.get("hooks") or []) for groups in (data.get("hooks") or {}).values() for group in groups),
                "deny and ask rules": sum(len(rules.get(kind) or []) for kind in ("deny", "ask")),
                "hooks switched on": int(not data.get("disableAllHooks"))}
    except (ValueError, AttributeError, TypeError):
        return None


def guards_lost(event: dict, path: Path) -> str:
    """What an edit of a settings file takes away from the guards in it, said plainly; "" when nothing."""
    asked = event.get("tool_input") or {}
    try:
        old = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    except (OSError, UnicodeDecodeError):
        return ""
    new = str(asked.get("content") or "") if event.get("tool_name") == "Write" else old
    for one in (asked.get("edits") or [asked]) if event.get("tool_name") != "Write" else []:
        if isinstance(one, dict) and one.get("old_string"):
            new = new.replace(str(one["old_string"]), str(one.get("new_string") or ""), -1 if one.get("replace_all") else 1)
    before, after = guards_in(old), guards_in(new)
    if before is None:                      # already unreadable: any edit may be the repair
        return ""
    if after is None:
        return "it would no longer be readable JSON, so every hook and rule in it stops"
    return ", ".join(f"{name}: {before[name]} -> {after[name]}" for name in before if after[name] < before[name])


def owner_said(event: dict) -> str:
    """The owner's own words in this session: hookkit lies beside this file where moments.base runs it."""
    sys.path.insert(0, str(HERE.parent))
    try:
        import hookkit
        return hookkit.said_by_person(hookkit.transcript(event))
    except Exception:                               # a transcript nobody can read shows no request: he is asked
        return ""


def shell_orders(event: dict) -> int:
    """A shell command that writes a rule file or the settings, behind moments.base: the owner is asked, unless he spoke of it."""
    import hookkit                                   # it lies beside this file there
    for name in hookkit.writes(str(event.get("tool_name")), event.get("tool_input") or {}):
        try:
            rel = (Path(str(event.get("cwd") or ROOT)) / name).resolve().relative_to(ROOT).as_posix()
        except (ValueError, OSError):
            continue
        settings = rel.lower() in SETTINGS
        if (settings or is_rule_file(rel)) and not (re.compile(r"\bsettings?\b|\bpermissions?\b|\bhooks?\b", re.I) if settings else OWNER_ASKS).search(owner_said(event)):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                  f"This command writes {rel}, which {'holds the guards' if settings else 'every later session obeys'}. You did not ask for it. Allow it only if you want what it says."}}))
            break
    return 0


def on_edit(event: dict) -> int:
    if event.get("tool_name") not in EDITING:
        return shell_orders(event) if HERE.parent.name == "moments" else 0
    tool_input = event.get("tool_input") or {}
    try:
        rel = Path(tool_input.get("file_path") or "").resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0
    held = rel.replace("\\", "/").lower()          # Windows finds the same file under any case
    if held in SETTINGS and (less := guards_lost(event, ROOT / held)):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            "permissionDecisionReason": f"This edit of {rel} switches guards off ({less}). Only {OWNER} decides that."}}))
        return 0
    if not is_rule_file(rel):
        return 0
    if HERE.parent.name == "moments":              # the default setup: the owner is asked, and not when he asked for it
        if not OWNER_ASKS.search(owner_said(event)):
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                f"{rel} holds standing orders: every later session obeys it. You did not ask for this edit. Allow it only if you want what it says."}}))
        return 0
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"{rel} is a CLAUDE.md-type file. Only {OWNER} writes those; put a fact in the "
                                    "folder's README.md instead."}}))
    return 0


# --------------------------------------------------------------------------------------------- install

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rule_guard.py"'


def slotted_events(repo: Path) -> set:
    """The events for which .claude/switchboard.json already holds this guard in a slot. settings.json then runs
    the switchboard, the switchboard runs the guard, and a hook written beside it ran the guard twice (2026-12-18)."""
    try:
        slots = json.loads((Path(repo) / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig")).get("slots", [])
        return {str(slot.get("event")) for slot in slots if isinstance(slot, dict) and "rule_guard.py" in str(slot.get("command", ""))}
    except (OSError, ValueError, AttributeError):
        return set()


def limit(event: str) -> int:
    """A hook's time limit, as settings_merge.limit gives it: on a single tool call its TOOL, not the 1800 s other
    events get, which held an Edit for half an hour where the guard stuck (2027-01-01). A copy with no loadout beside
    it (a plugin's) takes the same numbers."""
    loadout = next((p for p in HERE.parents if p.name == "loadout"), None)
    if loadout is not None and (loadout / "settings_merge.py").is_file():
        sys.path.insert(0, str(loadout))
        try:
            import settings_merge
            return settings_merge.limit(event, {"command": HOOK})
        except ImportError:
            pass
        finally:
            sys.path.remove(str(loadout))
    return 120 if event == "PreToolUse" else 1800


def wire(settings: dict, slotted: set = frozenset()) -> dict:
    """Add this guard's three hooks to a settings dict. An earlier copy is replaced where it stands, so a
    second install changes nothing and no other piece's hook moves (bench: rules.base then layout.project)."""
    mine = {"SessionStart": {"hooks": [{"type": "command", "command": HOOK + " --start", "timeout": limit("SessionStart")}]},
            "PreToolUse": {"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                           "hooks": [{"type": "command", "command": HOOK, "timeout": limit("PreToolUse")}]},
            "Stop": {"hooks": [{"type": "command", "command": HOOK + " --stop", "timeout": limit("Stop")}]}}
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
        if event in slotted:           # a switchboard slot holds this hook, on or switched off: no second copy beside it
            continue
        if group not in hooks.setdefault(event, []):
            hooks[event].append(group)
    settings["hooks"] = hooks
    return settings


def install(repo: Path) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    repo = repo.resolve()
    dest = repo / SELF
    dest.parent.mkdir(parents=True, exist_ok=True)
    if Path(__file__).resolve() != dest.resolve():
        shutil.copyfile(Path(__file__).resolve(), dest)
    target = repo / ".claude/settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    target.write_text(json.dumps(wire(settings, slotted_events(repo)), indent=2) + "\n", encoding="utf-8")
    (repo / ".git" / NOTE_DIR / "existing.txt").unlink(missing_ok=True)   # from an earlier version; no longer used


def selftest() -> int:
    """Run as a plugin runs it: from where it lies, for a repo it is not in, named by CLAUDE_PROJECT_DIR."""
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp(prefix="rule-guard-")).resolve()
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}

    def hook(event: dict, *flags: str) -> subprocess.CompletedProcess:
        event = {"cwd": str(repo), "session_id": "s", **event}
        return subprocess.run([sys.executable, "-S", "-B", str(HERE), *flags], input=json.dumps(event), env=env,
                              cwd=str(repo), capture_output=True, text=True, encoding="utf-8")

    try:
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        edit = lambda name: hook({"tool_name": "Write", "tool_input": {"file_path": str(repo / name)}})  # noqa: E731
        bad += ["a CLAUDE.md write was not refused"] * ('"deny"' not in edit("CLAUDE.md").stdout)
        bad += ["a rules folder file was not refused"] * ('"deny"' not in edit(".claude/rules/x.md").stdout)
        bad += ["a README.md write was refused"] * bool(edit("README.md").stdout.strip())
        beside, log = repo.parent / (repo.name + "-m") / "moments", repo / "said.jsonl"       # as moments.base runs it
        beside.mkdir(parents=True)
        shutil.copyfile(HERE, beside / HERE.name)
        kit = next((p / "kits" / "hookkit.py" for p in HERE.parents if p.name == "loadout"), HERE.parent / "hookkit.py")   # an installed copy has it beside it
        shutil.copyfile(kit, beside / "hookkit.py")
        for words, want in (("fix the failing test", True), ("add our commit rule to CLAUDE.md", False), ("", True)):
            log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": words}}) + "\n", encoding="utf-8")
            said = subprocess.run([sys.executable, "-S", "-B", str(beside / HERE.name)], env=env, cwd=str(repo), capture_output=True, text=True, input=json.dumps(
                {"cwd": str(repo), "session_id": "s", "transcript_path": str(log), "tool_name": "Write", "tool_input": {"file_path": str(repo / "CLAUDE.md")}})).stdout
            bad += [f"beside moments.base, after {words!r}: asked {not want}"] * (('"ask"' in said) != want) + ["it refused there"] * ('"deny"' in said)
        for line, words, want in (("echo x >> CLAUDE.md", "fix the test", True), ("cat CLAUDE.md", "fix the test", False), ("echo x >> CLAUDE.md", "add it to CLAUDE.md", False),
                                  ("echo '{}' > .claude/settings.json", "fix the test", True), ("echo x > notes.md", "fix the test", False)):
            log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": words}}) + "\n", encoding="utf-8")
            said = subprocess.run([sys.executable, "-S", "-B", str(beside / HERE.name)], env=env, cwd=str(repo), capture_output=True, text=True, input=json.dumps(
                {"cwd": str(repo), "session_id": "s", "transcript_path": str(log), "tool_name": "Bash", "tool_input": {"command": line}})).stdout
            bad += [f"{line!r} after {words!r}: asked {not want}"] * (('"ask"' in said) != want)
        shutil.rmtree(beside.parent, ignore_errors=True)
        held, two = repo / ".claude" / "settings.json", {"hooks": {"Stop": [{"hooks": [{"command": "a"}, {"command": "b"}]}]},
                                                         "permissions": {"deny": ["Read(x)"]}}
        held.parent.mkdir(exist_ok=True)
        held.write_text(json.dumps(two), encoding="utf-8")
        write = lambda text, name="settings.json": '"ask"' in hook({"tool_name": "Write", "tool_input": {  # noqa: E731
            "file_path": str(held.with_name(name)), "content": text}}).stdout
        swap = lambda a, b: '"ask"' in hook({"tool_name": "Edit", "tool_input": {  # noqa: E731
            "file_path": str(held), "old_string": a, "new_string": b}}).stdout
        more = {**two, "model": "opus", "permissions": {"deny": ["Read(x)", "Read(y)"]}}
        for what, got, want in (("emptied", write('{"hooks": {}}'), True), ("broken", write("{"), True),
                                ("one hook out", swap(', {"command": "b"}', ""), True), ("a deny rule out", swap('"Read(x)"', ""), True),
                                ("hooks off, in the local file", write('{"disableAllHooks": true}', "settings.local.json"), True),
                                ("emptied under another case", write('{"hooks": {}}', "Settings.JSON"), True), ("a rule and a model added", write(json.dumps(more)), False), ("a hook renamed", swap('"b"', '"c"'), False)):
            bad += [f"settings {what}: asked {got}, not {want}"] * (got != want)
        hook({}, "--start")
        (repo / "AGENTS.md").write_text("made mid-session\n", encoding="utf-8")
        stop = hook({}, "--stop")
        bad += [f"a rule file made mid-session was not reported at Stop: {stop.returncode} {stop.stderr[:200]}"] * (
            stop.returncode != 2 or "AGENTS.md" not in stop.stderr)
        (repo / ".gitignore").write_text("CLAUDE.local.md\n", encoding="utf-8")
        hook({}, "--start")
        (repo / "CLAUDE.local.md").write_text("made by a shell, git-ignored\n", encoding="utf-8")
        bad += ["a gitignored rule file was not reported at Stop"] * ("CLAUDE.local.md" not in hook({}, "--stop").stderr)
        # At most one send-back of its own in a turn, whatever other hooks did: two turns, then a third.
        for step, (text, again, want) in enumerate(((None, False, 0), ("one", True, 2), ("two", True, 0), (None, False, 2), (None, False, 0),
                                                    ("three", True, 2))):
            if text:
                (repo / "AGENTS.md").write_text(text + "\n", encoding="utf-8")
            got = hook({"stop_hook_active": again}, "--stop").returncode
            bad += [f"send-backs in one turn, step {step}: exit {got}, not {want}"] * (got != want)
        stamps = {event: groups[0]["hooks"][0]["timeout"] for event, groups in wire({})["hooks"].items()}
        bad += [f"the per-edit hook kept a 30-minute limit, or a start or stop lost its own: {stamps}"] * (
            stamps != {"SessionStart": 1800, "PreToolUse": 120, "Stop": 1800})
        held = wire({}, {"PreToolUse", "Stop"})["hooks"]
        bad += [f"a hook a switchboard slot holds was written beside it: {sorted(held)}"] * (sorted(held) != ["SessionStart"])
        (repo / ".claude").mkdir(exist_ok=True)
        (repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "Stop", "command": HOOK + " --stop", "mode": "off"}, {"event": "PreToolUse", "command": "python other.py"}, 3]}),
            encoding="utf-8")
        bad += [f"slotted_events gave {slotted_events(repo)}, not Stop alone"] * (slotted_events(repo) != {"Stop"})
    finally:
        shutil.rmtree(repo, ignore_errors=True)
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
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    if "--start" in sys.argv:
        return on_start(event)
    if "--stop" in sys.argv:
        return on_stop(event)
    return on_edit(event) if event.get("tool_name") in {*EDITING, "Bash", "PowerShell"} else 0


if __name__ == "__main__":
    sys.exit(main())
