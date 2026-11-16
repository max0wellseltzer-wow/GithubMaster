"""Refuse a second copy of something the repo already has. Installed by dupes.graph as
.claude/hooks/dupes_guard.py. Standard library only. There is no retry: the only way past a refusal is a
line in config/twins-allowed.txt, which sessions cannot write.

  PreToolUse Write/Edit/MultiEdit   refuses, before the write:
      a new file that is a version of an existing one      settings_merge_v2.py, guard_new.py, old_seed.py
      a new file with an existing file's words reordered   merge_settings.py beside settings_merge.py
      a new function or class that is a version of one     guard_edit2, guard_edit_fixed, new_guard_edit
      a new function or class whose name exists elsewhere  only names of two words or more: `guard_edit`
                                                           is specific, `load` or `main` is not
  Stop   refuses to end while a function added since the last commit has the same body as another
         function under a different name (Python). After MAX_BLOCKS refusals in one session it lets go,
         because the copy may be another session's uncommitted work and a hook must not loop forever.
  --audit   every clone pair and twin name in the repo, for Max.     --added   names new since the last commit.
  --selftest

What exists is read from graphify's graph (every language it parses) and checked against the file itself,
plus a fresh scan of files changed since the graph was built. What it cannot catch, stated: the same idea
written again with new names and new code. The session-start map (graphify.base+map) is what covers that.
"""

from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # .claude/hooks/dupes_guard.py -> the repo root
ALLOWED = "config/twins-allowed.txt"
SKIP = {"archived", "archive", "90-archive", "node_modules", "graphify-out", "scratch", "__pycache__", "venv", "dist", "build", "vendor"}
CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".rb", ".cs", ".swift", ".php"}
TOP = re.compile(r"^(?:export\s+)?(?:async\s+)?(?:def|class|function|func|fn)\s+([A-Za-z_]\w*)", re.M)
VERSION = r"v?\d+|new|old|copy|final|fixed|backup|bak|tmp|temp|alt|draft"
TAIL = re.compile(r"(?:[_\-. ]?(?:" + VERSION + r"))+$", re.I)
LEAD = re.compile(r"^(?:(?:" + VERSION + r"|my)[_\-])+", re.I)
MIN_NODES = 40        # a function body smaller than this is too short to call a copy
MAX_BLOCKS = 3


def sequence(name: str) -> tuple:
    return tuple(w.lower() for w in re.findall(r"[A-Za-z][a-z]*|\d+", name.replace("_", " ")))


def words(name: str) -> tuple:
    return tuple(sorted(sequence(name)))


def reordered(name: str, others) -> list:
    """Names made of the same words in another order. `EdgeKind` beside `edge_kind` is a type and its
    accessor, not a twin, so the same order in another style does not count."""
    return sorted(other for other in others if other != name and sequence(other) != sequence(name))


def unversioned(name: str) -> str:
    return LEAD.sub("", TAIL.sub("", name)) or name


def version_of(name: str, known) -> str:
    """The existing name this one is a version of, or ''. A number on the end always counts (`load2`,
    `parse_v2`). A word on the end counts only when what is left is specific: `guard_edit_new` is a second
    `guard_edit`, but `allowed_new` is not a second `allowed`."""
    base = unversioned(name)
    if base == name or base not in known:
        return ""
    return base if len(words(base)) > 1 or re.sub(r"[_\-]?v?\d+$", "", name, flags=re.I) == base else ""


def allowed(*names: str) -> bool:
    path = ROOT / ALLOWED
    patterns = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")] if path.is_file() else []
    return any(fnmatch.fnmatch(name, pattern) for name in names for pattern in patterns)


def live() -> list[Path]:
    out = []
    for root, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        out += [Path(root) / name for name in names]
    return out


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def defined(name: str, text: str) -> bool:
    return bool(re.search(r"\b(?:def|class|function|func|fn)\s+" + re.escape(name) + r"\b", text))


def index() -> dict[str, set]:
    """name -> the live files that define it. The graph first, then every code file newer than the graph."""
    found: dict[str, set] = defaultdict(set)
    graph, built = ROOT / "graphify-out" / "graph.json", 0.0
    if graph.is_file():
        built = graph.stat().st_mtime
        for node in json.loads(read(graph) or "{}").get("nodes", []):
            label, source = str(node.get("label") or ""), str(node.get("source_file") or "").replace("\\", "/")
            name = label[:-2] if label.endswith("()") else label
            if node.get("file_type") == "code" and re.fullmatch(r"[A-Za-z_]\w*", name) \
                    and not set(source.split("/")) & SKIP and not any(p.startswith(".") for p in source.split("/")) \
                    and defined(name, read(ROOT / source)):
                found[name].add(source)
    for path in live():
        if path.suffix in CODE and path.stat().st_mtime > built:
            for name in TOP.findall(read(path)):
                found[name].add(path.relative_to(ROOT).as_posix())
    return found


