"""guard.fence: before an edit removes lines, says in one line which commit put them there (Chesterton's fence).

    PreToolUse hook (Edit|MultiEdit):  python -S -B .claude/hooks/guard_fence.py --hook
    python guard_fence.py --why <file> <line text>     the commit that added that line, as the hook would say it
    python guard_fence.py --selftest

G. K. Chesterton: do not take a fence down until you know why it was put up. When an Edit or MultiEdit takes out
lines that are in the file now (a line of 4 characters or more, not kept in the new text), the hook asks git blame
for the commit that added the first of them it can date, and adds ONE line of context:
    [guard.fence] in hookkit.py the lines you remove came in with 3f2a9c1 "hooks fail open: log, never raise"
    (max, 2026-11-20). If that reason still holds, keep them; if not, go ahead.
Once per file per session (state in the git folder, never tracked). Never refuses, never rewrites the edit. Silent
when nothing is removed, the file is not in git, or the lines are not committed yet (the session's own new lines).

Ported from Deck (deck/handoff/fence.py, `deck fence on`), where it also shows Deck's notes about the file; here the
commit message is the note. Bred 2026-12-18 in the Deck x GHM cross-pollination
(workshop/research/2026-12-18_deck-graft/): three library skills (deck-fence, differential-review,
harvest-take-giveback-count) arrived at it on their own, and nothing in GHM said why a line was there before it went.
Cost: 0 bytes at start; one python -S run per Edit/MultiEdit (~40 ms with one git blame of one line); 0 tokens when
silent, one line once per file. Standard library only.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, TRIES = "guard_fence.json", 5   # files told, per session; removed lines tried for a date


def gone_lines(tool: str, inp: dict) -> list:
    """The lines an Edit or MultiEdit takes out: old text lines (4+ characters) that the new text does not keep."""
    pairs = []
    if tool == "Edit":
        pairs = [(inp.get("old_string") or "", inp.get("new_string") or "")]
    elif tool == "MultiEdit":
        pairs = [(e.get("old_string") or "", e.get("new_string") or "") for e in inp.get("edits") or [] if isinstance(e, dict)]
    out = []
    for old, new in pairs:
        keep = {x.strip() for x in str(new).splitlines()}
        out += [x for x in str(old).splitlines() if len(x.strip()) >= 4 and x.strip() not in keep]
    return out


def added_by(path: Path, text: str) -> str:
    """'<sha7> "<subject>" (<author>, <date>)' of the commit that added the line `text` of path, or ""."""
    try:
        rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    n = next((i for i, x in enumerate(rows, 1) if x == text), 0)
    if not n:
        return ""
    out = kit.git(path.parent, "blame", "--porcelain", "-L", f"{n},{n}", "--", path.name).splitlines()
    if not out or out[0].startswith("0" * 40):
        return ""
    info = dict(x.split(" ", 1) for x in out[1:] if " " in x and not x.startswith("\t"))
    when = time.strftime("%Y-%m-%d", time.gmtime(int(info.get("author-time", "0") or 0)))
    return f"{out[0][:7]} \"{info.get('summary', '')}\" ({info.get('author', '?')}, {when})"


def reply(ev: dict) -> dict | None:
    tool, inp = str(ev.get("tool_name") or ""), ev.get("tool_input")
    if ev.get("hook_event_name") != "PreToolUse" or tool not in ("Edit", "MultiEdit") or not isinstance(inp, dict):
        return None
    gone = gone_lines(tool, inp)
    name = str(inp.get("file_path") or "")
    if not gone or not name:
        return None
    path = Path(name) if Path(name).is_absolute() else Path(str(ev.get("cwd") or ".")) / name
    top, sid = kit.root(ev), str(ev.get("session_id") or "x")
    told = kit.load(top, STATE)
    if str(path) in told.get(sid, []):
        return None
    why = next((w for w in (added_by(path, x) for x in gone[:TRIES]) if w), "")
    if not why:
        return None
    kit.save(top, STATE, {sid: told.get(sid, []) + [str(path)]})   # only this session's list is kept
    return kit.context("PreToolUse", f"[guard.fence] in {path.name} the lines you remove came in with {why}. "
                                     "If that reason still holds, keep them; if not, go ahead.")


def selftest() -> int:
    top = kit.sandbox()
    f = top / "rules.py"
    f.write_text("def check():\n    return fail_open()   # never raise in a hook\n", encoding="utf-8")
    kit.git(top, "add", "rules.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "hooks fail open")
    ev = lambda tool, inp, sid="s1": {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid,  # noqa: E731
                                      "tool_name": tool, "tool_input": inp}
    said = lambda e: ((reply(e) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")  # noqa: E731
    cut = {"file_path": str(f), "old_string": "    return fail_open()   # never raise in a hook\n", "new_string": "    raise\n"}
    first = said(ev("Edit", cut))
    bad = [f"no fence note: {first!r}"] * ('"hooks fail open"' not in first or "[guard.fence] in rules.py" not in first)
    bad += ["spoke twice on one file in one session"] * bool(said(ev("Edit", cut)))
    bad += ["silent for another session"] * (not said(ev("Edit", cut, "s2")))
    add = {"file_path": str(f), "old_string": "def check():", "new_string": "def check():\n    x = 1"}
    bad += ["spoke on a pure addition"] * bool(said(ev("Edit", add, "s4")))
    f.write_text(f.read_text(encoding="utf-8") + "new_line_not_committed = 1\n", encoding="utf-8")
    fresh = {"file_path": str(f), "old_string": "new_line_not_committed = 1", "new_string": ""}
    bad += ["spoke on uncommitted lines"] * bool(said(ev("Edit", fresh, "s5")))
    multi = {"file_path": "rules.py", "edits": [{"old_string": "def check():", "new_string": "def checked():"}]}
    bad += ["MultiEdit with a relative path not dated"] * ('"hooks fail open"' not in said(ev("MultiEdit", multi, "s6")))
    bad += ["spoke on a Write"] * bool(said(ev("Write", {"file_path": str(f), "content": ""}, "s7")))
    bad += ["spoke on a PostToolUse"] * (reply({**ev("Edit", cut, "s8"), "hook_event_name": "PostToolUse"}) is not None)
    bad += ["spoke outside git"] * bool(added_by(Path(kit.sandbox().parent) / "nowhere.py", "x"))
    return kit.report("guard.fence", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--why"] and len(sys.argv) == 4:
        print(added_by(Path(sys.argv[2]).resolve(), sys.argv[3]) or "not dated: not in git, not committed, or not in the file")
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
