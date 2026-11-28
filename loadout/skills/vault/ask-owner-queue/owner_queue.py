"""owner_queue.py - the owner's question queue in a notes vault: list what is waiting on him, or park one new question.

    python3 -B owner_queue.py list <vault>                               # open and answered questions, read only
    python3 -B owner_queue.py new <vault> "<title>" "<question>"         # dry run: prints the note it would write
    python3 -B owner_queue.py new <vault> "<title>" "<question>" --write # writes notes/<date>-<slug>.md
    python3 -B owner_queue.py --selftest

A question is a note with `waiting_on: max` and `question:`. It is answered when its `answer:` line is filled in.
The dashboard waiting-on-max.base reads the same fields. Standard library only. Only --write changes a file.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from pathlib import Path


def fields_of(text: str) -> dict:
    block = text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else ""
    return {key: value.strip().strip('"') for key, value in re.findall(r"^([a-z_-]+):[ \t]*(.*)$", block, re.M)}


def queue(vault: Path) -> tuple[list[tuple], list[tuple]]:
    open_, answered = [], []
    for note in sorted(vault.rglob("*.md")):
        fields = fields_of(note.read_text(encoding="utf-8"))
        if fields.get("waiting_on") != "max":
            continue
        row = (note.relative_to(vault).as_posix(), fields.get("question", ""), fields.get("date", ""))
        if fields.get("answer"):
            answered.append(row + (fields["answer"],))
        else:
            open_.append(row)
    return open_, answered


def planned(vault: Path, title: str, question: str) -> tuple[Path, str]:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "question"
    today = dt.date.today().isoformat()
    text = (f"---\ntype: question\nstatus: open\ndate: {today}\nwaiting_on: max\n"
            f'question: "{question}"\nanswer:\n---\n# {title}\n\n{question}\n\nAnswer under `answer:` above.\n')
    return vault / "notes" / f"{today}-{slug}.md", text


def selftest() -> int:
    vault = Path(tempfile.mkdtemp())
    path, text = planned(vault, "Pick a database", "Which one: A or B?")
    problems = []
    if "waiting_on: max" not in text or "answer:\n" not in text:
        problems.append("the parked note lacks waiting_on or answer")
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    answered = path.parent / "old.md"
    answered.write_text('---\nwaiting_on: max\nquestion: "Keep it?"\nanswer: yes\n---\n', encoding="utf-8")
    open_, done = queue(vault)
    if len(open_) != 1 or len(done) != 1:
        problems.append(f"queue split wrong: open {len(open_)}, answered {len(done)}")
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("list", "new"):
        print(__doc__)
        return 0
    vault = Path(argv[1])
    if argv[0] == "list":
        open_, done = queue(vault)
        print(f"OPEN {len(open_)}")
        for name, question, date in open_:
            print(f"  {date}  {name}: {question}")
        print(f"ANSWERED {len(done)}")
        for name, question, date, answer in done:
            print(f"  {name}: {question} -> {answer}")
        return 0
    if len(argv) < 4:
        print(__doc__)
        return 2
    path, text = planned(vault, argv[2], argv[3])
    print(f"PLANNED: {path}\n{text}")
    if "--write" not in argv:
        print("NOT WRITTEN: dry run. Ask the owner, then run again with --write.")
        return 0
    if path.exists():
        print(f"REFUSED: {path} exists")
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"WRITTEN: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
