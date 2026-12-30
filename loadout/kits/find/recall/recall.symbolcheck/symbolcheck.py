"""recall.symbolcheck: lists the code names a note gives in backticks that no code file of the repo holds any more.

    python -S -B .claude/hooks/symbolcheck.py <repo> <notes folder>    one MISSING line per name, then a count
    python -S -B .claude/hooks/symbolcheck.py                          the same for this repo, memory/ and docs/
    python -S -B .claude/hooks/symbolcheck.py --selftest               proves it on a temp repo; exit 0 means it works

A note that says `load_config()` after load_config was renamed sends the next session to a function that is not
there. A backticked name counts as code when it ends in () or its last part carries a _. Such a name is missing when it
stands as a whole word in no code file git lists, new ones included (in a folder without git: in no code file; folders starting with a
dot and node_modules are skipped), so a constant, an argument or a name in another language is found too. Text files
(.md, .txt, .rst) and files over 2 MB are no code. Read only. Silent when every name is found.
Why: card 217 of breed batch 03, bred from recall.walk (follows links between notes) and memory.recipes (names
functions); checking that the name still exists is the graft. Parents: recall.walk, memory.recipes.
Cost every session: 0 at start; it runs only when someone calls it. Measured: not measured.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

NAMED = re.compile(r"`([A-Za-z_][\w.]*)(\(\))?`")
WORD = re.compile(rb"[A-Za-z_]\w*")
SKIP = {"node_modules", "__pycache__", "venv", ".venv"}
TEXT = {".md", ".txt", ".rst", ".jsonl", ".log", ".csv", ".tsv", ".lock", ".svg"}
BIG = 2_000_000


def code_names(note_text: str) -> list:
    """(line number, bare name) for each backticked name in the note that looks like code."""
    found = []
    for number, line in enumerate(note_text.splitlines(), 1):
        for match in NAMED.finditer(line):
            last = match.group(1).split(".")[-1]
            if match.group(2) or "_" in last:
                found.append((number, last))
    return found


def code_files(repo: Path) -> list:
    """The repo's code files: the ones git lists (tracked, and new ones it does not ignore), or, in a folder without git, the ones on disk."""
    try:
        done = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
        found = [repo / name for name in done.stdout.decode("utf-8", "replace").split("\0")
                 if name and not name.startswith(".claude/moments/")] if done.returncode == 0 else []
    except OSError:
        found = []
    if not found:
        for top, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
            found += [Path(top, file) for file in files]
    return [p for p in found if p.suffix.lower() not in TEXT]


def repo_words(repo: Path) -> set:
    """Every whole word that stands in a code file."""
    words = set()
    for path in code_files(repo):
        try:
            if path.is_file() and path.stat().st_size <= BIG:
                words.update(WORD.findall(path.read_bytes()))
        except OSError:
            pass
    return {word.decode("ascii", "replace") for word in words}


def missing_names(repo: Path, notes: Path) -> list:
    """(note file name, line number, name) for each code name in the notes that no code file holds."""
    have = repo_words(repo)
    out = []
    for note in sorted(notes.glob("*.md")):
        for number, name in code_names(note.read_text(encoding="utf-8", errors="replace")):
            if name not in have:
                out.append((note.name, number, name))
    return out


def main(argv: list) -> int:
    repo = Path(argv[1] if argv[1:] else os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    folders = [Path(argv[2])] if argv[2:] else [repo / name for name in ("memory", "docs") if (repo / name).is_dir()]
    gone = [row for notes in folders for row in missing_names(repo, notes)]
    for note, number, name in gone:
        print(f"MISSING  {name}  ({note}:{number})")
    if gone:
        print(f"symbolcheck: {len(gone)} name(s) in the notes stand in no code file of {repo}")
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
    (notes / "old.md").write_text("Run `Store.drop_all` first.\nCall `load_config()` then `Store.save_all`.\n"
                                  "The old name `fetch_rows()` was renamed.\nIt also said `init_cache`.\n",
                                  encoding="utf-8")
    (notes / "prose.md").write_text("Plain prose with `Store` and `x.y` only.\n", encoding="utf-8")
    want = [("old.md", 1, "drop_all"), ("old.md", 3, "fetch_rows"), ("old.md", 4, "init_cache")]
    bad += ["missing names not reported, or a found name reported"] * (missing_names(repo, notes) != want)
    (quiet / "ok.md").write_text("Use `load_config()` and `Store.save_all`.\n", encoding="utf-8")
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        code = main(["symbolcheck.py", str(repo), str(quiet)])
    bad += ["an all-found note printed something"] * (shown.getvalue() != "" or code != 0)
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        main(["symbolcheck.py", str(repo), str(notes)])
    bad += ["the count line is missing"] * ("symbolcheck: 3 name(s)" not in shown.getvalue())
    (repo / "pkg" / "limits.py").write_text("MAX_BATCH = 9\njson.dumps({}, sort_keys=True)\n", encoding="utf-8")
    (repo / "web.js").write_text("const load_view = () => 1;\n", encoding="utf-8")
    (repo / "README.md").write_text("`gone_name` is only spoken of\n", encoding="utf-8")
    (quiet / "ok.md").write_text("`MAX_BATCH`, `sort_keys`, `load_view()` and `gone_name`.\n", encoding="utf-8")
    bad += [f"a constant, an argument or a JavaScript name was called missing: {missing_names(repo, quiet)}"] * (
        missing_names(repo, quiet) != [("ok.md", 1, "gone_name")])
    for item in bad:
        print("  " + item)
    print("recall.symbolcheck FAILED" if bad else "recall.symbolcheck OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))
