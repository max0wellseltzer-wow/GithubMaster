"""metabolismGHM: what each piece writes, who reads it, and which files nothing ever reads.

A hook that saves a file nobody opens costs a write, disk and a line of code to keep, and looks like a feature. The
idea is "Metabolism" in workshop/research/2026-12-19_novel-arrangements/README.md. blocksGHM.py draws the wires
between pieces line by line; this follows each file name through the code (constants, f-strings, Path parts, helper
functions and their callers), so a name built while the program runs is seen, and asks of every save: who reads it back?

    python -B workshop/bench/metabolismGHM.py               the unread files, the best move first, and the totals
    python -B workshop/bench/metabolismGHM.py all           every saved file with its reader, one line each
    python -B workshop/bench/metabolismGHM.py piece NAME    what the pieces matching NAME save and who reads it
    python -B workshop/bench/metabolismGHM.py check         exit 1 on a save with no reader and no row in metabolism.txt,
                                                            or a row that is no longer true
    python -B workshop/bench/metabolismGHM.py watch FILE    run FILE --selftest with every file it opens written down, and
                                                            list the saves this reader could not name
    python -B workshop/bench/metabolismGHM.py --json        the whole map, for other tools
    python -B workshop/bench/metabolismGHM.py --selftest

A saved file is READ when one of these holds, looked for in this order:
    tool     Claude Code, git or a shell opens it by its name (settings.json, rules, skills, hooks, .gitignore)
    temp     a lock, or a half-written copy that is renamed into place
    piece    another piece's code opens the same name in the same folder
    itself   the piece opens it again: in another function, or before it saves (its own memory)
    told     the piece says the path in what it prints, so the session or the person is handed it
    named    a skill, an agent page, a setting or a program in another language names it
Anything left is OPEN. A person looks at the code and writes the answer in workshop/bench/metabolism.txt:
    <piece file> | <saved name> | unread|person|other | <move> | <why, and who reads it if anyone>
`unread` is waste, and its move is one of: wire (give it a reader), stop (do not write it), join (a piece it was made for
is not built), watch (a branch adds its reader). A file whose only reader is a piece whose own files are all unread LEADS
NOWHERE and is listed under them. Heuristic, not proof: read the lines it names before you change a piece.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from fnmatch import fnmatch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocksGHM  # noqa: E402  the same root, and what is not a piece (tests, evals, fixtures)

ROOT = blocksGHM.ROOT
ROWS = "workshop/bench/metabolism.txt"
MOVES = ("wire", "stop", "join", "watch")
WRITERS = ("loadout/", ".claude/hooks/", "workshop/bench/", "workshop/build/", "workshop/vaults/", "ghm2/", "apps/", "cloud-environment/")
NOT_PIECES = re.compile(r"(^|/)(evals|fixtures|livecases|jobs|skeleton|archived|research|wayfinder)/|plugins/native/|^apps/.*/tests?/|"
                        r"(^|/)(warmrun|parity|conftest)\.py$|(^|/)(test_|hidden_)[^/]*$|^workshop/bench/metabolismGHM\.py$")
PROVES = re.compile(r"^_?(selftest|self_test|test|check_self|demo)|selftest")
TOOL = re.compile(r"(^|/)(settings(\.local)?\.json|CLAUDE(\.local)?\.md|\.gitignore|\.ignore|\.gitkeep|\.gitattributes|info/exclude|"
                  r"hooks\.json|plugin\.json|marketplace\.json|SKILL\.md|\.mcp\.json|\.lsp\.json|\.claude\.json|AGENTS\.md|app\.json|"
                  r"core-plugins\.json|templates\.json)$|(^|/)\.claude/(rules|skills|agents|commands|hooks|bin|output-styles|"
                  r"workflows)/|(^|/)(\.githooks|\.git/hooks)/|\.(py|js|sh|ps1|cmd|bat|cpp|hpp|base)$")
TEMP = re.compile(r"\.(tmp|new|lock|pid|part|took|old)$|\.tmp\b|^<tmp>$")
TEXTS = ("*.js", "*.ts", "*.sh", "*.ps1", "*.toml", "*.yml", "*.yaml", ".claude/settings*.json", ".claude/switchboard.json",
         ".claude/startpack.txt", "*SKILL.md", ".claude/agents/*.md", ".claude/commands/*.md", "loadout/skills/*.md")
MANY = 12           # patterns kept for one expression


def called(node) -> str:
    return node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else ""


def stem_of(text: str) -> str:
    return re.sub(r"\.\w+$", "", text.rsplit("/", 1)[-1])


class Source:
    """One program: which functions only prove it, and every file it opens with the name each expression builds."""

    def __init__(self, text: str, shared: dict | None = None):
        self.tree, self.shared = ast.parse(text), shared or {"used": set(), "constants": {}, "stems": set()}
        self.modules = {}
        self.up, self.defs, self.values, self.calls, self.memo = {}, {}, defaultdict(list), defaultdict(list), {}
        for node in ast.walk(self.tree):
            for child in ast.iter_child_nodes(node):
                self.up[id(child)] = node
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.defs.setdefault(node.name, node)
        for node in ast.walk(self.tree):
            self.learn(node)
        self.proofs = self.only_proofs()

    def learn(self, node) -> None:
        here = self.inside(node)[:1] or [""]
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                pairs = [(target, node.value)]
                if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                    pairs = zip(target.elts, node.value.elts)
                for name, value in pairs:
                    if isinstance(name, ast.Name):
                        self.values[here[0], name.id].append(value)
        elif isinstance(node, ast.NamedExpr):
            self.values[here[0], node.target.id].append(node.value)
        elif isinstance(node, ast.withitem) and isinstance(node.optional_vars, ast.Name):
            self.values[here[0], node.optional_vars.id].append(node.context_expr)
        elif isinstance(node, ast.Import):
            self.modules.update({name.asname: name.name.rsplit(".", 1)[-1] for name in node.names if name.asname})
        elif isinstance(node, ast.Call):
            self.calls[called(node.func)].append(node)

    def inside(self, node) -> list:
        """The functions a node stands in, the nearest first."""
        out = []
        node = self.up.get(id(node))
        while node is not None:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append(node.name)
            node = self.up.get(id(node))
        return out

    def only_proofs(self) -> set:
        """Functions named for a selftest, and those only such functions use: what they save is made up."""
        found = {name for name in self.defs if PROVES.search(name)}
        users = defaultdict(list)
        for node in ast.walk(self.tree):
            name = called(node)
            if name in self.defs:
                users[name].append(self.inside(node))
        size = -1
        while found and size != len(found):
            size = len(found)
            for name, node in self.defs.items():
                if name in self.shared["used"]:                          # another program calls it: not only a proof's
                    continue
                others = [u for u in users[name] if name not in u]
                if found & set(self.inside(node)) or others and all(found & set(u) for u in others):
                    found.add(name)
        return found

    def only_install(self) -> None:
        """Every function `install` does not lead to counts as a proof."""
        reached, todo = set(), ["install"]
        while todo:
            name = todo.pop()
            if name in self.defs and name not in reached:
                reached.add(name)
                todo += [called(n) for n in ast.walk(self.defs[name]) if isinstance(n, (ast.Name, ast.Attribute))]
        self.proofs |= set(self.defs) - reached if reached else set()

    def names(self, node, fn: str) -> set:
        """What an expression can be as text; `*` stands for a part only the run knows."""
        key = id(node), fn
        if key not in self.memo:
            self.memo[key] = {"*"}                                       # a name built from itself stops here
            self.memo[key] = set(sorted(self.build(node, fn))[:MANY])
        return self.memo[key]

    def glue(self, parts: list, fn: str, by: str = "") -> set:
        out = {""}
        for n, part in enumerate(parts):
            out = {a + (by if n else "") + b for a in out for b in self.names(part, fn)}
            out = set(sorted(out)[:MANY])
        return out

    def build(self, node, fn: str) -> set:
        if isinstance(node, ast.Constant):
            return {str(node.value)} if isinstance(node.value, (str, int)) else {"*"}
        if isinstance(node, ast.JoinedStr):
            return self.glue(node.values, fn)
        if isinstance(node, ast.FormattedValue):
            return self.names(node.value, fn)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
            return self.glue([node.left, node.right], fn, "/" if isinstance(node.op, ast.Div) else "")
        if isinstance(node, ast.IfExp):
            return self.names(node.body, fn) | self.names(node.orelse, fn)
        if isinstance(node, ast.BoolOp):
            return set().union(*(self.names(v, fn) for v in node.values))
        if isinstance(node, ast.NamedExpr):
            return self.names(node.value, fn)
        if isinstance(node, ast.Name):
            return self.variable(node.id, fn)
        if isinstance(node, ast.Attribute):
            if node.attr.isupper() and isinstance(node.value, ast.Name):  # kit.ERRORS: a name kept in another program
                other = self.modules.get(node.value.id, node.value.id)
                kept = self.shared["constants"].get(node.attr, {})
                if other in self.shared["stems"]:
                    return {kept.get(other, "*")}
                if len(set(kept.values())) == 1:                         # a program loaded by its path: its one such name
                    return {*kept.values()}
            base = self.names(node.value, fn)
            return {"name": {b.rsplit("/", 1)[-1] for b in base}, "stem": {stem_of(b) for b in base},
                    "parent": {b.rsplit("/", 1)[0] if "/" in b else "*" for b in base}}.get(node.attr, {"*"})
        return self.answer(node, fn) if isinstance(node, ast.Call) else {"*"}

    def variable(self, name: str, fn: str) -> set:
        for where in (fn, ""):
            if self.values.get((where, name)):
                return set().union(*(self.names(v, where) for v in self.values[where, name][:5]))
        node = self.defs.get(fn)
        params = [a.arg for a in node.args.posonlyargs + node.args.args] if node else []
        if name not in params:
            return {"*"}
        at, out = params.index(name) - (params[0] == "self"), set()        # a parameter is what its callers hand over
        for call in self.calls[fn][:MANY]:
            inside = self.inside(call)
            if self.proofs & set(inside):
                continue
            given = {k.arg: k.value for k in call.keywords}.get(name) or (call.args[at] if 0 <= at < len(call.args) else None)
            if given is not None:
                out |= self.names(given, (inside or [""])[0])
        extra = node.args.defaults                                       # and what it holds when they hand nothing
        if not out and params.index(name) >= len(params) - len(extra):
            out = self.names(extra[params.index(name) - len(params)], "")
        return out or {"*"}

    def answer(self, node, fn: str) -> set:
        name, on = called(node.func), node.func.value if isinstance(node.func, ast.Attribute) else None
        if name in ("TemporaryDirectory", "mkdtemp", "mkstemp", "NamedTemporaryFile", "sandbox"):
            return {"<tmp>"}
        if name == "join" and on is not None and called(on) == "path" or name in ("Path", "PurePosixPath"):
            return self.glue(node.args, fn, "/") if node.args else {"*"}
        if name == "joinpath":
            return self.glue([on, *node.args], fn, "/")
        if name in ("str", "fspath") and node.args:
            return self.names(node.args[0], fn)
        if name in ("resolve", "expanduser", "absolute", "as_posix", "strip") and on is not None:
            return self.names(on, fn)
        if name in ("with_name", "with_suffix") and node.args:
            base, new = self.names(on, fn), self.names(node.args[0], fn)
            return {(b.rsplit("/", 1)[0] + "/" if "/" in b else "") + (n if name == "with_name" else stem_of(b) + n)
                    for b in base for n in new}
        if name in self.defs:
            got = [r.value for r in ast.walk(self.defs[name]) if isinstance(r, ast.Return) and r.value is not None]
            return set().union(*(self.names(g, name) for g in got)) if got else {"*"}
        return {"*"}

    def files(self):
        """(saves?, line, function, names, the expression) for each file opened outside the proofs."""
        for name, calls in list(self.calls.items()):
            for node in calls:
                inside = self.inside(node)
                if self.proofs & set(inside):
                    continue
                fn, got = (inside or [""])[0], opened(name, node)
                if name in ("glob", "rglob") and node.args and isinstance(node.func, ast.Attribute):
                    yield False, node.lineno, fn, self.glue([node.func.value, node.args[0]], fn, "/"), node.args[0]
                if got:
                    yield got[0], node.lineno, fn, self.names(got[1], fn), got[1]

    def says(self, fn: str, target) -> bool:
        """The saved path stands in a text the same function builds or prints."""
        want = {ast.unparse(target)}
        scope = self.defs.get(fn, self.tree)
        for node in ast.walk(scope):
            if isinstance(node, ast.JoinedStr) and any(isinstance(v, ast.FormattedValue) and ast.unparse(v.value).split(".")[0] in want
                                                       for v in node.values):
                return True
            if isinstance(node, ast.Call) and called(node.func) == "print" and any(ast.unparse(a) in want for a in node.args):
                return True
        return False


def opened(name: str, node) -> tuple | None:
    """(saves?, the expression that names the file) when a call opens, copies or tests a file."""
    on = node.func.value if isinstance(node.func, ast.Attribute) else None
    args, given = node.args, {k.arg: k.value for k in node.keywords}

    def saves(mode) -> bool:
        text = mode.value if isinstance(mode, ast.Constant) else ast.unparse(mode) if mode is not None else "r"
        return bool(set(str(text)) & set("wax+")) if isinstance(mode, ast.Constant) else bool(re.search(r"WRONLY|RDWR|['\"][wax]", str(text)))

    owner = called(on) if on is not None else ""
    if name in ("write_text", "write_bytes", "touch") and on is not None:
        return True, on
    if name in ("read_text", "read_bytes", "is_file", "exists", "stat") and on is not None and not args:
        return False, on
    if name == "open" and on is not None and owner not in ("io", "os", "gzip", "codecs", "webbrowser"):
        return saves(args[0] if args else given.get("mode")), on
    if name == "open" and args:
        return saves(args[1] if len(args) > 1 else given.get("mode")), args[0]
    if name in ("replace", "rename", "copy", "copy2", "copyfile", "move") and owner in ("os", "shutil") and len(args) > 1:
        return True, args[1]
    if name in ("replace", "rename") and on is not None and len(args) == 1 and not node.keywords:
        return True, args[0]
    if name in ("save", "load") and owner in ("hookkit", "kit", "hk") and len(args) > 1:
        return name == "save", args[1]
    if name in ("getsize", "getmtime", "isfile", "exists") and args:
        return False, args[0]
    if name in ("read", "read_json", "tail") and len(args) == 1 and owner in ("guard", ""):
        return False, args[0]
    return None


def short(name: str) -> str:
    """From the folder that says what a file is, else its last part."""
    name = re.sub(r"/{2,}", "/", name.replace("\\", "/"))
    for mark in (".git/", ".claude/", "graphify-out/", "scratch/", "docs/", "config/"):
        at = ("/" + name).rfind("/" + mark)
        if at >= 0:
            return name[at:]
    known = [p for p in name.split("/") if p]
    while len(known) > 1 and ("*" in known[0] or known[0] in (".", "~", "<tmp>")):
        known.pop(0)
    return "/".join(known[-3:])


def tells(name: str) -> bool:
    return len(re.sub(r"[*.<>]|tmp$", "", name.rsplit("/", 1)[-1])) >= 2


def same(a: str, b: str) -> bool:
    """One file by both names: the last parts agree, and so does every folder above that both know."""
    a, b = a.split("/")[::-1], b.split("/")[::-1]
    if not (tells(stem_of(a[0])) and tells(stem_of(b[0]))):              # notes/*.md: the folder is the name
        if a[:3] != b[:3] or not tells("".join(a[1:2])):
            return False
    elif a[0] != b[0] and not (("*" in a[0]) != ("*" in b[0]) and (fnmatch(a[0], b[0]) or fnmatch(b[0], a[0]))):
        return False
    return all(x == y or "*" in x + y or {x, y} & {".git", ".claude", "<tmp>"} for x, y in zip(a[1:], b[1:]))


def shared_names(texts: dict) -> dict:
    """What programs take from each other: functions called on an imported program, and file names kept as constants."""
    used, constants = set(), defaultdict(dict)
    for rel, text in texts.items():
        modules = {a or m.rsplit(".", 1)[-1] for m, a in re.findall(r"^\s*import ([\w.]+)(?: as (\w+))?", text, re.M)}
        modules |= set(re.findall(r"^\s*(\w+) = .*(?:load|import|module|run_path)", text, re.M)) - {"path", "text", "got"}
        used |= {word for on, word in re.findall(r"\b(\w+)\.([a-z_]\w+)", text) if on in modules}
        for names in re.findall(r"^\s*from [\w.]+ import ([\w, ]+)", text, re.M):
            used |= set(re.findall(r"\w+", names))
        for name, value in re.findall(r"^([A-Z_]{3,}) *= *['\"]([\w./-]+\.\w+)['\"]", text, re.M):
            constants[name][stem_of(rel)] = value
    return {"used": used, "constants": dict(constants), "stems": {stem_of(rel) for rel in texts}}


def scan(job: tuple) -> tuple | None:
    """One program's opened files as plain data, so programs are read side by side."""
    rel, text, shared = job
    try:
        source = Source(text, shared)
        if rel.endswith("/install.py"):                                  # its other functions prove the piece
            source.only_install()
    except (SyntaxError, RecursionError):
        return None
    out = []
    for saves, line, fn, names, target in source.files():
        out.append((saves, line, fn, sorted(names), saves and source.says(fn, target)))
    return rel, out


