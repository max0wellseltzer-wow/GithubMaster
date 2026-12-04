"""heardGHM.py: did each correction Max gave reach the code that should hold it, or is it still only words.

    python -B workshop/bench/heardGHM.py                 the report; exit 1 if the links are broken (not for `none`)
    python -B workshop/bench/heardGHM.py --selftest

CONSTITUTION article 16 promised this: "nothing yet checks that a correction Max gave reached the piece it corrects".
loadout/practices/README.md holds Max's own words and must not be reworded. loadout/practices/holders.txt is its
sidecar: one line per row, by the row's About cell, naming the file and name that hold it (strength as the
constitution: refused, built, checked, told) or `none`: words only. This reads both and says:
- BROKEN: a row with no line, a line for no row, a holder whose file is gone or no longer defines its name
  (checkupGHM.defines, the constitution's own test: one way to ask), or a strength that is not one of the four.
  Exit 1, so a gate that runs it stops a renamed holder.
- WORDS ONLY: the rows held by `none`, listed. A count, not a failure: making it zero by writing holders no code
  backs would move the number and not the thing (order 99). The links are a session's reading and say so
  (UNREAD BY MAX), until Max confirms them.
Coverage is printed: rows read, held, words only, broken. It does not judge whether a holder is enough for its row:
that is the reader's, and only as good as the link someone wrote. Cost to a session: nothing; on command; writes
nothing. Standard library only.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
STRENGTHS = ("refused", "built", "checked", "told")


def heard_defines(path: Path, name: str) -> bool:
    """checkupGHM.defines, loaded by path: the constitution's own test of a holder."""
    spec = importlib.util.spec_from_file_location("checkup_for_heard", HERE / "checkupGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.defines(path, name)


def heard_rows(text: str) -> list:
    """About cells of README.md's rows: `| About | "words" | date |`, the header and the rule line left out."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) >= 3 and cells[0] != "About" and not set(cells[0]) <= {"-", " "}:
            out.append(cells[0])
    return out


def heard_links(text: str) -> list:
    """(about, strength, file, name) per line of holders.txt; `none` has no file or name."""
    out = []
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            cells = [c.strip() for c in line.split("|")]
            out.append((cells[0], *(cells[1:4] + [""] * 3)[:3]))
    return out


def heard_report(root: Path, defines=heard_defines) -> tuple:
    """(lines, broken count, counts) for the practices folder under root."""
    folder = root / "loadout/practices"
    rows = heard_rows((folder / "README.md").read_text(encoding="utf-8", errors="replace"))
    side = folder / "holders.txt"
    links = heard_links(side.read_text(encoding="utf-8", errors="replace")) if side.is_file() else []
    by = {}
    broken, words, held = [], [], 0
    for about, strength, file, name in links:
        broken += [f"holders.txt names the row {about!r} twice"] * (about in by)
        by[about] = (strength, file, name)
        if about not in rows:
            broken.append(f"holders.txt has a line for {about!r}, which is no row of README.md")
        if strength == "none":
            words += [about]
        elif strength not in STRENGTHS:
            broken.append(f"{about!r}: strength {strength!r} is not one of {', '.join(STRENGTHS)}, or none")
        elif not (root / file).is_file():
            broken.append(f"{about!r}: {file} is not there")
        elif not defines(root / file, name):
            broken.append(f"{about!r}: {file} no longer defines {name}")
        else:
            held += 1
    broken += [f"README.md row {about!r} has no line in holders.txt" for about in rows if about not in by]
    lines = [f"coverage: {len(rows)} rows read, {held} held, {len(words)} words only, {len(broken)} broken. "
             "Links are a session's reading (UNREAD BY MAX)."]
    lines += [f"BROKEN: {item}" for item in broken]
    lines += ["WORDS ONLY (nothing in the code holds it yet; a count, not a failure):"] + [f"  {about}" for about in words] * bool(words)
    return lines, len(broken), {"rows": len(rows), "held": held, "words": len(words)}


def heard_selftest() -> int:
    """A made-up practices folder: three rows, one held by a real holder, one `none`, one with no line; then the
    faults planted one at a time (a holder that is gone, a name no longer defined, a line for no row, a bad
    strength, a doubled line); each must be BROKEN, `none` must not be, and counts must equal what was built."""
    readme = ('| About | Max\'s words | Date |\n|---|---|---|\n| A | "a" | 2026-01-01 |\n| B | "b" | 2026-01-02 |\n'
              '| C | "c" | 2026-01-03 |\n')
    bad = []

    def run(side: str, extra: dict | None = None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "loadout/practices").mkdir(parents=True)
            (root / "loadout/practices/README.md").write_text(readme, encoding="utf-8")
            (root / "loadout/practices/holders.txt").write_text(side, encoding="utf-8")
            (root / "h.py").write_text("def holds():\n    pass\n", encoding="utf-8")
            return heard_report(root, heard_defines)
    good = "# c\nA | built | h.py | holds\nB | none\n"
    lines, broken, n = run(good)
    bad += [f"a good set was not as built: {broken} {n}"] * (n != {"rows": 3, "held": 1, "words": 1} or broken != 1)
    bad += ["row C unmapped not found"] * ("README.md row 'C' has no line in holders.txt" not in "\n".join(lines))
    lines, broken, n = run(good + "C | none\n")
    bad += [f"none counted broken: {broken}"] * (broken != 0)
    bad += ["words only not listed"] * ("  B" not in lines or "  C" not in lines)
    for what, side in {"gone file": "A | built | gone.py | holds\nB | none\nC | none\n",
                       "undefined name": "A | built | h.py | nothere\nB | none\nC | none\n",
                       "line for no row": good + "C | none\nZ | none\n", "bad strength": "A | strong | h.py | holds\nB | none\nC | none\n",
                       "doubled": good + "C | none\nB | none\n"}.items():
        bad += [f"{what} not broken"] * (run(side)[1] == 0)
    print("HEARDGHM selftest:", "OK" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(heard_selftest())
    out, count, _ = heard_report(GM)
    print("\n".join(out))
    sys.exit(1 if count else 0)
