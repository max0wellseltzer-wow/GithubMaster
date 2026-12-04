"""PreCompact hook: say what the summary of a long session must keep. Installed by compact.base as
.claude/hooks/compact_keep.py. Standard library only.

When a session's context fills, Claude Code replaces the conversation with a summary. What the summary
drops is gone: a ruling of Max's becomes "the user gave feedback", a file left uncommitted is forgotten,
a question he has not answered gets answered by guess. Whatever this hook prints becomes instructions for
writing that summary (Claude Code hooks reference, PreCompact). It prints two things:

  KEEP    what to carry over word for word, and what to drop.
  facts   what it can read off the workspace itself, which therefore survives exactly: the files changed
          and not committed, the short-term memory notes and the questions waiting on Max (when
          memory.base is installed).

After a compaction Claude Code runs the SessionStart hooks again, so the rules and the map of what exists
come back on their own; this hook does not repeat them.

The owner's own words are the one thing a summary must never reword, so they do not go through it. Before
the summary is written, the newest messages the owner typed (WORDS bytes at most, newest first, a long
one cut) are copied from the transcript to scratch/compact/<session>.txt; with `--after`, as the
SessionStart hook for source "compact", they are put back word for word under the summary. Taken from
OpenAI Codex (core/src/compact.rs keeps 20,000 tokens of user messages and rebuilds history as those
messages plus the summary). Text a hook or the harness put into a turn is not the owner's and is left out.

    --after       SessionStart, source compact: give back the words saved before the summary
    --selftest
"""

from __future__ import annotations

import json
import re
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
    ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
FILES = 40          # uncommitted files named; past this they are counted
WORDS, ONE = 8000, 2000     # bytes of the owner's newest messages kept through a compaction; bytes of any one
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
KEEP = f"""Keep in the summary, word for word where quoted:
- Every decision or ruling {OWNER} made, in their own words, with what it was about. Never paraphrase one.
- Every question still waiting on {OWNER}. Do not answer it in the summary.
- What was tried and failed, and why, so it is not tried again.
- What is done and proven (the command and its result), apart from what is only claimed.
- The exact next step, and the files it touches.
Drop: tool output already acted on, file contents that can be read again, and the back-and-forth that led to a decision."""


def run(*args: str) -> list[str]:
    try:
        done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [line for line in done.stdout.splitlines() if line.strip()]


def facts() -> str:
    out = []
    changed = run("git", "status", "--porcelain")
    if changed:
        out.append(f"Files changed and not committed right now ({len(changed)}); keep this list exactly:")
        out += ["  " + line for line in changed[:FILES]]
        if len(changed) > FILES:
            out.append(f"  (+{len(changed) - FILES} more: `git status`)")
    memory = ROOT / ".claude" / "hooks" / "memory.py"
    notes = run(sys.executable, "-S", "-B", str(memory), "list", "working") if memory.is_file() else []
    if notes:
        out.append("Short-term memory notes (keep each path; the note holds the detail, so do not restate it):")
        out += ["  " + line for line in notes[:12]]
    return "\n".join(out)


INJECTED = re.compile(r"<(system-reminder|command-[a-z]+|local-command-[a-z]+|task-notification|user-prompt-submit-hook)"
                      r"\b[^>]*>.*?</\1>", re.S)             # what the harness wraps into a turn; pasted HTML is the owner's
NOT_SAID = ("[Request interrupted by user", "The conversation before this point was summarized.")


def typed(entry: dict, strict: bool = False) -> str:
    """What the owner typed in one transcript line, without what a hook or the harness added; "" if none.
    `strict`: the transcript marks typed turns (origin.kind "human"), so a line without the mark is not one."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary") or entry.get("isSidechain"):
        return ""
    origin = entry.get("origin")
    if (origin.get("kind") if isinstance(origin, dict) else None) != "human" and (strict or isinstance(origin, dict)):
        return ""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content if isinstance(content, list) else []
    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks):
        return ""
    texts = [INJECTED.sub("", b.get("text") or "").strip() for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(t for t in texts if t and not t.startswith(NOT_SAID)).strip()


def words(transcript: Path) -> list[str]:
    """The owner's newest messages, oldest first, within WORDS bytes; one over ONE bytes is cut."""
    entries = []
    try:
        with open(transcript, encoding="utf-8", errors="replace", newline="") as lines:
            for line in lines:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                entries += [entry] * isinstance(entry, dict)
    except OSError:
        return []
    strict = any(isinstance(e.get("origin"), dict) for e in entries if e.get("type") == "user")
    said = [text for text in (typed(e, strict) for e in entries) if text]
    kept, used = [], 0
    for text in reversed(said):
        raw = text.encode("utf-8")
        if len(raw) > ONE:
            text = raw[:ONE].decode("utf-8", "ignore") + f" …(+{len(raw) - ONE} bytes cut)"
        used += len(text.encode("utf-8"))
        if used > WORDS and kept:
            break
        kept.append(text)
    return kept[::-1]


