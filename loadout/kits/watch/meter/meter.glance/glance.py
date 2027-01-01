"""glance.py: a statusline command that prints "spent N / cap M, rising" from turns.csv.

    statusLine command:  python -S -B .claude/hooks/glance.py        (the statusline JSON on stdin; its cwd is used)
    python glance.py --selftest

Card 134 (meter.glance; bred: budget.meter x budget.tide, crossover). It reads <cwd>/scratch/spend/turns.csv (rows
"turn,tokens,tag,session", a header is skipped), which spend.perturn wrote until it was taken out on 2026-12-24, so
the spent part shows only for a session that has a writer of its own. spent = the newest session's tokens; cap = GHM_SPEND_CAP (default 3000000); direction = the last 3 turns' mean against the 3 before
("rising" above 1.1x, "falling" below 0.9x, else "steady"). Prints nothing when there is no file. One short read, no
state. The installer sets statusLine only when none is set. Cost every session: 0 at start; one run a redraw.
Measured: not measured.

Extended 2026-12-18 (idea #42): the same line also shows, each only when it is known,
    tok N      this session's tokens: input + cache writes + cache reads + output, summed over the transcript's
               assistant rows (the payload's transcript_path), one count per message id (a message is written in parts)
    leak P%    cache writes / all input tokens: the share of context paid at the write price instead of read
    deck #ID   Deck's active task (DECK_HOME or ~/.deck state.json; the focus project's first), when Deck is there
    trips N    guard trips today: the tool calls a hook refused in today's transcripts of this project, once each: a
               tool_result marked is_error whose text starts with `PreToolUse:` (seen in a real transcript of Claude
               Code, 2026-12-24). Until then the words were counted wherever they stood: 3 for one refusal, and 3 for
               a grep that printed them
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TURNS = Path("scratch") / "spend" / "turns.csv"


def tokens(path: Path) -> list[int]:
    try:
        cells = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    return [int(c[1]) for c in cells if len(c) > 1 and c[1].strip().isdigit() and c[3:] == cells[-1][3:]]


def direction(rows: list[int]) -> str:
    now, before = rows[-3:], rows[-6:-3]
    if not before:
        return "steady"
    ratio = (sum(now) / len(now)) / max(sum(before) / len(before), 1)
    return "rising" if ratio > 1.1 else "falling" if ratio < 0.9 else "steady"


def line(rows: list[int]) -> str:
    text = os.environ.get("GHM_SPEND_CAP", "")
    cap = int(float(text)) if text.replace(".", "", 1).isdigit() and float(text) > 0 else 3_000_000
    return f"spent {sum(rows)} / cap {cap}, {direction(rows)}"


TRIP = re.compile(r"PreToolUse:[\w-]+ hook (?:error|denied|blocking)")


def refusals(line: str) -> int:
    """How many tool calls one transcript row says a hook refused."""
    if '"tool_result"' not in line or "PreToolUse:" not in line:
        return 0
    try:
        body = (json.loads(line).get("message") or {}).get("content")
    except (ValueError, AttributeError):
        return 0
    text = lambda c: c if isinstance(c, str) else "".join(str(p.get("text") or "") for p in c or [] if isinstance(p, dict))  # noqa: E731
    return sum(isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error") is True
               and bool(TRIP.match(text(b.get("content")))) for b in (body if isinstance(body, list) else []))


def session(transcript: str) -> tuple[int, int]:
    """(tokens, leak %) of one transcript; (0, 0) when it cannot be read."""
    seen, total, written, read = {}, 0, 0, 0
    try:
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            for text in handle:
                if '"usage"' not in text:
                    continue
                try:
                    row = json.loads(text)
                except ValueError:
                    continue
                message = row.get("message") if isinstance(row, dict) else None
                usage = message.get("usage") if isinstance(message, dict) else None
                if isinstance(usage, dict):
                    seen[message.get("id") or len(seen)] = usage      # the last part of a message holds its count
    except OSError:
        return 0, 0
    for usage in seen.values():
        get = lambda k: int(usage.get(k) or 0)  # noqa: E731
        total += get("input_tokens") + get("cache_creation_input_tokens") + get("cache_read_input_tokens") + get("output_tokens")
        written += get("cache_creation_input_tokens")
        read += get("input_tokens") + get("cache_creation_input_tokens") + get("cache_read_input_tokens")
    return total, round(100 * written / read) if read else 0


def deck_task() -> str:
    state = Path(os.environ.get("DECK_HOME") or Path.home() / ".deck") / "state.json"
    try:
        got = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    active = [t for t in got.get("tasks") or [] if isinstance(t, dict) and t.get("status") == "active"]
    mine = [t for t in active if t.get("project") == got.get("focus")] or active
    return f"deck #{mine[0].get('id')} {str(mine[0].get('title') or '')[:24]}".rstrip() if mine else ""


def trips(transcript: str, now: float | None = None) -> int:
    """Hook refusals in today's transcripts beside this one (its folder: one project)."""
    import time
    folder = Path(transcript).parent
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    count = 0
    for path in folder.glob("*.jsonl") if transcript else []:
        try:
            if time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime)) != day:
                continue
            with path.open(encoding="utf-8", errors="replace") as handle:
                count += sum(map(refusals, handle))
        except OSError:
            continue
    return count


