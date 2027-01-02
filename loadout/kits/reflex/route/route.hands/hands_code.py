"""hands_code: the chores of route.hands that know code and git: bump a version, take unused imports out, list the
environment, and say what changed, what is broken and what is there. No model is asked. Moving files is hands_move.py.
Standard library only.
"""

from __future__ import annotations

import ast
import os
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from pathlib import PurePosixPath

import hookkit as kit
from hands_desk import SECRET, Refused, chore, parse_fault, whole_flag
from hands_jobs import MARKS, heading_slugs, line_end, loaded_json, one_or_many, outside_fences, shown_line
from hands_move import JS_KINDS, MD_LINK, joined, python_tree

VERSION_FILES = re.compile(r"package(-lock)?\.json|(pyproject|Cargo)\.toml|VERSION|[^/]+/([^/]+/)?(__init__|_version|__about__|version)\.py")
SIDE_EFFECTS = {"readline", "rlcompleter", "antigravity", "this", "site", "sitecustomize"}


# ---- versions, imports, settings -----------------------------------------------------------------------------------
def version_spots(rel: str, text: str) -> list:
    """[(start, end, version)] of the project's own version in one file."""
    name = rel.rsplit("/", 1)[-1]
    if re.fullmatch(r"(package(-lock)?|plugin|manifest)\.json", name):
        data = loaded_json(rel, text)
        if not isinstance(data, dict) or not isinstance(data.get("version"), str):
            return []
        found = [m for m in re.finditer(r'"version"\s*:\s*"([^"]*)"', text)][:2 if "-lock." in name and "packages" in data else 1]
        if any(m.group(1) != data["version"] for m in found):
            raise Refused(f"{rel}: its first \"version\" is not the project's own: change this one by hand")
        return [(*m.span(1), m.group(1)) for m in found]
    if name in ("pyproject.toml", "Cargo.toml"):
        head = re.search(r"^\[(?:project|tool\.poetry|package|workspace\.package)\][^\n]*\n((?:(?!\[)[^\n]*\n?)*)", text, re.M)
        m = re.search(r"^version\s*=\s*[\"']([^\"']+)[\"']", head.group(1), re.M) if head else None
        return [(head.start(1) + m.start(1), head.start(1) + m.end(1), m.group(1))] if m else []
    if name == "VERSION":
        m = re.fullmatch(r"\s*(\S+)\s*", text)
        return [(*m.span(1), m.group(1))] if m else []
    return [(*m.span(1), m.group(1)) for m in re.finditer(r"^__version__\s*(?::\s*str\s*)?=\s*[\"']([^\"']+)[\"']", text, re.M)][:1]


