"""Max is told. Installed by rebuild.notice as .claude/hooks/rebuild_notice.py. Standard library only.

Every guard and check tells the SESSION when it refuses: the message goes to the model. Max sees none of
it, so a session can be refused six times for building a second copy and he types his next message
knowing nothing. Two hooks close that:

  UserPromptSubmit   when anything was refused since Max's last message, his message is held once and he
                     is shown the list: what was tried, what already exists, which check failed. He sends
                     it again to go on. What a held message prints goes to the user, not to the model.
  PreToolUse Write   the first file in a new folder under ROOTS is a new package. The session stops and
                     Max is asked, with the packages the repo already has and the ones closest by name.
                     He decides at that moment, instead of finding a second system afterwards.

The list is the ledger, <git folder>/notice-ledger.jsonl: dupes.graph writes a line for each refusal and
gate.base for each failed check. This file only reads it, and remembers in <git folder>/notice-shown how
far Max has been shown. It refuses nothing itself: the guards refuse, this makes sure he knows.

    --selftest
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
    ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
ROOTS = ("src",)       # where a new folder is a new package
MOST = 12              # lines shown; older ones are counted


def home() -> Path | None:
    done = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, capture_output=True, text=True)
    return Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None


def unseen(folder: Path) -> tuple[list[dict], int]:
    """The ledger lines Max has not been shown, and how many lines the ledger has."""
    try:
        lines = [line for line in (folder / "notice-ledger.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    except OSError:
        return [], 0
    try:
        shown = int((folder / "notice-shown").read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        shown = 0
    entries = []
    for line in lines[shown if shown <= len(lines) else 0:]:     # a shorter ledger was started again: none of it was shown
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        entries += [entry] * isinstance(entry, dict)
    return entries, len(lines)


def hold() -> int:
    folder = home()
    entries, total = unseen(folder) if folder else ([], 0)
    if not entries:
        return 0
    counted: dict[tuple, int] = {}
    for entry in entries:                        # a check that failed eight times in a row is one line, counted
        key = (str(entry.get("by")), str(entry.get("what")))
        counted[key] = counted.get(key, 0) + 1
    rows = list(counted.items())
    out = [f"BEFORE YOU GO ON: {len(entries)} refusal(s) in this workspace since your last message. "
           "The session was told each time. You were not, until now."]
    out += [f"  {by}: {what}" + (f"  (x{times})" if times > 1 else "") for (by, what), times in rows[-MOST:]]
    if len(rows) > MOST:
        out.append(f"  (+{len(rows) - MOST} earlier)")
    out.append("Your message was not sent. Send it again to continue; this list will not be shown twice.")
    print("\n".join(out), file=sys.stderr)
    (folder / "notice-shown").write_text(str(total), encoding="utf-8")     # after the print: a crash above loses no refusal
    return 2


def ask(event: dict) -> int:
    target = (event.get("tool_input") or {}).get("file_path") or ""
    if event.get("tool_name") != "Write" or not target:
        return 0
    try:
        parts = Path(target).resolve().relative_to(ROOT).parts
    except ValueError:
        return 0
    if len(parts) < 3 or parts[0] not in ROOTS or (ROOT / parts[0] / parts[1]).exists():
        return 0
    have = sorted(p.name for p in (ROOT / parts[0]).glob("*") if p.is_dir() and not p.name.startswith((".", "_")))
    if not have:                                 # the first package of a new repo is not a second system
        return 0
    bits = lambda name: set(re.findall(r"[a-z]+|\d+", re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower()))
    close = [name for name in have if bits(name) & bits(parts[1])]
    reason = (f"`{parts[0]}/{parts[1]}/` would be a NEW package. This repo already has: {', '.join(have)}."
              + (f" Closest by name: {', '.join(close)}." if close else "")
              + " Allow it only if it does a job none of those does. If one of them does it, deny: the session extends that one.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}}))
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    global ROOT
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q"], cwd=ROOT, capture_output=True)
        (ROOT / "src" / "order_book").mkdir(parents=True)
        quiet = io.StringIO()
        with contextlib.redirect_stderr(quiet), contextlib.redirect_stdout(quiet):
            if hold() != 0:
                problems.append("a message was held with nothing in the ledger")
            line = json.dumps({"at": "t", "by": "gate.base", "what": "a check failed: `x`"})
            (home() / "notice-ledger.jsonl").write_text((line + "\n") * 8 + json.dumps(
                {"at": "t", "by": "dupes.graph", "what": "a second copy was refused: `guard_edit`"}) + "\n", encoding="utf-8")
            if hold() != 2:
                problems.append("a message was not held with refusals the owner has not seen")
            if "(x8)" not in quiet.getvalue() or "guard_edit" not in quiet.getvalue():
                problems.append("the list did not count the repeat or name the refusal")
            if hold() != 0:
                problems.append("the same list held a second message")
            (home() / "notice-ledger.jsonl").write_text('"not a refusal"\n' + line + "\n", encoding="utf-8")
            if hold() != 2:
                problems.append("a ledger started again, with a line that is no refusal, was not shown")
            write = lambda rel: {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / rel), "content": "x"}}
            (ROOT / "src").rename(ROOT / "later")
            try:
                before = quiet.getvalue()
                if ask(write("src/first/core.py")) or quiet.getvalue() != before:
                    problems.append("the first file of a repo with no src/ yet asked the owner")
            except OSError as error:
                problems.append(f"the first file of a repo with no src/ yet crashed the hook: {type(error).__name__}")
            (ROOT / "later").rename(ROOT / "src")
            before = quiet.getvalue()
            ask(write("src/order_feed/core.py"))
            asked = quiet.getvalue()[len(before):]
            if '"ask"' not in asked or "order_book" not in asked:
                problems.append("a new package did not ask the owner, or did not name the closest one")
            before = quiet.getvalue()
            ask(write("src/order_book/more.py"))
            ask(write("docs/notes/x.md"))
            if quiet.getvalue() != before:
                problems.append("a file in an existing package, or outside src, asked the owner")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("REBUILD NOTICE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    # Each worktree has its own ledger, so Max is shown what was refused in the session he is typing to.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    return hold() if "--prompt" in sys.argv else ask(event)


if __name__ == "__main__":
    sys.exit(main())
