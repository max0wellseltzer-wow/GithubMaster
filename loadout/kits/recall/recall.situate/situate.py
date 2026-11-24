"""Situated sections: each section focus.py cuts carries where it sits, so a passage that never names its own topic
is still found by it. Standard library only; imported by recall_focus.py when .claude/recall.json says "situate".

    sections(paths, root) -> (secs, keys)

secs are focus.py's sections, labelled with the file's path from the root and the heading chain the section sits
under (`# A > ## B > ### C`; in a .py file the top-level def or class it is in); their text is unchanged. keys are
the same sections with that line, `path > chain`, put before the text: what they are ranked by. A long section
focus.py splits keeps its chain in every piece, as its first piece has it.
"""

import os
import re

import focus

MARK = {".py": re.compile(r"^()(?:async def|def|class) +(\w+)", re.M), "": re.compile(r"^(#{1,6}) +(.+?)[ #]*$", re.M)}
SUFFIXES = (".md", ".txt", ".py", ".csv", ".tsv")          # what focus.load reads in a folder


def files(paths: list[str]) -> list[str]:
    out = []
    for path in paths:
        if os.path.isdir(path):
            for top, _, names in os.walk(path):
                out += [os.path.join(top, name) for name in sorted(names) if name.endswith(SUFFIXES)]
        else:
            out.append(path)
    return out


def chains(path: str, secs: list) -> list[str]:
    """For each section of one file, in order: the headings (or definition) it sits under, outermost first."""
    text = open(path, encoding="utf-8", errors="replace").read()
    marks = [(m.start(), len(m[1]), m[2].strip()) for m in MARK[".py" if path.endswith(".py") else ""].finditer(text)]
    out, at = [], 0
    for _, head, body in secs:
        start = body.split(" (cont.)\n\n", 1)[1] if " (cont.)\n\n" in body else body
        found = text.find(start.strip()[:80], at)
        at = found if found >= 0 else at
        chain: list = []
        for where, level, title in marks:
            if where > at:
                break
            chain = [c for c in chain if c[0] < level] + [(level, title)]
        out.append(" > ".join(title for _, title in chain))
    return out


def sections(paths: list[str], root) -> tuple[list, list]:
    secs, keys = [], []
    for path in files(paths):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        mine = focus.sections(path, 300)
        for (_, head, body), chain in zip(mine, chains(path, mine)):
            secs.append((rel, chain or head, body))
            keys.append((rel, chain or head, f"{rel} > {chain}\n{body}"))
    return secs, keys
