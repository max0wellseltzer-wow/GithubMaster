"""Terse notes found by their long meaning: each section is ranked with the definitions of the coined terms it
uses written after it, while the section itself stays as short as it was written. Standard library only;
imported by recall_focus.py when .claude/recall.json names "glossary" files.

    glossary(files) -> {term words: definition}
    expand(keys, terms) -> keys, each text followed by the definitions of the terms it holds

A glossary is read from two forms: a table row `| term | what it means |` (the first two cells; a header row,
the one above a `|---|` line, is skipped) and sutra's coined term `term: drift = scope creep`. A term is at most
three words; one defined twice keeps both meanings. Terms are matched as focus.py's words (lower case, a plural
or -ed/-ing stem), so `twins` finds `twin`.
"""

import re

import focus

ROW = re.compile(r"^\|\s*([^|]{1,60}?)\s*\|\s*([^|]{8,}?)\s*\|")
COINED = re.compile(r"^\W*term:\s*(.{1,60}?)\s*=\s*(.{3,}?)\W*$")


def glossary(files) -> dict:
    terms = {}
    for path in files:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines() + [""]
        for line, below in zip(lines, lines[1:]):
            found = ROW.match(line) if not re.match(r"^\|[\s:|-]+\|?$", below) else None
            found = found or COINED.match(line)
            words = tuple(focus.W(found[1].strip("`*"))) if found else ()
            if 0 < len(words) <= 3 and not re.fullmatch(r"[\s:|-]+", found[2]):
                terms[words] = (terms.get(words, "") + " " + found[2].strip()).strip()
    return terms


def expand(keys: list, terms: dict) -> list:
    out = []
    for name, head, text in keys:
        words = focus.W(text)
        held, joined = set(words), " " + " ".join(words) + " "
        meant = [meaning for term, meaning in terms.items()
                 if (term[0] in held if len(term) == 1 else f" {' '.join(term)} " in joined)]
        out.append((name, head, text + ("\n" + "\n".join(meant) if meant else "")))
    return out
