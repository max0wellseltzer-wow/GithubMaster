"""recall.focus over notes kept short: a section is ranked with the definitions of the coined terms it uses written
after it, so a question that describes an idea in plain words finds the note that only names it; the passage
added to the session stays as short as it was written.

    python <GithubMaster>/loadout/kits/recall/recall.sugram/install.py <repo> --glossary <file> [...] [--path <file or folder> ...]
    python install.py --selftest

Installs recall.focus (its --path, its refusals), copies sugram.py to .claude/hooks/ (its docstring is the two
glossary forms it reads) and adds each --glossary, a file in the repo, to "glossary" in .claude/recall.json. A
glossary that is not a file in the repo, or holds no term, is refused before anything is written. Why: small
experiment 04 (ticket 19's experiments page, the strongest lead of 22): with each concept of a terse note expanded
to a one-line definition inside the index, plain-language queries found the right note first 0.36 -> 0.80 (its
20 queries) and 0.35 -> 0.87 (15 by haiku); wrong definitions fell below terse.
Cost every session: nothing at start, no byte added to the context; recall.focus's one script a prompt reads the
glossary too.
Quality floor (the card, written before the test): on a blind set, not below indexing plain notes. Kill test: below.

Seen on real data, 2026-11-24: notes = the 36 notes of GithubMaster's wayfinder first-whole-preset and perm handoffs
folders (290 sections); glossary = GithubMaster's README.md (39 terms from its tables, the Words table among them); questions
written by haiku from one passage each, shown the meanings of the terms it uses. Right passage ranked first,
plain index against this one: 72 questions told not to use the terms or the passage's other distinctive words
(two sets of 36, the second held out) 24 against 26; 36 free questions 26 against 27. Passage in the 1,350-token
context: 28 against 28, and 28 against 26. A control with each term given another term's meaning: 12 and 25
first on the first and free sets (plain 12 and 26). So by experiment 04's measure the floor holds, by the
context the free set is 2 below, and experiment 04's gain did not appear here: these notes are prose that a
plain index already finds by their other words, and 5 of README's terms (lean, max, start, preset, bench) are in
more than a quarter of the sections. Leaving those 5 out did not help either (held-out set: 12 first, as plain). Not measured: notes really kept in sutra, which this real data does not have; a bench row.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

FOCUS = settings_merge.piece(HERE.parent / "recall.focus" / "install.py")


def install(repo: Path, glossaries: list[str], paths: list[str] | None = None) -> int:
    """Returns how many terms the glossaries define; 0 is said by the caller, the files are kept."""
    repo = Path(repo).resolve()
    names = [Path(g).as_posix() for g in glossaries or []]
    bad = [g for g in names if not (repo / g).is_file()]
    if not names or bad:
        raise SystemExit(f"REFUSED: no --glossary, or not a file in {repo}: {', '.join(bad)}. Nothing was written.")
    FOCUS.install(repo, paths)
    hooks = repo / ".claude" / "hooks"
    shutil.copyfile(HERE / "sugram.py", hooks / "sugram.py")
    FOCUS.configure(repo, glossary=names)
    sys.path.insert(0, str(hooks))
    import sugram
    return len(sugram.glossary([repo / g for g in names]))


def selftest() -> int:
    """On GithubMaster's own words: its README as the glossary, a passage of ticket 18 that names an island."""
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo, ["no-such.md"])
        bad.append("a glossary that is not a file was accepted")
    except SystemExit:
        bad += ["a refused install wrote something"] * any(repo.iterdir())
    ticket = FOCUS.G.parent / "workshop" / "vaults" / "wayfinder" / "first-whole-preset" / "18-the-stackable-brief.md"
    (repo / "notes").mkdir()
    shutil.copyfile(ticket, repo / "notes" / ticket.name)
    shutil.copyfile(FOCUS.G.parent / "README.md", repo / "README.md")
    install(repo, ["README.md"], ["notes"])
    count = install(repo, ["README.md"], ["notes"])
    conf = json.loads((repo / FOCUS.CONF).read_text(encoding="utf-8"))
    bad += ["installed twice, recall.json is doubled"] * (conf != {"paths": ["notes"], "glossary": ["README.md"]})
    import focus
    import sugram
    terms = sugram.glossary([repo / "README.md"])
    bad += ["README's words were not read as terms"] * (count != len(terms) or not {("island",), ("twin",), ("gate",)} <= set(terms))
    bad += ["a table's header row was read as a term"] * (("word",) in terms or ("kind",) in terms)
    line = repo / "coined.md"
    line.write_text("term: drift = scope creep\n", encoding="utf-8")        # sutra's own example of a coined term
    bad += ["sutra's coined term was not read"] * (sugram.glossary([line]).get(("drift",)) != "scope creep")
    secs = focus.load([str(repo / "notes")], 300)
    keys = sugram.expand(secs, terms)
    held = [i for i, s in enumerate(secs) if "island" in focus.W(s[2])]
    bad += ["a section that names an island was not given the island's meaning"] * any(terms[("island",)] not in keys[i][2] for i in held)
    bad += ["a section's own text was changed"] * any(not k[2].startswith(s[2]) for s, k in zip(secs, keys))
    asked = "which design stops a block of new code that uses nothing the repo had?"
    bad += ["the island's section was not ranked first by its meaning"] * (focus.rank(keys, asked)[:1] != held[:1])
    done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "recall_focus.py")], cwd=repo, capture_output=True,
                          input=json.dumps({"cwd": str(repo), "prompt": asked}), text=True, encoding="utf-8")
    given = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else done.stderr
    bad += [f"the hook failed or gave nothing: {given[-300:]}"] * (done.returncode or not given)
    bad += ["a definition was added to the session's context, not only to the index"] * (terms[("island",)] in given)
    for item in bad:
        print("  " + item)
    print("RECALL SUGRAM FAILED" if bad else f"RECALL SUGRAM OK ({len(terms)} terms from README, {len(held)} island sections given its meaning)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--glossary", action="append", metavar="FILE", help="a glossary file in the repo; again for more")
    ap.add_argument("--path", action="append", metavar="PATH", help="a memory file or folder in the repo; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    terms = install(a.repo, a.glossary, a.path)
    print(f"recall.sugram installed; {terms} terms" + ("; none found: a glossary is `| term | meaning |` rows or `term: x = y` lines" * (not terms)))
