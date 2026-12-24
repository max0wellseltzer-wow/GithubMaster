"""Stop hook: a number in the last reply that no tool output and no word of the person's ever showed is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_numbers.py
    python claims_numbers.py <transcript.jsonl>     the last reply's numbers, each BACKED or UNBACKED (no blocking)
    python claims_numbers.py --selftest

claims.tests' and claims.files' sibling: those check "tests pass" and "I created `x`"; this checks the figures.
Why: one session recomputed another's numbers and refuted 41 of 186 claims (session card 2026-12-04_DxZa9Wnu);
a stop hook caught "checks pass" said without a run (2026-12-05_TfzWn69i). A figure that was never in any output
was made up, misread or carried from memory.
A number is judged when it looks measured: two or more digits, a decimal, a %, a $, thousands commas or a unit glued
on ("86 commits", "1.5 min", "41%", "$0.50", "2,000", "4213ms", "42MB", "60k"). Left alone: text in backticks or code
blocks (paths, SHAs, commands), dates and times, #123 and owner/repo#123, versions (v2, 3.12.1), words with digits
(x22, Q1), years, and a number hedged just before it (about, ~, roughly, around, nearly, estimated, maybe, guess).
Backed: the same number (commas, $, % and the unit aside), or one that a shortened number rounds to (60k, 1.2s),
appears in any user-side row of the session: a tool result, what the person typed, a helper's hand-back, a hook's or
the system's notice. The session's own words never back it, and neither does a compaction summary (it holds them).
Ranges (145-192, 97–144) are references, not measurements.
Silent when the event says stop_hook_active (never twice in a row) or the transcript cannot be read. No model.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

UNIT = (r"(?i:x|[numµ]?s|secs?|mins?|hrs?|h|d|[kmgt]i?b|[kmb]n?|bps|bp|pp|px|pt|[kmg]?hz|fps|rps|qps|[km]?w|kwh"
        r"|[kcm]?m|[km]?g)")
NUMBER = re.compile(r"(?<![\w.#/:–—-])(\$?)(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(%?)(" + UNIT + r"?)(?![\w/]|\.\d|:\d|[-–—]\d)")
SCALE = {"k": (1e3,), "m": (1e6,), "mn": (1e6,), "b": (1e9,), "bn": (1e9,), "s": (1e3,), "kb": (1e3, 2**10),
         "mb": (1e6, 2**20), "gb": (1e9, 2**30), "tb": (1e12, 2**40), "kib": (2**10,), "mib": (2**20,), "gib": (2**30,)}
HEDGE = re.compile(r"(?:\babout|~|\broughly|\baround|\bnearly|\bestimated?|\bmaybe|\bguess|\bapprox\w*|\bup to)\s*\$?$", re.I)
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
DATES = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?\S*)?|\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\w+/\w+#\d+")
KEEP = 8                                    # at most this many named in a send-back


def key(raw: str) -> str:
    """A number as compared: commas, $ and % gone; 1.50 and 1.5 the same."""
    text = re.sub(r"[A-Za-zµ]+$", "", raw.replace(",", "")).strip("$%")
    return text.rstrip("0").rstrip(".") if "." in text else text.lstrip("0") or "0"


def backed(raw: str, seen: set) -> bool:
    """Shown as it stands, or a shortened number (60k, 1.5GB, 1.2s) that a shown one rounds to."""
    short, unit = key(raw), re.search(r"[A-Za-z]+$", raw)
    if short in seen:
        return True
    places = len(short.partition(".")[2])
    by = SCALE.get(unit.group().lower(), ()) if unit else ()
    return any(abs(round(float(s) / b, places) - float(short)) < 1e-9 for s in seen for b in by)


def looks_measured(dollar: str, digits: str, percent: str, unit: str = "") -> bool:
    if dollar or percent or "," in digits or "." in digits:
        return True
    return len(digits) >= 2 and not (not unit and len(digits) == 4 and digits.startswith(("19", "20")))   # a year is a date


def claims(text: str) -> list[str]:
    """The measured-looking numbers of a reply, in order, once each, as written."""
    text = DATES.sub(" ", CODE.sub(" ", text))
    found = []
    for hit in NUMBER.finditer(text):
        if HEDGE.search(text[max(0, hit.start() - 14):hit.start()]):
            continue
        if looks_measured(*hit.groups()):
            found.append(hit.group(0))
    return list(dict.fromkeys(found))


def texts(part) -> list[str]:
    if isinstance(part, str):
        return [part]
    if isinstance(part, list):
        return [t for p in part for t in texts(p)]
    if isinstance(part, dict):
        return texts(part.get("text") or part.get("content") or "")
    return []


def read(lines: list) -> tuple[str, set]:
    """(the last assistant text, the keys of every number any tool result or the person ever showed)."""
    last, seen = "", set()
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        role = msg.get("role") or rec.get("type")
        content = msg.get("content")
        if rec.get("type") == "attachment":          # what arrived mid-turn (queued_command): helpers, the person
            role, content = "user", json.dumps(rec.get("attachment") or {})
        if role == "assistant":
            said = [p.get("text") for p in content if isinstance(p, dict) and p.get("type") == "text"] \
                if isinstance(content, list) else [content] if isinstance(content, str) else []
            said = [str(s) for s in said if s and str(s).strip()]
            if said:
                last = said[-1]
            continue
        if role != "user" or rec.get("isCompactSummary"):      # a summary holds the session's own old words
            continue
        for text in texts(content):     # tool results, the person, helpers' hand-backs, hook and system notices
            seen.update(key(m.group(2)) for m in NUMBER.finditer(text.replace("\\n", " ")))
            seen.update(key(m) for m in re.findall(r"\d[\d,]*(?:\.\d+)?", text))    # numbers inside words count as shown
    return last, seen


def unbacked(lines: list) -> list[str]:
    last, seen = read(lines)
    return [c for c in claims(last) if not backed(c, seen)]


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    bare = unbacked(lines)
    if not bare:
        return None
    return kit.block(f"[claims.numbers] These figures in your reply appear in no tool output and nothing the person "
                     f"typed: {', '.join(bare[:KEEP])}{' ...' * (len(bare) > KEEP)}. Run what measures each, correct "
                     "it, or say it is an estimate (\"about N\").")


def selftest() -> int:
    bad = []
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa
    tool = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": [  # noqa: E731
        {"type": "tool_result", "tool_use_id": "x", "content": [{"type": "text", "text": t}]}]}})
    person = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
    cases = {
        "backed by a tool": ([tool("36 checks, 0 faults"), say("Checkup: 36 checks, 0 faults.")], []),
        "made up": ([tool("36 checks, 0 faults"), say("It saved 41% and 2,113 lines.")], ["41%", "2,113"]),
        "a unit glued on hides nothing": ([tool("36 checks"), say("It took 4213ms, 42MB, $1.5B and 60k tokens.")],
                                          ["4213ms", "42MB", "$1.5B", "60k"]),
        "units, shown or rounded": ([tool("1213 ms, 45088768 bytes, 59870 tokens, 87"),
                                     say("It took 1.2s, 43MB and 60k tokens, 87s a run; test26a and 26abc stay names.")], []),
        "commas and $": ([tool("cost 2000 tokens, $0.5"), say("About it: 2,000 tokens at $0.50.")], []),
        "hedged": ([say("It takes about 90 s and ~1.5 min, roughly 300 tokens.")], []),
        "code and paths": ([say("See `ship.py:120`, sha `4cdf0eda`, ```x = 99```.")], []),
        "dates, times, refs": ([say("On 2026-12-13 at 12:33 UTC, owner/repo#320 and #321 merged; v2 and x22.")], []),
        "a year alone": ([say("Since 2026 it holds.")], []),
        "single digits": ([say("All 4 checks and 3 tickets.")], []),
        "the person's own": ([person("why 192 cards?"), say("Because 192 cards were read.")], []),
        "own earlier words do not back": ([say("It was 77 runs."), say("So 77 runs.")], ["77"]),
        "only the last reply": ([say("It was 77 runs."), tool("ok"), say("Done.")], []),
        "helper report": ([tool("Report: 71 cards ran the gate"), say("The gate came up in 71 cards.")], []),
        "hand-back message": ([person("Another Claude session sent a message: 491 rows"), say("It had 491 rows.")], []),
        "sent mid-turn": ([json.dumps({"type": "attachment", "attachment": {"type": "queued_command",
                           "prompt": "Report: 71 cards"}}), say("It was 71 cards.")], []),
        "a range": ([say("Cards 145–192 and lines 49-96 were read.")], []),
        "a summary does not back": ([json.dumps({"type": "user", "isCompactSummary": True, "message": {"role": "user",
                                     "content": "it was 77 runs"}}), say("So 77 runs.")], ["77"]),
    }
    for name, (rows, want) in cases.items():
        got = unbacked(rows)
        bad += [f"{name}: unbacked {got}, wanted {want}"] * (got != want)
    with __import__("tempfile").TemporaryDirectory() as t:
        path = Path(t) / "t.jsonl"
        path.write_text("\n".join([tool("1 check"), say("It ran 55 checks.")]), encoding="utf-8")
        got = str(reply({"transcript_path": str(path)}))
        bad += ["a made-up figure was not sent back"] * ("55" not in got)
        bad += ["sent back twice"] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.NUMBERS", bad)


def main() -> int:
    args = sys.argv[1:]
    if args == ["--selftest"]:
        return selftest()
    if args and not args[0].startswith("-"):
        lines = Path(args[0]).read_text(encoding="utf-8", errors="replace").splitlines()
        last, seen = read(lines)
        for number in claims(last):
            print(f"{'BACKED  ' if backed(number, seen) else 'UNBACKED'} {number}")
        return 0
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
