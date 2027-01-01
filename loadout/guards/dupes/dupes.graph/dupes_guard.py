"""Refuse a second copy of something the repo already has, before it is written. Installed by dupes.graph
as .claude/hooks/dupes_guard.py. Standard library only. There is no retry: the only way past a refusal is
a line in config/twins-allowed.txt, which sessions cannot write.

  PreToolUse Write/Edit/MultiEdit   refuses:
      a new file that is a version of an existing one      settings_merge_v2.py, guard_new.py, old_seed.py
      a new file with an existing file's words reordered   merge_settings.py beside settings_merge.py
      a new folder that is a version of the one beside it  engine_v2/, core-rebuild/, new_engine/
      a new function or class that is a version of one     guard_edit2, guard_edit_fixed, new_guard_edit
      a new function or class whose name exists elsewhere  only names of two words or more: `guard_edit`
                                                           is specific, `load` or `main` is not
    asks once about a new folder (Max, 2026-12-26: "You do not get to make new folders before checking if a fitting
    enough folder already exists"), made by a write or by mkdir: refused with the existing folders that fit it best;
    sent again, it is made.
    asks once, the same way, about a new command or environment variable that shares words with one the repo has, and a
    package a manifest did not list (npm, cargo, uv... `add`, or an edit of the manifest): refused with what exists.
    and, when a new file is allowed, tells the session which existing files share its words, so it reads them before it
    writes the same thing under new names. A hint, not a refusal: a refused file would have to be written out twice.
    All of it is this script comparing names: no model is asked, and with nothing to show it says nothing.
  twin_workspace(folder)   for a start: a new workspace that is a version of the folder beside it
                           (autotrade.2 beside Autotrade). Only Max's line in MACHINE_ALLOWED lets one through.
  --selftest

The verdicts (a copied body, a twin that arrived by another route, new code that uses nothing the repo had)
are checks: checks/dupes/dupes.clones and checks/rebuild/rebuild.island. They import this file.

What exists is read from graphify's graph (every language it parses) and checked against the file itself,
plus a fresh scan of every code file the graph does not know or that changed since it was built. What no
piece here can prove, stated: that new code with new names does a job existing code already does. The
hint, the island check and the session-start map (graphify.base+map) are what stand against that. Nor does it read a file
written by the shell (`cat > x.py`), or see that two commands or variables with no word in common do the same.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
ALLOWED = "config/twins-allowed.txt"
MACHINE_ALLOWED = Path("C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt")   # Max's; sessions cannot write it
SKIP = {"archived", "archive", "90-archive", "node_modules", "graphify-out", "scratch", "__pycache__", "venv", "dist", "build", "vendor"}
CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".rb", ".cs", ".swift", ".php"}
TOP = re.compile(r"^(?:export\s+)?(?:async\s+)?(?:def|class|function|func|fn)\s+([A-Za-z_]\w*)", re.M)
VERSION = r"v?\d+|new|old|copy|final|fixed|backup|bak|tmp|temp|alt|draft"
TAIL = re.compile(r"(?:[_\-. ]?(?:" + VERSION + r"))+$", re.I)
LEAD = re.compile(r"^(?:(?:" + VERSION + r"|my)[_\-])+", re.I)
REDO = VERSION + r"|rebuild|rewrite|redo|remake|reborn"       # a folder is also a version when it says so
FOLDER_TAIL = re.compile(r"(?:[_\-. ]?(?:" + REDO + r"))+$", re.I)
FOLDER_LEAD = re.compile(r"^(?:(?:" + REDO + r"|my)[_\-. ])+", re.I)
MAKES = re.compile(r"\b(?:mkdir|md|new-item)\b", re.I)
COMMAND = re.compile(r"""(?:add_parser|\.command)\(\s*["']([a-z][\w-]*)|\b(?:word|command|cmd|verb) == ["']([a-z][\w-]*)["']"""
                     r"""|["']([a-z][\w-]*)["']:\s*["'][\w/.-]+\.(?:py|js|ts|sh)["']""")
SETTING = re.compile(r"""(?:environ(?:\.get\(|\.setdefault\(|\[)|getenv\()\s*["']([A-Za-z_]\w*)|process\.env\.([A-Za-z_]\w*)""")
ADDS = re.compile(r"\s*(?:(?:npm|pnpm|yarn|bun)\s+(?:install|i|add)|(?:cargo|uv|poetry|pdm)\s+add|go\s+get)\s+(.+)")
MANIFEST = re.compile(r"package\.json|requirements[\w.-]*\.txt|pyproject\.toml|Cargo\.toml|go\.mod")
LONG = 3000              # characters: a longer text is not asked for a second time
NOISE = {"get", "set", "the", "and", "for", "run", "main", "init", "test", "tests", "new", "make", "util", "utils",
         "check", "git", "selftest", "install"}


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


def twin_folder(folder: Path) -> str:
    """The existing folder beside `folder` that it is a version of, or ''. The original must be there under
    its plain name: `step2` beside `step1` is a series, `engine2` beside `engine` is a second engine."""
    if not folder.parent.is_dir():
        return ""
    name = folder.name.lower()
    base = (FOLDER_LEAD.sub("", FOLDER_TAIL.sub("", folder.name)) or folder.name).lower()
    for other in sorted(p.name for p in folder.parent.iterdir() if p.is_dir() and p.name.lower() != name):
        shuffled = len(words(name)) > 1 and words(other) == words(name) and sequence(other) != sequence(name)
        if (base != name and other.lower() == base) or shuffled:
            return other
    return ""


def patterns(path: Path) -> list:
    return [line.strip() for line in read(path).splitlines() if line.strip() and not line.startswith("#")]


def allowed(*names: str) -> bool:
    return any(fnmatch.fnmatch(name, pattern) for name in names for pattern in patterns(ROOT / ALLOWED))


def twin_workspace(folder: Path) -> str:
    """For a start, before it makes a workspace: the folder beside it that the new one is a version of,
    unless Max listed the new folder's name in MACHINE_ALLOWED. A rebuild is his decision, never a session's."""
    listed = any(fnmatch.fnmatch(folder.name.lower(), pattern.lower()) for pattern in patterns(MACHINE_ALLOWED))
    return "" if listed else twin_folder(folder)


def live_paths() -> list[str]:
    """live() as strings, in the same order: a caller that only needs names and suffixes skips pathlib, whose parse of
    9,000 paths cost more than the walk (2026-12-13)."""
    out = []
    join = os.path.join
    for root, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        out += [join(root, name) for name in names]
    return out


def live() -> list[Path]:
    return [Path(path) for path in live_paths()]


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def defined(name: str, text: str) -> bool:
    return bool(re.search(r"\b(?:def|class|function|func|fn)\s+" + re.escape(name) + r"\b", text))


DEFINES = re.compile(r"(?=\b(?:def|class|function|func|fn)\s+([A-Za-z_]\w*))")


def defined_names(text: str) -> set:
    """Every name defined(name, text) is true for, in one pass: index() asked defined() once per graph node, one
    regex compiled each time (about 6,000 here, 1.3 s every Edit and Write, 2026-12-05). The lookahead finds
    overlapping matches too (`def def foo` defines def and foo), as defined()'s search does."""
    return set(DEFINES.findall(text))


def own_names(source: str) -> set:
    """The names index() may take from the graph for one file: a Python file's top-level ones, any other's every one."""
    text = read(ROOT / source)
    return set(TOP.findall(text)) if source.endswith(".py") else defined_names(text)


def index() -> dict[str, set]:
    """name -> the live files that define it. The graph first, then every code file the graph does not
    hold or that is newer than it (a moved file keeps its date, so the date alone is not enough).
    From a Python file the graph gives only what TOP finds too, defined at the line's start: graphify also lists a
    helper nested in a function, and two files' nested as_text read as a twin wherever a graph had been built (Max's
    PC: 7 such, the gate refused every commit) and nowhere else (CI has no graph). With or without one, the same answer."""
    found: dict[str, set] = defaultdict(set)
    graph, built, held, names = ROOT / "graphify-out" / "graph.json", 0.0, set(), {}
    if graph.is_file():
        try:
            nodes = json.loads(read(graph) or "{}").get("nodes", [])
            built = graph.stat().st_mtime
        except (ValueError, AttributeError):
            nodes = []          # half-written by a rebuild, or broken: the files are read instead. A graph
            #                     that cannot be parsed must not take the guard down with it (it did: exit 1).
        for node in nodes:
            label, source = str(node.get("label") or ""), str(node.get("source_file") or "").replace("\\", "/")
            name = label[:-2] if label.endswith("()") else label
            if node.get("file_type") == "code" and re.fullmatch(r"[A-Za-z_]\w*", name) \
                    and not set(source.split("/")) & SKIP and not any(p.startswith(".") for p in source.split("/")) \
                    and name in (names.get(source) if source in names else names.setdefault(source, own_names(source))):
                found[name].add(source)
                held.add(source)
    root = str(ROOT) + os.sep
    for text in live_paths():      # string work, not pathlib's: 9,000 files, every Edit and Write
        if os.path.splitext(text)[1] not in CODE:
            continue
        rel = text[len(root):].replace(os.sep, "/") if text.startswith(root) else Path(text).relative_to(ROOT).as_posix()
        if rel not in held or os.stat(text).st_mtime > built:
            for name in TOP.findall(read(Path(text))):
                found[name].add(rel)
    return found


def nearest(stem: str, names: list, known: dict, skip: str = "") -> list[tuple]:
    """Up to three existing files that share two or more words with a new file's name and the names it
    defines: (file, the shared words, its names that hold them). Words, not meaning: a pointer, no verdict."""
    want = {w for name in [stem, *names] for w in sequence(name) if len(w) > 2 and w not in NOISE and not w.isdigit()}
    theirs = defaultdict(set)
    for name, files in known.items():
        for file in files:
            theirs[file].add(name)
    scored = []
    for file, have in theirs.items():
        shared = want & ({w for name in have for w in sequence(name)} | set(sequence(Path(file).stem)))
        if file != skip and len(shared) >= 2:
            scored.append((-len(shared), file, sorted(shared),
                           sorted(name for name in have if shared & set(sequence(name)))[:4] or [Path(file).name]))
    return [(file, shared, some) for _, file, shared, some in sorted(scored)[:3]]


def home() -> Path | None:
    """The checkout's git folder, where what must never be tracked is kept: .git, or in a git worktree the
    folder its .git file points at, so each worktree has its own. None when there is neither."""
    dot = ROOT / ".git"
    try:
        return dot if dot.is_dir() else Path(dot.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
    except (OSError, IndexError):
        return None


def tell_max(text: str) -> None:
    """A refusal is told to the session. This also writes it where rebuild.notice shows it to Max before his
    next message, so he is never the one who does not know. No git folder: no line, and no error."""
    try:
        with open((home() or Path(os.devnull)) / "notice-ledger.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "dupes.graph", "what": text}) + "\n")
    except OSError:
        pass


def refuse(what: str, existing: str, key: str) -> int:
    tell_max(f"a second copy was refused: {what} already exists as {existing}")
    print(f"REFUSED (dupes.graph): {what} already exists as {existing}. Use it, extend it, or move it to where "
          f"both callers can reach it. Do not rename your way around this. A deliberate twin is {OWNER}'s decision: "
          f"they add `{key}` to {ALLOWED}.", file=sys.stderr)
    return 2


def made_folders(event: dict) -> list:
    """The outermost folders inside the checkout, not there yet, that a shell command makes with mkdir, md or New-Item. A
    name the shell still has to work out ($x, $(...)) is not read."""
    line, at = str((event.get("tool_input") or {}).get("command") or ""), Path(event.get("cwd") or ROOT)
    out = []
    for part in re.split(r"&&|\|\||[;\n|]", line) if MAKES.search(line) else []:
        try:
            said = shlex.split(part.replace("\\", "/"))
        except ValueError:
            continue
        if said[:1] == ["cd"] and len(said) == 2:
            at = at / os.path.expanduser(said[1])
        if not said or not MAKES.fullmatch(said[0]) or (said[0].lower() == "new-item" and "directory" not in part.lower()):
            continue
        for name in said[1:]:
            if name.startswith(("-", ">")) or "$" in name or "`" in name or name.lower() == "directory":
                continue
            target = Path(os.path.abspath(at / os.path.expanduser(name.split("{")[0])))
            if ROOT in target.parents and not target.exists():
                out.append(outermost(target.relative_to(ROOT)))
    return list(dict.fromkeys(out))


def outermost(rel: Path) -> Path:
    """The first part of a path in the checkout that is not there yet."""
    return next((p for p in (*reversed(rel.parents[:-1]), rel) if not (ROOT / p).exists()), rel)


def fitting(folder: Path, stem: str = "") -> list:
    """The existing folders whose own name (3 a word) or whose files' names (1 a word, 2 at most) share a new folder's words; the ones
    it would stand beside when none does."""
    split = lambda text: {w.rstrip("s") for w in words(text) if len(w) > 2 and w not in NOISE}      # noqa: E731
    asked, score = split(folder.name) | split(stem), {}
    for path in live_paths():
        inside, name = os.path.split(os.path.relpath(path, ROOT))
        for made in (Path(inside), *Path(inside).parents)[:-1]:
            if made not in score:
                score[made] = [3 * len(asked & split(made.name)), 0]
        if inside:
            score[Path(inside)][1] += len(asked & split(name.rsplit(".", 1)[0]))
    if not any(own + files > 1 for own, files in score.values()):       # no word in common: the folders it would stand beside
        return sorted(made.as_posix() for made in score if made.parent == folder.parent)[:12]
    ranked = {made: own + min(2, files) + (folder.parent in made.parents) for made, (own, files) in score.items() if own + files > 1}
    return [made.as_posix() for made in sorted(ranked, key=lambda f: (-ranked[f], len(f.parts), f))][:5]


def ask_once(key: str, session: str, text: str) -> int:
    """2, with the text, the first time this session asks for the thing; 0 from then on. A thing sent again is noted with ` =`
    after it, so `ghm weekly` can say how often the question changed anything."""
    kept, key = (home() or Path(os.devnull)) / "dupes-asked.json", f"{session} {key}"
    try:
        asked = json.loads(kept.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        asked = []
    if not isinstance(asked, list) or not kept.parent.is_dir():
        asked = []
    if f"{key} =" in asked:
        return 0
    again = key in asked
    try:
        kept.write_text(json.dumps([f"{key} =" if k == key else k for k in asked] if again else [*asked, key][-200:]), encoding="utf-8")
    except OSError:
        return 0                                             # nowhere to remember the question: never ask for ever
    if again:
        return 0
    print(f"REFUSED once (dupes.graph): {text} If none fits, send this again: it goes through, and your reply tells {OWNER} "
          "why none fitted.", file=sys.stderr)
    return 2


def ask_folder(folder: Path, session: str, stem: str = "") -> int:
    """0 when the folder may be made: the owner listed it, or this session was shown what exists and still wants it."""
    if set(folder.parts) & SKIP or any(part.startswith(".") for part in folder.parts) or allowed(folder.name, folder.as_posix()):
        return 0
    fits = fitting(folder, stem)
    there = f"{folder.parent.as_posix()}/" if folder.parent != Path(".") else "the top of the repo"
    return ask_once(folder.as_posix(), session, f"`{folder.as_posix()}/` would be a new folder. Use one that exists if it fits well "
                    "enough: " + ("; ".join(f"`{f}/`" for f in fits) if fits else "there is none beside it")
                    + f"; or {there} itself. Look inside the likely one first.")


def package(said: str) -> str:
    """The bare name in `Requests[socks]>=2`, `react@18` or `@types/node@20`."""
    found = re.match(r"\s*(@?[A-Za-z0-9][\w./-]*)", said)
    return found.group(1).lower().replace("_", "-") if found else ""


def packages(name: str, text: str) -> set:
    """The packages a manifest lists; none when it cannot be read."""
    out = set()

    def gather(table: dict, inside: bool = False) -> None:
        for key, value in table.items():
            here = inside or key.lower().endswith(("dependencies", "dependency-groups"))
            if isinstance(value, dict) and not (here and {"version", "path", "git", "workspace"} & set(value)):
                gather(value, here)
            elif here:
                out.update(package(v) for v in value if isinstance(v, str)) if isinstance(value, list) else out.add(package(key))
    try:
        if name.endswith(".json"):
            gather(json.loads(text))
        elif name.endswith(".toml"):
            import tomllib
            gather(tomllib.loads(text))
        else:
            mod = name == "go.mod"
            out = {package(row.removeprefix("require ")) for row in text.splitlines()
                   if (re.match(r"(?:\s+|require )[\w.-]+/\S+ v", row) if mod else re.match(r"[A-Za-z0-9]", row))}
    except (ValueError, AttributeError, ImportError):
        return set()
    return out - {"", "python"}


def ask_packages(new: set, have: set, session: str) -> int:
    new = {name for name in new - have if not allowed(name)}
    if not new:
        return 0
    return ask_once("package " + " ".join(sorted(new)), session, f"{', '.join(f'`{n}`' for n in sorted(new))} would be a new dependency. "
                    "Use the language's own library, " + (f"or one that is already here ({', '.join(sorted(have)[:40])}), " if have else "")
                    + "if it does the job well enough.")


def shell_packages(event: dict) -> int:
    """`npm install x`, `cargo add x`...: each names packages for the manifest of the folder it runs in."""
    line, at = str((event.get("tool_input") or {}).get("command") or ""), Path(event.get("cwd") or ROOT)
    new = set()
    for part in re.split(r"&&|\|\||[;\n|]", line):
        if (moved := re.fullmatch(r"\s*cd\s+([^\s$`]+)\s*", part)):
            at = at / moved.group(1).strip("\"'")
        found = ADDS.match(part)
        said = found.group(1).split() if found else []
        if not {"-g", "--global"} & set(said):
            new |= {package(w.strip("\"'")) for w in said if re.match(r"[\"']?@?[A-Za-z0-9]", w) and "://" not in w} - {""}
    at = Path(os.path.abspath(at))
    if not new or (at != ROOT and ROOT not in at.parents):
        return 0
    have = set()
    for folder in (at, *at.parents):
        for path in folder.iterdir() if folder.is_dir() else []:
            if MANIFEST.fullmatch(path.name):
                have |= packages(path.name, read(path))
        if have or folder == ROOT:
            break
    return ask_packages(new, have, str(event.get("session_id")))


def ask_names(text: str, here: str, rel: Path, session: str) -> int:
    """New commands and environment variables in `text` beside the ones the repo has that share a telling word (a variable:
    two): one that at most five of them hold, so a prefix they all carry says nothing. One question for all of them; a text
    long enough to cost more to send again than the question is worth gets it as a hint."""
    asks = []
    for kind, shape, least in (("command", COMMAND, 1), ("environment variable", SETTING, 2)):
        found = lambda body: {"".join(m) for m in shape.findall(body)}      # noqa: B023,E731
        new = {name for name in found(text) - found(here) if not allowed(name)}
        if not new:
            continue
        known = defaultdict(set)
        for path in live_paths():
            if os.path.splitext(path)[1] in CODE:
                for name in found(read(Path(path))):
                    known[name].add(os.path.relpath(path, ROOT).replace(os.sep, "/"))
        told = lambda name: {w for w in words(name.lower()) if len(w) > 2 and w not in NOISE | {"file", "path"}}      # noqa: E731
        held = defaultdict(set)
        for name in known:
            for word in told(name):
                held[word].add(name)
        for name in sorted(new - set(known)):
            rare = {word for word in told(name) if len(held[word]) <= 5}
            near = sorted({other for word in rare for other in held[word] if len(rare & told(other)) >= least})[:3]
            if near:
                asks.append(f"{kind} `{name}`, beside " + ", ".join(f"`{n}` ({sorted(known[n])[0]})" for n in near))
    if not asks:
        return 0
    said = f"new here: {'; '.join(asks[:6])}. Use or extend what exists if it fits well enough."
    if len(text) > LONG:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": f"dupes.graph: in {rel.as_posix()}, {said}"}}))
        return 1                                             # allowed, and the one hint this write gets
    return ask_once("names " + " ".join(sorted(a.split("`")[1] for a in asks)), session, said)


def hint(rel: Path, close: list) -> int:
    if close:
        listed = "; ".join(f"{file} ({', '.join(some)})" for file, _, some in close)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext":
              f"dupes.graph: {rel.as_posix()} is a new file, and these existing files share its words: {listed}. "
              "If one of them already does this job, use or extend it instead of writing it again."}}))
    return 0


