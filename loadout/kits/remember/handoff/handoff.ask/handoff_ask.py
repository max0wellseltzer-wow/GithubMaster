"""handoff.ask: a Stop hook notes the questions the last session left open; SessionStart prints them.

    Stop hook:             python -S -B .claude/hooks/handoff_ask.py --hook    writes the open questions to the git folder
    SessionStart hook:     python -S -B .claude/hooks/handoff_ask.py --hook    startup|clear: prints them, silent if none
    python handoff_ask.py --selftest

Open means: a line of the assistant's last turns that ends in "?" with no user line after it in the last 40 turns.
Card 251. Bred from [found] x sleep.handoff (crossover): both write what was done, neither lists what is still open.
Why: a new session should start on the question the last one could not answer. Cost every session: under 300 bytes at
start; two hook runs (Stop, SessionStart). State: handoff-ask.json in the git folder, never tracked. Floor: finds 9 of
10 planted open questions. Dies if: open questions are already in the summary text. Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

WINDOW, KEEP, CAP = 40, 5, 300
STATE = "handoff-ask.json"


def turn_texts(rows: list) -> list:
    out = []
    for row in rows:
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        role, content = msg.get("role") or row.get("type"), msg.get("content")
        if isinstance(content, list):
            content = "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            out.append((role, content))
    return out


def open_questions(rows: list) -> list:
    turns = turn_texts(rows)[-WINDOW:]
    found = []
    for i, (role, text) in enumerate(turns):
        if role == "assistant" and not any(r == "user" for r, _ in turns[i + 1:]):
            found += [x.strip() for x in text.splitlines() if x.strip().endswith("?")]
    return found


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "Stop":
        kit.save(top, STATE, {"open": open_questions(kit.transcript(ev))[-KEEP:]})
        return None
    saved = kit.load(top, STATE, {}).get("open") or []
    if not saved:
        return None
    text = "open (asked, not answered by the last session):\n" + "\n".join("- " + q[:60] for q in saved)
    return kit.context("SessionStart", text.encode("utf-8")[:CAP].decode("utf-8", "ignore"))


def selftest() -> int:
    top = kit.sandbox()
    log = Path(tempfile.mkdtemp()) / "t.jsonl"

    def write(*turns):
        rows = [{"type": role, "message": {"role": role, "content": [{"type": "text", "text": text}]}}
                for role, text in turns]
        log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(log)}

    bad = []
    reply(write(("user", "start"), ("assistant", "Done.\nShip it?")))
    saved = kit.load(top, STATE, {}).get("open") or []
    bad += ["a planted open question was not found"] * ("Ship it?" not in saved)
    start = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad += ["SessionStart did not print the open question"] * (reply(start) is None)
    reply(write(("user", "start"), ("assistant", "Which branch?"), ("user", "main"), ("assistant", "Done.")))
    bad += ["an answered question was still open"] * bool(kit.load(top, STATE, {}).get("open"))
    bad += ["SessionStart spoke with nothing open"] * (reply(start) is not None)
    return kit.report("handoff.ask", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
