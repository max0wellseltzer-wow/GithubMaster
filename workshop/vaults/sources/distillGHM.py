"""Distill a transcript or article into a short insight note, so the source never rides in a prompt again.

    python workshop/vaults/sources/distillGHM.py <file> [<file> ...]

The small model reads the whole source once (the same lean call the judge makes: no tools, hooks, plugins or
project settings) and writes insights/<date>_<name>.md: at most 12 things worth keeping, each with the
speaker's own words. The source file is not copied here; the note records its name and sha256, and a source
already distilled is skipped. A quote the source does not contain is marked, so a made-up one shows.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "loadout" / "checks" / "rebuild" / "rebuild.judge"))
import judge_check  # noqa: E402

MOST = 400_000        # characters of one source sent; a longer one is cut there and the note says so
SYSTEM = ("You distill a transcript or article for someone who builds and maintains setups for AI coding sessions. "
          "Write at most 12 bullets and nothing else. Each bullet is one technique, rule or fact that can be applied, "
          "in one or two plain sentences, followed by the source's own words that support it, copied exactly, in "
          "double quotes. Leave out stories, greetings and sales talk. If nothing is worth keeping, write NOTHING.")


STAMP = re.compile(r"^\d+:\d\d\d* ?(?:hours?|minutes?|seconds?)(?:, \d+ (?:minutes?|seconds?))*", re.M)


def distill(source: Path) -> str:
    raw = source.read_text(encoding="utf-8", errors="replace")
    mark, text = hashlib.sha256(raw.encode()).hexdigest(), STAMP.sub("", raw)   # a video's time marks are not words
    notes = HERE / "insights"
    notes.mkdir(exist_ok=True)
    if any(mark in note.read_text(encoding="utf-8") for note in notes.glob("*.md")):
        return f"skipped, already distilled: {source.name}"
    answer = judge_check.ask(text[:MOST], SYSTEM)
    if not answer or answer.strip() == "NOTHING":
        return f"nothing kept: {source.name}" if answer else f"the small model could not be reached: {source.name}"
    plain = " ".join(text.split()).lower()
    quotes = [quote for quote in answer.split('"')[1::2] if len(quote) >= 20]
    absent = [quote for quote in quotes if " ".join(quote.split()).lower().rstrip(".,") not in plain]
    for quote in absent:
        answer = answer.replace(f'"{quote}"', f'"{quote}" (NOT FOUND IN THE SOURCE)')
    name = re.sub(r"[^a-z0-9]+", "-", source.stem.lower()).strip("-")[:40]
    note = notes / f"{dt.date.today().isoformat()}_{name}.md"
    note.write_text(f"---\ntype: finding\nsource: {source.name}\nsha256: {mark}\ncharacters: {len(raw)}"
                    f"{' (cut at ' + str(MOST) + ')' if len(text) > MOST else ''}\ngenerated: {{ by: claude/"
                    f"{judge_check.MODEL}, at: {dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%MZ} }}\nverified:\n---\n\n"
                    f"{answer.strip()}\n", encoding="utf-8", newline="\n")
    return f"{note.name}: {len(quotes) - len(absent)} of {len(quotes)} quotes found in the source"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    print("\n".join(distill(Path(arg)) for arg in sys.argv[1:]) or __doc__)