def tracked(root: Path) -> list:
    done = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", "ls-files"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.stdout.splitlines() or [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]


def programs(root: Path, files: list) -> list:
    """Every tracked program, an installed hook that copies a loadout piece left out."""
    kept = {f.rsplit("/", 1)[-1] for f in files if f.startswith("loadout/")}
    return [f for f in files if f.endswith(".py") and not NOT_PIECES.search(f)
            and not (f.startswith((".claude/hooks/", ".claude/bin/")) and f.rsplit("/", 1)[-1] in kept)]


def survey(root: Path = ROOT) -> dict:
    """{"saves": {(piece, name): {...}}, "loads": [(name, piece, function, line)], "blank": saves no name was found for}."""
    from concurrent.futures import ProcessPoolExecutor
    files = tracked(root)
    texts = {f: (root / f).read_text(encoding="utf-8", errors="replace") for f in programs(root, files) if (root / f).is_file()}
    shared = shared_names(texts)
    jobs = [(f, text, {**shared, "used": shared["used"] & set(re.findall(r"^def (\w+)", text, re.M))}) for f, text in texts.items()]
    if len(jobs) > 40:
        with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
            got = list(pool.map(scan, jobs, chunksize=16))
    else:
        got = [scan(j) for j in jobs]
    saves, loads, blank = {}, [], 0
    for rel, found in filter(None, got):
        for is_save, line, fn, names, said in found:
            full = [n.replace("\\", "/") for n in names if tells(n)]
            full = [n for n in full if not any(n != wide and "*" in wide and fnmatch(n, wide) for wide in full)]
            if is_save and rel.startswith(WRITERS):
                blank += not full
                for name in {short(n) for n in full}:                    # night/log.txt and log.txt are one file here
                    name = next((k for r, k in saves if r == rel and k.rsplit("/", 1)[-1] == name.rsplit("/", 1)[-1]), name)
                    row = saves.setdefault((rel, name), {"at": [], "said": False, "temp": True})
                    row["at"].append((fn, line))
                    row["said"] |= said
                    row["temp"] &= all(n.startswith("<tmp>") for n in full if n.endswith(name.rsplit("/", 1)[-1]))
            elif not is_save:
                loads += [(name, rel, fn, line) for name in {short(n) for n in full}]
    return {"saves": saves, "loads": loads, "blank": blank, "files": files}