def saved(session: str) -> Path:
    name = "".join(c for c in session if c.isalnum() or c in "-_")[:64] or "session"
    return ROOT / "scratch" / "compact" / f"{name}.txt"


def keep_words(event: dict) -> None:
    said = words(Path(str(event.get("transcript_path") or "")))
    where = saved(str(event.get("session_id") or ""))
    if said:
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text("\n\n---\n\n".join(said), encoding="utf-8", newline="")
    else:
        where.unlink(missing_ok=True)                       # never give back an older compaction's words


def give_back(event: dict) -> str:
    where = saved(str(event.get("session_id") or ""))
    if event.get("source") not in (None, "compact") or not where.is_file():
        return ""
    return (f"The conversation before this point was summarized. These are the last messages {OWNER} typed, word "
            f"for word, oldest first (copied from the transcript before the summary was written: "
            f"{where.relative_to(ROOT).as_posix()}). Where the summary differs from them, they are right. "
            f"Do not redo work the summary says is done.\n\n" + where.read_bytes().decode("utf-8", "replace"))


def selftest() -> int:
    import tempfile
    global ROOT
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        if facts() != "":
            problems.append("a folder that is not a git repo must give no facts, not fail")
        subprocess.run(["git", "init", "-q"], cwd=ROOT, capture_output=True)
        (ROOT / "half_done.py").write_text("x = 1\n", encoding="utf-8")
        if "half_done.py" not in facts():
            problems.append("an uncommitted file was not named")
        for number in range(FILES + 5):
            (ROOT / f"f{number}.txt").write_text("x", encoding="utf-8")
        if "more: `git status`" not in facts():
            problems.append("a long list was not cut and counted")
        talk = ROOT / "t.jsonl"
        lines = [{"type": "user", "origin": {"kind": "human"}, "message": {"content": [
                     {"type": "text", "text": "<system-reminder>injected</system-reminder>"},
                     {"type": "text", "text": "keep the gate at 8"}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "content": "noise"}]}},
                 {"type": "user", "isMeta": True, "message": {"content": "caveat"}},
                 {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "a subagent finished"}},
                 {"type": "assistant", "message": {"content": [{"type": "text", "text": "fine"}]}},
                 {"type": "user", "message": {"content": "unmarked line in a marked transcript"}},
                 {"type": "user", "origin": {"kind": "human"}, "message": {"content": "[Request interrupted by user]"}},
                 {"type": "user", "origin": {"kind": "human"}, "message": "not a dict"},
                 {"type": "user", "origin": {"kind": "human"}, "message": {"content": [{"type": "text", "text": None}]}},
                 {"type": "user", "origin": {"kind": "human"}, "message": {"content": "<div>pasted html</div>\r\nsecond line"}}]
        talk.write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n", encoding="utf-8")
        got = words(talk)
        if got != ["keep the gate at 8", "<div>pasted html</div>\r\nsecond line"]:
            problems.append(f"the owner's words, and only those, were not found: {got}")
        old = ROOT / "old.jsonl"                             # a transcript from before typed turns were marked
        old.write_text(json.dumps({"type": "user", "message": {"content": "old form " + "w" * 5000}}), encoding="utf-8")
        got = words(old)
        if len(got) != 1 or len(got[0].encode()) > ONE + 40:
            problems.append("an unmarked transcript's message was not kept, or not cut")
        event = {"transcript_path": str(talk), "session_id": "abc-1"}
        keep_words(event)
        back = give_back({**event, "source": "compact"})
        if "keep the gate at 8" not in back or "word for word" not in back or "html</div>\r\nsecond" not in back:
            problems.append("the words were not given back exactly after a compaction")
        if give_back({**event, "source": "startup"}) or give_back({"session_id": "other"}):
            problems.append("words were given back to a session that was not compacted")
        keep_words({**event, "transcript_path": str(ROOT / "missing.jsonl")})
        if give_back({**event, "source": "compact"}):
            problems.append("an older compaction's words were given back")
        many = ROOT / "m.jsonl"
        many.write_text("\n".join(json.dumps({"type": "user", "message": {"content": f"msg {i} " + "q" * 900}})
                                  for i in range(40)), encoding="utf-8")
        got = words(many)
        if not got or not got[-1].startswith("msg 39") or sum(len(x.encode()) for x in got) > WORDS + ONE:
            problems.append("the newest messages were not the ones kept, or the budget was blown")
        if words(ROOT / "missing.jsonl") != []:
            problems.append("a missing transcript must give nothing, not fail")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("COMPACT KEEP " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:                                                    # UTF-8 bytes, not the Windows codepage
        event = {} if sys.stdin.isatty() else json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        event = {}
    event = event if isinstance(event, dict) else {}
    try:
        # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
        # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
        # Without this the summary is handed the files another session left unfinished in the main checkout.
        asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
        at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
        ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                       for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
        if "--after" in sys.argv:
            print(give_back(event))
        else:
            keep_words(event)
    except Exception:                                       # whatever went wrong, the summary still gets KEEP
        pass
    if "--after" not in sys.argv:
        print(KEEP + ("\n\n" + facts() if facts() else ""))
