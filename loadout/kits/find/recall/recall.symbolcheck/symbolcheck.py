"""recall.symbolcheck: lists the functions and classes a note names in backticks that the repo no longer defines.

    python -S -B .claude/hooks/symbolcheck.py <repo> <notes folder>    one MISSING line per name, then a count
    python -S -B .claude/hooks/symbolcheck.py --selftest               proves it on a temp repo; exit 0 means it works

A note that says `load_config()` after load_config was renamed sends the next session to a function that is not
there. A backticked name counts as code when it ends in () or its last part carries a _. Each such name is looked
up in every file of the repo that is not a .md note (folders starting with a dot and node_modules are skipped): one
that stands in the code or a config, in any language, is not gone. ALL_CAPS names are settings, not functions, and are
left out. Read only. Silent when every name is found.
Why: card 217 of breed batch 03, bred from recall.walk (follows links between notes) and memory.recipes (names
functions); checking that the name still exists is the graft. Parents: recall.walk, memory.recipes.
Cost every session: 0 at start; it runs only when someone calls it. Measured: not measured.
"""

import os
import re
import sys
from pathlib import Path

NAMED = re.compile(r"`([A-Za-z_][\w.]*)(\(\))?`")
BIG = 1_000_000             # bytes: a larger file is data
SKIP = {"node_modules", "__pycache__", "venv", ".venv"}


def code_names(note_text: str) -> list:
    """(line number, bare name) for each backticked name in the note that looks like code."""
    found = []
    for number, line in enumerate(note_text.splitlines(), 1):
        for match in NAMED.finditer(line):
            last = match.group(1).split(".")[-1]
            if (match.group(2) or "_" in last) and not last.isupper():
                found.append((number, last))
    return found


def repo_words(repo: Path) -> set:
    words = set()
    for top, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        for file in files:
            path = Path(top, file)
            if not file.endswith(".md") and path.is_file() and path.stat().st_size < BIG:
                words |= set(re.findall(r"[A-Za-z_]\w*", path.read_text(encoding="utf-8", errors="replace")))
    return words


def missing_names(repo: Path, notes: Path) -> list:
    """(note file name, line number, name) for each code name in the notes that no code or config holds."""
    have = repo_words(repo)
    out = []
    for note in sorted(notes.glob("*.md")):
        for number, name in code_names(note.read_text(encoding="utf-8", errors="replace")):
            if name not in have:
                out.append((note.name, number, name))
    return out


def main(argv: list) -> int:
    repo, notes = Path(argv[1]), Path(argv[2])
    gone = missing_names(repo, notes)
    for note, number, name in gone:
        print(f"MISSING  {name}  ({note}:{number})")
    if gone:
        print(f"symbolcheck: {len(gone)} name(s) in the notes stand nowhere in the code of {repo}")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    repo, notes, quiet = top / "repo", top / "notes", top / "quiet"
    (repo / "pkg").mkdir(parents=True)
    notes.mkdir()
    quiet.mkdir()
    (repo / "pkg" / "core.py").write_text("def load_config(path):\n    pass\n\n"
                                          "class Store:\n    def save_all(self):\n        pass\n", encoding="utf-8")
    (repo / "action.yml").write_text("inputs:\n  max_turns: 3\n", encoding="utf-8")
    (notes / "old.md").write_text("Run `Store.drop_all` first.\nCall `load_config()` then `Store.save_all`.\n"
                                  "The old name `fetch_rows()` was renamed.\nIt also said `init_cache`.\n",
                                  encoding="utf-8")
    (notes / "prose.md").write_text("Plain prose with `Store` and `x.y` only.\n", encoding="utf-8")
    want = [("old.md", 1, "drop_all"), ("old.md", 3, "fetch_rows"), ("old.md", 4, "init_cache")]
    bad += ["missing names not reported, or a found name reported"] * (missing_names(repo, notes) != want)
    (quiet / "ok.md").write_text("Use `load_config()` and `Store.save_all`; set `max_turns` and `API_KEY`.\n", encoding="utf-8")
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        code = main(["symbolcheck.py", str(repo), str(quiet)])
    bad += ["an all-found note printed something"] * (shown.getvalue() != "" or code != 0)
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        main(["symbolcheck.py", str(repo), str(notes)])
    bad += ["the count line is missing"] * ("symbolcheck: 3 name(s)" not in shown.getvalue())
    for item in bad:
        print("  " + item)
    print("recall.symbolcheck FAILED" if bad else "recall.symbolcheck OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))
