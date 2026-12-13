"""recall.focus with situated sections: each section is ranked with the line that says where it sits (its path, the
heading chain above it, the def or class it is in), and is added under that line, so a passage that never names
its own topic is still found by the words of its file and headings.

    python <GithubMaster>/loadout/kits/find/recall/recall.situate/install.py <repo> [--path <file or folder> ...]
    python install.py --selftest

Installs recall.focus (its --path, its refusals, its hook), copies situate.py to .claude/hooks/ (its docstring is how the
line is made, by code, no model) and sets "situate" in .claude/recall.json. Why: Anthropic's Contextual Retrieval
(source 13 of ticket 18) cut retrieval failures by putting a situating line before each chunk; this is that line
made by code, not by a model.
Cost every session: nothing at start; recall.focus's one script a prompt. Each added passage's label grows by its
path and heading chain (a few to some tens of tokens) inside the same budget.
Quality floor (the card, written before the test): on a blind set, fewer misses than bare chunks.
Kill test: not fewer.

Seen on real data, 2026-11-24, focus.py's sections, budget 1,350, a miss = the passage a question was written from
is not in the built context. 72 questions written by haiku, each from one passage of a file it read whole:
on the 22 handoff notes of Max's brain repo (36 questions, recall.focus's set) 7 misses bare and 7 situated, no
question changed sides; on GithubMaster's loadout/, code and docs (36), at 6df6e94 12 bare and 9 situated, 4 found
only situated and 1 only bare (re-run later on 1,523 sections of a grown loadout/: 15 bare, 11 situated). Together
at 6df6e94 16 misses against 19: fewer, so the floor is met, but on 5 one-way questions, under the 6 longrun asks
before a method is called better. The passage ranked first: 31 misses situated against
32 bare. Not measured: a reader's answers, a bench row.
Safe to run again.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FOCUS = settings_merge.piece(HERE.parent / "recall.focus" / "install.py")


def install(repo: Path, paths: list[str] | None = None) -> dict:
    FOCUS.install(repo, paths)
    shutil.copyfile(HERE / "situate.py", Path(repo).resolve() / ".claude" / "hooks" / "situate.py")
    return FOCUS.configure(repo, situate=True)


def selftest() -> int:
    """On two real files of GithubMaster: its README and settings_merge.py."""
    import json
    import os
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / "notes").mkdir()
    for source in (FOCUS.G.parent / "README.md", FOCUS.G / "settings_merge.py"):
        shutil.copyfile(source, repo / "notes" / source.name)
    install(repo, ["notes"])
    conf = install(repo, ["notes"])
    bad += ["installed twice, recall.json is not one path with situate on"] * (conf != {"paths": ["notes"], "situate": True})
    sys.path[:0] = [str(repo / ".claude" / "hooks")]
    import focus
    import situate
    files = [str(repo / "notes")]
    secs, keys = situate.sections(files, repo)
    bad += ["a section's text was changed"] * ([s[2] for s in secs] != [s[2] for s in focus.load(files, 300)])
    bad += ["a key is not its path and chain before the text"] * any(not (k[2].startswith(s[0] + " > ") and k[2].endswith(s[2]))
                                                                      for s, k in zip(secs, keys))
    where = {s[2].strip().split("\n")[0]: s[1] for s in secs}
    bad += ["README's last section is not under `GithubMaster > GithubMaster guards itself`"] * (
        where.get("## GithubMaster guards itself") != "GithubMaster > GithubMaster guards itself")
    bad += ["settings_merge.py's owner() is not situated by its name"] * (where.get("def owner() -> str:") != "owner")
    cont = [s for s in secs if "(cont.)" in s[2].split("\n")[0]]
    bad += ["a split section's later piece lost its chain"] * (not cont or any(" > " not in s[1] for s in cont))
    done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "recall_focus.py")], cwd=repo / "notes",
                          input=json.dumps({"cwd": str(repo / "notes"), "prompt": "what does owner() return: GHM_OWNER, the line name_owner() wrote, or NOBODY"}),
                          capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
    given = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else done.stderr
    bad += [f"the hook did not add owner() under its situated label: {given[-300:]}"] * ("[notes/settings_merge.py | owner]" not in given)
    for item in bad:
        print("  " + item)
    print("RECALL SITUATE FAILED" if bad else f"RECALL SITUATE OK ({len(secs)} real sections situated, text unchanged)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--path", action="append", metavar="PATH", help="a memory file or folder in the repo; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("recall.situate installed; recall.focus searches " + ", ".join(install(a.repo, a.path)["paths"]))
