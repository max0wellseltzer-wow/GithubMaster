"""The definitions most referred to here, cut to a token budget: a map made by code, no model. Standard library only.

    python .claude/hooks/defs_map.py [--tokens N] [--repo R]

The definitions are dupes_guard's (dupes.graph): graphify's graph where there is one, then a scan of every code file
it does not hold or that changed since. A name defined in COMMON files or more says nothing about any one of them
and is left out, as the start map leaves it out; so are __dunder__ and test_ names, names under 3 characters and
Python's own (`print` defined in a .tsx file is not what a call to print calls). Each name left is ranked by how many
other files refer to it: call it (`name(`), import it, or reach it through one of the repo's own modules
(`settings_merge.merge`, or `guard.index` after `import dupes_guard as guard`), in a file of the same kind as the one
that defines it or in a note. A plain word is no reference, and neither is `json.loads` or `text.strip`: what is
before the dot is not a module of the repo. The most referred to are kept, as many as fit in N tokens at
BYTES_A_TOKEN bytes a token, then printed by folder and file, a file's names in rank order.
"""

import argparse
import builtins
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(next((p for p in HERE.parents if p.name == "loadout"), HERE) / "guards" / "dupes" / "dupes.graph")])   # installed: beside it, and no folder above is asked. In GithubMaster: its piece
import dupes_guard as guard  # noqa: E402

COMMON = 3                # a name defined in this many files is in no line
BYTES_A_TOKEN = 2.18      # two maps of this repo counted by index.count (haiku, 2026-11-24): 2.18 and 2.19. Only cuts
NOTES = {".md", ".txt"}
USE = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*\(|(\w+)\.([A-Za-z_]\w*)|^\s*(?:from|import)\s+(.*)$", re.M)
ALIAS = re.compile(r"\bimport\s+(\w+)\s+as\s+(\w+)")
WORD = re.compile(r"[A-Za-z_]\w*")


def ranked(root: Path) -> list:
    """(other files that refer to it, name, the file that defines it), most referred to first."""
    guard.ROOT = Path(root).resolve()
    defined = {name: files for name, files in guard.index().items()
               if len(files) < COMMON and len(name) > 2 and not name.startswith(("__", "test_")) and name not in dir(builtins)}
    kinds = {name: {Path(file).suffix for file in files} | NOTES for name, files in defined.items()}
    naming, readable = Counter(), [path for path in guard.live() if path.suffix in guard.CODE | NOTES]
    modules = {path.stem for path in readable if path.suffix in guard.CODE}
    for path in readable:
        text = guard.read(path)
        found, ours = USE.findall(text), modules | {alias for module, alias in ALIAS.findall(text) if module in modules}
        used = {word for call, _, _, imported in found for word in WORD.findall(call + " " + imported)}
        used |= {attribute for _, before, attribute, _ in found if before in ours}
        rel = path.relative_to(guard.ROOT).as_posix()
        naming.update(name for name in used & defined.keys() if rel not in defined[name] and path.suffix in kinds[name])
    out = [(naming[name], name, sorted(files)[0]) for name, files in defined.items()]
    return sorted(out, key=lambda item: (-item[0], item[1]))


def render(entries: list, total: int) -> str:
    by_file, order = defaultdict(list), []
    for _, name, file in entries:
        order += [file] * (file not in by_file)
        by_file[file].append(name)
    lines, last = [f"DEFINITIONS MOST REFERRED TO ({len(entries)} of {total}, by how many other files refer to them):"], None
    for file in order:
        folder, _, base = file.rpartition("/")
        lines += [(folder or ".") + "/"] * (folder != last)
        lines.append(f"  {base}: " + ", ".join(by_file[file]))
        last = folder
    return "\n".join(lines)


def build(root: Path, tokens: int) -> str:
    """The longest prefix of the ranked names whose map fits the budget."""
    entries, room = ranked(root), tokens * BYTES_A_TOKEN
    low, high = 0, len(entries)
    while low < high:
        middle = (low + high + 1) // 2
        low, high = (middle, high) if len(render(entries[:middle], len(entries)).encode()) <= room else (low, middle - 1)
    return render(entries[:low], len(entries))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tokens", type=int, default=2000)
    ap.add_argument("--repo", type=Path, default=Path("."))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(build(a.repo, a.tokens))
