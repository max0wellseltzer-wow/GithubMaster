"""recall.focus over notes kept short: a section is ranked with the definitions of the coined terms it uses written
after it, so a question that describes an idea in plain words finds the note that only names it; the passage
added to the session stays as short as it was written.

    python <GithubMaster>/loadout/kits/find/recall/recall.sugram/install.py <repo> --glossary <file> [...] [--path <file or folder> ...]
    python install.py --selftest

Installs recall.focus (its --path, its refusals), copies sugram.py to .claude/hooks/ (its docstring is the two
glossary forms it reads) and adds each --glossary, a file in the repo, to "glossary" in .claude/recall.json. A
glossary that is not a file in the repo (an absolute path or ../ outside it included), or holds no term, is refused
before anything is written; one deleted later is skipped by the hook. Why: small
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
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FOCUS = settings_merge.piece(HERE.parent / "recall.focus" / "install.py")


def terms(files: list[Path]) -> int:
    """How many terms the glossaries define, read by sugram.py with focus.py from longrun's page, nothing written."""
    if "focus" not in sys.modules:
        sys.modules["focus"] = focus = types.ModuleType("focus")
        exec(FOCUS.focus_source(), focus.__dict__)
    sys.path.insert(0, str(HERE))
    import sugram
    return len(sugram.glossary(files))


def install(repo: Path, glossaries: list[str], paths: list[str] | None = None) -> int:
    """Returns how many terms the glossaries define, after refusing a glossary not a file in the repo, or none."""
    repo = Path(repo).resolve()
    full = [(repo / g).resolve() for g in glossaries or []]
    bad = [g for g, f in zip(glossaries or [], full) if not (f.is_file() and f.is_relative_to(repo))]
    if not full or bad:
        raise SystemExit(f"REFUSED: no --glossary, or not a file in {repo}: {', '.join(bad)}. Nothing was written.")
    count = terms(full)
    if not count:
        raise SystemExit("REFUSED: no term in " + ", ".join(glossaries) + ": a glossary is `| term | meaning |` rows or"
                         " `term: x = y` lines. Nothing was written.")
    FOCUS.install(repo, paths)
    shutil.copyfile(HERE / "sugram.py", repo / ".claude" / "hooks" / "sugram.py")
    FOCUS.configure(repo, glossary=[f.relative_to(repo).as_posix() for f in full])
    return count


TICKET_18 = '## What a stackable is here (the form every one of yours must have)\n\n- One folder: `loadout/kits/<family>/<family>.<name>/` (or `guards/`, `checks/`), holding `install.py` and\n  whatever it copies into a workspace. Copy the shape of `loadout/kits/find/reads/reads.fence/install.py` (the\n  smallest) or `loadout/kits/limit/skills/skills.lang/install.py` (options, a refusal, a selftest).\n- `install.py <repo>` only adds, is safe to run twice, and refuses before it writes when something it needs is\n  missing. `install.py --selftest` proves it on a temp folder and exits 0.\n- Its docstring says what it does, why, what it costs every session (bytes read at start, hook runs), and its\n  measured numbers, or "not measured". `workshop/maps/PIECES.md` is generated from that docstring\n  (`python -B workshop/bench/benchGHM.py --map`).\n- Hooks are Python, standard library only (the checkup\'s `stdlib` check). A program a piece needs (rtk,\n  graphify) is not shipped: it is a row of the table in `loadout/README.md`, and the piece refuses without it.\n- Nothing exists twice. Before a new file, search for what already does the job; reuse `settings_merge`,\n  `fractal`, the bench. The gate: `config/checks.txt` (dupes, island, every selftest). Run its commands by\n  hand before every commit if the commit hook is not active.\n- A new folder under `loadout/kits/` is a new family: that is Max\'s decision. He has agreed to eight new ones: `index`, `recall`,\n  `route`, `budget`, `lab`, `ledger`, `sleep`, `lift` ("Max\'s answers", 6). Any other new family: ask him first.\n\n'