@chore("bump", "major|minor|patch|<version> [<file>...]", "the project's version, in every file at the top that states it; refused when they disagree", 1, None, edits=True)
def do_bump(desk, words, flags):
    asked = [desk.path(w) for w in words[1:]] or [n for n in desk.names() if VERSION_FILES.fullmatch(n) and not desk.closed(n)]
    spots = {n: found for n in asked if (found := version_spots(n, desk.text(n)))}
    if not spots:
        raise Refused("no version found (package.json, pyproject.toml, Cargo.toml, VERSION, __version__): name the file")
    said = {v for found in spots.values() for _, _, v in found}
    if len(said) > 1:
        raise Refused("the files disagree: " + ", ".join(f"{n} {found[0][2]}" for n, found in spots.items()) + ". Name the files that belong together")
    old, kind = said.pop(), words[0].lower()
    plain = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", old)
    if kind in ("major", "minor", "patch"):
        if not plain:
            raise Refused(f"{old} is not a plain x.y.z version: give the whole new one")
        a, b, c = map(int, plain.groups())
        new = {"major": f"{a + 1}.0.0", "minor": f"{a}.{b + 1}.0", "patch": f"{a}.{b}.{c + 1}"}[kind]
    else:
        new = words[0].removeprefix("v")
        if not re.fullmatch(r"\d+(\.\d+)+([-+.]?[0-9A-Za-z.-]+)?", new):
            raise Refused(f"{words[0]!r} is no version: say major, minor, patch or one like 1.4.0")
        both = [tuple(map(int, m.groups())) if (m := re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", v)) else None for v in (old, new)]
        if new == old or (None not in both and both[1] < both[0]):
            raise Refused(f"the version is {old}: {new} is not above it")
    for rel, found in spots.items():
        text = desk.text(rel)
        for start, end, _ in reversed(found):
            text = text[:start] + new + text[end:]
        desk.write(rel, text)
    desk.say(f"bump: {old} -> {new} in {', '.join(spots)}")
    for name, lock in (("Cargo.toml", "Cargo.lock"), ("pyproject.toml", "uv.lock")):
        if name in spots and lock in desk.names():
            desk.say(f"  {lock} states it too: its own tool writes that file")


def unused_imports(desk, globs: list, edit: bool = False) -> list:
    """[(file, node, [aliases nothing uses])]: names whose word is nowhere else in the file, nor taken from it by another file."""
    out, globs = [], globs or desk.changed_names()
    for rel, text in desk.texts(globs, edit) if globs else []:
        if not rel.endswith(".py") or rel.rsplit("/", 1)[-1] in ("__init__.py", "conftest.py") or re.search(r"\b(globals|eval|exec|locals|vars)\(", text):
            continue
        tree, rows = python_tree(text), text.split("\n")
        for node in tree.body if tree else []:
            if not isinstance(node, (ast.Import, ast.ImportFrom)) or getattr(node, "module", "") == "__future__":
                continue
            own = "\n".join(rows[node.lineno - 1:node.end_lineno])
            if "#" in own or ";" in own:                           # a noqa, a type comment, a reason: somebody meant it
                continue
            rest = "\n".join(rows[:node.lineno - 1] + rows[node.end_lineno:])
            idle = [a for a in node.names if a.name != "*" and a.asname != a.name
                    and not re.search(rf"\b{re.escape(a.asname or a.name.split('.')[0])}\b", rest)]
            if idle:
                out.append((rel, node, idle))
    others, kept = dict(desk.texts(["*.py"])) if out else {}, []
    for rel, node, idle in out:
        stem = re.compile(rf"\b{re.escape(PurePosixPath(rel).stem)}\b")
        near = [held for other, held in others.items() if other != rel and stem.search(held)]
        idle = [a for a in idle if not any(re.search(rf"\b{re.escape(a.asname or a.name)}\b", held) for held in near)]
        if idle:
            kept.append((rel, node, idle))
    return kept


@chore("unused", "[<file, folder or glob>...]", "Python imports nothing uses (no name: in the files you changed)", 0)
def do_unused(desk, words, flags):
    found = unused_imports(desk, words)
    desk.say(f"unused: {one_or_many(sum(len(idle) for _, _, idle in found), 'import')} nothing uses")
    for rel, node, idle in found[:30]:
        desk.say(f"  {rel}:{node.lineno}: {', '.join(a.asname or a.name for a in idle)}")


@chore("drop-unused", "[<file, folder or glob>...]", "those imports taken out; an `import x` of a package stays, since importing it may do something", 0, None, edits=True)
def do_drop_unused(desk, words, flags):
    by_file, stays, count = defaultdict(list), [], 0
    for rel, node, idle in unused_imports(desk, words, edit=True):
        gone = [a for a in idle if isinstance(node, ast.ImportFrom) or (a.name.split(".")[0] in sys.stdlib_module_names and a.name not in SIDE_EFFECTS)]
        stays += [f"{rel}:{node.lineno}: import {a.name}" for a in idle if a not in gone]
        if gone:
            by_file[rel].append((node, gone))
    for rel, edits in by_file.items():
        rows = desk.text(rel).split("\n")
        cr = "\r" if line_end(desk.text(rel)) == "\r\n" else ""
        for node, gone in sorted(edits, key=lambda e: -e[0].lineno):
            left = [a.name + (f" as {a.asname}" if a.asname else "") for a in node.names if a not in gone]
            head = "import " if isinstance(node, ast.Import) else f"from {'.' * node.level}{node.module or ''} import "
            line = head + ", ".join(left)
            made = [] if not left else [line + cr] if len(line) <= 88 or isinstance(node, ast.Import) else \
                [f"{head}({cr}", *(f"    {name},{cr}" for name in left), f"){cr}"]
            rows[node.lineno - 1:node.end_lineno] = made
            count += len(gone)
        desk.write(rel, "\n".join(rows))
    desk.say(f"drop-unused: {one_or_many(count, 'import')} out of {one_or_many(len(by_file), 'file')}")
    if stays:
        desk.say(f"  kept, importing may be the point: {'; '.join(stays[:5])}")


ENV_READ = re.compile(r"""(?:os\.environ(?:\.get\(|\[|\.setdefault\(|\.pop\()|os\.getenv\(|\bgetenv\(|\bENV\[|\bENV\.fetch\(|Deno\.env\.get\()\s*['"]([A-Za-z_]\w*)['"]"""
                      r"""|(?:process\.env|import\.meta\.env)(?:\.([A-Za-z_]\w*)|\[['"]([A-Za-z_]\w*)['"]\])""")
SYSTEM_OWN = {"PATH", "HOME", "USER", "PWD", "SHELL", "TMPDIR", "TEMP", "NODE_ENV", "CI"}


@chore("env", "[<file, folder or glob>...] [--example <file>]",
       "the environment variables the code reads, and where (--example .env.example: those it lacks are added there, with no value)",
       0, None, {"example": True})
def do_env(desk, words, flags):
    found = defaultdict(list)
    for rel, text in desk.texts(words):
        for m in ENV_READ.finditer(text) if rel.endswith((".py", ".rb", ".go", *JS_KINDS)) else ():
            found[next(filter(None, m.groups()))].append(f"{rel}:{text.count(chr(10), 0, m.start()) + 1}")
    if "example" not in flags:
        desk.say(f"env: the code reads {one_or_many(len(found), 'variable')}")
        for name, spots in sorted(found.items()):
            desk.say(f"  {name}  {', '.join(spots[:3])}" + (f" and {len(spots) - 3} more" if len(spots) > 3 else ""))
        return
    rel = desk.path(flags["example"])
    if SECRET.search(rel) or not re.search(r"example|sample|template", rel):
        raise Refused(f"{rel} may hold real values: this writes an example file only")
    text = desk.text(rel) if desk.bytes(rel) is not None else ""
    have = set(re.findall(r"^\s*#?\s*(?:export\s+)?([A-Za-z_]\w*)\s*=", text, re.M))
    fresh, end = [n for n in sorted(found) if n not in have | SYSTEM_OWN], line_end(text)
    if fresh:
        desk.write(rel, text + ("" if not text or text.endswith("\n") else end) + "".join(f"{n}={end}" for n in fresh))
    desk.say(f"env: {one_or_many(len(fresh), 'name')} added to {rel}" + (f": {', '.join(fresh[:12])}" if fresh else ""))


# ---- what changed --------------------------------------------------------------------------------------------------
DEFINED = re.compile(r"^(?:export\s+)?(?:default\s+)?(?:pub(?:\([a-z]+\))?\s+)?(?:async\s+)?(?:abstract\s+)?"
                     r"(?:function\*?|class|interface|type|enum|struct|trait|fn|func(?:\s+\([^)]*\))?|def|module)\s+([A-Za-z_$][\w$]*)", re.M)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def code_by_name(rel: str, text: str) -> dict:
    """{name: its code} of the functions and classes a file defines (methods as Class.name); names only outside Python."""
    if not rel.endswith(".py"):
        return dict.fromkeys(DEFINED.findall(text), "") if rel.endswith((*JS_KINDS, ".go", ".rs", ".java", ".rb", ".php", ".swift", ".kt")) else {}
    out, tree = {}, python_tree(text)
    for node in tree.body if tree else []:
        if isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            inner = [n for n in node.body if isinstance(n, FUNCTIONS)] if isinstance(node, ast.ClassDef) else []
            out.update({f"{node.name}.{n.name}": ast.dump(n) for n in inner})
            node.body = [n for n in node.body if n not in inner]
            out[node.name] = ast.dump(node)
    return out


def what_changed(desk, base: str = "", staged: bool = False) -> list:
    """[(sign, file, old name, +, -, added names, changed names, removed names)] against a commit, or the last one."""
    top, since = desk.top, "HEAD"
    if base:
        since = kit.git(top, "merge-base", base, "HEAD").strip() if not base.startswith("-") else ""
        if not since:
            raise Refused(f"git knows no {base!r} that shares history with this branch")
    side = ["--cached"] if staged else []
    raw, counts, i = kit.git(top, "diff", "--numstat", "-M", "-z", *side, since).split("\0"), {}, 0
    while i < len(raw) and raw[i]:
        plus, minus, name = raw[i].split("\t", 2)
        if not name:                                               # a moved file: its two names follow
            name, i = raw[i + 2], i + 2
        counts[name], i = (plus, minus), i + 1
    signs, rows, out, i = kit.git(top, "diff", "--name-status", "-M", "-z", *side, since).split("\0"), [], [], 0
    while i + 1 < len(signs):
        sign, old, new = signs[i][:1], signs[i + 1], signs[i + 1]
        i += 2
        if sign in ("R", "C"):
            new, i = signs[i], i + 1
        rows.append((sign, old, new))
    if not staged:
        have = set(desk.names())
        rows += [("A", n, n) for n in kit.git(top, "ls-files", "-z", "--others", "--exclude-standard").split("\0") if n in have]
    for sign, old, new in rows:
        if desk.closed(new):
            out.append((sign, new, old, "?", "?", [], [], []))
            continue
        before = kit.git(top, "show", f"{since}:{old}") if sign != "A" else ""
        try:
            after = "" if sign == "D" else kit.git(top, "show", f":{new}") if staged else desk.text(new)
        except Refused:
            after = ""                                             # a picture, a link: it has no names to compare
        a, b = code_by_name(old, before), code_by_name(new, after)
        plus, minus = counts.get(new, (str(after.count("\n")), "0"))
        out.append((sign, new, old, plus, minus, [n for n in b if n not in a], [n for n in b if n in a and a[n] != b[n]], [n for n in a if n not in b]))
    return out


def change_line(row: tuple) -> str:
    sign, new, old, plus, minus, added, changed, removed = row
    word = {"A": "new, ", "D": "deleted, ", "R": "moved, "}.get(sign, "")
    names = "; ".join(f"{verb} {', '.join(got[:6])}" + (f" +{len(got) - 6}" if len(got) > 6 else "")
                      for verb, got in (("adds", added), ("changes", changed), ("removes", removed)) if got)
    return (f"{old} -> {new}" if sign == "R" else new) + f" ({word}+{plus} -{minus})" + (f": {names}" if names else "")


@chore("changed", "[<branch or commit>]", "what changed since the last commit, or since a branch: files, lines, and the functions added, changed, removed", 0, 1)
def do_changed(desk, words, flags):
    rows = what_changed(desk, *words)
    desk.say(f"changed: {one_or_many(len(rows), 'file')}" + (f" since {words[0]}" if words else " since the last commit"))
    for row in rows[:40]:
        desk.say(f"  {change_line(row)}")
    if len(rows) > 40:
        desk.say(f"  and {len(rows) - 40} more")


@chore("message", "", "a commit message drafted from the staged changes (none staged: from all of them); it says what, you add why", 0, 0)
def do_message(desk, words, flags):
    rows = what_changed(desk, staged=bool(kit.git(desk.top, "diff", "--cached", "--name-only").strip()))
    if not rows:
        raise Refused("nothing has changed since the last commit")
    kinds = {row[0] for row in rows}
    verb = {"A": "Add", "D": "Remove", "R": "Move"}.get(kinds.pop(), "Update") if len(kinds) == 1 else "Update"
    if len(rows) == 1:
        sign, new, old, _, _, added, changed, removed = rows[0]
        names = added if added and not changed else changed or added or removed
        if sign == "M" and names:
            verb = "Add" if names is added else "Remove" if names is removed else "Change"
        subject = f"Move {old} to {new}" if sign == "R" else f"{verb} {new}" if sign in "AD" or not names else \
            f"{verb} {', '.join(names[:3])}{' and more' if len(names) > 3 else ''} in {new.rsplit('/', 1)[-1]}"
    else:
        folder = os.path.commonpath([row[1] for row in rows]).replace("\\", "/")
        subject = f"{verb} {len(rows)} files" + (f" in {folder}" if folder else "")
    desk.say(subject if len(subject) <= 72 else subject[:69] + "...")
    if len(rows) > 1 or rows[0][5] or rows[0][6]:
        desk.say("")
        for row in rows[:15]:
            desk.say(f"- {change_line(row)}")
        if len(rows) > 15:
            desk.say(f"- and {len(rows) - 15} more files")


@chore("notes", "[<tag or commit>]", "release notes from the commits since a tag (none given: the newest tag), grouped by kind", 0, 1)
def do_notes(desk, words, flags):
    since = words[0] if words else kit.git(desk.top, "describe", "--tags", "--abbrev=0").strip()
    if since.startswith("-") or (since and not kit.git(desk.top, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}").strip()):
        raise Refused(f"git knows no {since!r}")
    lines = kit.git(desk.top, "log", "--no-merges", "--format=%h%x09%s", *([f"{since}..HEAD"] if since else ["-50"])).splitlines()
    heads = {"feat": "Added", "add": "Added", "fix": "Fixed", "perf": "Faster", "docs": "Docs", "doc": "Docs", "test": "Tests", "tests": "Tests", "refactor": "Inside",
             "chore": "Inside", "ci": "Inside", "build": "Inside", "style": "Inside", "remove": "Removed", "revert": "Undone"}
    groups = defaultdict(list)
    for line in lines:
        sha, _, subject = line.partition("\t")
        m = re.match(r"(\w+)(?:\([^)]*\))?(!)?:\s*(.+)", subject)
        word = (m.group(1) if m else subject.split(" ", 1)[0]).lower()
        kind = next((heads[w] for w in (word, word.removesuffix("s"), word.removesuffix("d"), word.removesuffix("ed"), word.removesuffix("es")) if w in heads), "Changed")
        groups["BREAKING" if m and m.group(2) else kind].append(f"- {m.group(3) if m and word in heads else subject} ({sha})")
    desk.say(f"## {one_or_many(len(lines), 'commit')} " + (f"since {since}" if since else "(no tag yet: the newest 50)"))
    for head in ("BREAKING", "Added", "Changed", "Fixed", "Faster", "Removed", "Undone", "Docs", "Tests", "Inside"):
        for n, line in enumerate(groups[head]):
            desk.say(line if n else f"\n### {head}\n{line}")


# ---- what is broken, what is there ---------------------------------------------------------------------------------
@chore("check", "[<file, folder or glob>...]", "files that do not parse (Python, JSON, TOML), conflict marks, a key twice in JSON (no name: the files you changed)", 0)
def do_check(desk, words, flags):
    bad, count, globs = [], 0, words or desk.changed_names()
    for rel, text in desk.texts(globs) if globs else []:
        count += 1
        fault = parse_fault(rel, text.encode("utf-8"))
        if fault:
            bad.append(f"  {rel}: does not parse ({fault})")
        elif rel.endswith(".json"):
            try:
                loaded_json(rel, text)
            except Refused as why:
                bad.append(f"  {why}")
        marks = [n for n, row in enumerate(text.split("\n"), 1) if row.startswith((MARKS[0] + " ", MARKS[3] + " "))]
        if marks:
            bad.append(f"  {rel}:{marks[0]}: merge-conflict marks")
    desk.say(f"check: {one_or_many(count, 'file')}, {one_or_many(len(bad), 'fault')}")
    for line in bad[:30]:
        desk.say(line)


@chore("links", "[<file, folder or glob>...]", "links in markdown files that lead to no file or no heading (no name: every note)", 0)
def do_links(desk, words, flags):
    bad, count, slugs = [], 0, {}
    have = set(desk.names())
    folders = {p.as_posix() for n in have for p in PurePosixPath(n).parents}
    for rel, text in desk.texts(words or ["*.md"]):
        if not rel.lower().endswith((".md", ".markdown")):
            continue
        here = PurePosixPath(rel).parent.as_posix()
        for n, row in outside_fences(text.split("\n")):
            for m in MD_LINK.finditer(re.sub(r"`[^`]*`", lambda c: " " * len(c.group()), row)):
                link = next(m.group(k) for k in (2, 4, 6) if m.group(k) is not None)
                if re.match(r"[a-zA-Z][\w+.-]*:|//", link):
                    continue
                count += 1
                path, _, mark = link.partition("#")
                path = urllib.parse.unquote(path.split("?")[0])
                target = rel if not path else joined("" if path.startswith("/") else here, path.lstrip("/"))
                if target is None or (target and target not in have and target.rstrip("/") not in folders and not (desk.top / target).exists()):
                    bad.append(f"  {rel}:{n + 1}: {shown_line(link, 80)}: no such file")
                elif mark and target in have and target.lower().endswith((".md", ".markdown")) and not re.match(r"L\d+|:~:", mark):
                    if target not in slugs:
                        held = desk.text(target)
                        slugs[target] = {s for _, _, s in heading_slugs(held)} | set(re.findall(r"(?:id|name)=\"([^\"]+)\"", held))
                    if urllib.parse.unquote(mark).lower() not in slugs[target]:
                        bad.append(f"  {rel}:{n + 1}: {shown_line(link, 80)}: no such heading")
    desk.say(f"links: {one_or_many(count, 'link')} looked at, {len(bad)} broken")
    for line in bad[:30]:
        desk.say(line)
    if len(bad) > 30:
        desk.say(f"  and {len(bad) - 30} more")


@chore("census", "[<file, folder or glob>...]", "files and lines by kind, and the longest files", 0)
def do_census(desk, words, flags):
    kinds, sizes = defaultdict(lambda: [0, 0]), []
    for rel in desk.pick(words, made=True):
        data = (desk.top / rel).read_bytes() if rel not in desk.new else desk.new[rel]
        lines = 0 if b"\0" in data[:8192] else data.count(b"\n") + (not data.endswith(b"\n") and bool(data))
        kind = PurePosixPath(rel).suffix or PurePosixPath(rel).name
        kinds[kind][0] += 1
        kinds[kind][1] += lines
        sizes.append((lines, rel))
    desk.say(f"census: {one_or_many(len(sizes), 'file')}, {one_or_many(sum(n for n, _ in sizes), 'line')}")
    for kind, (files, lines) in sorted(kinds.items(), key=lambda pair: -pair[1][1])[:15]:
        desk.say(f"  {kind:<14} {files:>7,} files {lines:>10,} lines")
    desk.say("  longest: " + ", ".join(f"{rel} {n:,}" for n, rel in sorted(sizes, reverse=True)[:5]))


@chore("tree", "[<folder>] [--depth N]", "the folders, each with its files counted", 0, 1, {"depth": True})
def do_tree(desk, words, flags):
    top, depth = (desk.path(words[0]) + "/" if words and words[0] != "." else ""), whole_flag(flags, "depth", 1) or 2
    counts, loose = Counter(), []
    for n in desk.names():
        if n.startswith(top):
            parts = n[len(top):].split("/")
            loose += [parts[0]] if len(parts) == 1 else []
            for k in range(1, min(len(parts) - 1, depth) + 1):
                counts["/".join(parts[:k])] += 1
    if not counts and not loose:
        raise Refused(f"there is no folder {top or '.'} with files here")
    desk.say(f"tree: {top or './'}")
    for name in sorted(counts, key=lambda n: n.split("/"))[:80]:
        desk.say(f"{'  ' * (name.count('/') + 1)}{name.rsplit('/', 1)[-1]}/  {counts[name]}")
    if len(counts) > 80:
        desk.say(f"  and {len(counts) - 80} more folders (--depth 1 shows fewer)")
    if loose:
        desk.say(f"  files here: {', '.join(loose[:20])}" + (f" and {len(loose) - 20} more" if len(loose) > 20 else ""))


@chore("same", "<file or folder> <file or folder>", "whether two files or folders hold the same, and what differs", 2, 2)
def do_same(desk, words, flags):
    a, b = desk.path(words[0]), desk.path(words[1])
    names = desk.names()
    if a in names and b in names:
        if why := desk.closed(a) or desk.closed(b):
            raise Refused(f"{a if desk.closed(a) else b}: {why}")
        one, two = desk.bytes(a), desk.bytes(b)
        if one == two:
            desk.say("same: byte for byte")
        else:
            rows = [data.split(b"\n") for data in (one, two)]
            at = next((n for n, pair in enumerate(zip(*rows), 1) if pair[0] != pair[1]), min(map(len, rows)) + 1)
            desk.say(f"DIFFERENT: first at line {at}" + (" (only in blanks and line ends)" if one.split() == two.split() else "") + f"; {len(one):,} and {len(two):,} bytes")
        return
    mine, other = ({n[len(top) + 1:]: n for n in names if n.startswith(top + "/")} for top in (a, b))
    if not mine or not other:
        raise Refused(f"{a if not mine else b}: name two files, or two folders with files in them")
    only_a, only_b = sorted(set(mine) - set(other)), sorted(set(other) - set(mine))
    differ = sorted(n for n in set(mine) & set(other) if desk.bytes(mine[n]) != desk.bytes(other[n]))
    desk.say(f"{'DIFFERENT' if only_a or only_b or differ else 'same'}: {one_or_many(len(set(mine) & set(other)) - len(differ), 'file')} the same")
    for head, got in ((f"only in {a}", only_a), (f"only in {b}", only_b), ("differ", differ)):
        if got:
            desk.say(f"  {head} ({len(got)}): {', '.join(got[:12])}" + (" ..." if len(got) > 12 else ""))


if __name__ == "__main__":
    sys.exit("hands_code.py is a part of route.hands: run route_hands.py")
