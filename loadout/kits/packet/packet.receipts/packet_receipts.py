"""Packet receipts: before a new session trusts packet.state's packet, every line of it is made again from its source.

    Stop and SessionStart hook:  python -S -B .claude/hooks/packet_receipts.py
    python packet_receipts.py check [repo]       the verdict on the packet saved now, as a start would give it
    python packet_receipts.py --selftest

At Stop it notes which transcript the packet is made from (ghm-packet.receipt, beside the packet in the git folder).
At SessionStart, whenever packet.state gives the packet, it runs state_packet's own maker again on that transcript
and the repo as they are, in the packet's own layout, and every saved line that the maker does not give again is
refused, with the source that shows the truth (SOURCE). Lines are compared whole, so a changed word is caught as surely as a changed number:
the receipt checker of receipt-cage marks a line true when its words all appear in the cited log entry (small
experiment 12), and this does not. After a compaction the transcript holds the summary, so the lines read from the
transcript are not checked then, and the verdict says so. One line in the context when every line stands.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "packet.state")]   # installed beside state_packet.py, then in GithubMaster
import state_packet  # noqa: E402
from state_packet import brief, packet, saved_at  # noqa: E402

SOURCE = {"L0": "git branch --show-current; git log -1", "Now": "the transcript", "Changed": "git diff --shortstat",
          "Open": "git status --short", "Files": "the transcript's edits", "Do not redo": "git log --since=<session start>",
          "task, as last typed": "the transcript", "last said": "the transcript", "edited this session": "the transcript",
          "git": "git branch --show-current; git log -1", "uncommitted": "git status --short", "diff": "git diff --shortstat",
          "last test run": "scratch/out/last-test.txt", "plan, open": "docs/60-plans/ACTIVE.md", "Go on from here": "fixed text"}
TOLD = ("Now", "Files", "task, as last typed", "last said", "edited this session")


def source(line: str) -> str:
    return next((name for name in SOURCE if line.startswith(name + ":") or line.startswith(name + " (")), "")


def refused(repo: Path, text: str, transcript_path: str | None, compacted: bool = False) -> list[str]:
    """The saved lines the maker does not give again now; the header (its time) is not a claim."""
    make = brief if text.startswith("# Handbrief") else packet
    again = set(make(repo, transcript_path).splitlines()[1:])
    lines = [line for line in text.splitlines()[1:] if line.strip()]
    return [line for line in lines if line not in again and not (compacted and source(line) in TOLD)]


def verdict(repo: Path, text: str, transcript_path: str | None, compacted: bool = False) -> str:
    bad = refused(repo, text, transcript_path, compacted)
    count = len([line for line in text.splitlines()[1:] if line.strip()])
    skipped = " The lines read from the transcript were not checked: it now holds the summary." if compacted else ""
    if not bad:
        return f"Packet receipts: {count - len(bad)} of {count} lines of the packet were made again from their sources just now and match.{skipped}"
    return (f"Packet receipts: {len(bad)} of {count} lines of the packet are REFUSED: their sources do not say so now. "
            f"Do not act on them; read the source named instead.{skipped}\n" + "\n".join(
                f"  refused ({SOURCE.get(source(line), 'no source: no code writes this line')}): {line[:200]}" for line in bad))


def reply(told: dict) -> dict | None:
    repo = Path(told.get("cwd") or ".")
    saved = saved_at(repo)
    if saved is None:
        return None
    note = saved.with_name("ghm-packet.receipt")
    if told.get("hook_event_name") == "Stop":
        note.write_text(json.dumps({"transcript": told.get("transcript_path")}), encoding="utf-8")
        return None
    if not note.is_file() or state_packet.reply(told) is None:     # checked only when packet.state gives the packet
        return None
    made_from = json.loads(note.read_text(encoding="utf-8")).get("transcript")
    said = verdict(repo, saved.read_text(encoding="utf-8", errors="replace"), made_from, told.get("source") == "compact")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": said}}


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True)  # noqa: E731
    run("init", "-q"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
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
    bad += ["after a compaction the transcript's lines were checked"] * bool(
        refused(repo, text.replace("3 tests", "4 tests"), str(log), compacted=True))
    run("commit", "-q", "-am", "fixed")
    bad += ["a commit made after the packet left its git lines standing"] * (len(refused(repo, text, str(log))) < 2)
    bad += ["a resume was checked (its context is whole)"] * (reply({**stop, "hook_event_name": "SessionStart", "source": "resume"}) is not None)
    for item in bad:
        print("  " + item)
    print("PACKET RECEIPTS FAILED" if bad else "PACKET RECEIPTS OK (true packets stand in both layouts; planted and stale lines refused)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["check"]:
        where = Path(args[1] if len(args) > 1 else ".")
        found = reply({"hook_event_name": "SessionStart", "cwd": str(where), "source": "clear"})
        print(found["hookSpecificOutput"]["additionalContext"] if found else "no packet, or no receipt note, to check")
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                            # a check that cannot run is no reason to stop a session
        pass
    sys.exit(0)
