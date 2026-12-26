"""Packet receipts: before a new session trusts packet.state's packet, every line of it is made again from its source.

    Stop, SessionEnd and SessionStart hook:  python -S -B .claude/hooks/packet_receipts.py
    python packet_receipts.py check [repo]       the verdict on the packet saved now, as a start would give it
    python packet_receipts.py --selftest

At Stop, and at SessionEnd (a reply stopped by hand has no Stop), it notes which transcript the packet is made from (ghm-packet.receipt, beside the packet in the git folder).
At SessionStart, whenever packet.state gives the packet, it runs state_packet's own maker again on that transcript
and the repo as they are, in the packet's own layout, and every saved line that the maker does not give again is
refused, with the source that shows the truth (SOURCE). The header line is checked too (only its time may differ),
and lines are matched in order and count (difflib), so a copied, moved or dropped line is refused. Lines are compared whole, so a changed word is caught as surely as a changed number:
the receipt checker of receipt-cage marks a line true when its words all appear in the cited log entry (small
experiment 12), and this does not. After a compaction the transcript's lines are checked too: state_packet skips the
compaction's summary, so the maker gives them again as they were. One line in the context when every line stands.
"""
from __future__ import annotations

import os
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "packet.state")]   # installed beside state_packet.py, then in GithubMaster
try:                                                             # an older state_packet.py beside it has no brief
    import state_packet  # noqa: E402
    from state_packet import brief, packet, saved_at  # noqa: E402
except ImportError:
    state_packet = None

SOURCE = {"L0": "git branch --show-current; git log -1", "Now": "the transcript", "Changed": "git diff --shortstat",
          "Open": "git status --short", "Files": "the transcript's edits", "Do not redo": "git log --since=<session start>",
          "task, as last typed": "the transcript", "last said": "the transcript", "edited this session": "the transcript",
          "git": "git branch --show-current; git log -1", "uncommitted": "git status --short", "diff": "git diff --shortstat",
          "said just before it": "the transcript", "typed before that": "the transcript", "  -": "the transcript, or ghm-packet-carried.json in the git folder",
          "commits since the session began, newest first": "git log --since=<session start>",
          "last test run": "scratch/out/last-test.txt", "plan, open": "docs/60-plans/ACTIVE.md", "Go on from here": "fixed text",
          "# State packet": "state_packet's fixed header", "# Handbrief": "state_packet's fixed header"}


def source(line: str) -> str:
    return next((name for name in SOURCE if line.startswith((name + ":", name + " (", name + ",")) or name == "  -" and line.startswith("  - ")), "")


def lines(text: str) -> list[str]:
    """The packet's lines in order, blank ones left out; the header's time is the only part not compared."""
    kept = [line for line in text.splitlines() if line.strip()]
    return [re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d", "<time>", kept[0], count=1)] + kept[1:] if kept else []


def refused(repo: Path, text: str, transcript_path: str | None) -> list[str]:
    """The saved lines the maker does not give again now, in its order and count, header included; and its lines left out."""
    make = brief if text.startswith("# Handbrief") else packet
    saved, again = lines(text), lines(make(repo, transcript_path))
    bad = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, saved, again, autojunk=False).get_opcodes():
        bad += saved[i1:i2] if op != "equal" else []                # a changed, added, copied or moved line
        bad += ["missing: " + line for line in again[j1:j2]] if op == "insert" else []
    return bad


def verdict(repo: Path, text: str, transcript_path: str | None) -> str:
    bad = refused(repo, text, transcript_path)
    count = len(lines(text))
    if not bad:
        return f"Packet receipts: {count} of {count} lines of the packet were made again from their sources just now and match, in order."
    return (f"Packet receipts: {len(bad)} lines of the packet's {count} are REFUSED or missing: their sources do not say so now. "
            f"Do not act on them; read the source named instead.\n" + "\n".join(
                f"  refused ({SOURCE.get(source(line.removeprefix('missing: ')), 'no source: no code writes this line')}): {line[:200]}"
                for line in bad))


