"""Myelin: which notes cost the most to re-read, and what a two-line sheath would save. Reads only.

A path used often gets wrapped in myelin and conducts faster at less cost. Here a note's conduction cost is its size in
tokens times how often sessions open it (note_reads.json, 30 days). A sheath is two lines at the top, approved by Max,
after which a session can stop reading. This prints the notes where a sheath pays most, the saving in tokens, and a draft
sheath (the title plus the first sentence that says what the note is for) for each. Nothing is written to any note.
Usage: python -I -B brain/myelin.py [--top N] [--min-opens N] [--selftest]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHEATH_TOKENS = 60
BYTES_PER_TOKEN = 4


def reads(root):
    p = root / "note_reads.json"
    data = json.loads(p.read_text(encoding="utf8")) if p.exists() else {}
    return {k: v for k, v in data.items() if "*" not in k and (root / k).is_file()}


def draft(text):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    title = (lines[0].lstrip("# ").strip() if lines else "")[:110]
    body = next((x for x in lines[1:] if not x.startswith(("|", "#", "- ", "* ", "<"))), "")
    first = re.split(r"(?<=[.!?])\s", body)[0][:160]
    return title, first


def table(root, counts, min_opens=5):
    rows = []
    for rel, opens in counts.items():
        if opens < min_opens or not rel.endswith((".md", ".txt")):      # a script is read to be edited; a sheath cannot replace it
            continue
        size = (root / rel).stat().st_size
        tokens = size // BYTES_PER_TOKEN
        if tokens <= SHEATH_TOKENS:
            continue
        saving = opens * (tokens - SHEATH_TOKENS)
        rows.append((saving, opens, tokens, rel))
    rows.sort(reverse=True)
    return rows


def report(root, rows, top=10):
    total = sum(r[0] for r in rows)
    lines = [f"MYELIN     {len(rows)} notes opened 5+ times in 30 days and longer than a sheath; a sheath on each would have saved up to {total:,} tokens",
             "  (an upper bound: 'opens' counts every tool call that named the note, greps and edits included, not only full reads)"]
    lines.append("  saving   opens  tokens  note  (saving = opens x (tokens - 60); opens count tool calls that named the note)")
    for saving, opens, tokens, rel in rows[:top]:
        lines.append(f"  {saving:7,}  {opens:5}  {tokens:6}  {rel}")
    lines.append("SHEATHS    (drafts; Max approves each before it goes at the top of its note)")
    for saving, opens, tokens, rel in rows[:top]:
        title, first = draft((root / rel).read_text(encoding="utf8", errors="replace"))
        lines.append(f"  {rel}")
        lines.append(f"    SHEATH: {title}")
        lines.append(f"    {first or '(no plain first sentence; write one)'}")
    return "\n".join(lines)


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        r = Path(d)
        (r / "ideas").mkdir()
        (r / "ideas" / "big.md").write_text("# Big note\n\n| t |\n|---|\nThis note says what the brain owes. More words follow here.\n" + "x " * 2000, encoding="utf8")
        (r / "ideas" / "tiny.md").write_text("# Tiny\n\nshort.\n", encoding="utf8")
        (r / "ideas" / "cold.md").write_text("# Cold\n\n" + "y " * 2000, encoding="utf8")
        (r / "big.py").write_text("# script\n" + "z " * 2000, encoding="utf8")
        (r / "note_reads.json").write_text(json.dumps({"ideas/big.md": 12, "ideas/tiny.md": 40, "ideas/cold.md": 1, "*.md": 9, "gone.md": 5, "big.py": 30}), encoding="utf8")
        c = reads(r)
        assert set(c) == {"ideas/big.md", "ideas/tiny.md", "ideas/cold.md", "big.py"}, c      # globs and missing files dropped
        rows = table(r, c)
        assert [x[3] for x in rows] == ["ideas/big.md"], rows                         # tiny is too short; cold is opened once; a .py is not a note
        saving, opens, tokens, _ = rows[0]
        assert opens == 12 and saving == 12 * (tokens - 60)
        out = report(r, rows)
        assert "SHEATH: Big note" in out and "This note says what the brain owes." in out, out
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--min-opens", type=int, default=5)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(ROOT, table(ROOT, reads(ROOT), a.min_opens), a.top))


if __name__ == "__main__":
    sys.exit(main())
