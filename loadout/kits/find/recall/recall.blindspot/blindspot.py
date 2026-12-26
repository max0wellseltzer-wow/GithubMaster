"""recall.blindspot: which questions did I get asked that no memory note answers? Lists them.

    python .claude/hooks/blindspot.py <transcript dir> <memory dir>     prints the unanswered questions, one per line
    python .claude/hooks/blindspot.py                                   the same for this checkout: its own transcripts
                                                                        (not the running session's), memory/ or docs/
    python -B blindspot.py --selftest

Card 203, bred from recall.absent x transcript-recall-test (crossover: absent finds missing notes by guess; the transcript
test uses real questions, so the gaps are real).
Why: a question asked again and again, with no note behind it, is a gap the memory should close. The question of each
past transcript (.jsonl in the transcript dir) is the first line the person typed: Claude Code's own rows (meta rows, a
slash command, a tool result) are skipped, and the text beside a picture is read. Its rare words are the words of 4 or more letters
that are not stop words. A question is answered when some memory file (*.md under the memory dir) holds 2 or more of
its rare words. Unanswered questions are listed; a question with no rare words counts as answered (there is nothing to
look for). Reads transcripts only and writes nothing: redirect the output to keep it.
Cost every session: 0 at start; script on demand. Measured: not measured (the floor, that the next 20 sessions ask the
top 5 gaps less often after notes are added, is not run). Standard library only.
"""

import json
import os
import re
import sys
from pathlib import Path

STOP = set("""about after again also another back been before being between both but came come could does doing
done down each even ever from have having here into just like long make many more most much must need only other over
really same should since some such than that their them then there these they this those though through today under
until very want was wants were what when where which while whom will with would your yours didn't isn't
can't don't know think""".split())
WORD = re.compile(r"[a-z]{4,}")


def question(path: Path) -> str:
    """The first line the person typed in a transcript, or '' when it has none."""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("type") != "user" or any(row.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary")):
            continue
        content = (row.get("message") or {}).get("content")
        for text in [content] if isinstance(content, str) else [b.get("text") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]:
            if text and text.strip() and not text.lstrip().startswith(("<", "[Request interrupted", "Caveat:")):
                return text.strip()
    return ""


def rare(text: str) -> set:
    return {word for word in WORD.findall(text.lower()) if word not in STOP}


def unanswered(questions: list, memory: Path) -> list:
    """The questions no memory file answers: fewer than 2 of their rare words in any one file."""
    notes = [md.read_text(encoding="utf-8", errors="replace").lower() for md in sorted(memory.rglob("*.md"))]
    out = []
    for text in questions:
        words = rare(text)
        if len(words) < 2:
            continue
        if not any(sum(word in note for word in words) >= 2 for note in notes):
            out.append(text)
    return out


def here() -> tuple:
    """(this checkout's past transcripts, its notes folder): what is read when no folder is named."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))
    past = [p for p in sorted(folder.glob("*.jsonl")) if p.stem != os.environ.get("CLAUDE_CODE_SESSION_ID")]
    return past, next((top / name for name in ("memory", "docs", ".") if list((top / name).glob("*.md"))), top)


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        transcripts, memory = root / "transcripts", root / "memory"
        transcripts.mkdir()
        memory.mkdir()
        (transcripts / "a.jsonl").write_text(json.dumps({"type": "user", "message": {"content": "how do I rotate the staging certificate"}}) + "\n", encoding="utf-8")
        (transcripts / "b.jsonl").write_text(json.dumps({"type": "user", "message": {"content": "why is the zebra crossing painted"}}) + "\n", encoding="utf-8")
        (memory / "ops.md").write_text("staging certificate rotation: run the rotate step\n", encoding="utf-8")
        asked = [question(p) for p in sorted(transcripts.glob("*.jsonl"))]
        left = unanswered(asked, memory)
        bad += [f"the zebra question was not left open: {left}"] * ("why is the zebra crossing painted" not in left)
        bad += [f"an answered question was listed: {left}"] * ("how do I rotate the staging certificate" in left)
        rows = [{"type": "user", "isMeta": True, "message": {"content": "<local-command-caveat>Caveat: the messages below</local-command-caveat>"}},
                {"type": "user", "message": {"content": "<command-name>/model</command-name>"}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "content": "zebra zebra"}]}},
                {"type": "user", "message": {"content": [{"type": "image", "source": {}}, {"type": "text", "text": "which gearbox ratio fits the tandem"}]}}]
        (transcripts / "c.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        bad += [f"a session begun by a slash command and a picture gave {question(transcripts / 'c.jsonl')!r}"] * (
            question(transcripts / "c.jsonl") != "which gearbox ratio fits the tandem")
        empty = root / "empty"
        empty.mkdir()
        bad += ["a question with nothing rare was listed"] * bool(unanswered(["why do you do that"], empty))
    for item in bad:
        print("  " + item)
    print("recall.blindspot FAILED" if bad else "recall.blindspot OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    past, notes = (sorted(Path(sys.argv[1]).glob("*.jsonl")), Path(sys.argv[2])) if sys.argv[2:] else here()
    asked = list(dict.fromkeys(q for q in map(question, past) if q))
    left = unanswered(asked, notes)
    if not sys.argv[2:]:
        print(f"{len(left)} of the {len(asked)} requests that began a past session here have no note in {notes.name or notes}/ that shares two of their words:")
    for text in left:
        print(text.splitlines()[0])
