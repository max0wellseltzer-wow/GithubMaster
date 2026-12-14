"""audiologistGHM, GithubMaster's audiologist (GHM marks a tool that lives in GithubMaster). Tests a workspace's
HEARING: of everything its hooks tell a session at start and with each prompt, what did the session act on?
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/audiologistGHM.py <repo> [<repo> ...] [--last N]   findings, exit 1 if any
    python <GithubMaster>/loadout/audiologistGHM.py <repo> --halflife [--last N]       when each voice stops being heeded
    python <GithubMaster>/loadout/audiologistGHM.py --selftest

A start hook that is never heeded still costs its bytes in every request of every session. The audiologist reads the
newest LAST transcripts of the repo and its worktrees (allergistGHM.collect; top-level sessions only, as helpers
get no start hooks) and keeps each hook record a SessionStart or UserPromptSubmit hook added to the context
(usageGHM.hook_text: what the model was told, not what the person saw). Each record belongs to a VOICE: its first
line's first words, numbers turned to <n>, so the same hook is one voice in every session.

A voice's ASKS are what it tells the session to run: each `backticked` span that reads as a command or a file. An
ask's KEY is the word a later call would carry: a path's file name (`python tools/x.py --y` -> x.py), else the
command's first two words (`git log --stat` -> git log). The session ACTED on a voice when a tool call it made after
the record carries one of the voice's keys (a call that writes a file, Write or Edit, does not count: the
key may only be quoted in what it writes). Acting is a floor, not a verdict: a session that obeyed a voice in what
it wrote, not in a call, is not seen; a key shared with ordinary work (git log) can be met by chance.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  deaf        a voice with asks, told in DEAF_SESSIONS or more sessions, acted on in none. Shows its bytes, carried in
              every request of those sessions, and its keys. needle: shorten it to the one ask that matters, make it
              on demand, or, where it must be obeyed, a hook that refuses instead of one that tells
  faint       a voice with asks acted on in under FAINT_SHARE of the sessions it was told in (and at least
              DEAF_SESSIONS of them). needle: say the ask first, in one line, or drop it

--halflife reads the same records by TURN (a model's tool call, counted from the session's start): each record of a
voice with asks is an event at its turn, ACTED when a call carrying one of the voice's keys follows before that voice's
next record. Events fall in buckets of BUCKET turns. A voice's half-life is the first bucket from which every
bucket's acted share is under FAINT_SHARE, when an earlier bucket was at or above it and at least FADE_MIN events
lie in that tail. Finding (exit 1):
  fading      `<voice>` heeded in X of Y events before turn T, then in none or few of the Z after (C compactions
              had passed by T). needle: say it again after a compaction (a SessionStart:compact hook), or drop it

The last line is a summary: voices, the bytes they put into context, how many carry asks, and the share of
(voice, session) pairs with asks that were acted on. Thresholds are round numbers, the owner's to change.
Cost to a session: 0 bytes. Nothing is added to any context; the run costs the owner one command.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
from acupuncturistGHM import kb  # noqa: E402
from allergistGHM import collect  # noqa: E402

LAST = 30                  # newest transcripts read
DEAF_SESSIONS = 3          # sessions a voice must be told in before it is judged
FAINT_SHARE = 0.25         # acted on in fewer than this share of its sessions is faint
EVENTS = ("SessionStart", "UserPromptSubmit")
KINDS = ("hook_success", "hook_additional_context")
VOICE_WORDS = 4
BUCKET = 25                # turns in one bucket of the half-life
FADE_MIN = 3               # events a voice's faded tail needs before it is called fading
WRITERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")    # text written into a file is not a call obeying a voice
SPAN = re.compile(r"`([^`\n]{3,200})`")
FILE = re.compile(r"^[\w.~/-]*[\w-]\.(?:py|sh|js|ts|md|txt|json|toml|ya?ml)$")
SKIP = {"python", "python3", "py", "bash", "sh", "node", "uv", "run", "sudo", "env"}
COMMAND = re.compile(r"^[a-z][\w.-]{1,30}$")


def voice_of(text: str) -> str:
    """The voice: the first line's first words, with numbers as <n>, so one hook is one voice everywhere."""
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    words = re.sub(r"\d+(?:[.,]\d+)*", "<n>", first).split()[:VOICE_WORDS]
    return " ".join(words)[:60]