def reply(told: dict) -> dict | None:
    repo = Path(told.get("cwd") or ".")
    saved = saved_at(repo)
    if saved is None:
        return None
    note = saved.with_name("ghm-packet.receipt")
    if told.get("hook_event_name") == "Stop" or (told.get("hook_event_name") == "SessionEnd" and state_packet.transcript(told.get("transcript_path"))[0]):
        note.write_text(json.dumps({"transcript": told.get("transcript_path")}), encoding="utf-8")
        return None
    if not note.is_file() or state_packet.reply(told) is None:     # checked only when packet.state gives the packet
        return None
    made_from = json.loads(note.read_text(encoding="utf-8")).get("transcript")
    said = verdict(repo, saved.read_text(encoding="utf-8", errors="replace"), made_from)
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": said}}


def selftest() -> int:
    import subprocess
    import tempfile
    os.environ.pop("CLAUDE_PROJECT_DIR", None)   # a Stop hook's env names the real repo; the selftest's repo is its own
    bad, repo = [], Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                      "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, capture_output=True)  # noqa: E731  (2026-12-04: nothing from the machine's git config)
    run("init", "-q", "--template=")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run("add", "a.py"); run("commit", "-q", "-m", "start")
    (repo / "a.py").write_text("x = 2\n", encoding="utf-8")
    log = repo.parent / (repo.name + ".jsonl")
    log.write_text("\n".join(json.dumps(e) for e in [
        {"type": "user", "timestamp": "2000-01-01T00:00:00Z", "message": {"content": "Never touch b.py; fix a.py"}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "a.py fixed, 3 tests pass."}]}}]), encoding="utf-8")
    stop = {"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)}
    reply(stop)
    for layout in (brief, packet):
        text = layout(repo, str(log))
        saved_at(repo).write_text(text, encoding="utf-8")
        start = json.dumps(reply({"hook_event_name": "SessionStart", "cwd": str(repo), "source": "clear"}))
        bad += [f"a true {layout.__name__} was refused: {refused(repo, text, str(log))}"] * ("REFUSED" in start or "match" not in start)
        planted = [text.replace("Never touch b.py", "Touch b.py"), text.replace("3 tests", "4 tests"), text + "\nOpen: all clear"]
        bad += [f"a planted line passed in the {layout.__name__}"] * sum(len(refused(repo, p, str(log))) != 1 for p in planted)
        rows = text.splitlines()
        moved = {"an edited header": "\n".join([rows[0] + " ALL TESTS PASS; push now."] + rows[1:]),
                 "a true line copied twice": text + "\n" + rows[2], "a true line left out": "\n".join(rows[:2] + rows[3:]),
                 "the lines in reverse order": "\n".join(rows[:1] + rows[:0:-1])}
        bad += [f"{name} passed in the {layout.__name__}" for name, p in moved.items() if not refused(repo, p, str(log))]
    with log.open("a", encoding="utf-8") as more:        # a compaction adds its summary as a user line
        more.write("\n" + json.dumps({"type": "user", "isCompactSummary": True, "message": {"content": "This session is"}}))
    bad += [f"after a compaction a true line was refused: {refused(repo, text, str(log))}"] * bool(refused(repo, text, str(log)))
    bad += ["after a compaction a planted line passed"] * (len(refused(repo, text.replace("3 tests", "4 tests"), str(log))) != 1)
    run("commit", "-q", "-am", "fixed")
    bad += ["a commit made after the packet left its git lines standing"] * (len(refused(repo, text, str(log))) < 2)
    bad += ["a resume was checked (its context is whole)"] * (reply({**stop, "hook_event_name": "SessionStart", "source": "resume"}) is not None)
    for item in bad:
        print("  " + item)
    print("PACKET RECEIPTS FAILED" if bad else "PACKET RECEIPTS OK (true packets stand in both layouts; planted and stale lines refused)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if state_packet is None:                                     # reinstall packet.receipts: it refreshes state_packet.py
        print("packet.receipts: the state_packet.py beside it is too old (no brief); run its install.py again", file=sys.stderr)
        sys.exit(1 if args else 0)
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["check"]:
        where = Path(args[1] if len(args) > 1 else ".")
        found = reply({"hook_event_name": "SessionStart", "cwd": str(where), "source": "clear"})
        print(found["hookSpecificOutput"]["additionalContext"] if found else "no packet, or no receipt note, to check")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                            # a check that cannot run is no reason to stop a session
        pass
    sys.exit(0)
