"""compact.lossdiff: after a compaction, names the paths, ids and numbers of the talk that the summary dropped.

    PreCompact hook:                      python -S -B .claude/hooks/compact_lossdiff.py --hook    saves the names
    PostCompact hook:                     the same line    compares them with the new summary, which this event carries
    UserPromptSubmit and PostToolUse hook: the same line   says the lost ones, once, at whichever comes first
    python compact_lossdiff.py --selftest

Card 243, bred from `compaction-loss-diff` x `compact.seal` (heterosis: the seal keeps a list but cannot say what the
summary dropped; the diff says what dropped but keeps nothing). PreCompact reads what the owner and Claude wrote since the
compaction before (not tool output, not the transcript's own ids) and keeps, in the git folder, every path (a known
extension), every id like ABC-42 or #123, every commit id (7 to 40 hex characters with a digit and a letter, from
compact.numbers) and every number of 3 or more digits; a number only Claude wrote counts from its second mention on, a
year never. PostCompact keeps those the summary does not contain, and nothing else can speak at that moment: what a
PostCompact hook prints reaches Claude after a typed /compact only, so the line waits for the next prompt or tool call (not a helper's).
The owner's own names come first, then the ones said most often, capped at 400 bytes. Silent when nothing is lost.
Until 2026-12-24 it looked for the summary at SessionStart, before Claude Code has written it, and listed raw ids.
Floor (card): no false loss on a name still in the summary; the summary is searched as text, so `parser.py` is not lost
when the summary says `src/parser.py`, nor `src/parser.py` when it says `parser.py`.
Cost every session: about 400 bytes after a compaction that lost something; one hook run a prompt and a tool call (a
small file is looked for). Seen in Claude Code 2.1.358 with planted facts and scripted summaries; how long the list is
after a real summary is not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, CAP = "lossdiff.json", 400
NAME = re.compile(r"(?<![\w/.-])(?:[\w.-]+/)*[\w.-]+\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm)(?![\w/-])"
                  r"|\b[A-Z]{2,6}-\d+\b|(?<!\w)#\d+\b|(?<![\w.,/-])\d{1,3}(?:,\d{3})+(?![\w-])|(?<![\w.,/-])\d{3,}(?![\w-]|,\d{3})"
                  r"|\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
YEAR = re.compile(r"(19|20)\d\d")
PLACED = "This session is being continued from a previous conversation"      # Claude Code's own words around a summary


def texts(row: dict) -> str:
    """The words of a message row: its text, without tool calls and tool results."""
    said = (row.get("message") or {}).get("content")
    if isinstance(said, str):
        return said
    return "\n".join(str(b.get("text") or "") for b in said or [] if isinstance(b, dict) and b.get("type") == "text") if isinstance(said, list) else ""


def kept_names(rows: list) -> list[str]:
    """The names in what was written since the last compaction, the owner's first, then those said most often."""
    start = max((n for n, row in enumerate(rows) if row.get("subtype") == "compact_boundary"), default=-1)
    owner, times = {}, {}
    for row in rows[start + 1:]:
        if not isinstance(row.get("message"), dict) or row.get("isSidechain"):
            continue
        mine = row.get("type") == "user" and kit.person_row(row) and not row.get("isCompactSummary")
        text = texts(row)
        if row.get("isCompactSummary"):                    # the summary before: its facts, without Claude Code's frame
            text = "\n".join(line for line in text.splitlines() if PLACED not in line and ".jsonl" not in line)
        elif row.get("type") != "assistant" and not mine:
            continue
        for found in NAME.finditer(text):
            name = found[0]
            if YEAR.fullmatch(name):
                continue
            times[name] = times.get(name, 0) + 1
            if mine:
                owner[name] = True
    told = [n for n in times if n in owner or times[n] > 1 or not re.fullmatch(r"[\d,]+", n)]
    return sorted(told, key=lambda n: (n not in owner, -times[n]))


def lost_from(summary: str, names: list) -> list[str]:
    plain = summary.replace(",", "")
    return [n for n in names if n not in summary and n.replace(",", "") not in plain
            and not ("/" in n and re.search(r"(?<![\w.-])" + re.escape(n.rsplit("/", 1)[1]), summary))]


def lost_line(names: list[str]) -> str:
    shown, size = [], 0
    for name in names:
        if size + len(name) + 2 > CAP - 210:                             # the words around the list
            break
        shown.append(name)
        size += len(name) + 2
    more = f" (+{len(names) - len(shown)} more)" if len(shown) < len(names) else ""
    return ("[compact.lossdiff: said in this talk before the compaction, not in its summary: " + ", ".join(shown) + more +
            ". If one matters now, look it up in the transcript or ask; do not guess it.]")


def keep(top: Path, state: dict) -> None:
    """The state file, gone when there is nothing to keep: a session with no file has nothing to say."""
    if state:
        kit.save(top, STATE, state)
    else:
        (kit.home(top) / STATE).unlink(missing_ok=True)