def obey_key(span: str) -> str:
    """The word a later call carries when it obeys this ask; '' when the span is no command or file."""
    words = [w.strip("\"'") for w in span.split()]
    while words and (words[0] in SKIP or words[0].startswith("-")):
        words = words[1:]
    if not words:
        return ""
    head = words[0].rstrip(":,;")
    if FILE.match(head):
        return head.rsplit("/", 1)[-1]
    if "/" in head or not COMMAND.match(head) or len(words) < 2:
        return ""
    second = words[1]
    return f"{head} {second}" if re.match(r"^[a-z][\w-]*$", second) else ""


def asks_of(text: str) -> set[str]:
    return {key for key in (obey_key(s) for s in SPAN.findall(text)) if key}


def hearing(paths: list[Path]) -> dict:
    """Voices of the given transcripts: sessions told, bytes, asks, sessions acted. Takes paths so a test never
    touches ~/.claude."""
    voices: dict[str, dict] = {}
    bad_lines = 0
    for path in paths:
        if path.parent.name == "subagents":
            continue
        lines, bad = usageGHM.read_jsonl(path)
        bad_lines += bad
        session = path.stem
        told: dict[str, set[str]] = {}          # voice -> its keys still waiting for a call, in this session
        for item in lines:
            said = item.get("attachment")
            if item.get("type") == "attachment" and isinstance(said, dict):
                if said.get("type") in KINDS and said.get("hookEvent") in EVENTS:
                    text = usageGHM.hook_text(said)
                    if not text.strip():
                        continue
                    name = voice_of(text)
                    rec = voices.setdefault(name, {"sessions": set(), "acted": set(), "bytes": 0, "asks": set()})
                    rec["sessions"].add(session)
                    rec["bytes"] += len(text.encode("utf-8", errors="replace"))
                    keys = asks_of(text)
                    rec["asks"] |= keys
                    if keys and session not in rec["acted"]:
                        told.setdefault(name, set()).update(keys)
                continue
            msg = item.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if item.get("type") != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if not (isinstance(block, dict) and block.get("type") == "tool_use") or block.get("name") in WRITERS:
                    continue
                call = json.dumps(block.get("input"), ensure_ascii=False)
                for name, keys in list(told.items()):
                    if any(key in call for key in keys):
                        voices[name]["acted"].add(session)
                        del told[name]
    return {"voices": voices, "bad": bad_lines}


def findings(result: dict) -> list[str]:
    out = []
    ranked = sorted(result["voices"].items(), key=lambda kv: -kv[1]["bytes"])
    for name, rec in ranked:
        told, acted = len(rec["sessions"]), len(rec["acted"])
        if not rec["asks"] or told < DEAF_SESSIONS:
            continue
        keys = ", ".join(sorted(rec["asks"])[:4])
        if acted == 0:
            out.append(f"{'deaf':<12}  \"{name}\" told in {told} sessions, acted on in none; {kb(rec['bytes'])} carried "
                       f"(asks: {keys})  needle: shorten it to the one ask that matters, make it on demand, or make "
                       "it refuse where it must be obeyed")
        elif acted / told < FAINT_SHARE:
            out.append(f"{'faint':<12}  \"{name}\" acted on in {acted} of {told} sessions; {kb(rec['bytes'])} carried "
                       f"(asks: {keys})  needle: say the ask first, in one line, or drop it")
    return out


def acted_share(result: dict) -> tuple[int, int]:
    """(acted, told) over every (voice, session) pair whose voice carries asks."""
    asking = [v for v in result["voices"].values() if v["asks"]]
    return sum(len(v["acted"]) for v in asking), sum(len(v["sessions"]) for v in asking)


