"""Pairs up notes that say the same thing: 5-word runs shared by two notes, Jaccard 0.6 or more.

    python -S -B dupe.py [repo]           each pair, its score and the line counts of both; nothing when none
    python -S -B dupe.py --keys [repo]    one line a key two notes give different numbers for (nothing when none)
    python -S -B dupe.py --links [repo] [--root index.md]   unreachable notes and dead links (see below)
    python -S -B dupe.py --selftest       proves it on a temp folder; exit 0 means it works

A pair whose bodies each hold a number the other lacks is marked "numbers differ": not a copy, or one is out of date.

Card 209 (recall.dupe), bred from memory.recipes (the same instructions written again by hand) x recall.seen (what
was read already): shingles catch a near copy that a plain diff misses. Words are lower-case runs of letters and
digits; a note's shingles are its 5-word runs; two notes pair when shared shingles over all shingles is 0.6 or more.
A copy with one word renamed throughout breaks most runs (0.27 on the selftest's note): a pair at 0.2 or more is also
paired when its normalized compression distance (zlib, both under 30 KB) is 0.35 or less, scored 1 minus that distance.
Carries the different-numbers-for-one-key check (--keys) from recall.contradict (folded 2026-12-18).
Carries unreachable notes from recall.orphan and dead links from recall.stale (folded 2026-12-18).
--links: the root is --root FILE, else memory/MEMORY.md or memory/index.md or index.md under the repo; a note in the
root's folder that no walk from the root reaches is listed "orphan" (CLAUDE.md and AGENTS.md, which are read without a
link, are not; nor is anything in a folder whose name starts with a dot); with no root it says so and lists no orphans. A
markdown link to a .md file that is not on disk, or a wikilink to no note's stem, is listed "dead" (http links skipped).
Read only. Cost every session: 0 at start; it runs when someone runs it. Measured: not measured.
"""

from __future__ import annotations

import math
import re
import subprocess
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path

HEAD = re.compile(r"\A\ufeff?---\r?\n.*?\n---\r?\n", re.S)
LOADED = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md"}      # read at start by themselves: no link leads there
SIZE, SAME = 5, 0.6
NEAR, NCD, WINDOW = 0.2, 0.35, 30000   # a renamed twin: shingles 0.2+ and compression distance 0.35 or less


def dupe_ncd(a: str, b: str) -> float:
    """Normalized compression distance (Cilibrasi and Vitanyi 2005): 0 the same text, about 1 nothing shared."""
    x, y = a.encode(), b.encode()
    cx, cy = len(zlib.compress(x, 9)), len(zlib.compress(y, 9))
    return (len(zlib.compress(x + y, 9)) - min(cx, cy)) / max(cx, cy, 1)
VALUE = re.compile(r"^\s*[-*]?\s*([A-Za-z][\w .\-/]{0,40}?)\s*(?::|=)\s*(-?\d+(?:\.\d+)?)\b")
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def dupe_files(root: Path) -> list[Path]:
    return sorted((p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts)
                   and not any(part.startswith(".") for part in p.relative_to(root).parts[:-1])),
                  key=lambda p: p.as_posix())             # one order everywhere: Windows sorts paths without case


def dupe_words(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(words[i:i + SIZE]) for i in range(len(words) - SIZE + 1)}


def numbers_apart(a: str, b: str) -> tuple[list[str], list[str]] | None:
    """The numbers each note's body holds and the other lacks, when both have one: then they are not copies of one fact
    (pull request 12 and 13 paired at 0.64), or one is out of date. None otherwise. The head is left out: its dates
    always differ. Graphiti refuses to merge two names whose numbers conflict (graphiti_core dedup_helpers, Apache-2.0)."""
    x, y = (set(re.findall(r"\d+(?:\.\d+)*", HEAD.sub("", text))) for text in (a, b))
    return (sorted(x - y), sorted(y - x)) if x - y and y - x else None


def could_pair(sets: list[set]) -> list[set[int]]:
    """For each note, the later notes that can reach NEAR with it: every other pair is left out unread. Two sets that
    share a fifth of their union share one of the rarest four fifths of each, so only those are looked up (6,500
    notes: from over three minutes to seconds, the same pairs)."""
    count = Counter(run for runs in sets for run in runs)
    seen: dict = {}
    out: list[set[int]] = [set() for _ in sets]
    for j, runs in enumerate(sets):
        rare = sorted(runs, key=lambda run: (count[run], run))[:len(runs) - math.ceil(NEAR * len(runs)) + 1]
        for run in rare:
            if count[run] > 1:
                for i in seen.setdefault(run, []):
                    if min(len(sets[i]), len(runs)) >= NEAR * max(len(sets[i]), len(runs)):
                        out[i].add(j)
                seen[run].append(j)
    return out


