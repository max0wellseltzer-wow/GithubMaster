"""recall.budgetcut: fills a byte cap with the memory notes that past sessions cited most per byte.

    python -S -B .claude/hooks/budgetcut.py --bytes N --notes <notes folder> --transcripts <folder of .jsonl>
    python -S -B .claude/hooks/budgetcut.py --selftest      proves it on a temp folder; exit 0 means it works

A note's score is the number of transcripts that name it inside a tool call, divided by its size in bytes. Notes
never cited score 0 and are never packed. The best scores go in first; a note that would overflow the cap is
skipped and the next one tried. Prints each packed note with its cites and bytes, then the total. Read only.
Why: card 220 of breed batch 03, bred from recall.pack (fills a budget by rule) and ic-decay (rank by use that
predicts later use). Parents: recall.pack, ic-decay. recall.ledger is not read here.
Cost every session: N bytes of notes when loaded (the pack itself is what a session is given). Measured: not measured.
"""

import sys
from pathlib import Path


def cited_in(transcripts: Path, name: str) -> int:
    """How many transcripts name the note in a tool call (a line holding both the tool marker and the name)."""
    count = 0
    for file in transcripts.glob("*.jsonl"):
        text = file.read_text(encoding="utf-8", errors="replace")
        if any('"tool_use"' in line and name in line for line in text.splitlines()):
            count += 1
    return count


def score_notes(notes: Path, transcripts: Path) -> list:
    """(score, name, bytes, cites) for each note, best score first; ties go to the smaller note."""
    rows = []
    for note in notes.glob("*.md"):
        size = max(note.stat().st_size, 1)
        cites = cited_in(transcripts, note.name)
        rows.append((cites / size, note.name, size, cites))
    return sorted(rows, key=lambda row: (-row[0], row[2], row[1]))


def pack_notes(rows: list, cap: int) -> list:
    """The rows that fit under the cap, best first. A note cited 0 times is never packed."""
    chosen, used = [], 0
    for score, name, size, cites in rows:
        if cites and used + size <= cap:
            chosen.append((name, size, cites))
            used += size
    return chosen


def main(argv: list) -> int:
    cap = int(argv[argv.index("--bytes") + 1])
    notes, transcripts = Path(argv[argv.index("--notes") + 1]), Path(argv[argv.index("--transcripts") + 1])
    chosen = pack_notes(score_notes(notes, transcripts), cap)
    for name, size, cites in chosen:
        print(f"{name}  cited {cites}x  {size} bytes")
    print(f"budgetcut: {sum(size for _, size, _ in chosen)} of {cap} bytes, {len(chosen)} note(s)")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    notes, sessions = top / "notes", top / "sessions"
    notes.mkdir()
    sessions.mkdir()
    sizes = {"a.md": 100, "b.md": 1000, "c.md": 50, "d.md": 10}
    cites = {"a.md": 5, "b.md": 6, "c.md": 1, "d.md": 0}
    for name, size in sizes.items():
        (notes / name).write_text("x" * size, encoding="utf-8")
    for name, times in cites.items():
        for number in range(times):
            (sessions / f"{name}-{number}.jsonl").write_text(
                '{"type": "assistant", "message": {"content": [{"type": "tool_use", "input": '
                f'{{"file_path": "/repo/memory/{name}"}}}}]}}}}\n', encoding="utf-8")
    names = [name for name, _, _ in pack_notes(score_notes(notes, sessions), 200)]
    bad += [f"at 200 bytes the pack was {names}, want a and c"] * (names != ["a.md", "c.md"])
    names = [name for name, _, _ in pack_notes(score_notes(notes, sessions), 2000)]
    bad += ["a never-cited note was packed"] * ("d.md" in names)
    bad += [f"at 2000 bytes the pack was {names}"] * (names != ["a.md", "c.md", "b.md"])
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        main(["budgetcut.py", "--bytes", "200", "--notes", str(notes), "--transcripts", str(sessions)])
    bad += ["the total line does not match the pack"] * ("150 of 200 bytes, 2 note(s)" not in shown.getvalue())
    for item in bad:
        print("  " + item)
    print("recall.budgetcut FAILED" if bad else "recall.budgetcut OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))