def before_write(event: dict) -> int:
    tool, given = event.get("tool_input") or {}, event.get("tool_name")
    if given in ("Bash", "PowerShell"):
        return max((ask_folder(f, str(event.get("session_id"))) for f in made_folders(event)), default=0) or shell_packages(event)
    target = Path(tool.get("file_path") or "")
    if given not in ("Write", "Edit", "MultiEdit") or not tool.get("file_path"):
        return 0
    try:
        rel = target.resolve().relative_to(ROOT)
    except ValueError:
        return 0
    if set(rel.parts) & SKIP or any(part.startswith(".") for part in rel.parts):
        return 0
    stem, creating = target.stem, not target.exists()
    if creating and not allowed(stem, target.name, rel.as_posix()):
        for folder in reversed(rel.parents[:-1]):        # the outermost folder this write would make
            if not (ROOT / folder).exists():
                twin = twin_folder(ROOT / folder)
                if twin and not allowed(folder.name, folder.as_posix()):
                    return refuse(f"`{folder.as_posix()}/`: this folder", f"`{twin}/` beside it", folder.name)
                if ask_folder(folder, str(event.get("session_id")), stem):
                    return 2
                break
        for other in live():
            if other.suffix != target.suffix or other.stem == stem:
                continue
            versioned = unversioned(stem) != stem and unversioned(stem) == other.stem
            shuffled = len(words(stem)) > 1 and words(stem) == words(other.stem)
            if versioned or shuffled:
                return refuse(f"`{rel.as_posix()}`: this file", f"`{other.relative_to(ROOT).as_posix()}`", stem)
    text = given == "Write" and tool.get("content") or "\n".join(
        [tool.get("new_string") or ""] + [edit.get("new_string") or "" for edit in tool.get("edits") or []])
    here = "" if creating else read(target)
    if MANIFEST.fullmatch(target.name):
        after = text if given == "Write" else here
        for edit in [tool, *(tool.get("edits") or [])] if given != "Write" else []:
            if edit.get("old_string"):
                after = after.replace(edit["old_string"], edit.get("new_string") or "", -1 if edit.get("replace_all") else 1)
        have = packages(target.name, here)
        return ask_packages(packages(target.name, after), have, str(event.get("session_id"))) if have or not here else 0
    if target.suffix not in CODE:
        same = defaultdict(set)
        for path in live_paths() if creating else []:
            if path.endswith(target.suffix or os.sep):
                same[Path(path).stem].add(os.path.relpath(path, ROOT).replace(os.sep, "/"))
        return hint(rel, nearest(stem, [], same, rel.as_posix()))
    new = [name for name in dict.fromkeys(TOP.findall(text or ""))
           if not defined(name, here) and not name.startswith("__") and not name.startswith("test_") and not allowed(name)]
    named = ask_names(text or "", here, rel, str(event.get("session_id")))
    if named == 2 or not new and not creating:
        return 2 if named == 2 else 0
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
    return hint(rel, nearest(stem, new, known, rel.as_posix()) if creating and not named else [])


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    global ROOT
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        (ROOT / ".git").mkdir()
        (ROOT / "a").mkdir()
        (ROOT / "b").mkdir()
        (ROOT / "config").mkdir()
        (ROOT / "a/settings_merge.py").write_text(
            "def guard_edit(items):\n    return items\n\ndef load(x):\n    return x\n", encoding="utf-8")

        def write(rel, content, tool="Write"):
            key = "content" if tool == "Write" else "new_string"
            with contextlib.redirect_stdout(io.StringIO()) as said:
                code = before_write({"tool_name": tool, "session_id": "s1", "tool_input": {"file_path": str(ROOT / rel), key: content}})
            return code, said.getvalue()

        def code(*args):
            return write(*args)[0]

        def shell(line, session="s1", cwd=ROOT):
            with contextlib.redirect_stderr(io.StringIO()) as said:
                code = before_write({"tool_name": "Bash", "session_id": session, "cwd": str(cwd), "tool_input": {"command": line}})
            return code, said.getvalue()

        cases = [("the same specific name in another file", code("b/other.py", "def guard_edit():\n    pass\n"), 2),
                 ("a versioned file", code("a/settings_merge_v2.py", "x = 1\n"), 2),
                 ("a file with the words reordered", code("b/merge_settings.py", "x = 1\n"), 2),
                 ("a versioned folder", code("a_v2/thing.py", "x = 1\n"), 2),
                 ("a folder that says it is a rebuild", code("a-rebuild/deep/thing.py", "x = 1\n"), 2),
                 ("a versioned function", code("b/other.py", "def guard_edit_new():\n    pass\n"), 2),
                 ("a versioned function, prefix form", code("b/other.py", "def new_guard_edit():\n    pass\n"), 2),
                 ("the words reordered in a function", code("b/other.py", "def edit_guard():\n    pass\n"), 2),
                 ("a one-word name with a word on the end", code("b/other.py", "def load_new(y):\n    return y\n"), 0),
                 ("a one-word name with a number on the end", code("b/other.py", "def load2(y):\n    return y\n"), 2),
                 ("a class named like a function, same word order", code("b/other.py", "class GuardEdit:\n    pass\n"), 0),
                 ("a one-word name that exists", code("b/other.py", "def load(y):\n    return y\n"), 0),
                 ("an edit of the function where it lives",
                  code("a/settings_merge.py", "def guard_edit(items):\n    return 1\n", "Edit"), 0),
                 ("something new", code("b/report.py", "def write_report(rows):\n    return rows\n"), 0),
                 ("the same file name in another folder", code("b/settings_merge.py", "y = 2\n"), 0),
                 ("a hint naming the file that shares a new file's words",
                  "a/settings_merge.py" in write("b/helper.py", "def merge_all_settings(x):\n    return x\n")[1], True),
                 ("no hint for a new file that shares nothing",
                  write("b/report.py", "def write_report(rows):\n    return rows\n")[1], "")]
        env = "import os\nx = os.environ.get('{}')\n"
        (ROOT / "a/tool.py").write_text(env.format("APP_CACHE_FOLDER") + "sub.add_parser('export-rows')\n", encoding="utf-8")
        (ROOT / "package.json").write_text('{"dependencies": {"react": "18"}}', encoding="utf-8")
        cases += [("a variable near one that exists", code("b/v.py", env.format("APP_CACHE_DIR")), 2),
                  ("sent again", code("b/v.py", env.format("APP_CACHE_DIR")), 0),
                  ("the variable that exists", code("b/v.py", env.format("APP_CACHE_FOLDER")), 0),
                  ("a variable like no other", code("b/v.py", env.format("TIMEZONE")), 0),
                  ("a command near one that exists", code("b/v.py", "sub.add_parser('export-table')\n"), 2),
                  ("two new names are one question", [code("b/v.py", "sub.add_parser('export-all')\nsub.add_parser('export-one')\n") for _ in "12"], [2, 0]),
                  ("a long text is told, not refused", (lambda got: (got[0], "export-rows" in got[1]))(
                      write("b/v.py", "sub.add_parser('export-long')\n" + "# x\n" * 1000)), (0, True)),
                  ("a command like no other", code("b/v.py", "sub.add_parser('login')\n"), 0),
                  ("a new package from the shell", shell("npm install --save left-pad@1")[0], 2),
                  ("and what is there is named", "react" in shell("npm i lodash", "s3")[1], True),
                  ("the package again", shell("npm install left-pad")[0], 0),
                  ("a package that is there", shell("npm install react@19")[0], 0),
                  ("the lock file's install", shell("npm install")[0], 0),
                  ("a tool for the whole PC", shell("npm install -g vercel")[0], 0),
                  ("a new package in the manifest", code("package.json", '{"dependencies": {"react": "18", "vue": "3"}}'), 2),
                  ("a manifest edit that adds none", code("package.json", '{"dependencies": {"react": "19"}, "name": "x"}'), 0),
                  ("every manifest is read", [sorted(packages(n, t)) for n, t in (
                      ("requirements.txt", "# c\nRequests[socks]>=2\n-r other.txt\n"), ("go.mod", "module x\nrequire (\n\tgithub.com/a/b v1.2\n)\n"),
                      ("Cargo.toml", "[dependencies]\nserde = {version = '1'}\n"), ("pyproject.toml", "[project]\nname='x'\ndependencies=['httpx>=1']\n"),
                      ("package.json", "{broken"))], [["requests"], ["github.com/a/b"], ["serde"], ["httpx"], []])]
        for made in ("package.json", "a/tool.py"):
            (ROOT / made).unlink()
        (ROOT / "reports/weekly").mkdir(parents=True)
        (ROOT / "reports/weekly/sales_report.md").write_text("x", encoding="utf-8")
        first = shell("mkdir -p report-files/2026")
        cases.append(("what was sent again is noted", [k for k in json.loads((ROOT / ".git/dupes-asked.json").read_text(encoding="utf-8"))
                                                       if "report-files" in k or "s3" in k], ["s3 package lodash", "s1 report-files"]))
        cases += [("a new document hears of the one like it", "sales_report.md" in write("sales_report_notes.md", "x")[1], True),
                  ("a new document like no other", write("ideas.md", "x")[1], "")]
        cases += [("a new folder is asked about", first[0], 2), ("naming the one that fits", "`reports/`" in first[1], True),
                  ("sent again, it is made", shell("mkdir -p report-files/2026")[0], 0),
                  ("another session is asked too", shell("mkdir report-files", "s2")[0], 2),
                  ("a write that makes a folder", code("fresh/note.md", "x"), 2), ("sent again", code("fresh/note.md", "x"), 0),
                  ("a folder that is there", shell("mkdir -p reports/weekly")[0], 0),
                  ("a folder outside the repo", shell("mkdir -p /tmp/some-scratch-place")[0], 0),
                  ("a hidden folder", shell("mkdir .cache")[0], 0), ("a scratch folder", shell("mkdir scratch")[0], 0),
                  ("after a cd", shell("cd reports && mkdir monthly")[0], 2),
                  ("a name the shell works out", shell('mkdir "$OUT"')[0], 0), ("no mkdir", shell("ls reports")[0], 0),
                  ("PowerShell's way", shell("New-Item -ItemType Directory -Path charts")[0], 2),
                  ("New-Item for a file", shell("New-Item -ItemType File -Path charts.md")[0], 0)]
        samples = ("def def foo(): pass", "class A:\n  def bar(self)", "fn x9()", "def foobar", "function  _z(){}", "xdef nope")
        cases.append(("defined_names() says what defined() says", [(t, w) for t in samples for w in ("def", "foo", "bar", "A", "x9", "foobar", "_z", "nope")
                                                               if (w in defined_names(t)) != defined(w, t)], []))
        (ROOT / "g").mkdir()
        (ROOT / "g/one.py").write_text("def as_text(x):\n    return x\n", encoding="utf-8")
        (ROOT / "g/two.py").write_text("def main():\n    def as_text(y):\n        return y\n    return as_text\n", encoding="utf-8")
        (ROOT / "graphify-out").mkdir()
        (ROOT / "graphify-out/graph.json").write_text(json.dumps({"nodes": [{"label": "as_text()", "source_file": f"g/{n}.py", "file_type": "code"} for n in ("one", "two")]}), encoding="utf-8")
        cases.append(("a helper nested in a function is no twin, graph or not", sorted(index().get("as_text", ())), ["g/one.py"]))
        (ROOT / "graphify-out/graph.json").unlink()
        (ROOT / ALLOWED).write_text("guard_edit\n", encoding="utf-8")
        cases.append(("a twin the owner allowed", code("b/other.py", "def guard_edit():\n    pass\n"), 0))
        (ROOT / "proj").mkdir()
        (ROOT / "step1").mkdir()
        cases += [("a workspace that is a version of the one beside it", twin_workspace(ROOT / "Proj.2"), "proj"),
                  ("a workspace named as a rebuild", twin_workspace(ROOT / "proj-rebuild"), "proj"),
                  ("the next folder in a series", twin_workspace(ROOT / "step2"), ""),
                  ("a workspace with its own name", twin_workspace(ROOT / "other"), "")]
        problems = [f"{label}: wanted {want!r}, got {got!r}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DUPES GUARD " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(event, dict):
        return 0
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    return before_write(event)


if __name__ == "__main__":
    sys.exit(main())
