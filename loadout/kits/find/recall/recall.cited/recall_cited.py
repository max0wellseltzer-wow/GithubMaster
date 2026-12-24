"""Stop hook: per session, which notes it read were then cited in its final reply. Kept in the git folder for memory.decay.

    Stop hook:  python -S -B .claude/hooks/recall_cited.py --hook     writes scratch/cited.jsonl; says nothing
    python recall_cited.py --recency <index.tsv>      three lines: share of new notes in the top 20, cited 3+, whole index
    python recall_cited.py --selftest

Card 213 (recall.cited), bred from recall.ledger (what the session read, in .claude/ledger/<session>.tsv) x
memory.boxes (sorting): counting citations shows what was used. Core only: "shown" is read as "read this session"
(the ledger's note files, or, where recall.ledger is not installed, the transcript's Read calls), since no injection
log is read. The reader is memory.decay: `memory_decay.py cold` says how often each note was used, and names the notes
read again and again and never used. A note counts as cited when its file stem or its path appears in the final assistant text.
One JSON line per session goes to <git folder>/scratch/cited.jsonl, only when the session read a note.
Carries the new-note share report (--recency <index.tsv>: top 20, cited 3+, whole index, from "date<TAB>cites<TAB>text"
rows) from recall.recency (folded 2026-12-18).
Cost every session: no output, one ledger read and one transcript read at Stop. Measured: not measured.
"""

from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("scratch") / "cited.jsonl"


def cited_read(top: Path, session: str, transcript: list = ()) -> list[str]:
    """The note files (.md) this session read or edited, by their paths as the ledger has them; with no ledger, those
    its transcript's Read calls name inside the checkout. Until 2026-12-23 a workspace without recall.ledger (stack
    memory-lab) got no record at all."""
    name = re.sub(r"[^A-Za-z0-9_-]", "_", session or "session")
    target = top / ".claude" / "ledger" / f"{name}.tsv"
    try:
        rows = target.read_text(encoding="utf-8").splitlines()
    except OSError:
        here = top.resolve()                    # joined and resolved: on Windows "/x.md" is not absolute, on a Mac /var is a link
        asked = [(here / str((ask or {}).get("file_path") or "")).resolve() for _, name, ask in kit.tool_uses(list(transcript)) if name == "Read"]
        return sorted({file.relative_to(here).as_posix() for file in asked if file.suffix == ".md" and file.is_relative_to(here)})
    return sorted({row.split("\t", 1)[0] for row in rows if row.endswith(".md") or ".md\t" in row})


def cited_final(ev: dict) -> str:
    """The text of the last assistant message in the transcript, "" when there is none."""
    for row in reversed(kit.transcript(ev)):
        msg = row.get("message") or {}
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            parts = msg.get("content") if isinstance(msg.get("content"), list) else []
            return " ".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")
    return ""


def cited_record(top: Path, ev: dict) -> dict | None:
    notes = cited_read(top, str(ev.get("session_id") or ""), kit.transcript(ev))
    if not notes:
        return None
    said = cited_final(ev).lower()
    used = {note: (Path(note).stem.lower() in said or note.lower() in said) for note in notes}
    line = {"session": str(ev.get("session_id") or ""), "at": datetime.date.today().isoformat(), "notes": used}
    target = kit.home(top) / FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as out:
        out.write(json.dumps(line) + "\n")
    return line


def recency_rows(path: Path) -> list:
    """[(date, cites, text)] of an index TSV in rank order; malformed lines are skipped."""
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\t")
        try:
            out.append((datetime.date.fromisoformat(parts[0].strip()), int(parts[1]), parts[2]))
        except (ValueError, IndexError):
            continue
    return out


def recency_report(index: list, today: datetime.date, new_days: int = 7, top: int = 20, cites: int = 3) -> list:
    """Three lines: the share of notes dated in the last new_days among the top 20, the cited 3+ times, the whole index."""
    if not index:
        return []
    cutoff = today - datetime.timedelta(days=new_days)

    def share(label: str, group: list) -> str:
        new = sum(1 for day, _c, _t in group if day >= cutoff)
        return f"{label}: {new}/{len(group)} = {new / len(group) if group else 0:.2f} from the last {new_days} days"
    return [share(f"top {top}", index[:top]), share(f"cited {cites}+", [r for r in index if r[1] >= cites]), share("whole index", index)]


def reply(ev: dict) -> dict | None:
    cited_record(kit.root(ev), ev)
    return None


def selftest() -> int:
    top = kit.sandbox()
    sid = "sess-1"
    (top / ".claude" / "ledger").mkdir(parents=True)
    (top / ".claude" / "ledger" / "sess-1.tsv").write_text(
        "memory/alpha.md\tread whole\nsrc/app.py\tread 1-9\nmemory/beta.md\tread whole\n", encoding="utf-8")
    transcript = top / "t.jsonl"
    transcript.write_text(json.dumps({"message": {"role": "assistant", "content": [
        {"type": "text", "text": "The budget is in Alpha, as the note says."}]}}) + "\n", encoding="utf-8")
    line = cited_record(top, {"session_id": sid, "transcript_path": str(transcript)})
    bad = ["the cited note was not marked cited"] * (not line or line["notes"].get("memory/alpha.md") is not True)
    bad += ["an uncited note was marked cited"] * (not line or line["notes"].get("memory/beta.md") is not False)
    bad += ["a non-note file was recorded"] * bool(line and "src/app.py" in line["notes"])
    written = (kit.home(top) / FILE).read_text(encoding="utf-8").splitlines()
    bad += ["the record was not written once"] * (len(written) != 1)
    transcript.write_text("\n".join(json.dumps({"message": {"role": "assistant", "content": block}}) for block in (
        [{"type": "tool_use", "name": "Read", "input": {"file_path": str(top / "memory" / "gamma.md")}},
         {"type": "tool_use", "name": "Read", "input": {"file_path": "/elsewhere/x.md"}},
         {"type": "tool_use", "name": "Read", "input": {"file_path": str(top / "src.py")}}],
        [{"type": "text", "text": "Gamma says so."}])) + "\n", encoding="utf-8")
    line = cited_record(top, {"session_id": "no-ledger", "transcript_path": str(transcript)})
    bad += [f"with no ledger the transcript's reads gave {line and line['notes']}"] * (not line or line["notes"] != {"memory/gamma.md": True})
    today = datetime.date.today()
    fresh, old = (today - datetime.timedelta(days=1)).isoformat(), (today - datetime.timedelta(days=100)).isoformat()
    tsv = top / "index.tsv"
    tsv.write_text("\n".join([f"{fresh}\t0\tnew {i}" for i in range(16)] + [f"{old}\t4\told {i}" for i in range(4)]
                             + [f"{fresh}\t0\trest {i}" for i in range(20)]) + "\n", encoding="utf-8")
    got = recency_report(recency_rows(tsv), today)
    bad += [f"recency report wrong: {got}"] * (len(got) != 3 or not got[0].startswith("top 20: 16/20 ")
                                               or not got[1].startswith("cited 3+: 0/4 ") or not got[2].startswith("whole index: 36/40 "))
    tsv.write_text("", encoding="utf-8")
    bad += ["an empty index printed lines"] * bool(recency_report(recency_rows(tsv), today))
    bad += ["a session with no notes was recorded"] * (cited_record(top, {"session_id": "none"}) is not None)
    return kit.report("RECALL.CITED", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--recency"] and len(sys.argv) > 2:
        print("\n".join(recency_report(recency_rows(Path(sys.argv[2])), datetime.date.today())))
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
