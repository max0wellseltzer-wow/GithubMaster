"""guard.fence: before an edit removes lines, says in one line which commit put them there (Chesterton's fence).

    PreToolUse hook (Edit|MultiEdit):  python -S -B .claude/hooks/guard_fence.py --hook
    python guard_fence.py --why <file> <line text>     the commit that added that line, as the hook would say it
    python guard_fence.py --selftest

G. K. Chesterton: do not take a fence down until you know why it was put up. When an Edit or MultiEdit takes out
lines that are in the file now (a line of 4 characters or more, not kept in the new text), the hook asks git blame
for the commit that added the first of them it can date, and adds ONE line of context:
    [guard.fence] in hookkit.py the lines you removed came in with 3f2a9c1 "hooks fail open: log, never raise"
    (max, 2026-11-20). If that reason still holds, put them back; if not, go on.
Once per commit per session (state in the git folder, never tracked). Never refuses, never rewrites the edit; Claude
reads the line together with the edit's result, so it speaks of lines already gone. Silent when the edit adds as many
lines as it takes out (a line changed is not a fence taken down: until 2026-12-24 the first such edit used up the
file's one note), the file is not in git, the lines are not committed yet (the session's own new lines), or they came
with the commit that made the file (its message is about the file, not about them).

Ported from Deck (deck/handoff/fence.py, `deck fence on`), where it also shows Deck's notes about the file; here the
commit message is the note. Bred 2026-12-18 in the Deck x GHM cross-pollination
(workshop/research/2026-12-18_deck-graft/): three library skills (deck-fence, differential-review,
harvest-take-giveback-count) arrived at it on their own, and nothing in GHM said why a line was there before it went.
Cost: 0 bytes at start; one python -S run per Edit/MultiEdit (~40 ms with one git blame of one line); 0 tokens when
silent, one line once per commit. Standard library only.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, TRIES = "guard_fence.json", 5   # commits told, per session; removed lines tried for a date


def gone_lines(tool: str, inp: dict) -> list:
    """The lines an Edit or MultiEdit takes out: old text lines (4+ characters) that the new text does not keep; []
    when it puts in as many new ones, which is a change and not a removal."""
    pairs = []
    if tool == "Edit":
        pairs = [(inp.get("old_string") or "", inp.get("new_string") or "")]
    elif tool == "MultiEdit":
        pairs = [(e.get("old_string") or "", e.get("new_string") or "") for e in inp.get("edits") or [] if isinstance(e, dict)]
    out, put = [], 0
    for old, new in pairs:
        keep, had = ({x.strip() for x in str(text).splitlines()} for text in (new, old))
        out += [x for x in str(old).splitlines() if len(x.strip()) >= 4 and x.strip() not in keep]
        put += sum(len(x.strip()) >= 4 and x.strip() not in had for x in str(new).splitlines())
    return out if len(out) > put else []


def added_by(path: Path, text: str, later: bool = False) -> str:
    """'<sha7> "<subject>" (<author>, <date>)' of the commit that added the line `text` of path, or "". later=True: ""
    too when that commit made the file (blame then names no `previous` version of it)."""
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
    if later and "previous" not in info:
        return ""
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
    told = kit.load(top, STATE).get(sid, [])
    why = next((w for w in (added_by(path, x, later=True) for x in gone[:TRIES]) if w and w.split(" ", 1)[0] not in told), "")
    if not why:
        return None
    kit.save(top, STATE, {sid: told + [why.split(" ", 1)[0]]})   # only this session's list is kept
    return kit.context("PreToolUse", f"[guard.fence] in {path.name} the lines you removed came in with {why}. "
                                     "If that reason still holds, put them back; if not, go on.")


def selftest() -> int:
    top = kit.sandbox()
    f = top / "rules.py"
    def commit(text: str, why: str) -> None:
        f.write_text(text, encoding="utf-8")
        kit.git(top, "add", "rules.py")
        kit.git(top, "commit", "-q", "--no-verify", "-m", why)
    commit("def check():\n    first = 1\n    second = 2\n    return first\n", "rules")
    commit("def check():\n    first = 1\n    second = 2\n    fail_open()   # never raise in a hook\n    return first\n", "hooks fail open")
    commit(f.read_text(encoding="utf-8") + "\n\nkeep_utc()      # the importer reads local time\n", "importer breaks without it")
    ev = lambda tool, inp, sid="s1": {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid,  # noqa: E731
                                      "tool_name": tool, "tool_input": inp}
    said = lambda e: ((reply(e) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")  # noqa: E731
    line = "    fail_open()   # never raise in a hook\n"
    cut = {"file_path": str(f), "old_string": line, "new_string": ""}
    change = {"file_path": str(f), "old_string": line, "new_string": "    fail_open(1)   # never raise in a hook\n"}
    bad = ["spoke on a line that was changed, not removed"] * bool(said(ev("Edit", change)))
    first = said(ev("Edit", cut))
    bad += [f"no fence note after an ordinary change came first: {first!r}"] * ('"hooks fail open"' not in first or "[guard.fence] in rules.py" not in first)
    bad += ["spoke twice of one commit in one session"] * bool(said(ev("Edit", cut)))
    later = said(ev("Edit", {"file_path": str(f), "old_string": "keep_utc()      # the importer reads local time\n", "new_string": ""}))
    bad += [f"silent on another commit's lines in the same file: {later!r}"] * ('"importer breaks without it"' not in later)
    bad += ["silent for another session"] * (not said(ev("Edit", cut, "s2")))
    add = {"file_path": str(f), "old_string": "def check():", "new_string": "def check():\n    x = 1"}
    bad += ["spoke on a pure addition"] * bool(said(ev("Edit", add, "s4")))
    born = {"file_path": str(f), "old_string": "    second = 2\n", "new_string": ""}
    bad += ["spoke of the commit that made the file, which gives no reason for one line"] * bool(said(ev("Edit", born, "s4")))
    f.write_text(f.read_text(encoding="utf-8") + "new_line_not_committed = 1\n", encoding="utf-8")
    fresh = {"file_path": str(f), "old_string": "new_line_not_committed = 1", "new_string": ""}
    bad += ["spoke on uncommitted lines"] * bool(said(ev("Edit", fresh, "s5")))
    multi = {"file_path": "rules.py", "edits": [{"old_string": line, "new_string": ""}]}
    bad += ["MultiEdit with a relative path not dated"] * ('"hooks fail open"' not in said(ev("MultiEdit", multi, "s6")))
    bad += ["spoke on a Write"] * bool(said(ev("Write", {"file_path": str(f), "content": ""}, "s7")))
    bad += ["spoke on a PostToolUse"] * (reply({**ev("Edit", cut, "s8"), "hook_event_name": "PostToolUse"}) is not None)
    bad += ["spoke outside git"] * bool(added_by(Path(kit.sandbox().parent) / "nowhere.py", "x"))
    # a line of exactly four characters is the shortest that counts, taken out or put in
    commit(f.read_text(encoding="utf-8") + "wait\n", "the pause stays")
    bad += ["a removed line of four characters was not dated"] * (
        '"the pause stays"' not in said(ev("Edit", {"file_path": str(f), "old_string": "wait\n", "new_string": ""}, "s9")))
    bad += ["spoke on a line changed to one of four characters"] * bool(
        said(ev("Edit", {"file_path": str(f), "old_string": line, "new_string": "    pass\n"}, "s10")))
    return kit.report("guard.fence", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--why"] and len(sys.argv) == 4:
        print(added_by(Path(sys.argv[2]).resolve(), sys.argv[3]) or "not dated: not in git, not committed, or not in the file")
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