def mentions(root: Path, words: set) -> dict:
    """{word: the first skill, setting or other-language program that names it}."""
    out = {}
    if not words:
        return out
    done = subprocess.run(["git", "-C", str(root), "grep", "-nIoFh", "--full-name", "-f", "-", "-H", "--", *TEXTS],
                          input="\n".join(sorted(words)), capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in done.stdout.splitlines():
        where, _, word = line.split(":", 2) if line.count(":") >= 2 else ("", "", "")
        if where and not NOT_PIECES.search(where) and "/cards/" not in where:
            out.setdefault(word, where)
    return out


def digest(root: Path = ROOT) -> dict:
    """Each save with who reads it: {(piece, name): {"at", "by", "who"}}."""
    seen = survey(root)
    by_last = defaultdict(list)
    for load in seen["loads"]:
        last = load[0].rsplit("/", 1)[-1]
        by_last["*" if "*" in last else last].append(load)
    out = {}
    for (rel, name), row in sorted(seen["saves"].items()):
        last = name.rsplit("/", 1)[-1]
        near = [x for group in ([by_last[k] for k in list(by_last)] if "*" in last else [by_last[last], by_last["*"]])
                for x in group if same(name, x[0])]
        sure = [x for x in near if x[0].rsplit("/", 1)[-1] == last]
        mine = [x for x in near if x[1] == rel] or [x for x in by_last["*" if "*" in last else last]
                                                    if x[1] == rel and x[0].rsplit("/", 1)[-1] == last]
        others = [x for x in sure if x[1] != rel]
        if TOOL.search(name):
            by, who = "tool", ""
        elif row["temp"] or TEMP.search(name):
            by, who = "temp", ""
        elif others:
            by, who = "piece", ", ".join(sorted({x[1] for x in others})[:3])
        elif mine:
            by, who = "itself", f"{mine[0][2] or 'main'}:{mine[0][3]}"
        elif row["said"]:
            by, who = "told", ""
        else:
            by, who = "open", ""
        out[rel, name] = {"at": row["at"], "by": by, "who": who, "own": any(x[2] not in {fn for fn, _ in row["at"]} for x in mine)}
    left = {n.rsplit("/", 1)[-1] for (_, n), r in out.items() if r["by"] == "open" and "*" not in n.rsplit("/", 1)[-1]}
    named = mentions(root, left)
    for (rel, name), row in out.items():
        if row["by"] == "open" and name.rsplit("/", 1)[-1] in named:
            row["by"], row["who"] = "named", named[name.rsplit("/", 1)[-1]]
    return {"saves": out, "blank": seen["blank"], "stacks": stacks(root)}


def stacks(root: Path) -> dict:
    """{piece folder: the stacks and presets that hold it}."""
    out = defaultdict(set)
    for path in [*(root / "loadout/stacks").glob("*.txt"), *(root / "loadout/presets/use").glob("*.json")]:
        for piece in set(re.findall(r"(?:kits|checks|guards|starts)/[\w./+-]+", path.read_text(encoding="utf-8", errors="replace"))):
            out["loadout/" + piece.rstrip("./")].add(path.stem)
    return out


def rows(root: Path = ROOT) -> dict:
    """{(piece, name): (verdict, move, why)} from metabolism.txt."""
    out = {}
    path = root / ROWS
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        cells = [c.strip() for c in line.split(" | ", 4)]
        if len(cells) == 5 and not line.startswith("#"):
            out[cells[0], cells[1]] = tuple(cells[2:])
    return out


def nowhere(net: dict, told: dict) -> list:
    """[(piece, name, reader)]: saves whose every reader is a piece with nothing but unread files of its own."""
    kept = defaultdict(list)
    for key, row in net["saves"].items():
        if row["by"] not in ("tool", "temp"):
            kept[key[0]].append(told.get(key, ("",))[0] == "unread")
    dead = {piece for piece, unread in kept.items() if all(unread)}
    out = [(piece, name, row["who"]) for (piece, name), row in net["saves"].items()
           if row["by"] == "piece" and not row["own"] and set(row["who"].split(", ")) <= dead]
    return sorted(out)


def faults(net: dict, told: dict) -> list:
    out = []
    for (piece, name), row in net["saves"].items():
        if row["by"] == "open" and (piece, name) not in told:
            out.append(f"NEW    {piece}:{row['at'][0][1]} saves {name} and nothing reads it: give it a reader, or a row in {ROWS}")
    for key, (verdict, move, _) in told.items():
        row = net["saves"].get(key)
        if row is None:
            out.append(f"GONE   {key[0]} no longer saves {key[1]}: take its row out of {ROWS}")
        elif verdict == "unread" and row["by"] == "piece":
            out.append(f"FED    {key[1]} is read by {row['who']} now: take its row out of {ROWS}")
        elif verdict not in ("unread", "person", "other") or verdict == "unread" and move not in MOVES:
            out.append(f"ROW    {key[0]} | {key[1]}: say unread, person or other, and a move: {', '.join(MOVES)}")
    return sorted(out)


def stacks_of(net: dict, piece: str) -> str:
    names = sorted(net["stacks"].get(piece.rsplit("/", 1)[0], ()))
    return ", ".join(names) or "no stack or preset"


def show(net: dict, told: dict) -> None:
    unread = [(MOVES.index(m) if m in MOVES else 9, not net["stacks"].get(k[0].rsplit("/", 1)[0]), k, m, why)
              for k, (v, m, why) in told.items() if v == "unread"]
    print(f"{len(unread)} saved files nothing reads:")
    for _, _, (piece, name), move, why in sorted(unread):
        print(f"  {move:5} {name:34} {piece.rsplit('/', 1)[-1]} ({stacks_of(net, piece)})\n        {why}")
    lost = nowhere(net, told)
    if lost:
        print(f"\n{len(lost)} more lead nowhere (their only reader's own files are unread):")
        for piece, name, who in lost:
            print(f"        {name:34} {piece.rsplit('/', 1)[-1]} -> {who.rsplit('/', 1)[-1]}")
    count = Counter(r["by"] for r in net["saves"].values())
    print(f"\n{len(net['saves'])} saves by {len({p for p, _ in net['saves']})} programs: "
          + ", ".join(f"{n} {by}" for by, n in count.most_common()) + f"; {net['blank']} lines save where their caller says.")


TAP = r'''
import atexit, json, os, runpy, sys
seen, PROGRAM = set(), sys.argv[1]
def hook(event, args):
    if event == "open" and isinstance(args[0], str):
        path, mode, flags = args
        if not (mode and set(mode) & set("wax+") or not mode and isinstance(flags, int) and flags & 3):
            return
    elif event == "os.rename":
        path = str(args[1])
    else:
        return
    frame = sys._getframe(1)
    while frame and frame.f_code.co_filename != PROGRAM:       # the program's own line, whatever wraps the write
        frame = frame.f_back
    if frame:
        seen.add((frame.f_lineno, path))
atexit.register(lambda: open(os.environ["GHM_TAP"], "w", encoding="utf-8").write(json.dumps(sorted(seen))))
sys.addaudithook(hook)
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")
'''


def watch(path: Path, root: Path = ROOT) -> list:
    """[(line, name)]: what `path --selftest` really saved from lines outside its proofs whose name the code did not give."""
    source = Source(path.read_text(encoding="utf-8"))
    known = {line: names for saves, line, _, names, _ in source.files() if saves}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tap, log = Path(tmp) / "tap.py", Path(tmp) / "tap.json"
        tap.write_text(TAP, encoding="utf-8")
        subprocess.run([sys.executable, "-B", str(tap), str(path), "--selftest"], cwd=root, capture_output=True, timeout=300,
                       env={**os.environ, "GHM_TAP": str(log)})
        got = json.loads(log.read_text(encoding="utf-8")) if log.is_file() else []
    out = set()
    for line, name in got:
        if line in known and not any(tells(n) for n in known[line]):
            out.add((line, short(name)))
    return sorted(out)


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        for piece, code in {
            "waste": 'import hookkit as kit\nLOG = "waste.jsonl"\ndef reply(ev):\n    path = kit.home(ev) / "night" / LOG\n'
                     '    with path.open("a") as out:\n        out.write("x")\ndef selftest():\n    open("made-up.txt", "w")\n',
            "built": 'from pathlib import Path\ndef where(day):\n    return Path("scratch") / f"day-{day}.csv"\n'
                     'def reply(ev):\n    where(ev["day"]).write_text("x")\n',
            "state": 'import hookkit as kit\ndef reply(ev):\n    old = kit.load(ev, "state.json")\n    kit.save(ev, "state.json", old)\n',
            "teller": 'from pathlib import Path\ndef reply(ev):\n    path = Path("scratch") / "whole.txt"\n    path.write_text("x")\n'
                      '    return f"the rest is at {path}"\n',
            "giver": 'import hookkit as kit\ndef reply(ev):\n    kit.save(ev, "night/given.json", {})\n',
            "taker": 'import hookkit as kit\ndef reply(ev):\n    got = kit.load(ev, "night/given.json")\n    kit.save(ev, "night/end.json", got)\n',
            "other": 'from pathlib import Path\ndef reply(ev):\n    return Path("elsewhere/waste.jsonl").read_text()\n',
            "first": 'KEEP = "first.log"\n', "second": 'KEEP = "second.log"\n',        # one name in two programs
            "borrower": 'import second as s\nfrom pathlib import Path\ndef reply(ev):\n    Path(s.KEEP).write_text("x")\n',
            "skilled": 'from pathlib import Path\ndef reply(ev):\n    Path("scratch/for-skill.md").write_text("x")\n',
        }.items():
            home = root / f"loadout/kits/k/{piece}/{piece}.base"
            home.mkdir(parents=True)
            (home / f"{piece}.py").write_text(code, encoding="utf-8")
        (root / "loadout/skills/s").mkdir(parents=True)
        (root / "loadout/skills/s/SKILL.md").write_text("Read scratch/for-skill.md first.\n", encoding="utf-8")
        (root / "loadout/stacks").mkdir()
        (root / "loadout/stacks/one.txt").write_text("kits/k/waste/waste.base\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"]):
            subprocess.run(["git", "-C", tmp, *args], capture_output=True)
        net = digest(root)
        got = {(p.rsplit("/", 1)[-1][:-3], n): r["by"] for (p, n), r in net["saves"].items()}
        want = {("waste", "night/waste.jsonl"): "open", ("built", "scratch/day-*.csv"): "open", ("state", "state.json"): "itself",
                ("teller", "scratch/whole.txt"): "told", ("giver", "night/given.json"): "piece", ("taker", "night/end.json"): "open",
                ("skilled", "scratch/for-skill.md"): "named", ("borrower", "second.log"): "open"}
        bad += [f"{k}: {got.get(k)}, want {v}" for k, v in want.items() if got.get(k) != v]
        bad += [f"seen and not there: {k}" for k in got if k not in want]
        name = lambda p: f"loadout/kits/k/{p}/{p}.base/{p}.py"
        told = {(name("waste"), "night/waste.jsonl"): ("unread", "wire", "w"), (name("taker"), "night/end.json"): ("unread", "stop", "w"),
                (name("giver"), "gone.txt"): ("unread", "stop", "w")}
        said = faults(net, told)
        bad += [f"check said {said}"] * ([s.split()[0] for s in said] != ["GONE", "NEW", "NEW"])
        bad += [f"leads nowhere: {nowhere(net, told)}"] * ([x[1] for x in nowhere(net, told)] != ["night/given.json"])
        bad += ["a stack was not found"] * (stacks_of(net, name("waste")) != "one")
        fed = {**net, "saves": {**net["saves"], (name("waste"), "night/waste.jsonl"): {"at": [("r", 1)], "by": "piece", "who": "x.py", "own": False}}}
        bad += ["a file that found its reader kept its row"] * (not any(f.startswith("FED") for f in faults(fed, told)))
        run = root / "run.py"
        run.write_text('import sys, tempfile\nfrom pathlib import Path\ndef put(path):\n    Path(path).write_text("x")\ndef selftest():\n'
                       '    put(tempfile.mkdtemp() + "/late-name.txt")\n'
                       'if "--selftest" in sys.argv:\n    selftest()\nelse:\n    put(sys.argv[1])\n', encoding="utf-8")
        bad += [f"watch: {watch(run, root)}"] * ([n.rsplit("/", 1)[-1] for _, n in watch(run, root)] != ["late-name.txt"])
    for b in bad:
        print("FAIL", b)
    print("metabolismGHM selftest:", "FAIL" if bad else "ok")
    return 1 if bad else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] == ["watch"] and len(argv) > 1:
        for line, name in watch(Path(argv[1]).resolve()):
            print(f"{argv[1]}:{line} saves {name}")
        return 0
    net, told = digest(), rows()
    if "--json" in argv:
        print(json.dumps({"saves": [{"piece": p, "file": n, "at": r["at"], "read_by": r["by"], "who": r["who"], "row": told.get((p, n))}
                                    for (p, n), r in net["saves"].items()], "nowhere": nowhere(net, told)}, indent=1))
    elif argv[:1] == ["check"]:
        found = faults(net, told)
        print("\n".join(found) or "METABOLISM OK")
        return 1 if found else 0
    elif argv[:1] in (["all"], ["piece"]):
        for (piece, name), row in net["saves"].items():
            if argv[0] == "all" or len(argv) > 1 and argv[1] in piece:
                verdict = " ".join(told.get((piece, name), ("",))[:2])
                print(f"{verdict or row['by']:12} {name:40} {piece}:{row['at'][0][1]}  {row['who']}")
    else:
        show(net, told)
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