def dupe_pairs(root: Path) -> list[tuple[float, str, str, int, int]]:
    """(score, note a, note b, lines in a, lines in b) for each pair at or above SAME, closest first."""
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in dupe_files(root)}
    sets = {p: dupe_words(t) for p, t in texts.items()}
    out, names = [], list(texts)
    for i, near in enumerate(could_pair([sets[p] for p in names])):
        for j in sorted(near):
            first, second = names[i], names[j]
            shared = len(sets[first] & sets[second])
            score = shared / (len(sets[first]) + len(sets[second]) - shared)
            if NEAR <= score < SAME and max(len(texts[first]), len(texts[second])) < WINDOW:   # zlib sees 32 KB back
                far = dupe_ncd(texts[first], texts[second])
                score = round(1 - far, 2) if far <= NCD else score         # a renamed twin scores 1 - its distance
            if score >= SAME:
                out.append((round(score, 2), first.relative_to(root).as_posix(), second.relative_to(root).as_posix(),
                            len(texts[first].splitlines()), len(texts[second].splitlines())))
    return sorted(out, reverse=True)


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    body = ("always run the cache check before the first read of a session and write the result into the "
            "working notes so that the next session does not repeat the same search again")
    (root / "a.md").write_text(body + "\n", encoding="utf-8")
    (root / "copy.md").write_text(body + " and then tell the owner\n", encoding="utf-8")
    (root / "other.md").write_text("bread needs flour water salt yeast and an oven heated to two hundred\n",
                                   encoding="utf-8")
    pairs = dupe_pairs(root)
    bad = ["the planted near copy was not paired, or another pair was"] * (
        [(p[1], p[2]) for p in pairs] != [("a.md", "copy.md")])
    bad += ["the score for the planted copy is under 0.6"] * bool(not pairs or pairs[0][0] < SAME)
    root2 = Path(tempfile.mkdtemp())
    note = ("Run the cache check before the first read of a session. The cache check reads the cache folder and writes "
            "what the cache holds into the working notes. When the cache is stale the check says so and the session "
            "clears the cache before it reads again. A session that skips the cache check pays for the same read "
            "twice, and the cache grows until the next clean.")
    (root2 / "cache.md").write_text(note + "\n", encoding="utf-8")
    (root2 / "store.md").write_text(note.replace("cache", "store") + "\n", encoding="utf-8")   # one word renamed
    (root2 / "lint.md").write_text("Run the lint check before the first commit of a session. It reads the config folder "
                                   "and writes what it found into the log. When a rule is broken the check says so and "
                                   "the session fixes the file before it commits.\n", encoding="utf-8")
    bad += ["a copy with one word renamed was not paired, or a same-style note was"] * (
        [(p[1], p[2]) for p in dupe_pairs(root2)] != [("cache.md", "store.md")])
    bad += ["an empty folder paired something"] * bool(dupe_pairs(Path(tempfile.mkdtemp())))
    notes = {"p12.md": f"---\ndate: 2026-01-01\n---\n{body} of pull request 12\n",
             "p13.md": f"---\ndate: 2026-02-02\n---\n{body} of pull request 13\n"}
    bad += ["two notes with different numbers were not told apart"] * (numbers_apart(*notes.values()) != (["12"], ["13"]))
    bad += ["numbers in the head, or on one side only, told notes apart"] * bool(
        numbers_apart(notes["p12.md"], notes["p12.md"].replace("2026-01-01", "2026-03-03")) or numbers_apart(body, body + " 7"))
    root5 = Path(tempfile.mkdtemp())
    for name, text in notes.items():
        (root5 / name).write_text(text, encoding="utf-8")
    said = subprocess.run([sys.executable, "-S", "-B", __file__, str(root5)], capture_output=True, text=True).stdout
    bad += [f"the pair was printed as a plain copy: {said!r}"] * ("numbers differ: 12 | 13" not in said)
    root3 = Path(tempfile.mkdtemp())
    (root3 / "a.md").write_text("# a\nbudget: 500\n", encoding="utf-8")
    (root3 / "b.md").write_text("- Budget = 800\nbudget: 500\n", encoding="utf-8")
    (root3 / "c.md").write_text("2026-01-01|row|x|1>2|why\nplain text\n", encoding="utf-8")
    found = dupe_keys(root3)
    bad += ["--keys: the budget conflict was not found with both values"] * (sorted(found.get("budget", {})) != ["500", "800"] or len(found) != 1)
    (root3 / "b.md").write_text("- Budget = 500\n", encoding="utf-8")
    bad += ["--keys: an agreeing pair was reported"] * bool(dupe_keys(root3))
    root4 = Path(tempfile.mkdtemp())
    (root4 / "memory").mkdir()
    (root4 / "memory" / "MEMORY.md").write_text("- [a](a.md)\n", encoding="utf-8")
    (root4 / "memory" / "a.md").write_text("see [[b]] and [x](gone.md) and [web](http://x.io/y.md)\n", encoding="utf-8")
    (root4 / "memory" / "b.md").write_text("end\n", encoding="utf-8")
    (root4 / "memory" / "c.md").write_text("nobody links me\n", encoding="utf-8")
    got = dupe_links(root4)
    bad += ["--links: the unreachable note was not the only orphan"] * (got["orphans"] != ["memory/c.md"])
    bad += ["--links: the dead link was not the only one"] * (got["dead"] != [("memory/a.md", "gone.md")])
    bad += ["--links: a named root was ignored"] * (dupe_links(root4, "memory/a.md")["orphans"] != ["memory/MEMORY.md", "memory/c.md"])
    (root4 / "memory" / "MEMORY.md").unlink()
    (root4 / "index.md").write_text("[a](memory/a.md)\n", encoding="utf-8")
    (root4 / ".pytest_cache").mkdir()
    for name in (".pytest_cache/README.md", "CLAUDE.md"):
        (root4 / name).write_text("nobody links me either\n", encoding="utf-8")
    bad += [f"--links: a tool's cache or CLAUDE.md was called an orphan: {dupe_links(root4)['orphans']}"] * any(
        "pytest" in name or "CLAUDE" in name for name in dupe_links(root4)["orphans"])
    (root4 / "index.md").unlink()
    got = dupe_links(root4)
    bad += ["--links: a missing root flagged notes, or did not say so"] * (got["orphans"] or not got["noroot"])
    for item in bad:
        print("  " + item)
    print("recall.dupe FAILED" if bad else "recall.dupe OK")
    return 1 if bad else 0


