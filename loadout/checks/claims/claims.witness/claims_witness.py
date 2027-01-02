"""claims.witness: "I fixed src/a.py" is sent back when the file holds the same bytes as when the turn began.

    UserPromptSubmit + Stop hook:  python -S -B .claude/hooks/claims_witness.py
    python claims_witness.py --selftest

claims.deeds excuses a claim as soon as any call names the file, so a file only read, an edit that failed, or a change
put back again all pass. This one asks the file itself. At each prompt it notes what git cannot already tell later:
HEAD and the hash of every changed or new file (nothing is added to the object database). At the stop, each file the
reply says it fixed is hashed again. Sent back when its bytes are those of the turn's start, and either an editing tool
of this turn aimed at it (the edit did not land) or they are also those of the session's first prompt (nothing changed
it at all). So a recap of an earlier turn's real change passes. Silent on: a sentence about earlier work, a file git
ignores or does not have, an edit of a same-named file outside this checkout, over 500 changed files, no note taken.

Idea of the per-turn checkpoint from t3code (MIT, T3 Tools Inc); no code of it is here. The claim reading is
claims.deeds' own. Why: 2027-01-01, claims.deeds was silent on a reply that said it fixed a file it had only read.
Cost: 0 bytes at start; one python -S run a prompt (git status, one hash of the changed files) and one a stop.
Measured: scripted scenes only, no real session; how often it is wrong on real work is not known.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "claims.deeds")] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402
from claims_deeds import QUOTES, claimed, words_and_calls  # noqa: E402

STATE, MOST, SESSIONS = "claims-witness.json", 500, 8
RECAP = re.compile(r"\b(?:earlier|previously|already|yesterday|last (?:turn|session|time)|so far)\b", re.I)


def hashes(top: Path, names: list) -> dict:
    """{name: blob hash of the file as it is on disk}, None for one that is not a readable file."""
    there = [n for n in names if (top / n).is_file()]
    out = dict.fromkeys(names)
    for at in range(0, len(there), 100):                # a Windows command line holds 32,767 characters
        part = there[at:at + 100]
        got = kit.git(top, "hash-object", "--", *part).split()
        if len(got) == len(part):
            out.update(zip(part, got))
    return out


def snapshot(top: Path) -> dict | None:
    head = kit.git(top, "rev-parse", "--verify", "-q", "HEAD").strip()
    rows = kit.git(top, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0")
    names = [row[3:] for row in rows if row]
    return {"head": head, "dirty": hashes(top, names)} if head and len(names) <= MOST else None


def before(top: Path, snap: dict, name: str) -> str | None:
    if name in snap["dirty"]:
        return snap["dirty"][name]
    return kit.git(top, "rev-parse", "--verify", "-q", f"{snap['head']}:{name}").strip() or None


def this_turn(lines: list) -> list:
    """The transcript lines since the person last spoke."""
    for n in range(len(lines) - 1, -1, -1):
        try:
            if kit.person_row(json.loads(lines[n])):
                return lines[n:]
        except ValueError:
            continue
    return lines


def aimed(top: Path, calls: list) -> list:
    """The paths the editing tools among `calls` were given."""
    out = []
    for tool, what, _ in calls:
        if tool in kit.EDIT_TOOLS:
            try:
                given = json.loads(what)
                path = str(given.get("file_path") or given.get("notebook_path") or "")
            except (ValueError, AttributeError):
                continue
            if path:
                out.append(Path(os.path.realpath(top / path)))
    return out


def idle(top: Path, noted: dict, names: list, turn: list, session: list) -> list:
    out = []
    tried = aimed(top, turn)
    elsewhere = {p.name for p in aimed(top, session) if not p.is_relative_to(os.path.realpath(top))}
    for name in dict.fromkeys(names):
        if name.rpartition("/")[2] in elsewhere:
            continue
        found = kit.git(top, "ls-files", "-z", "-co", "--exclude-standard", "--", name, f"*/{name}").split("\0")
        found = [f for f in found if f == name or f.endswith("/" + name)]
        now = hashes(top, found)
        if found and all(now[f] and now[f] == before(top, noted["turn"], f)
                         and (Path(os.path.realpath(top / f)) in tried or now[f] == before(top, noted["first"], f)) for f in found):
            out.append(name)
    return out


def reply(ev: dict) -> dict | None:
    event, session = ev.get("hook_event_name"), str(ev.get("session_id") or "")
    if event not in ("UserPromptSubmit", "Stop") or not session or ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    kept = kit.load(top, STATE)
    if event == "UserPromptSubmit":
        now = snapshot(top)
        old = kept.pop(session, None)
        if now:
            kept[session] = {"first": (old or {}).get("first") or now, "turn": now}
            kit.save(top, STATE, dict(list(kept.items())[-SESSIONS:]))
        return None
    noted = kept.get(session)
    if not noted:
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    text, turn = words_and_calls(this_turn(lines))
    last = ev.get("last_assistant_message")
    text = last if isinstance(last, str) and last.strip() else text
    text = "\n".join(s for s in re.split(r"(?<=[.;!?])\s+|\n", QUOTES.sub(" ", text)) if not RECAP.search(s))
    names = claimed(text, "fix")
    if not names:
        return None
    same = idle(top, noted, names, turn, words_and_calls(lines)[1])
    if same:
        return kit.block(f"[claims.witness] You said you changed {', '.join(same[:3])}, but it holds the same bytes as when this "
                         "turn began. Make the change, or correct what you said.")
    return None


def selftest() -> int:
    top, bad, count = kit.sandbox(), [], [0]
    (top / "src").mkdir()
    for name in ("src/a.py", "src/b.py"):
        (top / name).write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "a")
    log = top / ".git" / "t.jsonl"
    say = lambda text: [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}]  # noqa: E731
    ask = [{"type": "user", "message": {"role": "user", "content": "go"}}]

    def call(tool: str, **given) -> list:
        count[0] += 1
        return [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": f"t{count[0]}", "name": tool, "input": given}]}},
                {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{count[0]}", "content": ""}]}}]

    def prompt(sid: str) -> None:
        reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": sid})

    def judge(rows: list, sid: str = "s", **more) -> str:
        log.write_text("".join(json.dumps(r) + "\n" for r in ask + rows), encoding="utf-8")
        return str((reply({"hook_event_name": "Stop", "cwd": str(top), "session_id": sid, "transcript_path": str(log), **more}) or {}).get("reason", ""))

    def check(name: str, got: str, word: str) -> None:
        bad.extend([f"{name}: {got or 'silent'}"] * ((word not in got) if word else bool(got)))

    a, edit = top / "src" / "a.py", lambda p: call("Edit", file_path=str(p), old_string="1", new_string="2")
    check("no note taken", judge(say("I fixed src/a.py.")), "")
    prompt("s")
    check("only read", judge(call("Read", file_path=str(a)) + say("I fixed src/a.py.")), "src/a.py")
    check("the edit failed", judge(edit(a) + say("Updated `a.py`.")), "a.py")
    check("on its own line, after a code block", judge(say("Done.\n```\nlog\n```\nFixed src/a.py.")), "src/a.py")
    check("a recap", judge(say("Earlier I fixed src/a.py.")), "")
    check("not mine to claim", judge(say("I have not fixed src/a.py.")), "")
    check("another checkout's file", judge(edit(top.parent / "other" / "a.py") + say("I fixed a.py.")), "")
    check("twice in a row", judge(say("I fixed src/a.py."), stop_hook_active=True), "")
    a.write_text("x = 2\n", encoding="utf-8")
    check("a real change", judge(edit(a) + say("I fixed src/a.py.")), "")
    prompt("s")                                                      # turn two: a.py was changed in turn one
    check("the last turn's change, retold", judge(say("I fixed src/a.py.")), "")
    check("a second fix that did not land", judge(edit(a) + say("I fixed src/a.py.")), "src/a.py")
    kit.git(top, "commit", "-qam", "two", "--no-verify")
    check("committed after the note, unchanged since", judge(edit(a) + say("I fixed src/a.py.")), "src/a.py")
    (top / "src" / "b.py").write_text("x = 3\n", encoding="utf-8")   # dirty before the session begins
    prompt("t")
    check("dirty before the session", judge(say("I fixed src/b.py."), "t"), "src/b.py")
    (top / "src" / "b.py").write_text("x = 4\n", encoding="utf-8")
    check("dirty and then changed", judge(say("I fixed src/b.py."), "t"), "")
    (top / "new.py").write_text("y\n", encoding="utf-8")
    check("a file made in the turn", judge(say("I fixed new.py."), "t"), "")
    check("no such file", judge(say("I fixed src/zzz.py."), "t"), "")
    return kit.report("claims.witness", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
