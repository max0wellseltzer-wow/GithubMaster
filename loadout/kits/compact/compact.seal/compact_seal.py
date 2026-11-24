"""Stop hook: the reply that takes the context past GHM_SEAL_AT tokens tells the owner, in one line, to /clear now.

    Stop hook:  python -S -B .claude/hooks/compact_seal.py
    python compact_seal.py --selftest

packet.state (in packet.handbrief's layout) writes the handbrief at this same reply's end, and gives it back after a
/clear, so a /clear there costs no summary. The line is a systemMessage: the owner sees it, the model's context does
not get it. It speaks once a session, at the end of the first reply in which a request passed the mark (one small
file a session in the system temp folder remembers it; after a /clear the transcript is new, so is the count).
The context of a request is its input, cache read and cache write tokens, read from the transcript's last 512 KB;
a helper's requests (sidechain) are not the session's. Standard library only.
"""

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

TAIL = 512 * 1024


def sizes(transcript: str | None) -> list[int]:
    """The context of each of the session's own requests in the transcript's tail, oldest first, each once."""
    seen, out = set(), []
    try:
        with open(transcript or "", "rb") as file:
            file.seek(max(0, file.seek(0, 2) - TAIL))
            raw = file.read().splitlines()
    except OSError:
        return []
    for line in raw:
        if b'"usage"' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") or {}
        used = message.get("usage") or {}
        if event.get("type") != "assistant" or event.get("isSidechain") or not used or message.get("id") in seen:
            continue
        seen.add(message.get("id"))
        out.append(sum(int(used.get(key) or 0) for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
    return out


def line(transcript: str | None, at: int) -> str:
    """The one line for the owner, or '' when it was said already in this session or the mark is not reached."""
    said = Path(tempfile.gettempdir()) / ("ghm-seal-" + hashlib.sha1(str(transcript).encode()).hexdigest()[:16])
    seen = sizes(transcript)
    if at <= 0 or not seen or seen[-1] < at or said.exists():
        return ""
    said.write_text(str(seen[-1]), encoding="utf-8")
    return (f"Context {seen[-1]:,} tokens, past {at:,}: the handbrief is written. Type /clear now; it comes back, "
            "and no summary is paid for.")


def selftest() -> int:
    bad, log = [], Path(tempfile.mkdtemp()) / "t.jsonl"

    def turn(n: int, size: int, side: bool = False) -> str:
        return json.dumps({"type": "assistant", "isSidechain": side, "message": {"id": f"m{n}", "usage": {
            "input_tokens": 3, "cache_read_input_tokens": size - 1003, "cache_creation_input_tokens": 1000}}})

    rows = [turn(1, 90_000), turn(1, 90_000), turn(2, 120_000, side=True), turn(3, 140_000)]
    log.write_text("\n".join(rows), encoding="utf-8")
    bad += [f"read {sizes(str(log))}, not [90000, 140000]"] * (sizes(str(log)) != [90_000, 140_000])
    bad += ["it spoke under the mark"] * bool(line(str(log), 200_000))
    bad += ["the crossing reply was silent"] * ("140,000 tokens, past 100,000" not in line(str(log), 100_000))
    log.write_text("\n".join(rows + [turn(4, 150_000)]), encoding="utf-8")
    bad += ["it spoke again after the crossing"] * bool(line(str(log), 100_000))
    Path(tempfile.gettempdir(), "ghm-seal-" + hashlib.sha1(str(log).encode()).hexdigest()[:16]).unlink(missing_ok=True)
    bad += ["a missing transcript did something"] * bool(line(str(log.with_name("none.jsonl")), 100_000))
    for item in bad:
        print("  " + item)
    print("COMPACT SEAL FAILED" if bad else "COMPACT SEAL OK (speaks once, at the crossing; helpers and repeats not counted)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        told = json.loads(sys.stdin.read() or "{}")
        said = line(told.get("transcript_path"), int(os.environ.get("GHM_SEAL_AT") or 0))
        if said:
            print(json.dumps({"systemMessage": said}))
    except Exception:                                            # a line that cannot be made is no reason to stop
        pass
    sys.exit(0)
