"""recall.aftershock: did a memory edit make the next calls fail more? Names the edits after which tool errors rose.

    python .claude/hooks/aftershock.py <memory dir> [transcript.jsonl]     one line an edit with a rise; nothing when none
    python -B aftershock.py --selftest

Card 202, bred from memory.changelog x memory-event-aftershock (heterosis: the changelog says what changed, the aftershock
says what broke after; together they name the bad edit).
Why: a memory line that is wrong sends the next calls down the wrong road; the changelog has the edit, the transcript has
the errors, and nothing joins them. Edits are the L2 rows of memory.changelog's form in each *.md of the memory dir
("date|item|field|old>new|reason", under "## L2"). The session log is a transcript (.jsonl, one JSON row per line); when
no transcript is given, the newest one for this folder in ~/.claude/projects/ is read. A call is a tool_use row, its error
is the is_error of the tool_result that answers it. For each edit: the first call dated on or after the edit's date is
the split; errors in the 10 calls after it are compared with the 10 before. Dates are whole days, so calls of the same
day land on the same side. Prints edits whose after count is higher. Cost every session: 0 at start; script on demand.
Measured: not measured (the floor, no report on a session with no memory edits, is checked by selftest; the rate, 20
past sessions with a bad edit flagged, is not run). Standard library only.
"""

import json
import sys
import tempfile
from pathlib import Path

WINDOW = 10


def edits(memory: Path) -> list:
    """[(date, file, item, field, reason)] from the L2 rows of every *.md in the memory folder."""
    out = []
    for md in sorted(memory.glob("*.md")):
        on = False
        for line in md.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("## "):
                on = line.startswith("## L2")
            elif on and line.count("|") >= 4:
                date, item, field, _change, reason = (part.strip() for part in line.split("|", 4))
                if len(date) == 10 and date[4] == "-":          # the header row says "date"
                    out.append((date, md.name, item, field, reason))
    return out


def calls(transcript: Path) -> list:
    """[(date, is_error)] for each tool call in the transcript, in order."""
    rows, answered = [], {}
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for block in (row.get("message") or {}).get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                rows.append((str(row.get("timestamp") or "")[:10], block.get("id")))
            if block.get("type") == "tool_result":
                answered[block.get("tool_use_id")] = bool(block.get("is_error"))
    return [(day, answered.get(tid, False)) for day, tid in rows]


def rise(memory_edits: list, log: list) -> list:
    """The edits whose next WINDOW calls had more errors than the WINDOW before."""
    out = []
    for date, name, item, field, reason in memory_edits:
        split = next((i for i, (day, _err) in enumerate(log) if day >= date), None)
        if split is None:
            continue
        before = sum(err for _d, err in log[max(0, split - WINDOW):split])
        after = sum(err for _d, err in log[split:split + WINDOW])
        if after > before:
            out.append(f"{date} {name} {item}.{field}: errors {before}/{WINDOW} before, {after}/{WINDOW} after ({reason})")
    return out


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        memory, session = Path(tmp) / "memory", Path(tmp) / "session.jsonl"
        memory.mkdir()
        (memory / "deploy.md").write_text("## L0 bindu\nthe deploy\n## L1 sutra\nitem|host\nhost|staging\n"
                                          "## L2 bhashya\ndate|item|field|old>new|reason\n"
                                          "2026-01-05|deploy|host|prod>staging|moved\n", encoding="utf-8")
        rows = []
        for i in range(20):
            day = "2026-01-04" if i < 10 else "2026-01-05"
            failed = i >= 10 and i % 2 == 0
            rows.append({"timestamp": f"{day}T10:00:00Z", "message": {"content": [{"type": "tool_use", "id": f"t{i}"}]}})
            rows.append({"message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "is_error": failed}]}})
        session.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        found = rise(edits(memory), calls(session))
        bad += [f"the edit with a rise was not named: {found}"] * (len(found) != 1 or "deploy.md" not in found[0])
        quiet = Path(tmp) / "quiet"
        quiet.mkdir()
        (quiet / "plain.md").write_text("## L0 bindu\nnothing edited\n", encoding="utf-8")
        bad += ["a memory with no edits printed a line"] * bool(rise(edits(quiet), calls(session)))
        steady = [("2026-01-04", False)] * 20
        bad += ["an edit with no rise was named"] * bool(rise(edits(memory), steady))
    for item in bad:
        print("  " + item)
    print("recall.aftershock FAILED" if bad else "recall.aftershock OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    memory = Path(sys.argv[1])
    if len(sys.argv) > 2:
        transcript = Path(sys.argv[2])
    else:
        folder = Path.home() / ".claude" / "projects" / str(Path.cwd()).replace("/", "-")
        transcript = max(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for line in rise(edits(memory), calls(transcript)):
        print(line)
