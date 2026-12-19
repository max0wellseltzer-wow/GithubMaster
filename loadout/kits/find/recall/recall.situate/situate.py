"""Situated sections: each section focus.py cuts carries where it sits, so a passage that never names its own topic
is still found by it. Standard library only; imported by recall_focus.py when .claude/recall.json says "situate".

    sections(paths, root) -> (secs, keys)

secs are focus.py's sections, labelled with the file's path from the root and the heading chain the section sits
under (`# A > ## B > ### C`; in a .py file the top-level def or class it is in); their text is unchanged. keys are
the same sections with that line, `path > chain`, put before the text: what they are ranked by. A long section
focus.py splits keeps its chain in every piece, as its first piece has it.

Carries the notes-for-this-branch pick (branch_notes: branch and changed-path words matched against each note's words,
most matches first, a first-line preview each, 800 bytes) from recall.firstturn (folded 2026-12-18); as a library
function it has no hook of its own, a caller wires it. Fixed in the carry: a note opening with `---` front matter
previews its first real line, not "---". Cost: none unless called.
"""

import os
import re
import sys
import types

try:
    import focus
except ImportError:      # run alone (--selftest): recall.focus's installer makes it
    focus = None

MARK = {".py": re.compile(r"^()(?:async def|def|class) +(\w+)", re.M), "": re.compile(r"^(#{1,6}) +(.+?)[ #]*$", re.M)}


def files(paths: list[str]) -> list[str]:
    """The files focus.load reads, in its order: its own walk, run with each file standing for its sections."""
    return types.FunctionType(focus.load.__code__, {**vars(focus), "sections": lambda path, _mx: [path]})(paths, 0)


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


def branch_notes(top, branch: str, changed: str = "", cap: int = 800) -> list:
    """(path, first real line) of the .md notes whose words match the words of the branch name and changed paths, most
    matches first, within cap bytes of preview. A leading `---` front-matter block is skipped for the preview."""
    terms = {w for w in re.findall(r"[a-z0-9]+", f"{branch} {changed}".lower()) if len(w) > 2}
    rows = []
    for dirpath, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if d not in {".git", ".claude", "node_modules", "archive", ".venv"}]
        for name in names:
            if not name.endswith(".md"):
                continue
            text = open(os.path.join(dirpath, name), encoding="utf-8", errors="replace").read()
            hits = len(terms & set(re.findall(r"[a-z0-9]+", text.lower())))
            lines = text.splitlines()
            if lines and lines[0].strip() == "---":
                end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), 0)
                lines = lines[end + 1:]
            first = next((l.strip("# ").strip() for l in lines if l.strip()), "")
            if hits:
                rows.append((-hits, os.path.relpath(os.path.join(dirpath, name), top).replace(os.sep, "/"), first[:120]))
    out, used = [], 0
    for _, path, first in sorted(rows):
        used += len(f"- {path}: {first}\n".encode("utf-8"))
        if used > cap:
            break
        out.append((path, first))
    return out


def selftest() -> int:
    """A markdown file and a .py file in a temporary root: each section is labelled with its path and the chain it
    sits under, its text is unchanged, and its key puts `path > chain` before that text."""
    global focus
    import tempfile
    if focus is None:
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("recall_focus_install", Path(__file__).resolve().parents[1] / "recall.focus" / "install.py")
        maker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(maker)
        focus = maker.focus_module()
    bad = []
    root = tempfile.mkdtemp(prefix="situate-")
    notes = os.path.join(root, "notes")
    os.makedirs(notes)
    with open(os.path.join(notes, "plan.md"), "w", encoding="utf-8") as out:
        out.write("# Garden\n\nintro words here\n\n## Tomatoes\n\nwater them daily\n\n### Pests\n\naphids come in june\n\n"
                  "## Beans\n\npoles go up in may\n")
    with open(os.path.join(notes, "tool.py"), "w", encoding="utf-8") as out:
        out.write("import os\n\n\nclass Shed:\n    pass\n\n\ndef rake(x):\n    return x\n")
    secs, keys = sections([notes], root)
    by = {body.strip().splitlines()[-1].strip(): (rel, chain) for rel, chain, body in secs}
    bad += [f"the sections are not labelled with their file's path from the root: {sorted({r for r, _ in by.values()})}"] * (
        {rel for rel, _ in by.values()} != {"notes/plan.md", "notes/tool.py"})
    bad += [f"a nested section's chain is wrong: {by.get('aphids come in june')}"] * (
        by.get("aphids come in june", ("", ""))[1] != "Garden > Tomatoes > Pests")
    bad += [f"a chain kept a sibling heading: {by.get('poles go up in may')}"] * (by.get("poles go up in may", ("", ""))[1] != "Garden > Beans")
    bad += [f"a .py section's chain is not its def: {by.get('return x')}"] * (by.get("return x", ("", ""))[1] != "rake")
    bad += ["a section's text was changed"] * (
        [body for _, _, body in secs] != [body for path in files([notes]) for _, _, body in focus.sections(path, 300)])
    bad += ["a key does not put `path > chain` before the section's text"] * (
        len(keys) != len(secs) or any(text not in (f"{rel} > {chain}\n{body}", f"{rel} > \n{body}")   # no chain: the label is the head
                                      for (rel, chain, body), (_, _, text) in zip(secs, keys)))
    bad += ["a section under no heading or def was not labelled with its own head"] * (
        not any(rel == "notes/tool.py" and chain == "import os" for rel, chain, _ in secs))
    bad += ["files() did not read focus.load's files in its order"] * (
        [os.path.basename(f) for f in files([notes])] != ["plan.md", "tool.py"])
    top = os.path.join(root, "repo")
    os.makedirs(top)
    with open(os.path.join(top, "a.md"), "w", encoding="utf-8") as out:
        out.write("---\nname: x\n---\n# Branch helper\nfirstturn notes live here\n")
    with open(os.path.join(top, "b.md"), "w", encoding="utf-8") as out:
        out.write("# Billing\nunrelated words only\n")
    got = branch_notes(top, "recall-firstturn")
    bad += [f"branch_notes did not name only the matching note: {got}"] * ([p for p, _ in got] != ["a.md"])
    bad += [f"a front-matter note previewed as {got[0][1]!r}, not its first real line"] * (bool(got) and got[0][1] != "Branch helper")
    for line in bad:
        print("FAIL", line)
    print("SITUATE OK" if not bad else f"SITUATE FAILED ({len(bad)})")
    return 1 if bad else 0


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]:
    sys.exit(selftest())