def refuse(what: str, existing: str, key: str) -> int:
    print(f"REFUSED (dupes.graph): {what} already exists as {existing}. Use it, extend it, or move it to where "
          f"both callers can reach it. Do not rename your way around this. A deliberate twin is Max's decision: "
          f"he adds `{key}` to {ALLOWED}.", file=sys.stderr)
    return 2


def before_write(event: dict) -> int:
    tool, given = event.get("tool_input") or {}, event.get("tool_name")
    target = Path(tool.get("file_path") or "")
    if given not in ("Write", "Edit", "MultiEdit") or not tool.get("file_path"):
        return 0
    try:
        rel = target.resolve().relative_to(ROOT)
    except ValueError:
        return 0
    if set(rel.parts) & SKIP or any(part.startswith(".") for part in rel.parts):
        return 0
    stem = target.stem
    if not target.exists() and not allowed(stem, target.name, rel.as_posix()):
        for other in live():
            if other.suffix != target.suffix or other.stem == stem:
                continue
            versioned = unversioned(stem) != stem and unversioned(stem) == other.stem
            shuffled = len(words(stem)) > 1 and words(stem) == words(other.stem)
            if versioned or shuffled:
                return refuse(f"`{rel.as_posix()}`: this file", f"`{other.relative_to(ROOT).as_posix()}`", stem)
    if target.suffix not in CODE:
        return 0
    text = given == "Write" and tool.get("content") or "\n".join(
        [tool.get("new_string") or ""] + [edit.get("new_string") or "" for edit in tool.get("edits") or []])
    here = read(target) if target.exists() else ""
    new = [name for name in dict.fromkeys(TOP.findall(text or ""))
           if not defined(name, here) and not name.startswith("__") and not name.startswith("test_") and not allowed(name)]
    if not new:
        return 0
    known = index()
    by_words = defaultdict(set)
    for name in known:
        by_words[words(name)].add(name)
    for name in new:
        base = version_of(name, known)
        if base:
            return refuse(f"`{name}`: `{base}`", f"`{sorted(known[base])[0]}`", name)
        if len(words(name)) < 2:
            continue
        elsewhere = sorted(known.get(name, set()) - {rel.as_posix()})
        if elsewhere:
            return refuse(f"`{name}`", f"`{elsewhere[0]}`", name)
        twin = reordered(name, by_words[words(name)])
        if twin:
            return refuse(f"`{name}`: the same words as `{twin[0]}`, which", f"`{sorted(known[twin[0]])[0]}`", name)
    return 0


def bodies(text: str) -> dict[str, str]:
    """function name -> a fingerprint of its body that ignores the names of variables and arguments."""
    out = {}
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            module = ast.Module(body=body, type_ignores=[])
            parts = list(ast.walk(module))
            if len(parts) < MIN_NODES:
                continue
            for part in parts:
                if isinstance(part, ast.Name):
                    part.id = "_"
                elif isinstance(part, ast.arg):
                    part.arg = "_"
            out[node.name] = hashlib.sha1(ast.dump(module).encode()).hexdigest()
    return out


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def added() -> dict[tuple, str]:
    """(file, function) -> fingerprint, for every Python function that is not in the last commit."""
    out = {}
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        rel = line[3:].strip().strip('"').split(" -> ")[-1]
        if not rel.endswith(".py") or set(rel.split("/")) & SKIP or any(p.startswith(".") for p in rel.split("/")):
            continue
        before = bodies(git("show", "HEAD:" + rel)) if line[:2] != "??" else {}
        out.update({(rel, name): mark for name, mark in bodies(read(ROOT / rel)).items() if name not in before})
    return out


def clones(only_new: bool = True) -> list[tuple]:
    new = added() if only_new else None
    if only_new and not new:
        return []
    marks = defaultdict(list)
    for path in live():
        if path.suffix == ".py":
            rel = path.relative_to(ROOT).as_posix()
            for name, mark in bodies(read(path)).items():
                marks[mark].append((rel, name))
    out = []
    for mark, places in marks.items():
        names = {name for _, name in places}
        if len(places) > 1 and len(names) > 1 or len({rel for rel, _ in places}) > 1:
            fresh = [place for place in places if new is None or place in new]
            for place in fresh[:1]:
                other = next(p for p in places if p != place)
                if not allowed(place[1], other[1]):
                    out.append((place, other))
    return out


