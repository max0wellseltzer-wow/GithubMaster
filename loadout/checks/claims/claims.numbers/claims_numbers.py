"""Stop hook: a figure the last reply reports as a result, and nothing the session was shown yields, is sent back once.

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
Only a result is judged: a tool ran since the person's last message, and the sentence says that something took, ran,
passed, saved, dropped, was ... (RESULT) and does not propose, bound or explain (PROPOSED: "would keep 500 items").
Known numbers are left alone (HTTP 301, port 443, line 90).
Backed: the same number (commas, $, % and the unit aside) in any user-side row of the session (a tool result, what the
person typed, a helper's hand-back, a hook's or the system's notice) or in what Claude itself ran or wrote through a
tool; or one worked out from shown numbers: rounded, in another unit, a sum, a difference, a share or a ratio of two,
the total of a column, a count of lines. The session's own words never back it, and neither does a compaction summary
(it holds them). In a session that showed many numbers a made-up two-digit one can match by chance: it then passes.
Ranges (145-192, 97–144) are references, not measurements.
Silent when the event says stop_hook_active (never twice in a row) or the transcript cannot be read. No model.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

UNIT = (r"(?i:x|[numµ]?s|secs?|mins?|hrs?|h|d|[kmgt]i?b|[kmb]n?|bps|bp|pp|px|pt|[kmg]?hz|fps|rps|qps|[km]?w|kwh"
        r"|[kcm]?m|[km]?g)")
NUMBER = re.compile(r"(?<![\w.#/:–—-])(\$?)(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(%?)(" + UNIT + r"?)(?![\w/]|\.\d|:\d|[-–—]\d)")
# what one of the unit is in smaller ones: 1.4 min is 84 (seconds) or 84,000 (milliseconds)
SCALE = {"k": (1e3,), "m": (1e6, 60), "mn": (1e6,), "b": (1e9,), "bn": (1e9,), "s": (1e3,), "kb": (1e3, 2**10),
         "mb": (1e6, 2**20, 1e3, 2**10), "gb": (1e9, 2**30, 1e6, 2**20, 1e3, 2**10), "tb": (1e12, 2**40, 1e3, 2**10),
         "kib": (2**10,), "mib": (2**20, 2**10), "gib": (2**30, 2**20, 2**10), "h": (3600, 60, 3.6e6), "ms": (1e3, 1e-3)}
SCALE.update({w: SCALE["s"] for w in ("sec", "secs", "second", "seconds")})
SCALE.update(thousand=(1e3,), million=(1e6,), billion=(1e9,))
SCALE.update({w: (60, 6e4) for w in ("min", "mins", "minute", "minutes")})
SCALE.update({w: SCALE["h"] for w in ("hr", "hrs", "hour", "hours")})
POOL = 200                                  # numbers shown last that two-number sums and ratios are tried on
# a sentence that reports a result, and one that proposes, bounds or explains
RESULT = re.compile(r"\b(?:took|ran|runs? in|passed|passes|failed|fails|measured|counted|found|saved?|saves|dropped|drops|fell|rose"
                    r"|grew|shrank|went|reduced|reduces|improved|improves|cuts?|added|removed|deleted|wrote|returned|printed|used|cost"
                    r"|costs|averaged|averages|covered|covers|coverage|came|was|were|had|(?:is|are) now|now (?:takes|runs|at)|faster|slower|fewer|smaller|bigger|larger"
                    r"|(?:down|up) (?:from|to|by))\b", re.I)
PROPOSED = re.compile(r"\b(?:should|would|could|can|may|might|will|if|unless|suppose|assum\w+|e\.g|for example|for instance|propos\w+"
                      r"|suggest\w*|recommend\w*|let's|let me|default\w*|limit\w*|max\w*|min(?:imum|imal)|at (?:most|least)|usually|typical\w*"
                      r"|often|generally|by design|target\w*|goal|plan\w*|expect\w*|design\w*)\b", re.I)
KNOWN = re.compile(r"\b(?:HTTPS?|port|status|code|error|exit|RFC|ISO|UTF|SHA|line|lines|page|step|section|chapter|version|python|node|PR|issue"
                   r"|localhost|Q|x|level|row|column|item|no\.)[\s:(=-]*$", re.I)
HEDGE = re.compile(r"(?:\babout|~|\broughly|\baround|\bnearly|\bestimated?|\bmaybe|\bguess|\bapprox\w*|\bup to)\s*\$?$", re.I)
HASH = re.compile(r"\b(?=[0-9a-f-]*\d)(?=[0-9a-f-]*[a-f])[0-9a-f]{7,}(?:-[0-9a-f]{4,})*\b")      # a commit, a uuid: no figure in it
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
DATES = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?\S*)?|\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\w+/\w+#\d+")
# rows Claude Code writes about itself: no measurement of this work in them (a system prompt alone holds some 300 numbers)
OWN = {"prompt_snapshot", "skill_listing", "agent_listing_delta", "deferred_tools_delta", "environment", "model", "date", "remote_session_change"}
KEEP = 8                                    # at most this many named in a send-back


def key(raw: str) -> str:
    """A number as compared: commas, $ and % gone; 1.50 and 1.5 the same."""
    text = re.sub(r"[A-Za-zµ]+$", "", raw.replace(",", "")).strip("$%")
    return text.rstrip("0").rstrip(".") if "." in text else text.lstrip("0") or "0"


def fits(value: float, short: str) -> bool:
    """`short` is `value` rounded to the places it shows, or a round number (2,000) within 2% of it."""
    want, places = float(short), len(short.partition(".")[2])
    slack = 0.02 * want if not places and want >= 100 and short.endswith("0") else 0.5 * 10 ** -places
    return abs(value - want) <= slack + 1e-9


def backed(raw: str, unit: str, seen: "Shown", near: tuple = ()) -> bool:
    """Shown as it stands, or worked out from shown numbers: rounded, in another unit, a sum, a difference, a total, a
    count of lines, a share or a ratio of two. `near`: the reply's own backed numbers, always among the two."""
    short = key(raw)
    if short in seen.keys:
        return True
    short = re.sub(r"[A-Za-zµ$%,]", "", raw)             # the places as written: 3.0 is not 3
    scales = (1.0, *SCALE.get(unit.lower(), ()))
    if any(fits(v / by, short) for v in (*seen.numbers[-5 * POOL:], *seen.totals[-POOL:]) for by in scales):
        return True
    pool = list(dict.fromkeys([*near, *seen.totals[-POOL // 5:], *seen.numbers[-POOL:]]))
    if raw.endswith("%") or unit.lower() in ("x", "times"):
        times = 100 if raw.endswith("%") else 1
        return any(fits(share * times, short) for a in pool for b in pool if b and a != b
                   for share in (a / b, abs(a - b) / b, a / (a + b) if a + b else 0))
    return any(fits(v / by, short) for i, a in enumerate(pool) for b in pool[i:] for v in (a + b, abs(a - b)) for by in scales)


def looks_measured(dollar: str, digits: str, percent: str, unit: str = "") -> bool:
    if dollar or percent or "," in digits or "." in digits:
        return True
    return len(digits) >= 2 and not (not unit and len(digits) == 4 and digits.startswith(("19", "20")))   # a year is a date


def claims(text: str) -> list[tuple]:
    """(number, unit) of the measured-looking numbers that a sentence of a reply reports as a result, in order, once
    each, as written."""
    text = DATES.sub(" ", CODE.sub(" ", text))
    found = []
    for said in re.split(r"(?<=[.!?])\s+|\n+", text):
        if not RESULT.search(said) or PROPOSED.search(said) or said.rstrip().endswith("?"):
            continue
        for hit in NUMBER.finditer(said):
            before = said[max(0, hit.start() - 14):hit.start()]
            if HEDGE.search(before) or KNOWN.search(before):
                continue
            if looks_measured(*hit.groups()):
                after = re.match(r"\s?(" + UNIT + r"|times|seconds?|minutes?|hours?|thousand|million|billion)\b", said[hit.end():])
                found.append((hit.group(0), hit.group(4) or (after.group(1) if after else "")))
    return list(dict.fromkeys(found))


def texts(part) -> list[str]:
    if isinstance(part, str):
        return [part]
    if isinstance(part, list):
        return [t for p in part for t in texts(p)]
    if isinstance(part, dict):
        return texts(part.get("text") or part.get("content") or "")
    return []


class Shown:
    """What a session was shown: every number as a key, the numbers to work with in order, and per output its count of
    lines (all, by first and by last word) and the totals of its columns."""

    def __init__(self):
        self.keys, self.raws, self.numbers, self.totals, self.runs = set(), set(), [], [], 0

    def add(self, text: str, work: bool = True) -> None:
        """`work` False: known, not a base for sums and shares (rule files, git status, hook notices)."""
        text = HASH.sub(" ", text.replace("\\n", "\n"))
        raws = {m.group(2) for m in NUMBER.finditer(text)}
        raws.update(re.findall(r"\d[\d,]*(?:\.\d+)?", text))    # numbers inside words count as shown
        raws -= self.raws           # a long session prints the same figures over and over: each is read once
        self.raws |= raws
        self.keys.update(map(key, raws))
        if not work:
            return
        plain = DATES.sub(" ", text)
        self.numbers += [float(m.replace(",", "")) for m in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", plain)][-POOL:]
        self.numbers += [int(m) * 60 + float(s) for m, s in re.findall(r"\b(\d+)m ?(\d+(?:\.\d+)?)s", plain)]
        rows = [ln.split() for ln in plain.splitlines() if ln.strip()]
        if len(rows) > 1:
            counts = [len(rows), len(rows) - 1, *Counter(r[0] for r in rows).values(), *Counter(r[-1] for r in rows).values()]
            columns = [sum(float(r[at]) for r in rows if re.fullmatch(r"\d+(?:\.\d+)?", r[at])) for at in (0, -1)]
            self.totals += [float(n) for n in dict.fromkeys(counts + columns) if n > 1]


def read(lines: list) -> tuple[str, Shown, bool]:
    """(the last assistant text, what any tool result or the person ever showed, whether a tool ran in the last turn)."""
    last, seen, ran = "", Shown(), False
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        if rec.get("type") not in (None, "user", "assistant", "attachment"):       # its copies of requests, its notes
            continue
        role = msg.get("role") or rec.get("type")
        content = msg.get("content")
        if rec.get("type") == "attachment":          # what arrived mid-turn (queued_command): helpers, the person
            kind = str((rec.get("attachment") or {}).get("type"))
            if kind in OWN:
                continue
            role, content = "user", json.dumps(rec.get("attachment") or {})
        parts = [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []
        if role == "assistant":
            said = [p.get("text") for p in parts if p.get("type") == "text"] or ([content] if isinstance(content, str) else [])
            said = [str(s) for s in said if s and str(s).strip()]
            if said:
                last = said[-1]
            for part in parts:                       # what it set, wrote or ran: a figure it chose, not one it measured
                if part.get("type") == "tool_use":
                    seen.keys.update(key(m) for m in re.findall(r"\d[\d,]*(?:\.\d+)?", json.dumps(part.get("input") or {})))
                    seen.totals += [float(v.count("\n") + (not v.endswith("\n"))) for v in (part.get("input") or {}).values()
                                    if isinstance(v, str) and "\n" in v]
            continue
        if role != "user" or rec.get("isCompactSummary"):      # a summary holds the session's own old words
            continue
        if any(p.get("type") == "tool_result" for p in parts):
            ran, seen.runs = True, seen.runs + 1
        elif rec.get("type") != "attachment" and not rec.get("isMeta"):
            ran = False                              # the person's next message: a new turn
        for text in texts(content):     # tool results, the person, helpers' hand-backs, hook and system notices
            seen.add(text, rec.get("type") != "attachment" or kind == "queued_command")
    seen.totals.append(float(seen.runs))
    return last, seen, ran


def last_said(lines: list) -> str:
    """The last assistant text, as `read` finds it, looked for from the end."""
    for line in reversed(lines):
        if '"assistant"' not in line:
            continue
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        if rec.get("type") not in (None, "user", "assistant") or (msg.get("role") or rec.get("type")) != "assistant":
            continue
        content = msg.get("content")
        parts = [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []
        said = [p.get("text") for p in parts if p.get("type") == "text"] or ([content] if isinstance(content, str) else [])
        said = [str(s) for s in said if s and str(s).strip()]
        if said:
            return said[-1]
    return ""


def judged(lines: list) -> list[tuple[str, bool]]:
    """Each figure the last reply reports as a result, and whether something backs it."""
    if not claims(last_said(lines)):    # most replies report no figure: the session's outputs need no reading then
        return []
    last, seen, ran = read(lines)
    found = claims(last) if ran else []
    near = tuple(float(key(m)) for m in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", DATES.sub(" ", last)) if key(m) in seen.keys)
    return [(raw, backed(raw, unit, seen, near)) for raw, unit in found]


def unbacked(lines: list) -> list[str]:
    return [raw for raw, held in judged(lines) if not held]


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
    return kit.block(f"[claims.numbers] These figures in your reply follow from no tool output and nothing the person "
                     f"typed: {', '.join(bare[:KEEP])}{' ...' * (len(bare) > KEEP)}. Run what measures each, correct "
                     "it, or say it is an estimate (\"about N\").")


def selftest() -> int:
    bad = []
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa
    tool = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": [  # noqa: E731
        {"type": "tool_result", "tool_use_id": "x", "content": [{"type": "text", "text": t}]}]}})
    person = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
    ran = tool("ok")                # a turn in which something ran: without one no figure is a result
    cases = {
        "a sum of two shown": ([tool("unit: 41 passed, 0 failed"), tool("e2e: 17 passed"), say("All 58 tests passed.")], []),
        "a sum the reply adds up itself": ([tool("lib 120 lines"), tool("cli 45 lines"), say("It dropped 120 + 45 = 165 lines.")], []),
        "a difference and its share": ([tool("before 2400 bytes"), tool("after 1800 bytes"),
                                        say("The file went from 2,400 to 1,800 bytes: 600 bytes fewer, 25% saved.")], []),
        "how many times faster": ([tool("old 12.6 s\nnew 4.2 s"), say("It ran 3.0x faster, 8.4 s less.")], []),
        "a share of a total": ([tool("Ran 80 tests: 72 passed, 8 failed"), say("90% passed.")], []),
        "rounded seconds, bytes as MB": ([tool("real 0m83.412s, 45088768 bytes"), say("The build took 83 s (1.4 min) and wrote 45 MB; it was 43 MiB.")], []),
        "lines it wrote itself": ([json.dumps({"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Write",
                                    "input": {"content": "x = 1\n" * 26}}]}}), ran, say("I added 26 lines.")], []),
        "a value it set itself": ([json.dumps({"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Edit",
                                    "input": {"new_string": "MAX = 500"}}]}}), ran, say("The batch size is now 500.")], []),
        "a rounded thousand": ([tool("1987 rows"), say("It found 2,000 rows.")], []),
        "lines counted from a list": ([tool("\n".join(f"src/m{chr(97 + i)}.py" for i in range(14))), say("I found 14 modules.")], []),
        "the total of a column": ([tool("a.py 31\nb.py 22\nc.py 14"), say("The three files were 67 lines.")], []),
        "a proposed design": ([ran, say("I would keep 500 items and retry after 30 seconds. The queue should drain in 45 s.")], []),
        "what the code now does": ([ran, say("The queue holds 500 items and gives up after 30 seconds.")], []),
        "common knowledge": ([ran, say("It returned HTTP 301, and the server was on port 443.")], []),
        "a turn in which nothing ran": ([tool("36 checks"), person("why?"), say("It took 77 s and saved 41%.")], []),
        "made up among real ones": ([tool("Ran 36 tests in 4.1 s"), say("All 36 tests passed. The new index cut the time by 41%, to 1,250 ms.")],
                                    ["41%", "1,250"]),
        "backed by a tool": ([tool("36 checks, 0 faults"), say("Checkup: 36 checks, 0 faults.")], []),
        "made up": ([tool("36 checks, 0 faults"), say("It saved 41% and 2,113 lines.")], ["41%", "2,113"]),
        "a unit glued on hides nothing": ([tool("36 checks"), say("It took 4213ms, 42MB, $1.5B and 60k tokens.")],
                                          ["4213ms", "42MB", "$1.5B", "60k"]),
        "units, shown or rounded": ([tool("1213 ms, 45088768 bytes, 59870 tokens, 87"),
                                     say("It took 1.2s, 43MB and 60k tokens, 87s a run; test26a and 26abc stay names.")], []),
        "commas and $": ([tool("cost 2000 tokens, $0.5"), say("About it: 2,000 tokens at $0.50.")], []),
        "hedged": ([ran, say("It takes about 90 s and ~1.5 min, roughly 300 tokens.")], []),
        "code and paths": ([ran, say("It found `ship.py:120`, sha `4cdf0eda`, ```x = 99```.")], []),
        "dates, times, refs": ([ran, say("On 2026-12-13 at 12:33 UTC, owner/repo#320 and #321 merged; v2 and x22.")], []),
        "a year alone": ([ran, say("Since 2026 it was so.")], []),
        "single digits": ([ran, say("All 4 checks passed and 3 tickets.")], []),
        "the person's own": ([person("why 192 cards?"), say("Because 192 cards were read.")], []),
        "own earlier words do not back": ([ran, say("It was 77 runs."), say("So it was 77 runs.")], ["77"]),
        "only the last reply": ([say("It was 77 runs."), tool("ok"), say("Done.")], []),
        "helper report": ([tool("Report: 71 cards ran the gate"), say("The gate came up in 71 cards.")], []),
        "hand-back message": ([person("Another Claude session sent a message: 491 rows"), say("It had 491 rows.")], []),
        "sent mid-turn": ([json.dumps({"type": "attachment", "attachment": {"type": "queued_command",
                           "prompt": "Report: 71 cards"}}), say("It was 71 cards.")], []),
        "Claude Code's own prompt and skill list back nothing": ([json.dumps({"type": "attachment", "attachment": {"type": kind,
            "content": "cut 41% of 1250 at 2014"}}) for kind in sorted(OWN)] + [ran, say("It cut the time by 41%, to 1,250 ms.")], ["41%", "1,250"]),
        "a commit's name is no figure": ([tool("4f41b7c Fix the index\n1d6a7f41-90ab-4c1e-8f41-02a4c641b9d0"), say("It cut the time by 41%.")], ["41%"]),
        "Claude Code's copy of a request is no turn": ([tool("36 checks"), json.dumps({"type": "api-request-blob", "message": {"role": "user",
            "content": "41 rules"}}), say("It cut the time by 41%.")], ["41%"]),
        "a rule file is known, not worked with": ([json.dumps({"type": "attachment", "attachment": {"type": "instructions",
            "content": "keep 90 days; 82 of 200"}}), ran, say("The oldest was 90 days old, 41% of it was dead, 59% was not.")], ["41%", "59%"]),
        "a range": ([ran, say("Cards 145–192 and lines 49-96 were read.")], []),
        "a summary does not back": ([json.dumps({"type": "user", "isCompactSummary": True, "message": {"role": "user",
                                     "content": "it was 77 runs"}}), ran, say("So it was 77 runs.")], ["77"]),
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
        # what the session wrote: its line count is a figure it can read off, with or without a newline at the end
        for written in ("x\n" * 37, "x\n" * 36 + "x"):
            wrote = json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "name": "Write", "input": {"content": written}}]}})
            # two runs: the run count is a figure too, and with one, a count off by one could be had by taking it away
            path.write_text("\n".join([tool("ok"), tool("ok"), wrote, say("I wrote 37 lines.")]), encoding="utf-8")
            got = reply({"transcript_path": str(path)})
            bad += [f"the line count of what it wrote was called made up: {got}"] * (got is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.NUMBERS", bad)


def main() -> int:
    args = sys.argv[1:]
    if args == ["--selftest"]:
        return selftest()
    if args and not args[0].startswith("-"):
        lines = Path(args[0]).read_text(encoding="utf-8", errors="replace").splitlines()
        for number, held in judged(lines):
            print(f"{'BACKED  ' if held else 'UNBACKED'} {number}")
        return 0
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
