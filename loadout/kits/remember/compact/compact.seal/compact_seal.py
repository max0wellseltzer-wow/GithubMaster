"""Stop hook: the reply that takes the context past GHM_SEAL_AT tokens tells the owner, in one line, to /clear now.

    Stop hook:  python -S -B .claude/hooks/compact_seal.py
    python compact_seal.py --selftest

packet.state (in packet.handbrief's layout) writes the handbrief at this same reply's end, and gives it back after a
/clear, so a /clear there costs no summary. The handbrief holds the last prompt and the last reply, not what was
settled earlier (seen 2026-12-24: 2 of 7 planted facts came back), so the line says to put that in a file first. It is a systemMessage: the owner sees it, the model's context does
not get it. It speaks once a session, at the end of the first reply in which a request passed the mark, noted in
budget.cap's own once-a-session file (budget-cap.said in the git folder, as `compact.seal:<session>`; after a /clear the
session is new, so is the count). The context of a request is bill.py's held(): input, cache read and cache write,
each request once, a helper's (sidechain) not the session's. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('budget.bill', 'budget.cap')] if LOADOUT else [])   # in GithubMaster; installed, both sit beside it
import bill  # noqa: E402
from budget_cap import said_file  # noqa: E402


def sizes(transcript: str | None) -> list[int]:
    """The context of each of the session's own requests, oldest first, each once (bill.py's reader)."""
    try:
        return [bill.held(turn) for turn in bill.read(Path(transcript or ""), nested=True)["turns"]]
    except OSError:
        return []


def line(told: dict, at: int, project: str = "") -> str:
    """The one line for the owner, or '' when it was said already in this session or the mark is not reached."""
    transcript = told.get("transcript_path")
    said = said_file(Path(project or told.get("cwd") or "."))
    key = "compact.seal:" + str(told.get("session_id") or Path(str(transcript)).stem)
    seen = sizes(transcript)
    if at <= 0 or not seen or seen[-1] < at or (said.is_file() and key in said.read_text(encoding="utf-8").split()):
        return ""
    said.parent.mkdir(parents=True, exist_ok=True)
    with said.open("a", encoding="utf-8") as kept:
        kept.write(key + "\n")
    return (f"Context {seen[-1]:,} tokens, past {at:,}. The handbrief holds the last task only: rules and decisions made "
            "earlier in this talk must be in a file first. Then type /clear: the handbrief comes back, and no summary is paid for.")


def selftest() -> int:
    import tempfile
    bad, log = [], Path(tempfile.mkdtemp()) / "t.jsonl"
    told = {"transcript_path": str(log), "cwd": str(log.parent), "session_id": "s1"}

    def turn(n: int, size: int, side: bool = False) -> str:
        return json.dumps({"type": "assistant", "isSidechain": side, "message": {"id": f"m{n}", "usage": {
            "input_tokens": 3, "cache_read_input_tokens": size - 1003, "cache_creation_input_tokens": 1000}}})

    rows = [turn(1, 90_000), turn(1, 90_000), turn(2, 120_000, side=True), turn(3, 140_000)]
    log.write_text("\n".join(rows), encoding="utf-8")
    bad += [f"read {sizes(str(log))}, not [90000, 140000]"] * (sizes(str(log)) != [90_000, 140_000])
    bad += ["it spoke under the mark"] * bool(line(told, 200_000))
    bad += ["the crossing reply was silent"] * ("140,000 tokens, past 100,000" not in line(told, 100_000))
    bad += ["it promised that everything comes back"] * ("last task only" not in line({**told, "session_id": "s4"}, 100_000))
    log.write_text("\n".join(rows + [turn(4, 150_000)]), encoding="utf-8")
    bad += ["it spoke again after the crossing"] * bool(line(told, 100_000))
    noted = said_file(log.parent).read_text(encoding="utf-8").split()
    bad += [f"not noted once in budget.cap's file: {noted}"] * (noted != ["compact.seal:s1", "compact.seal:s4"])
    bad += ["a new session after a /clear was silenced"] * (not line({**told, "session_id": "s2"}, 100_000))
    bad += ["a missing transcript did something"] * bool(line({**told, "transcript_path": str(log.with_name("none.jsonl")),
                                                              "session_id": "s3"}, 100_000))
    for item in bad:
        print("  " + item)
    print("COMPACT SEAL FAILED" if bad else "COMPACT SEAL OK (speaks once, at the crossing; helpers and repeats not counted)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        told = json.loads(sys.stdin.read() or "{}")
        told = told if isinstance(told, dict) else {}
        said = line(told, int(os.environ.get("GHM_SEAL_AT") or 0), os.environ.get("CLAUDE_PROJECT_DIR", ""))
        if said:
            print(json.dumps({"systemMessage": said}))
    except Exception:                                            # a line that cannot be made is no reason to stop
        pass
    sys.exit(0)