def stop(event: dict) -> int:
    found = clones()
    if not found:
        return 0
    state = ROOT / ".git" / "dupes-blocks.json"
    counts = json.loads(read(state) or "{}") if state.is_file() else {}
    session = str(event.get("session_id") or "?")
    counts[session] = counts.get(session, 0) + 1
    if state.parent.is_dir():
        state.write_text(json.dumps({session: counts[session]}), encoding="utf-8")
    if counts[session] > MAX_BLOCKS:
        return 0
    for (rel, name), (other_rel, other_name) in found:
        print(f"REFUSED TO END (dupes.graph): `{name}` in {rel} has the same body as `{other_name}` in {other_rel}. "
              f"Call the existing one and delete the copy. If you did not write it, leave it and tell Max.",
              file=sys.stderr)
    return 2


def audit() -> int:
    known, by_words = index(), defaultdict(set)
    for name in known:
        by_words[words(name)].add(name)
    for name, files in sorted(known.items()):
        if len(files) > 1 and len(words(name)) > 1:
            print(f"same name   {name}: {', '.join(sorted(files))}")
        if version_of(name, known):
            print(f"version of  {name} ({sorted(files)[0]}) -> {version_of(name, known)} ({sorted(known[version_of(name, known)])[0]})")
    for key, names in sorted(by_words.items()):
        if len(key) > 1 and any(reordered(name, names) for name in names):
            print(f"same words  {', '.join(sorted(names))}")
    for (rel, name), (other_rel, other_name) in clones(only_new=False):
        print(f"same body   {name} ({rel}) = {other_name} ({other_rel})")
    return 0


def selftest() -> int:
    import tempfile
    global ROOT
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        body = "    out = []\n    for item in items:\n        if item.ok and item.size > 3:\n            out.append((item.name, item.size * 2))\n    total = sum(size for _, size in out)\n    return sorted(out), total\n"
        (ROOT / "a").mkdir()
        (ROOT / "config").mkdir()
        (ROOT / "a/settings_merge.py").write_text("def guard_edit(items):\n" + body + "\ndef load(x):\n    return x\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=ROOT, capture_output=True)

        def write(rel, content, tool="Write"):
            key = "content" if tool == "Write" else "new_string"
            return before_write({"tool_name": tool, "tool_input": {"file_path": str(ROOT / rel), key: content}})

        cases = [("the same specific name in another file", write("b/other.py", "def guard_edit():\n    pass\n"), 2),
                 ("a versioned file", write("a/settings_merge_v2.py", "x = 1\n"), 2),
                 ("a file with the words reordered", write("b/merge_settings.py", "x = 1\n"), 2),
                 ("a versioned function", write("b/other.py", "def guard_edit_new():\n    pass\n"), 2),
                 ("a versioned function, prefix form", write("b/other.py", "def new_guard_edit():\n    pass\n"), 2),
                 ("the words reordered in a function", write("b/other.py", "def edit_guard():\n    pass\n"), 2),
                 ("a one-word name with a word on the end", write("b/other.py", "def load_new(y):\n    return y\n"), 0),
                 ("a one-word name with a number on the end", write("b/other.py", "def load2(y):\n    return y\n"), 2),
                 ("a class named like a function, same word order", write("b/other.py", "class GuardEdit:\n    pass\n"), 0),
                 ("a one-word name that exists", write("b/other.py", "def load(y):\n    return y\n"), 0),
                 ("an edit of the function where it lives",
                  write("a/settings_merge.py", "def guard_edit(items):\n    return 1\n", "Edit"), 0),
                 ("something new", write("b/report.py", "def write_report(rows):\n    return rows\n"), 0),
                 ("the same file name in another folder", write("b/settings_merge.py", "y = 2\n"), 0)]
        (ROOT / ALLOWED).write_text("guard_edit\n", encoding="utf-8")
        cases.append(("a twin Max allowed", write("b/other.py", "def guard_edit():\n    pass\n"), 0))
        (ROOT / ALLOWED).unlink()
        (ROOT / "b").mkdir()
        (ROOT / "b/other.py").write_text("def pick_rows(things):\n" + body.replace("item", "thing"), encoding="utf-8")
        cases.append(("a copied body under another name, at Stop", stop({"session_id": "s"}), 2))
        (ROOT / "b/other.py").write_text("def pick_rows(things):\n    return things\n", encoding="utf-8")
        cases.append(("the copy removed, at Stop", stop({"session_id": "s"}), 0))
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DUPES GUARD " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    if "--audit" in sys.argv:
        return audit()
    if "--added" in sys.argv:
        print("\n".join(f"{rel}: {name}" for rel, name in sorted(added())) or "(no new Python function since the last commit)")
        return 0
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    return stop(event) if "--stop" in sys.argv else before_write(event)


if __name__ == "__main__":
    sys.exit(main())
