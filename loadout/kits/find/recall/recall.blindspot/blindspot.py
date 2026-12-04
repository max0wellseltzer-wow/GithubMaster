"""recall.blindspot: which questions did I get asked that no memory note answers? Lists them, and writes the list.

    python .claude/hooks/blindspot.py <transcript dir> <memory dir>     prints the unanswered questions, one per line
                                                                     and writes them to scratch/blindspots.txt
    python -B blindspot.py --selftest

Card 203, bred from recall.absent x transcript-recall-test (crossover: absent finds missing notes by guess; the transcript
test uses real questions, so the gaps are real).
Why: a question asked again and again, with no note behind it, is a gap the memory should close. The question of each
past transcript (.jsonl in the transcript dir) is its first user line. Its rare words are the words of 4 or more letters
that are not stop words. A question is answered when some memory file (*.md under the memory dir) holds 2 or more of
its rare words. Unanswered questions are listed; a question with no rare words counts as answered (there is nothing to
look for). Reads transcripts only; writes one list file, scratch/blindspots.txt, under the folder it is run from.
Cost every session: 0 at start; script on demand. Measured: not measured (the floor, that the next 20 sessions ask the
top 5 gaps less often after notes are added, is not run). Standard library only.
"""

import json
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
    """The first user line of a transcript, or '' when it has none."""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get("message") or {}).get("content")
        if row.get("type") == "user" and isinstance(content, str) and content.strip():
            return content.strip()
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
    asked = [question(p) for p in sorted(Path(sys.argv[1]).glob("*.jsonl"))]
    left = unanswered([q for q in asked if q], Path(sys.argv[2]))
    out = Path("scratch") / "blindspots.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(text.splitlines()[0] + "\n" for text in left), encoding="utf-8", newline="\n")
    for text in left:
        print(text.splitlines()[0])