def summary(result: dict) -> str:
    voices = result["voices"].values()
    acted, pairs = acted_share(result)
    pct = f"{100 * acted / pairs:.0f}%" if pairs else "n/a"
    return (f"{'summary':<12}  {len(result['voices'])} voices put {kb(sum(v['bytes'] for v in voices))} into context; "
            f"{sum(1 for v in voices if v['asks'])} carry asks; acted on in {pct} of the sessions told "
            f"({acted} of {pairs})" + (f"; {result['bad']} malformed lines skipped" if result["bad"] else ""))


def fade_events(paths: list[Path]) -> dict[str, list[dict]]:
    """Per voice with asks, its events across all sessions: {turn, compactions so far, acted}. Takes paths, as hearing()."""
    events: dict[str, list[dict]] = {}
    for path in paths:
        if path.parent.name == "subagents":
            continue
        lines, _ = usageGHM.read_jsonl(path)
        turn = compactions = 0
        waiting: dict[str, tuple[dict, set[str]]] = {}
        for item in lines:
            said = item.get("attachment")
            if item.get("type") == "attachment" and isinstance(said, dict):
                if said.get("type") in KINDS and said.get("hookEvent") in EVENTS:
                    text = usageGHM.hook_text(said)
                    keys = asks_of(text) if text.strip() else set()
                    if keys:
                        name = voice_of(text)
                        event = {"turn": turn, "compactions": compactions, "acted": False}
                        events.setdefault(name, []).append(event)
                        waiting[name] = (event, keys)
                continue
            if item.get("subtype") == "compact_boundary" or item.get("isCompactSummary") is True:
                compactions += 1
                continue
            msg = item.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if item.get("type") != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if not (isinstance(block, dict) and block.get("type") == "tool_use"):
                    continue
                turn += 1
                if block.get("name") in WRITERS:
                    continue
                call = json.dumps(block.get("input"), ensure_ascii=False)
                for name, (event, keys) in list(waiting.items()):
                    if any(key in call for key in keys):
                        event["acted"] = True
                        del waiting[name]
    return events