def selftest() -> int:
    """On GithubMaster's own words: its README as the glossary, a passage of ticket 18 that names an island."""
    import json
    import os
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    ticket = FOCUS.G.parent / "workshop" / "vaults" / "wayfinder" / "first-whole-preset" / "18-the-stackable-brief.md"
    if not ticket.is_file():   # a bench copy hides the wayfinder tickets, and its grade runs every selftest: the
        ticket = Path(tempfile.mkdtemp()) / ticket.name   # section the test needs, as ticket 18 held it (2026-11-24)
        ticket.write_text(TICKET_18, encoding="utf-8")
    (repo / "notes").mkdir()
    shutil.copyfile(ticket, repo / "notes" / ticket.name)
    outside = Path(tempfile.mkdtemp()) / "README.md"
    shutil.copyfile(FOCUS.G.parent / "README.md", outside)
    (repo / "plain.md").write_text("Plain text, no table and no coined term.\n", encoding="utf-8")
    for glossary, why in (("no-such.md", "not a file"), (str(outside), "outside the repo"), ("../" + outside.parent.name + "/README.md",
                          "outside the repo by ..'s"), ("plain.md", "with no term")):
        try:
            install(repo, [glossary], ["notes"])
            bad.append(f"a glossary {why} was accepted")
            shutil.rmtree(repo / ".claude")
        except SystemExit:
            bad += [f"an install refused for a glossary {why} wrote something"] * (repo / ".claude").exists()
    (repo / "plain.md").unlink()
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
    line.write_text("term: drift = scope creep\nterm: drift = a fact that slowly stops being true\n", encoding="utf-8")  # sutra's example
    bad += ["sutra's coined term, defined twice, did not keep both meanings"] * (
        sugram.glossary([line]).get(("drift",)) != "scope creep a fact that slowly stops being true")
    short = repo / "short.md"
    short.write_text("| Term | Meaning |\n|---|---|\n| PR | merge |\n", encoding="utf-8")  # a 5-letter definition
    bad += ["a table row with a short definition was dropped"] * (sugram.glossary([short]).get(("pr",)) != "merge")
    rows = focus.load([str(repo / "README.md")], 300)
    multi = [t for t in terms if len(t) > 1 and any(" ".join(t) in " ".join(focus.W(s[2])) for s in rows)]
    bad += ["a term of several words (memory.graph) was not given its meaning"] * (("memory", "graph") not in multi or any(
        terms[t] not in k[2] for t in multi for s, k in zip(rows, sugram.expand(rows, terms)) if " ".join(t) in " ".join(focus.W(s[2]))))
    secs = focus.load([str(repo / "notes")], 300)
    keys = sugram.expand(secs, terms)
    held = [i for i, s in enumerate(secs) if "island" in focus.W(s[2])]
    bad += ["a section that names an island was not given the island's meaning"] * any(terms[("island",)] not in keys[i][2] for i in held)
    bad += ["a section's own text was changed"] * any(not k[2].startswith(s[2]) for s, k in zip(secs, keys))
    asked = "which design stops a block of new code that uses nothing the repo had?"
    bad += ["the island's section was not ranked first by its meaning"] * (focus.rank(keys, asked)[:1] != held[:1])

    def ask() -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "recall_focus.py")], cwd=repo, capture_output=True,
                              input=json.dumps({"cwd": str(repo), "prompt": asked}), text=True, encoding="utf-8",
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
        given = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else done.stderr
        bad.extend([f"the hook failed or gave nothing: {given[-300:]}"] * bool(done.returncode or not given))
        return given
    given = ask()
    bad += ["a definition was added to the session's context, not only to the index"] * (terms[("island",)] in given)
    (repo / "README.md").rename(repo / "gone")
    (repo / "README.md").mkdir()                # the glossary gone, a folder in its place: passages still given
    ask()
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
    print(f"recall.sugram installed; {install(a.repo, a.glossary, a.path)} terms")
