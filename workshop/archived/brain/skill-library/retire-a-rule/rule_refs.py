"""rule_refs - every reference to one decision/rule id (e.g. D70) across several roots, sorted into kinds.

When Max removes or replaces a decision, the true citations must change and nothing else may. This lists every hit:

  DEFINITION       the row itself (`| D70 |` in a DECISIONS*.md) - delete it only if Max ordered a deletion
  CITE             a real citation of that decision in the main numbering space - edit these
  OTHER-NUMBERING  a hit inside a project that keeps its OWN DECISIONS.md (a submodule's "D70" is not main's D70),
                   or a line that says it is a draft/was-number ("(was D70 on ...)") - leave alone
  RUNTIME-STRING   inside a non-docstring string literal in a .py file (tests may pin it) - leave alone or change
                   code and test together, deliberately
  APPEND-ONLY      a hit in errata/progress/*.chain.jsonl/MAX_PROMPTS (history: never rewritten)

    python rule_refs.py D70 <root> [<root> ...] [--main <root whose DECISIONS.md is the main space>] [--skip DIR]...
    python rule_refs.py --selftest

`--main` defaults to the first root. A file belongs to the nearest ancestor folder that has a DECISIONS.md; if that
folder is not the main root, its hits are OTHER-NUMBERING. Exit 0 always for a listing; the summary line gives counts
per kind. Stdlib only; reads only.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import sys
import tempfile
import tokenize
from pathlib import Path

TEXT_EXT = {".md", ".py", ".txt", ".json", ".jsonl", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".ps1", ".bat",
            ".sh", ".csv", ".html"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".pytest_cache"}
APPEND_ONLY = re.compile(r"(errata[^/\\]*\.md|progress[^/\\]*\.txt|\.chain\.jsonl|MAX_PROMPTS_[^/\\]*\.md)$", re.I)
DRAFT = re.compile(r"\(was D\d+|draft|its own D|renumber", re.I)


def _pat(rid: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(rid) + r"(?![0-9A-Za-z])")


def _decision_home(path: Path, cache: dict) -> Path | None:
    for d in path.parents:
        if d in cache:
            return cache[d]
        if (d / "DECISIONS.md").is_file():
            cache[d] = d
            return d
    return None


def _string_lines(src: str) -> set:
    """Line numbers covered by non-docstring string literals."""
    lines = set()
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return lines
    prev = None
    for t in toks:
        if t.type == tokenize.STRING:
            is_doc = prev is None or prev.type in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL, tokenize.DEDENT) \
                or (prev.type == tokenize.OP and prev.string == ":")
            if not is_doc:
                lines.update(range(t.start[0], t.end[0] + 1))
        if t.type not in (tokenize.COMMENT, tokenize.NL):
            prev = t
    return lines


def _walk(root: Path, skip: set):
    """Files under root; skipped folders are pruned, so they are never even listed."""
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in skip)
        for f in sorted(files):
            yield Path(d) / f


def scan(rid: str, roots: list, main: Path | None = None, skip=()) -> list:
    pat = _pat(rid)
    main = Path(main or roots[0]).resolve()
    skip_dirs = SKIP_DIRS | set(skip)
    cache, rows = {}, []
    for root in roots:
        root = Path(root).resolve()
        for p in _walk(root, skip_dirs):
            if p.suffix.lower() not in TEXT_EXT:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if not pat.search(text):
                continue
            home = _decision_home(p, cache)
            str_lines = _string_lines(text) if p.suffix == ".py" else set()
            for n, line in enumerate(text.splitlines(), 1):
                if not pat.search(line):
                    continue
                if APPEND_ONLY.search(p.name):
                    kind = "APPEND-ONLY"
                elif home is not None and home != main:
                    kind = "OTHER-NUMBERING"
                elif p.name.upper().startswith("DECISIONS") and re.match(r"^\|\s*" + re.escape(rid) + r"\s*\|", line):
                    kind = "DEFINITION"
                elif n in str_lines:
                    kind = "RUNTIME-STRING"
                elif DRAFT.search(line):
                    kind = "OTHER-NUMBERING"
                else:
                    kind = "CITE"
                rows.append((kind, p, n, line.strip()[:140]))
    return rows


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")      # a cp1252 console must not crash on a Greek letter
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if len(argv) < 2:
        print(__doc__)
        return 2
    main_root, skip = None, []
    while "--main" in argv or "--skip" in argv:
        i = argv.index("--main") if "--main" in argv else argv.index("--skip")
        if argv[i] == "--main":
            main_root = Path(argv[i + 1])
        else:
            skip.append(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    rows = scan(argv[0], [Path(a) for a in argv[1:]], main_root, skip)
    counts = {}
    for kind, p, n, line in rows:
        counts[kind] = counts.get(kind, 0) + 1
        print(f"{kind:16s} {p.as_posix()}:{n}  {line}")
    print("SUMMARY " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())) + f" total={len(rows)}")
    return 0


def _selftest() -> bool:
    ok = {}
    t = Path(tempfile.mkdtemp(prefix="rulerefs_"))
    (t / "DECISIONS.md").write_text("| D69 | x |\n| D70 | no Kraken/OKX api |\n| D700 | other |\n", encoding="utf-8")
    (t / "CLAUDE.md").write_text("Data rule: D70 forbids ...\r\nSee D71.\r\n", encoding="utf-8")
    (t / "errata.md").write_text("E12 cites D70\n", encoding="utf-8")
    (t / "plan.md").write_text("D88 (was D70 on claude/x) proposed\n", encoding="utf-8")
    sub = t / "tv-lens"
    sub.mkdir()
    (sub / "DECISIONS.md").write_text("| D70 | lens draft |\n", encoding="utf-8")
    (sub / "notes.md").write_text("per D70 we cache\n", encoding="utf-8")
    (t / "guard.py").write_text('"""Docstring cites D70."""\n# comment cites D70\nMSG = "blocked by D70"\n'
                                'X = 1  # D70a and D7 and D701 are not hits\n', encoding="utf-8")
    rows = scan("D70", [t])
    got = {(k, p.name, n) for k, p, n, _ in rows}
    want = {("DEFINITION", "DECISIONS.md", 2), ("CITE", "CLAUDE.md", 1), ("APPEND-ONLY", "errata.md", 1),
            ("OTHER-NUMBERING", "plan.md", 1), ("OTHER-NUMBERING", "DECISIONS.md", 1),
            ("OTHER-NUMBERING", "notes.md", 1), ("CITE", "guard.py", 1), ("CITE", "guard.py", 2),
            ("RUNTIME-STRING", "guard.py", 3)}
    if got != want:
        print("  got-want:", sorted((k, f, n) for k, f, n in got - want), " want-got:", sorted(want - got))
    ok["every kind is found and D700/D701/D7/D70a are not hits"] = got == want
    ok["the main-space definition row is DEFINITION, the submodule's same number is OTHER-NUMBERING"] = (
        ("DEFINITION", "DECISIONS.md", 2) in got and ("OTHER-NUMBERING", "DECISIONS.md", 1) in got)
    ok["a runtime string is told apart from a docstring and a comment"] = (
        ("RUNTIME-STRING", "guard.py", 3) in got and ("CITE", "guard.py", 1) in got)
    (t / "private").mkdir()
    (t / "private" / "n.md").write_text("D70 private note\n", encoding="utf-8")
    ok["--skip prunes a named folder (never read)"] = not any(
        p.parent.name == "private" for _, p, _, _ in scan("D70", [t], skip=["private"]))
    before = {p: p.read_bytes() for p in t.rglob("*") if p.is_file()}
    scan("D70", [t])
    ok["reads only (every file byte-identical after a scan)"] = all(p.read_bytes() == b for p, b in before.items())
    shutil.rmtree(t, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