def dupe_keys(root: Path) -> dict[str, dict[str, list[str]]]:
    """key -> {number: ["note:line", ...]} for each `key: number` / `key = number` line whose number differs between notes."""
    seen: dict[str, dict[str, list[str]]] = {}
    for note in dupe_files(root):
        rel = note.relative_to(root).as_posix()
        for at, line in enumerate(note.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            hit = VALUE.match(line)
            if hit:
                where = seen.setdefault(hit.group(1).strip().lower(), {}).setdefault(hit.group(2), [])
                where.append(rel + ":" + str(at))
    return dict(sorted((k, v) for k, v in seen.items() if len(v) > 1))


MDLINK = re.compile(r"\]\(([^)\s#]+\.md)(?:#[^)]*)?\)|\[\[([^\]|#]+)")


def dupe_links(root: Path, top: str = "") -> dict:
    """{"orphans": [...], "dead": [(note, target)], "noroot": bool} over the notes under root."""
    notes = dupe_files(root)
    stems = {p.stem for p in notes}
    out_links: dict[Path, set[str]] = {}
    dead: list[tuple[str, str]] = []
    for note in notes:
        names: set[str] = set()
        for hit in MDLINK.finditer(note.read_text(encoding="utf-8", errors="replace")):
            path, wiki = hit.group(1), hit.group(2)
            if path and "://" not in path:
                names.add(Path(path).stem)
                if not ((note.parent / path).is_file() or (root / path.lstrip("/")).is_file()):
                    dead.append((note.relative_to(root).as_posix(), path))
            elif wiki:
                names.add(Path(wiki.strip()).stem)
                if Path(wiki.strip()).stem not in stems:
                    dead.append((note.relative_to(root).as_posix(), "[[" + wiki.strip() + "]]"))
        out_links[note] = names
    start = (root / top) if top else next((root / c for c in ("memory/MEMORY.md", "memory/index.md", "index.md")
                                          if (root / c).is_file()), None)
    if start is None or not start.is_file():
        return {"orphans": [], "dead": dead, "noroot": True}
    by_stem: dict[str, list[Path]] = {}
    for note in notes:
        by_stem.setdefault(note.stem, []).append(note)
    seen, todo = {start}, [start]
    while todo:
        for stem in out_links.get(todo.pop(), ()):
            for hit in by_stem.get(stem, ()):
                if hit not in seen:
                    seen.add(hit)
                    todo.append(hit)
    # sorted as text: Windows orders paths without case, so MEMORY.md came after c.md there
    orphans = sorted(n.relative_to(root).as_posix() for n in notes if n not in seen and n.name not in LOADED and start.parent in (n.parent, *n.parents))
    return {"orphans": orphans, "dead": dead, "noroot": False}


def main(argv: list[str]) -> int:
    keys = "--keys" in argv
    if "--links" in argv:
        top = ""
        if "--root" in argv:
            top = argv[argv.index("--root") + 1]
            argv = [a for a in argv if a != top]
        argv = [a for a in argv if a not in ("--links", "--root")]
        found = dupe_links(Path(argv[1] if len(argv) > 1 else ".").resolve(), top)
        if found["noroot"]:
            print("no root index found (give --root FILE): orphans not checked")
        for note in found["orphans"]:
            print("orphan  " + note)
        for note, target in found["dead"]:
            print(f"dead  {note} -> {target}")
        return 0
    argv = [a for a in argv if a != "--keys"]
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    if keys:
        for key, found in sorted(dupe_keys(root).items()):
            print(f"{key}: " + "  vs  ".join(f"{n} at {', '.join(where)}" for n, where in found.items()))
        return 0
    for score, first, second, lines_a, lines_b in dupe_pairs(root):
        apart = numbers_apart(*((root / name).read_text(encoding="utf-8", errors="replace") for name in (first, second)))
        print(f"{score}  {first} ({lines_a} lines)  {second} ({lines_b} lines)"
              + (f"  numbers differ: {' '.join(apart[0][:3])} | {' '.join(apart[1][:3])}" if apart else ""))
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