def compose(payload: dict) -> str:
    cwd = payload.get("cwd") or "."
    rows = tokens(Path(cwd) / TURNS)
    parts = [line(rows)] if rows else []
    transcript = str(payload.get("transcript_path") or "")
    if transcript:
        used, leak = session(transcript)
        parts += [f"tok {used:,} leak {leak}%"] if used else []
        tripped = trips(transcript)
        parts += [f"trips {tripped}"] if tripped else []
    parts += [deck_task()] if deck_task() else []
    return " | ".join(parts)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    print(compose(payload if isinstance(payload, dict) else {}), end="")
    return 0


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "turns.csv"
    here.write_text("turn,tokens,meta\n" + "\n".join(f"{n},{t}," for n, t in enumerate([10, 10, 10, 30, 30, 30], 1)) + "\n", encoding="utf-8")
    bad = []
    got = line(tokens(here))
    bad += [f"wanted 'spent 120 / cap 3000000, rising': {got}"] * (got != "spent 120 / cap 3000000, rising")
    bad += ["falling not seen"] * (direction([30, 30, 30, 10, 10, 10]) != "falling")
    bad += ["steady not seen"] * (direction([10, 10, 10, 10, 10, 10]) != "steady")
    here.write_text("turn,tokens,tag,session\n1,900,-,old\n1,10,-,new\n2,20,-,new\n", encoding="utf-8")
    bad += ["an older session's turns counted"] * (tokens(here) != [10, 20])
    (here.parent / TURNS).parent.mkdir(parents=True)
    (here.parent / TURNS).write_text("turn,tokens,tag,session\n1,70,-,s\n", encoding="utf-8")
    bad += ["spend.perturn's file was not read"] * (not compose({"cwd": str(here.parent)}).startswith("spent 70 / cap"))
    bad += ["rows from a missing file"] * (tokens(here.with_name("none.csv")) != [])
    talk = here.with_name("s.jsonl")       # a fake payload's transcript: one message in two parts, one hook refusal
    usage = {"input_tokens": 10, "cache_creation_input_tokens": 30, "cache_read_input_tokens": 60, "output_tokens": 5}
    talk.write_text("\n".join(json.dumps(r) for r in [
        {"type": "assistant", "message": {"id": "m1", "usage": {**usage, "output_tokens": 1}}},
        {"type": "assistant", "message": {"id": "m1", "usage": usage}},
        {"type": "attachment", "attachment": {"type": "hook_blocking_error", "hookEvent": "PreToolUse"}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "is_error": True,
                                                                  "content": "PreToolUse:Edit hook error: not here"}]},
         "toolUseResult": "Error: PreToolUse:Edit hook error: not here"},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "is_error": False,
                                                                  "content": "a.log: PreToolUse:Edit hook error: old"}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "is_error": True,
                                                                  "content": "Exit code 1\nPreToolUse:Edit hook denied this"}]}},
        {"type": "progress", "data": {"message": {"content": [{"type": "tool_result", "content": "PreToolUse:Edit hook error: a helper's"}]}}},
        {"type": "user", "content": "nothing here"}]) + "\n", encoding="utf-8")
    deck = here.with_name("deck")
    deck.mkdir()
    (deck / "state.json").write_text(json.dumps({"focus": "p", "tasks": [
        {"id": 3, "title": "other", "status": "active", "project": "q"},
        {"id": 7, "title": "ship glance", "status": "active", "project": "p"}]}), encoding="utf-8")
    os.environ["DECK_HOME"] = str(deck)
    shown = compose({"cwd": str(here.parent / "nowhere"), "transcript_path": str(talk)})
    want = "tok 105 leak 30% | trips 1 | deck #7 ship glance"
    bad += [f"wanted {want!r}: {shown!r}"] * (shown != want)
    os.environ["DECK_HOME"] = str(here.with_name("no-deck"))
    bad += [f"an empty payload drew {compose({})!r}"] * (compose({}) != "")
    for item in bad:
        print("  " + item)
    print("meter.glance FAILED" if bad else "meter.glance OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
