"""lift.second: at Stop, write a diff-and-ask packet by code and send the session once to a cheap second reader.

    Stop hook:  python -S -B .claude/hooks/lift_second.py --hook
    By hand:    python .claude/hooks/lift_second.py --packet ["what was asked"]      the same packet, now
    python lift_second.py --selftest

Builds the core only: this hook calls no model. The work is all that changed since the session began: commits, edits
and new files (by hand: since the branch left its upstream or origin's main branch). When that is at least
GHM_SECOND_LINES changed lines (10 unset), it writes the packet (the session's first prompt as the ask, and the diff,
12,000 characters at most) to second-read.md in the git folder, and blocks once per session: start one haiku subagent that
reads ONLY that file and answers in at most five lines; fix what it confirms; note its token cost (card 042). The
haiku call itself is the session's, not this script's. Silent: no diff, a small diff, already asked, inside a block.
"""

from __future__ import annotations

import json
import os
import subprocess
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 12000


def first_ask(path: str) -> str:
    """The first plain user message of the transcript, 600 characters at most."""
    try:
        for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            note = json.loads(raw)
            said = (note.get("message") or {}).get("content") if note.get("type") == "user" else None
            if isinstance(said, str) and said.strip():
                return said.strip()[:600]
    except (OSError, ValueError, AttributeError):
        pass
    return "(the ask was not found in the transcript)"


def work(top: Path, stamp: str) -> str:
    """The diff since `stamp` (when the session began), or since the branch left its upstream: commits, edits, new files."""
    base = kit.git(top, "rev-parse", "-q", "--verify", f"HEAD@{{{stamp.split('.')[0].rstrip('Z')}+0000}}").strip() if stamp else next(
        filter(None, (kit.git(top, "merge-base", "HEAD", ref).strip() for ref in ("@{upstream}", "origin/HEAD", "origin/main"))), "")
    parts, began = [kit.git(top, "diff", base or "HEAD")], datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp() if stamp else 0
    for name in filter(None, kit.git(top, "ls-files", "-z", "-o", "--exclude-standard").split("\0")):
        if (top / name).is_file() and (top / name).stat().st_mtime >= began:
            parts.append(kit.git(top, "diff", "--no-index", "--", os.devnull, name))
    return "".join(parts)


def cut_note(diff: str) -> str:
    """What the packet's CAP leaves out, by file; empty when the whole diff fits."""
    if len(diff) <= CAP:
        return ""
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"^diff --git .*? b/(.*)$", diff, re.M)]
    left = [name for (_, name), (end, _) in zip(starts, starts[1:] + [(len(diff), "")]) if end > CAP]
    more = f" and {len(left) - 12} more" * (len(left) > 12)
    return (f"CUT: the packet holds {CAP} of the diff's {len(diff)} characters; not whole in it: "
            f"{', '.join(left[:12])}{more}. Read those with git diff.")


def packed(top: Path, diff: str, moved: int, ask: str) -> str:
    """Writes the packet; the words that hand it to a second reader."""
    packet = kit.home(top) / "second-read.md"
    cut = cut_note(diff)
    packet.write_text(f"# The ask\n{ask}\n\n# The diff\n{cut}\n{diff[:CAP]}\n", encoding="utf-8")
    return (f"lift.second: {moved} changed lines. Before stopping, start ONE haiku subagent that reads only "
            f"{packet} (the ask and the diff) and returns at most five lines of faults. Fix those you confirm, "
            "note its token cost, then stop." + (" " + cut if cut else ""))


def moved_lines(diff: str) -> int:
    return sum(1 for x in diff.splitlines() if x[:1] in "+-" and x[:3] not in ("+++", "---"))


