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
import sys

try:
    import focus
except ImportError:      # run alone (--selftest): recall.focus's installer makes it
    focus = None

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


def selftest() -> int:
    """A glossary of both forms read, its header row skipped, a term defined twice kept twice; expand() adds the
    definitions of the terms a text holds (a plural finds its singular, a three-word term only whole) and no others."""
    global focus
    import tempfile
    from pathlib import Path
    if focus is None:
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("recall_focus_install", Path(__file__).resolve().parents[1] / "recall.focus" / "install.py")
        maker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(maker)
        focus = maker.focus_module()
    bad = []
    folder = Path(tempfile.mkdtemp(prefix="sugram-"))
    (folder / "GLOSSARY.md").write_text(
        "| Term | Meaning of it |\n|---|---|\n| twin | a hook wired twice by two paths |\n"
        "| cold start cost | what a session pays before its first answer |\n"
        "| x | short |\n- term: drift = scope creep\n", encoding="utf-8")
    (folder / "MORE.md").write_text("term: twin = the same script in both settings files\n", encoding="utf-8")
    terms = glossary([folder / "GLOSSARY.md", folder / "MORE.md"])
    bad += [f"a header row was read as a term: {sorted(terms)}"] * (("term",) in terms)
    bad += [f"a table row was not read: {sorted(terms)}"] * (("cold", "start", "cost") not in terms)
    bad += [f"a coined term was not read: {sorted(terms)}"] * (terms.get(("drift",)) != "scope creep")
    bad += [f"a term defined twice did not keep both meanings: {terms.get(('twin',))!r}"] * (
        terms.get(("twin",)) != "a hook wired twice by two paths the same script in both settings files")
    bad += ["a meaning under 8 characters was read from a table row"] * (("x",) in terms)
    keys = [("a.md", "A", "two twins ran"), ("b.md", "B", "the cold start was long"), ("c.md", "C", "the cold start cost grew"),
            ("d.md", "D", "nothing here")]
    out = expand(keys, terms)
    bad += ["a plural did not find its term"] * ("a hook wired twice" not in out[0][2])
    bad += ["a three-word term was found from part of it"] * (out[1][2] != keys[1][2])
    bad += ["a three-word term was not found whole"] * ("before its first answer" not in out[2][2])
    bad += ["a text with no term was changed"] * (out[3] != keys[3])
    bad += ["a name or head was changed, or a text did not stay first"] * (
        any(o[:2] != k[:2] or not o[2].startswith(k[2]) for o, k in zip(out, keys)))
    for line in bad:
        print("FAIL", line)
    print("SUGRAM OK" if not bad else f"SUGRAM FAILED ({len(bad)})")
    return 1 if bad else 0


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]:
    sys.exit(selftest())