def reply(ev: dict) -> dict | None:
    top, event, sid = kit.root(ev), str(ev.get("hook_event_name") or ""), ev.get("session_id")
    if event == "PreCompact":
        names = kept_names(kit.transcript(ev))
        keep(top, {"sid": sid, "names": names} if names else {})
        return None
    saved = kit.load(top, STATE, {}) or {}
    if not saved or saved.get("sid") != sid:
        return None
    if event == "PostCompact":
        summary = str(ev.get("compact_summary") or "")
        lost = lost_from(summary, saved.get("names") or []) if summary else []
        keep(top, {"sid": sid, "lost": lost} if lost else {})
        return None
    if event not in ("UserPromptSubmit", "PostToolUse") or ev.get("agent_id") or not saved.get("lost"):      # a helper is not the one to tell
        return None
    keep(top, {})
    return kit.context(event, lost_line(saved["lost"]))


def selftest() -> int:
    top, bad = kit.sandbox(), []
    talk = top / "t.jsonl"
    ev = lambda name, **more: {"hook_event_name": name, "cwd": str(top), "transcript_path": str(talk), "session_id": "s", **more}  # noqa: E731
    owner = lambda text: json.dumps({"type": "user", "uuid": "0915e638-108a", "message": {"role": "user", "content": text}})  # noqa: E731
    claude = lambda text: json.dumps({"type": "assistant", "requestId": "08f19dfd18875bba", "message": {"id": "m", "usage": {"input_tokens": 120000}, "content": [  # noqa: E731
        {"type": "text", "text": text}, {"type": "tool_use", "id": "toolu_99887766aa", "name": "Bash", "input": {"command": "sleep 555"}}]}})
    output = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "777 lines, commit deadbee1"}]}})

    def after(rows: list, summary: str, event: str = "UserPromptSubmit") -> str:
        """What is said at the next event after a compaction of these rows into this summary."""
        talk.write_text("\n".join(rows) + "\n", encoding="utf-8")
        quiet = [reply(ev("PreCompact")), reply(ev("SessionStart", source="compact")), reply(ev("PostCompact", compact_summary=summary))]
        bad.extend(["it spoke before Claude can hear it"] * any(quiet))
        got = (reply(ev(event)) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        bad.extend(["it said it twice"] * (reply(ev("PostToolUse")) is not None))
        return got

    work = [owner("fix ticket QX-117: at most 4096 bytes, invoice 4711, since 2026"), claude("Fixed src/app.py, 253 tests pass, commit abc1234f."), output]
    said = after(work, "Worked on the limit of 4,096 in app.py.")
    bad += [f"a dropped name was not said: {said}"] * any(n not in said for n in ("QX-117", "4711", "abc1234f"))
    bad += [f"a name the summary kept was said as lost: {said}"] * any(n in said for n in ("src/app.py", "4096"))
    bad += [f"an id, a count, a year or tool output was taken for a fact: {said}"] * any(
        n in said for n in ("0915e638", "08f19dfd", "120000", "555", "777", "deadbee1", "253", "2026"))
    bad += ["the owner's names do not come first"] * (not 0 < said.find("QX-117") < said.find("abc1234f"))
    bad += ["silent at a tool call after an automatic compaction"] * ("QX-117" not in after(work, "nothing", "PostToolUse"))
    bad += ["nothing lost, yet the hook spoke"] * bool(after(work, "src/app.py, QX-117, 4096, 4711, abc1234f."))
    before = json.dumps({"type": "system", "subtype": "compact_boundary"})
    summary = json.dumps({"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": PLACED + " 999.\nTicket ZZ-9 is open.\nread /x/0123abc4.jsonl"}})
    said = after([*work, before, summary, owner("now the other one")], "The other one.")
    bad += [f"a second compaction lost the first summary's fact, or named what is older: {said}"] * ("ZZ-9" not in said or "QX-117" in said or "999" in said)
    said = after([owner("fix parser.py, sha 0123456789abcdef0123456789abcdef01234567, word defaced")], "Fixed src/parser.py.")
    bad += [f"hash, plain word or path read wrongly: {said}"] * ("0123456789abcdef" not in said or "defaced" in said or "parser.py" in said)
    bad += ["the line is longer than its cap"] * (len(after([owner(" ".join(f"AB-{n}" for n in range(500)))], "x")) > CAP)
    bad += ["a state file was left behind"] * (kit.home(top) / STATE).exists()
    talk.write_text("\n".join(work) + "\n", encoding="utf-8")
    reply(ev("PreCompact")), reply(ev("PostCompact", compact_summary="x"))
    bad += ["a helper was told in place of the session"] * (reply(ev("PostToolUse", agent_id="a1")) is not None)
    bad += ["another session was told"] * (reply(ev("UserPromptSubmit", session_id="other")) is not None)
    return kit.report("COMPACT LOSSDIFF", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
