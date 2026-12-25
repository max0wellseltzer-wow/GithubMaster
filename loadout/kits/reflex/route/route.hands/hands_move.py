"""hands_move: the chore of route.hands that moves a file or folder with everything that points at it. No model is asked.

It rewrites what it can prove points at the moved file (Python imports by ast, relative JavaScript imports and markdown
links by resolving them, whole paths by their text), refuses a reference it can see and cannot rewrite, and lists the
places that only name it. Standard library only.
"""

from __future__ import annotations

import ast
import os
import re
import sys
import urllib.parse
import warnings
from collections import Counter, defaultdict
from pathlib import PurePosixPath

from hands_desk import Refused, chore
from hands_jobs import line_end, one_or_many, outside_fences, shown_line

MD_LINK = re.compile(r"(\]\(\s*<?)([^)\s<>]+)|(^ {0,3}\[[^\]]+\]:\s+<?)([^\s<>]+)|((?:src|href)=\")([^\"]+)", re.M)
JS_KINDS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte")
JS_FROM = re.compile(r"((?:\bfrom|\bimport|\brequire\(|\bimport\()\s*)(['\"])(\.{1,2}/[^'\"\n]*|\.{1,2})\2")
STYLE_FROM = re.compile(r"((?:@import|@use|@forward)\s+|url\(\s*)(['\"]?)(\.{1,2}/[^'\")\s]+)\2")


def python_tree(text: str):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.parse(text.removeprefix("\ufeff"))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def near_path(target: str, folder: str) -> str:
    """target as it is written from folder ("" is the top)."""
    return PurePosixPath(os.path.relpath("/" + target, "/" + folder).replace("\\", "/")).as_posix()


def joined(folder: str, name: str) -> str | None:
    """The path name leads to from folder, from the top; None when it leaves the checkout."""
    whole = os.path.normpath(os.path.join("/top", folder, name)).replace("\\", "/")
    return whole.removeprefix("/top").removeprefix("/") if whole == "/top" or whole.startswith("/top/") else None


