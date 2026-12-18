"""dusk.promises: keeps the promises the last reply made ("I will", "next I'll", "still need to"); shows up to three at start.

Card 262, bred from sleep.handoff x decide.log (crossover: decide.log keeps what was chosen, the handoff keeps state,
the child keeps what the assistant said it would do next).

    Stop hook:          python -S -B .claude/hooks/dusk_promises.py --hook    appends the matching lines to scratch/dusk/promises.txt
    SessionStart hook:  python -S -B .claude/hooks/dusk_promises.py --hook    prints the last three, if any
    python dusk_promises.py --selftest

It reads the newest assistant reply that has text in transcript_path. It does NOT check whether a promise was done
later in the transcript: a done promise is carried until the file's 50-line cap drops it. The card's floor (no false
carry-over) is therefore not met by this build; the start line says "check before you assume done" for that reason.
The file lives in the git folder, never tracked. Silent when there is nothing to carry.
Cost every session: at most 300 bytes at start; one transcript read a turn.
Measured: not measured. Dies if half of the shown promises are already done or never needed.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

PHRASES = ("i will", "next i'll", "still need to")
SHOW, KEEP, CUT = 3, 50, 100


def promises_where(top: Path) -> Path:
    return kit.home(top) / "scratch" / "dusk" / "promises.txt"


def last_words(ev: dict) -> str:
    """Text of the newest assistant reply that has any text ("" when none)."""
    for row in reversed(kit.transcript(ev)):
        msg = row.get("message") or {}
        if msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        if isinstance(content, str) and content.strip():
            return content
        parts = [p.get("text", "") for p in content or [] if isinstance(p, dict) and p.get("type") == "text"]
        if any(x.strip() for x in parts):
            return "\n".join(parts)
    return ""


def promise_lines(text: str) -> list:
    return [line.strip()[:CUT] for line in text.splitlines()
            if line.strip() and any(p in line.lower() for p in PHRASES)]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    where = promises_where(top)
    if ev.get("hook_event_name") == "Stop":
        found = promise_lines(last_words(ev))
        if not found:
            return None
        try:
            old = where.read_text(encoding="utf-8").splitlines()
        except OSError:
            old = []
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text("\n".join((old + found)[-KEEP:]) + "\n", encoding="utf-8")
        return None
    try:
        lines = [x for x in where.read_text(encoding="utf-8").splitlines() if x.strip()]
    except OSError:
        return None
    if not lines:
        return None
    text = "[dusk.promises] the last turns said they would do these; check before you assume done:\n"
    return kit.context("SessionStart", text + "\n".join("- " + x for x in lines[-SHOW:]))


def selftest() -> int:
    import json
    top = kit.sandbox()
    bad = []
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad += ["spoke at a start with nothing carried"] * (reply(ev("SessionStart")) is not None)
    rows = [{"message": {"role": "user", "content": "go"}},
            {"message": {"role": "assistant", "content": [
                {"type": "text", "text": "Fixed the parser. I will run the tests next.\nStill need to update docs.\nAll else fine."}]}}]
    transcript = top / "t.jsonl"
    transcript.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    reply(ev("Stop", transcript_path=str(transcript)))
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["'I will' line not carried"] * ("run the tests next" not in text)
    bad += ["'still need to' line not carried"] * ("update docs" not in text)
    bad += ["a plain line was carried"] * ("All else fine" in text)
    bad += ["more than three shown"] * (text.count("\n- ") > 3)
    transcript.write_text(json.dumps({"message": {"role": "assistant", "content": "Done."}}) + "\n", encoding="utf-8")
    reply(ev("Stop", transcript_path=str(transcript)))
    bad += ["a reply with no promise added lines"] * (len(promises_where(top).read_text(encoding="utf-8").splitlines()) != 2)
    return kit.report("DUSK PROMISES", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
