"""The definitions most referred to here, cut to a token budget: a map made by code, no model. Standard library only.

    python .claude/hooks/defs_map.py [--tokens N] [--repo R]
    python .claude/hooks/defs_map.py --where NAME [--repo R]    "NAME: file" if one live file defines NAME, else nothing
    python .claude/hooks/defs_map.py --hook                     UserPromptSubmit (install.py wires it)

--where answers "which live file defines NAME": dupes_guard's index first (def, class, function at a line start),
then a module-level `NAME = ` or `NAME: T = ` line in a live .py file (the index holds no constants). It answers only
when exactly one file matches: zero or several is silent. --hook reads the prompt; when it asks where a name is
defined (`where is NAME`, `defines NAME`, or a name in backticks after those) and that name has one live file, it
adds one line of context. Any other prompt gets nothing. Nothing else in this file runs at a session's start.

The definitions are dupes_guard's (dupes.graph): the functions and classes every live code file defines at the start
of a line, read now (nested ones are left out: no other file can call them). A name defined in COMMON files or more says nothing about any one of them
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
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), HERE)
sys.path[:0] = [str(HERE), str(LOADOUT / "guards" / "dupes" / "dupes.graph"), str(LOADOUT / "kits")]   # installed, then in GithubMaster
import dupes_guard as guard  # noqa: E402

COMMON = 3                # a name defined in this many files is in no line
BYTES_A_TOKEN = 2.18      # two maps of this repo counted by index.count (haiku, 2026-11-24): 2.18 and 2.19. Only cuts
NOTES = {".md", ".txt"}
USE = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*\(|(\w+)\.([A-Za-z_]\w*)|^\s*(?:from|import)\s+(.*)$", re.M)
ALIAS = re.compile(r"\bimport\s+(\w+)\s+as\s+(\w+)")
WORD = re.compile(r"[A-Za-z_]\w*")
KIND = r"(?:(?:function|class|method|constant|variable|def)\s+)?"   # "defines the function `forms`": the name, not "function"
ASKED = re.compile(r"(?i:\bwhere\s+(?:is|are)\s+(?:the\s+)?" + KIND + r"|\bdefines?\s+(?:the\s+)?" + KIND + r")`?([A-Za-z_]\w*)`?")
STOP = {"it", "the", "this", "that", "these", "those", "there", "which", "what", "how"}   # not a name, whatever a prompt says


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


def build(root: Path, tokens: int, entries: list | None = None) -> str:
    """The longest prefix of the ranked names whose map fits the budget. `entries`: ranked(root) already made (a
    caller that builds several budgets ranks the repo once; each ranking reads every live file)."""
    entries, room = (ranked(root) if entries is None else entries), tokens * BYTES_A_TOKEN
    low, high = 0, len(entries)
    while low < high:
        middle = (low + high + 1) // 2
        low, high = (middle, high) if len(render(entries[:middle], len(entries)).encode()) <= room else (low, middle - 1)
    return render(entries[:low], len(entries))


_GRAPH: list = [None, []]     # [(graph path, its date), its nodes]: indexed() parses the graph once


def indexed(name: str) -> set:
    """guard.index().get(name), for one name: the same files, without building every name's entry. The whole index
    compiled one regex per graph node (about 6,000 here) to look up one name: 1.8 s a where-prompt, 2026-12-05.
    Here only the nodes labelled NAME, and the nodes of files whose text holds NAME, are checked."""
    graph, built, nodes = guard.ROOT / "graphify-out" / "graph.json", 0.0, []
    if graph.is_file():
        try:
            built = graph.stat().st_mtime
            key = (str(graph), built)
            if _GRAPH[0] != key:            # parsed once per graph file and date: a caller asking many names
                _GRAPH[:] = [key, json.loads(guard.read(graph) or "{}").get("nodes", [])]
            nodes = _GRAPH[1]
        except (ValueError, AttributeError, OSError):
            nodes, built = [], 0.0
    labels, texts, found = defaultdict(list), {}, set()      # source -> the names its graph nodes claim
    for node in nodes:
        label, source = str(node.get("label") or ""), str(node.get("source_file") or "").replace("\\", "/")
        label = label[:-2] if label.endswith("()") else label
        if node.get("file_type") == "code" and WORD.fullmatch(label) and not set(source.split("/")) & guard.SKIP \
                and not any(part.startswith(".") for part in source.split("/")):
            labels[source].append(label)

    def text(source: str) -> str:
        if source not in texts:
            texts[source] = guard.read(guard.ROOT / source)
        return texts[source]

    found |= {source for source, names in labels.items() if name in names and guard.defined(name, text(source))}
    for path in guard.live():
        if path.suffix not in guard.CODE:
            continue
        rel = path.relative_to(guard.ROOT).as_posix()
        body = texts.get(rel) if rel in texts else guard.read(path)
        if name not in body:
            continue
        held = any(guard.defined(label, text(rel)) for label in labels.get(rel, ()))
        if (not held or path.stat().st_mtime > built) and name in guard.TOP.findall(body):
            found.add(rel)
    return found


def where(root: Path, name: str) -> list:
    """The live files that define NAME, sorted: dupes_guard's index (def, class, function at a line start, graph
    first), else a module-level `NAME = ` or `NAME: T = ` line in a live .py file. Nothing for a name that is not a
    plain word of 3 characters or more."""
    if len(name) < 3 or not WORD.fullmatch(name):
        return []
    guard.ROOT = Path(root).resolve()
    files = sorted(indexed(name))
    if not files:
        pattern = re.compile(r"^" + re.escape(name) + r"\s*(?::[^=\n]+)?=", re.M)
        files = sorted(path.relative_to(guard.ROOT).as_posix() for path in guard.live()
                       if path.suffix == ".py" and pattern.search(guard.read(path)))
    return files


def lone(root: Path, name: str) -> str:
    """The one live file that defines NAME, or "". Zero or several is silent: the model searches as it does now."""
    files = where(root, name)
    return files[0] if len(files) == 1 else ""


def hook_main() -> None:
    """UserPromptSubmit: a prompt that asks where a name is defined gets one line naming its one live file."""
    import hookkit

    def reply(ev: dict):
        asked = ASKED.search(hookkit.prompt(ev))
        name = asked.group(1) if asked else ""
        file = lone(hookkit.root(ev), name) if name and name not in STOP else ""
        if not file:
            return None
        return hookkit.context("UserPromptSubmit",
                               f"defs.where: {name} is defined in {file} (live code; answer from this, no search)")
    hookkit.run(reply)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tokens", type=int, default=2000)
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--where", metavar="NAME", help="which live file defines NAME; prints nothing unless exactly one")
    ap.add_argument("--hook", action="store_true", help="the UserPromptSubmit hook (reads the event from stdin)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.hook:
        hook_main()
    elif a.where is not None:
        file = lone(a.repo, a.where)
        if file:
            print(f"{a.where}: {file}")
    else:
        print(build(a.repo, a.tokens))