class Moving:
    """One move: which file goes where, and each kind of reference rewritten from what it resolves to."""
    def __init__(self, desk, old: str, new: str):
        self.desk, self.old, self.new = desk, old, new
        self.names = desk.names()
        self.have = set(self.names)
        self.folders = {parent.as_posix() for n in self.names for parent in PurePosixPath(n).parents} - {"."}
        self.is_folder = old not in self.have
        self.map = {n: new + n[len(old):] for n in self.names if n == old or n.startswith(old + "/")}
        self.fixed: Counter = Counter()
        self.reading, self.doubts = "", []              # the text of the file at hand; imports that most likely mean another file
        # Python: a module's name is the end of its path, so `a.b` may be src/a/b.py, a/b.py or a/b/__init__.py
        self.by_name = defaultdict(list)
        for n in self.names:
            if n.endswith(".py"):
                parts = self.dotted(n)
                for k in range(len(parts)):
                    self.by_name[".".join(parts[k:])].append(n)

    def goes(self, target: str) -> str | None:
        """Where a file or folder ends up; itself when it stays; None when there is no such thing."""
        if target in self.map:
            return self.map[target]
        if self.is_folder and (target == self.old or target.startswith(self.old + "/")) and target in self.folders:
            return self.new + target[len(self.old):]
        return target if target in self.have or target in self.folders else None

    def linked(self, rel: str, text: str) -> str:
        """Markdown links and html src/href, relative to the note or to the top (/...)."""
        here, there = PurePosixPath(rel).parent.as_posix(), PurePosixPath(self.map.get(rel, rel)).parent.as_posix()

        def fix(m):
            lead, link = next((m.group(n), m.group(n + 1)) for n in (1, 3, 5) if m.group(n) is not None)
            path, mark, rest = re.match(r"([^#?]*)([#?]?)(.*)", link, re.S).groups()
            if not path or re.match(r"[a-zA-Z][\w+.-]*:|//", path):
                return m.group()
            plain, rooted = urllib.parse.unquote(path), path.startswith("/")
            target = joined("" if rooted else here, plain.lstrip("/") if rooted else plain)
            end = self.goes(target) if target else None
            if end is None:
                return m.group()
            made = "/" + end if rooted else near_path(end, there)
            if made.strip("/") == os.path.normpath(plain).replace("\\", "/").strip("/"):
                return m.group()
            made = ("./" if path.startswith("./") and not made.startswith("..") else "") + made + ("/" if path.endswith("/") else "")
            self.fixed["links"] += 1
            return lead + (urllib.parse.quote(made, safe="/@+~,=!$&*;:'") if "%" in path or " " in made else made) + mark + rest
        rows = text.split("\n")
        free = {n for n, _ in outside_fences(rows)}
        return "\n".join(MD_LINK.sub(fix, row) if n in free else row for n, row in enumerate(rows))

    def scripted(self, rel: str, text: str) -> str:
        """Relative imports of JavaScript, TypeScript and style sheets."""
        here, there = PurePosixPath(rel).parent.as_posix(), PurePosixPath(self.map.get(rel, rel)).parent.as_posix()
        style = rel.endswith((".css", ".scss", ".sass", ".less"))

        def fix(m):
            lead, quote, name = m.group(1), m.group(2), m.group(3)
            target = joined(here, name)
            if target is None:
                return m.group()
            tails = ["", ".scss", ".css", ".less"] if style else ["", *JS_KINDS, ".json", ".css", ".scss", *(f"/index{k}" for k in JS_KINDS)]
            swap = [(re.sub(r"\.([cm]?)jsx?$", rf".\1{k}", target), "") for k in ("ts", "tsx")] if re.search(r"\.[cm]?jsx?$", target) else []
            hit = next(((target + tail, tail) for tail in tails if target + tail in self.have), None) or next((s for s in swap if s[0] in self.have), None)
            if hit is None:
                return m.group()
            end = self.map.get(hit[0], hit[0])
            if end == hit[0] and here == there:
                return m.group()
            if hit[1]:                                             # written without its ending, or as its folder: still so
                if end.endswith(hit[1]):
                    end = end[:-len(hit[1])]
                elif not hit[1].startswith("/index"):
                    end = end.rsplit(".", 1)[0]
            elif not end.endswith(PurePosixPath(target).suffix):   # ./x.js that is x.ts on disk
                end = end[:-len(PurePosixPath(end).suffix)] + PurePosixPath(target).suffix
            made = near_path(end, there)
            made = made if made.startswith(".") else "./" + made
            if made == name:
                return m.group()
            self.fixed["script imports"] += 1
            return f"{lead}{quote}{made}{quote}"
        return (STYLE_FROM if style else JS_FROM).sub(fix, text)

    def found_module(self, rel: str, name: str) -> str | None:
        """The one file an absolute import can mean, when a moved file is among them. Refused when it cannot be told."""
        hits = self.by_name.get(name, [])
        if not any(h in self.map for h in hits):
            return None
        tail = name.replace(".", "/")
        for root in ("", PurePosixPath(rel).parent.as_posix() + "/", "src/", "lib/"):
            root = "" if root == "./" else root
            own = [h for h in hits if h in (f"{root}{tail}.py", f"{root}{tail}/__init__.py")]
            if own:
                return own[0] if own[0] in self.map else None
        if len(hits) == 1:
            return hits[0]
        # found through sys.path, then: a file that means the moved one has to name the folder it is in
        if not any(PurePosixPath(h).parent.name in self.reading for h in hits if h in self.map):
            self.doubts.append(f"{rel} imports {name}: one of {len(hits)} files of that name, and it does not name the moved one's folder")
            return None
        raise Refused(f"{rel} imports {name}, which could be any of {', '.join(hits[:4])}: move this one by hand")

    @staticmethod
    def dotted(path: str) -> list:
        parts = path[:-3].split("/")
        return parts[:-1] if parts[-1] == "__init__" else parts

    def new_name(self, rel: str, name: str, target: str) -> str:
        """The import name of a moved module, from the same root as the old one."""
        old, new, count = self.dotted(target), self.dotted(self.map[target]), len(name.split("."))
        root = old[:len(old) - count]
        if rel in self.map and "/".join([*root, ""]).startswith(self.old + "/"):
            return name                                            # the folder both are in moves whole: nothing between them changes
        if new[:len(root)] != root or len(new) == len(root) or not all(part.isidentifier() for part in new[len(root):]):
            raise Refused(f"{rel} imports {name}, and from {'/'.join(root) or 'the top'} the new place has no import name: move this one by hand")
        return ".".join(new[len(root):])

    def python(self, rel: str, text: str) -> str:
        self.reading, tree = text, python_tree(text)
        if tree is None:
            if any(re.search(rf"\b{re.escape(self.dotted(n)[-1])}\b", text) for n in self.map if n.endswith(".py") and self.dotted(n)):
                raise Refused(f"{rel} does not parse and may import what moves: mend it first")
            return text
        rows, edits, everywhere, end = text.split("\n"), [], {}, line_end(text)
        here = PurePosixPath(rel).parent.parts
        gone_to = PurePosixPath(self.map.get(rel, rel)).parent.parts

        def spot(node, made: str) -> None:
            first, last = rows[node.lineno - 1], rows[node.end_lineno - 1]
            note = last.encode()[node.end_col_offset:].decode().rstrip("\r")
            if first[:node.col_offset].strip() or note.split("#")[0].strip():
                raise Refused(f"{rel}:{node.lineno}: this import shares its line with other code: change it by hand, then move")
            if node.end_lineno > node.lineno and any("#" in row for row in rows[node.lineno - 1:node.end_lineno - 1]):
                raise Refused(f"{rel}:{node.lineno}: this import holds comments: change it by hand, then move")
            pad = first[:node.col_offset]
            edits.append((node.lineno, node.end_lineno, "\n".join(pad + line + ("\r" if end == "\r\n" else "") for line in (made + note).split("\n"))))

        def named(alias) -> str:
            return alias.name + (f" as {alias.asname}" if alias.asname else "")

        def plain_import(node) -> None:
            made, touched = [], False
            for alias in node.names:
                target = self.found_module(rel, alias.name)
                name = self.new_name(rel, alias.name, target) if target else alias.name
                if name == alias.name:
                    made.append(f"import {named(alias)}")
                    continue
                touched = True
                if alias.asname or "." in alias.name:
                    made.append(f"import {name}" + (f" as {alias.asname}" if alias.asname else ""))
                    if not alias.asname:
                        everywhere[alias.name] = name              # a.b.f() in the code follows its import
                elif name.rpartition(".")[2] == alias.name:
                    made.append(f"from {name.rpartition('.')[0]} import {alias.name}")
                else:
                    made.append(f"import {name} as {alias.name}")
            if touched:
                spot(node, "\n".join(made))

        def relative_import(node) -> None:
            level, module = node.level, node.module or ""
            if level - 1 > len(here):
                return
            stem = "/".join([*here[:len(here) - level + 1], *filter(None, module.split("."))])
            target = next((c for c in (f"{stem}.py", f"{stem}/__init__.py") if c in self.have), None) if stem else None
            if module and target and not any(f"{stem}/{alias.name}.py" in self.map or f"{stem}/{alias.name}/__init__.py" in self.map for alias in node.names):
                final = self.map.get(target, target)
                if final == target and here == gone_to:
                    return
                name, up = self.dotted(final), 0
                while tuple(name[:len(gone_to) - up]) != gone_to[:len(gone_to) - up]:
                    up += 1
                rest = name[len(gone_to) - up:]
                if "." * (up + 1) + ".".join(rest) != "." * level + module:
                    if not rest or not all(p.isidentifier() for p in rest):
                        raise Refused(f"{rel}:{node.lineno}: this relative import has no form at the new place: change it by hand, then move")
                    spot(node, f"from {'.' * (up + 1)}{'.'.join(rest)} import {', '.join(map(named, node.names))}")
                return
            for alias in node.names:                               # from . import name / from .sub import name (a folder)
                spots = ("/".join(filter(None, (stem, alias.name))) + tail for tail in (".py", "/__init__.py"))
                held = next((c for c in spots if c in self.have), "")
                moved, me = held in self.map, here != gone_to
                both = moved and me and near_path(self.map[held], "/".join(gone_to)) == near_path(held, "/".join(here))
                if (moved or (me and (held or target))) and not both:
                    raise Refused(f"{rel}:{node.lineno}: `from {'.' * level}{module} import {alias.name}` would break: change it by hand, then move")

        def absolute_import(node) -> None:
            module = node.module
            target = self.found_module(rel, module)
            name = self.new_name(rel, module, target) if target else module
            if name != module:
                spot(node, f"from {name} import {', '.join(map(named, node.names))}")
                if "." in module:
                    everywhere[module] = name
                return
            stay, out = [], []
            for alias in node.names:
                whole = f"{module}.{alias.name}"
                held = self.found_module(rel, whole) if whole in self.by_name else None
                fresh = self.new_name(rel, whole, held) if held else whole
                if fresh == whole:
                    stay.append(named(alias))
                    continue
                parent, _, last = fresh.rpartition(".")
                keep = alias.asname or alias.name
                out.append((f"from {parent} import {last}" if parent else f"import {last}") + (f" as {keep}" if keep != last else ""))
            if out:
                spot(node, "\n".join(([f"from {module} import {', '.join(stay)}"] if stay else []) + out))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                plain_import(node)
            elif isinstance(node, ast.ImportFrom):
                (relative_import if node.level else absolute_import)(node)
        for first, last, made in sorted(edits, reverse=True):
            rows[first - 1:last] = [made]
            self.fixed["python imports"] += 1
        text = "\n".join(rows)
        for name, fresh in everywhere.items():                     # code and strings (mock.patch("a.b.f")) alike
            text = re.sub(rf"(?<![\w.]){re.escape(name)}(?!\w)", fresh, text)
        return text

    def mentioned(self, rel: str, text: str) -> str:
        """Whole paths from the top, wherever they are written. A markdown link is not text: linked() has judged it."""
        links = [m.span() for m in MD_LINK.finditer(text)] if rel.lower().endswith((".md", ".markdown", ".html")) else []

        def fix(m):
            if any(a <= m.start() < b for a, b in links):
                return m.group()
            path = m.group().rstrip(".").rstrip("/")
            end = self.goes(path)
            if end is None or end == path:
                return m.group()
            self.fixed["paths"] += 1
            return end + m.group()[len(path):]
        if "/" not in self.old and not self.is_folder:
            return text                                            # `utils.py` alone is a name, not a path: listed instead
        return re.sub(rf"(?<![\w./\\-]){re.escape(self.old)}" + (r"/[\w./@+-]*" if self.is_folder else r"(?![\w/-]|\.\w)"), fix, text)

    def rewritten(self, rel: str, text: str) -> str:
        after = text
        if rel.endswith(".py"):
            after = self.python(rel, after)
        elif rel.lower().endswith((".md", ".markdown", ".html")):
            after = self.linked(rel, after)
        elif rel.endswith((*JS_KINDS, ".css", ".scss", ".sass", ".less")):
            after = self.scripted(rel, after)
        return self.mentioned(rel, after)