def reply(ev: dict, env: dict | None = None) -> dict | None:
    env, top = os.environ if env is None else env, kit.root(ev)
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    told = str(ev.get("transcript_path") or "")
    diff = work(top, next((str(r["timestamp"]) for r in kit.transcript(ev) if r.get("timestamp")), ""))
    try:
        floor = int(env.get("GHM_SECOND_LINES") or 10)
    except ValueError:
        floor = 10
    moved = moved_lines(diff)
    done = kit.load(top, "second-read-said.json")
    if not diff or moved < floor or done.get(str(ev.get("session_id", ""))):
        return None
    kit.save(top, "second-read-said.json", {**done, str(ev.get("session_id", "")): True})
    return kit.block(packed(top, diff, moved, first_ask(told)))


def selftest() -> int:
    # no project of the session's: with one named, the calls by hand below answer about that project
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    top = kit.sandbox()
    ev = {"hook_event_name": "Stop", "cwd": str(top), "session_id": "s"}
    bad = ["spoke with no diff"] * (reply(ev, {}) is not None)
    (top / "a.py").write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "a.py")
    bad += ["spoke on a one-line diff"] * (reply(ev, {}) is not None)
    (top / "a.py").write_text("".join(f"v{i} = {i}\n" for i in range(30)), encoding="utf-8")
    note = top / "t.jsonl"
    note.write_text(json.dumps({"type": "user", "message": {"content": "fix the parser"}}) + "\n", encoding="utf-8")
    got = reply({**ev, "transcript_path": str(note)}, {})
    packet = kit.home(top) / "second-read.md"
    bad += ["a 30-line diff did not block"] * (not got or got.get("decision") != "block" or "haiku" not in got["reason"])
    text = packet.read_text(encoding="utf-8") if packet.is_file() else ""
    bad += ["the packet lacks the ask or the diff"] * ("fix the parser" not in text or "+v29 = 29" not in text)
    bad += ["asked twice in a session"] * (reply(ev, {}) is not None)
    bad += ["asked inside a block"] * (reply({**ev, "session_id": "t", "stop_hook_active": True}, {}) is not None)
    # 2026-12-24: work in a new file, and work already committed, was never read
    kit.git(top, "add", "a.py")
    kit.git(top, "commit", "-qm", "t")
    note.write_text(json.dumps({"type": "user", "timestamp": "2001-01-01T00:00:00.000Z", "message": {"content": "add a parser"}}) + "\n", encoding="utf-8")
    now = {**ev, "transcript_path": str(note)}
    got = reply({**now, "session_id": "u"}, {})
    bad += ["work committed in the session was not read"] * (not got or "+v29 = 29" not in packet.read_text(encoding="utf-8"))
    note.unlink()
    (top / "new").mkdir()
    (top / "new" / "b.py").write_text("".join(f"w{i} = {i}\n" for i in range(30)), encoding="utf-8")
    got = reply({**ev, "session_id": "v"}, {})
    bad += ["work in a new file was not read"] * (not got or "+w29 = 29" not in packet.read_text(encoding="utf-8"))
    by_hand = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--packet", "add a parser"], cwd=top, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    bad += [f"--packet by hand: {by_hand.stdout[:200]!r}"] * (by_hand.returncode != 0 or "30 changed lines" not in by_hand.stdout)
    # a diff past CAP was cut with no word, and the second reader passed work it never saw
    (top / "new" / "big.py").write_text("".join(f"b{i} = {i}\n" for i in range(2000)), encoding="utf-8")
    (top / "new" / "last.py").write_text("unseen = 1\n" * 30, encoding="utf-8")
    got = reply({**ev, "session_id": "w"}, {})
    text = packet.read_text(encoding="utf-8")
    bad += ["a cut diff was not said in the words"] * (not got or "not whole" not in got["reason"] or "new/last.py" not in got["reason"])
    bad += ["a cut diff was not said in the packet"] * ("CUT:" not in text)
    return kit.report("lift.second", bad)


def main(argv: list) -> int:
    if argv[:1] != ["--packet"]:
        kit.run(reply)
    top = kit.root({})
    diff = work(top, "")
    moved = moved_lines(diff)
    print(packed(top, diff, moved, " ".join(argv[1:]) or "(not given: judge the diff by itself)") if moved else "lift.second: nothing changed here")
    return 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