def fading_lines(events: dict[str, list[dict]]) -> list[str]:
    """One `fading` finding per voice that was heeded early and then stopped, with its half-life turn."""
    out = []
    for name, evs in sorted(events.items()):
        buckets: dict[int, list[bool]] = {}
        for e in evs:
            buckets.setdefault(e["turn"] // BUCKET, []).append(e["acted"])
        order = sorted(buckets)
        share = {b: sum(buckets[b]) / len(buckets[b]) for b in order}
        cut = None
        for i, b in enumerate(order):
            if all(share[x] < FAINT_SHARE for x in order[i:]) and any(share[x] >= FAINT_SHARE for x in order[:i]):
                cut = b
                break
        if cut is None:
            continue
        head = [e for e in evs if e["turn"] // BUCKET < cut]
        tail = [e for e in evs if e["turn"] // BUCKET >= cut]
        if len(tail) < FADE_MIN:
            continue
        gone = sum(e["acted"] for e in tail)
        out.append(f"{'fading':<12}  \"{name}\" heeded in {sum(e['acted'] for e in head)} of {len(head)} events before "
                   f"turn {cut * BUCKET}, then in {gone} of {len(tail)} ({tail[0]['compactions']} compactions had passed)  "
                   "needle: say it again after a compaction (a SessionStart:compact hook), or drop it")
    return out


def selftest() -> int:
    """Planted voices: one always obeyed, one never, one rarely, one with no asks, one told too few times."""
    import tempfile
    cases = []

    def hook(text, event="SessionStart", kind="hook_success"):
        return json.dumps({"type": "attachment", "attachment": {"type": kind, "hookEvent": event, "content": text}})

    def call(command, name="Bash"):
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "x", "name": name, "input": {"command": command}}]}})

    cases.append(("a script ask keys on its file name", obey_key("python -B loadout/doctorGHM.py .") == "doctorGHM.py"))
    cases.append(("a command ask keys on two words", obey_key("git log --stat -5") == "git log"))
    cases.append(("prose in backticks is no ask", obey_key("$TMPDIR/RULES.md") == "" and obey_key("A or B?") == ""))
    cases.append(("the voice ignores numbers", voice_of("grew from 13.6 KB") == voice_of("grew from 19.8 KB")))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        paths = []
        for n in range(8):
            rows = [hook(f"obeyGHM: run `python tools/obey.py now` ({n} items)"),
                    hook(f"deafGHM: {n} faults. needle: `git stash list`"),
                    hook(f"rareGHM: try `deck brief` first ({n})"),
                    hook("PLAIN: be kind to the reader, every time"),
                    hook("ignored", event="PreToolUse")]
            if n < 2:
                rows.append(hook("fewGHM: run `fewtool go`"))
            rows.append(call("ls"))
            rows.append(call("git stash list", name="Write"))
            rows.append(call(f"python tools/obey.py now --n {n}"))
            if n == 0:
                rows.append(call("deck brief"))
            rows.append("{broken" if n == 7 else call("echo done"))
            p = root / f"s{n}.jsonl"
            p.write_text("\n".join(rows) + "\n", encoding="utf-8")
            paths.append(p)
        before = root / "early.jsonl"       # a call made before the voice spoke is not acting on it
        before.write_text("\n".join([call("git stash list"), hook("lateGHM: `git stash list`")]) + "\n", encoding="utf-8")
        sub = root / "s0" / "subagents" / "agent-1.jsonl"
        sub.parent.mkdir(parents=True)
        sub.write_text(hook("helperGHM: `git stash list`") + "\n", encoding="utf-8")
        result = hearing(paths + [before, sub])
        found = findings(result)
        joined = "\n".join(found)
        cases.append(("an obeyed voice is no finding", "obeyGHM" not in joined))
        cases.append(("a never-obeyed voice is deaf", any(f.startswith("deaf") and "deafGHM" in f for f in found)))
        cases.append(("a rarely obeyed voice is faint", any(f.startswith("faint") and "rareGHM" in f for f in found)))
        cases.append(("a voice with no asks is not judged", "PLAIN" not in joined))
        cases.append(("a voice told in too few sessions is not judged", "fewGHM" not in joined))
        cases.append(("a tool event's hook is not a voice", not any("ignored" in v for v in result["voices"])))
        cases.append(("a call before the voice is not acting", not result["voices"]["lateGHM: `git stash list`"]["acted"]))
        cases.append(("a helper's transcript is not read", not any("helperGHM" in v for v in result["voices"])))
        cases.append(("a malformed line is counted", result["bad"] == 1))
        cases.append(("the summary counts acted pairs", acted_share(result) == (9, 27) and "(9 of 27)" in summary(result)))
        rows = []
        for n in range(12):
            if n == 5:
                rows.append(json.dumps({"type": "system", "subtype": "compact_boundary"}))
            rows += [hook("fadeGHM: run `python tools/fade.py`", event="UserPromptSubmit"),
                     hook("keepGHM: run `python tools/keep.py`", event="UserPromptSubmit")]
            rows.append(call("python tools/fade.py" if n < 5 else "echo x"))
            rows.append(call("python tools/keep.py"))
            rows += [call(f"echo {i}") for i in range(8)]
        long = root / "long.jsonl"
        long.write_text("\n".join(rows) + "\n", encoding="utf-8")
        gone = fading_lines(fade_events([long]))
        cases.append(("a voice heeded early then not is fading", len(gone) == 1 and "fadeGHM" in gone[0]))
        cases.append(("the half-life turn and compactions are named", "before turn 50" in gone[0] and "1 compactions" in gone[0]))
        cases.append(("a voice always heeded is not fading", "keepGHM" not in "".join(gone)))
        cases.append(("a helper is not read for half-lives", fade_events([sub]) == {}))
        cases.append(("no events is clean", fading_lines({}) == []))
        cases.append(("no transcripts at all is clean", findings(hearing([])) == []))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("AUDIOLOGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    half = "--halflife" in argv
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("audiologistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"audiologistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        if half:
            found = fading_lines(fade_events(paths))
            print("\n".join(found) if found else f"{folder}: no voice stopped being heeded")
            code = 1 if found else code
            continue
        result = hearing(paths)
        found = findings(result)
        print("\n".join(found + [summary(result)]))
        code = 1 if found else code
    sys.exit(code)