@chore("move", "<file or folder> <new place>", "a file or folder moved or renamed, with the imports, links and paths that point at it", 2, 2, edits=True)
def do_move(desk, words, flags):
    old, new = desk.path(words[0]), desk.path(words[1])
    names = desk.names()
    if words[1].endswith(("/", "\\")) or any(n.startswith(new + "/") for n in names):
        new = f"{new}/{old.rsplit('/', 1)[-1]}"                    # into a folder, as mv does
    if new == old or new.startswith(old + "/"):
        raise Refused(f"{new} is the same place, or inside it")
    go = Moving(desk, old, new)
    if not go.map:
        raise Refused(f"there is no {old} here (paths are from {desk.top})")
    if new in names or any(n.startswith(new + "/") for n in names) or desk.bytes(new) is not None:
        raise Refused(f"{new} is there already")
    for n in go.map:
        if why := desk.closed(n, edit=True):
            raise Refused(f"{n}: {why}")
    leaf, eyes, held = old.rsplit("/", 1)[-1], [], {}
    stems = {leaf, leaf.rsplit(".", 1)[0], *(PurePosixPath(n).stem for n in go.map), *(PurePosixPath(n).parent.name for n in go.map if n.endswith("__init__.py"))}
    hint = re.compile("|".join(re.escape(s) for s in sorted(stems - {"", "__init__", "index"}, key=len, reverse=True)) or r"(?!)")
    lists = not go.is_folder and (leaf != new.rsplit("/", 1)[-1] or "/" not in old)
    for rel, text in desk.texts([]):
        if rel not in go.map and not hint.search(text):
            continue
        after = go.rewritten(rel, text)
        if after != text:
            if why := desk.closed(rel, edit=True):
                raise Refused(f"{rel} points at what moves, and {why}: nothing was moved")
            held[rel] = after
        for n, row in enumerate(after.split("\n") if lists and rel not in go.map and not rel.startswith(".claude/hooks/") else [], 1):
            if len(eyes) < 40 and re.search(rf"(?<![\w-]){re.escape(leaf)}(?![\w-])", row) and new not in row:
                eyes.append(f"{rel}:{n}: {shown_line(row, 80)}")
    for rel, text in held.items():
        if rel not in go.map:
            desk.write(rel, text)
    for rel, target in go.map.items():
        data = desk.bytes(rel)
        desk.write(target, held.get(rel, data))
        desk.delete(rel)
        if rel.endswith(".py") and b"__file__" in data and PurePosixPath(rel).parent != PurePosixPath(target).parent:
            eyes.insert(0, f"{target} finds things from its own place (__file__)")
    desk.say(f"move: {old} -> {new} ({one_or_many(len(go.map), 'file')}); rewritten: " +
             (", ".join(f"{n} {kind}" for kind, n in sorted(go.fixed.items())) or "nothing pointed at it"))
    eyes = go.doubts[:3] + eyes
    if eyes:
        desk.say(f"  only name it, not changed, for you to judge ({len(eyes)}):")
        for line in eyes[:6]:
            desk.say(f"    {line}")


if __name__ == "__main__":
    sys.exit("hands_move.py is a part of route.hands: run route_hands.py")
