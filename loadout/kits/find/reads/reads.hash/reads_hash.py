"""reads.hash: refuse a Read of a file part whose bytes are unchanged since this session last read it.

    PreToolUse (Read) hook:  python -S -B .claude/hooks/reads_hash.py --hook
    PreToolUse (Read) hook, advice only:  python -S -B .claude/hooks/reads_hash.py --hook --advise
    python reads_hash.py --selftest

The session already holds the text of a file it read: the same Read again pays for it a second time, and every byte in
the context is written to the prompt cache once and read back on every later turn. Per session and agent this hook keeps
the sha256 of each (real path, offset, limit, pages) it saw, and the number of compactions in the transcript then (a transcript
row with subtype compact_boundary, or isCompactSummary). A Read is refused when that part has the same bytes and no
compaction came since; changed bytes, another offset or limit, a missing file, or a compaction (which drops what was read)
all let it through. The refusal says to use the text above or read another part.
Differs from reads.once, which lets the Read run and then swaps its output for one line (PostToolUse); this one refuses
before the read, so the result never enters the context, and it needs the transcript to see a compaction.
--advise (or GHM_READS_HASH=advise; Crucible restriction on IDEAS.md #6, 2026-12-18: a refused Read can trip the
harness's own file-state tracking, and another process may have changed what the session holds) never refuses: the Read
runs and the session is given one line saying the part is unchanged since its read number N of this session.
Cost every session: one hook run per Read (a file hash, one small JSON in the git folder that keeps the last 20
sessions); no tokens unless it refuses.
Measured: not measured.
Origin: Forge (max0wellseltzer-wow/forge), forge/pieces/reread.py; Forge sources S060 S062 S017 S180 S067 S183 S174
(docs/06-sources.md: re-reads paid again on every request).
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "reads-hash.json"
KEEP = 20                                               # sessions (and agents) whose reads are kept; older ones dropped


def compactions(ev: dict) -> int:
    return sum(1 for r in kit.transcript(ev) if r.get("subtype") == "compact_boundary" or r.get("isCompactSummary"))


def advise() -> bool:
    return "--advise" in sys.argv[1:] or os.environ.get("GHM_READS_HASH") == "advise"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Read":
        return None
    top, ask = kit.root(ev), ev.get("tool_input") or {}
    path = Path(str(ask.get("file_path") or ""))
    if not path.is_absolute():
        path = top / path
    path = Path(os.path.realpath(path))                 # 'a', 'x/../a' and a symlink to 'a' are one file, one key
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None                                     # missing or unreadable: let Read say so
    part = hashlib.sha256(repr((str(path), ask.get("offset"), ask.get("limit"), ask.get("pages"))).encode()).hexdigest()[:16]
    who = f"{ev.get('session_id') or ''}|{ev.get('agent_id') or ''}"
    state = kit.load(top, STATE)
    mine = state[who] = state.pop(who, {})              # the session reading now goes last; the first KEEP back stay
    for old in list(state)[:-KEEP]:
        del state[old]
    era, seen = compactions(ev), mine.get(part)
    mine["#"] = number = mine.get("#", 0) + 1
    if seen is None or seen[:2] != [digest, era]:
        seen, mine[part] = None, [digest, era, number]
    kit.save(top, STATE, state)
    if seen and advise():
        return kit.context("PreToolUse", f"[reads.hash] {path.name} is unchanged since your read #{seen[2] if len(seen) > 2 else '?'} "
                           "this session (same bytes, same part, no compaction since); its text is above. This read still runs.")
    if seen:
        return kit.deny(f"REFUSED by reads.hash: {path.name} is unchanged since this session read it (same bytes, same part); "
                        "its text is already in your context above. Use that, or read another part with offset/limit.")
    return None


def selftest() -> int:
    top, bad, n = kit.sandbox(), [], [0]
    def say(name, text, session="a", records=None, **ask):
        (top / name).write_text(text, encoding="utf-8") if text is not None else None
        ev = {"hook_event_name": "PreToolUse", "tool_name": "Read", "session_id": session, "cwd": str(top),
              "tool_input": {"file_path": name, **ask}}
        if records is not None:
            n[0] += 1
            log = top / f"t{n[0]}.jsonl"
            log.write_text("".join(__import__("json").dumps(r) + "\n" for r in records), encoding="utf-8")
            ev["transcript_path"] = str(log)
        got = reply(ev)
        return got and got["hookSpecificOutput"].get("permissionDecision", "advise")
    cut = {"type": "system", "subtype": "compact_boundary"}
    bad += ["first read refused"] * bool(say("notes.md", "one"))
    bad += ["unchanged second read allowed"] * (say("notes.md", "one") != "deny")
    bad += ["changed bytes refused"] * bool(say("notes.md", "two"))
    bad += ["another offset refused"] * bool(say("notes.md", "two", offset=5))
    bad += ["same offset again allowed"] * (say("notes.md", "two", offset=5) != "deny")
    bad += ["another session refused"] * bool(say("notes.md", "two", session="b"))
    bad += ["first read refused (with transcript)"] * bool(say("x.md", "x", "c", records=[]))
    bad += ["read after a compaction refused"] * bool(say("x.md", "x", "c", records=[cut]))
    bad += ["repeat after the same compaction allowed"] * (say("x.md", "x", "c", records=[cut]) != "deny")
    bad += ["compact summary row not counted"] * bool(say("x.md", "x", "c", records=[cut, {"type": "user", "isCompactSummary": True}]))
    (top / "sub").mkdir()
    bad += ["same file under another spelling allowed"] * (say("sub/../notes.md", None) != "deny")
    bad += ["missing file refused"] * (bool(say("gone.md", None)) or bool(say("gone.md", None)))
    for k in range(30):
        say("many.md", "m", session=f"s{k}")
    kept = kit.load(top, STATE)
    bad += [f"{len(kept)} sessions kept, not at most {KEEP}: the state grows forever"] * (len(kept) > KEEP)
    bad += ["the newest session was dropped"] * ("s29|" not in kept)
    bad += ["spoke on another tool"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Grep", "cwd": str(top)}) is not None)
    sys.argv.append("--advise")
    bad += ["advise mode: first read spoke"] * bool(say("adv.md", "a", session="adv"))
    bad += ["advise mode: unchanged re-read was not advised (or was refused)"] * (say("adv.md", "a", session="adv") != "advise")
    got = reply({"hook_event_name": "PreToolUse", "tool_name": "Read", "session_id": "adv", "cwd": str(top),
                 "tool_input": {"file_path": "adv.md"}})
    bad += ["advise mode: the line does not name the first read's number"] * ("read #1" not in str(got))
    bad += ["advise mode: changed bytes advised"] * bool(say("adv.md", "b", session="adv"))
    sys.argv.remove("--advise")
    return kit.report("reads.hash", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
