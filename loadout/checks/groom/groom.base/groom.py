"""groom: finds what is broken in any repo without running its code: names nothing binds, links to nothing, skill
headers that will not load, hook commands naming a missing file.

    python groom.py [REPO] [--since REV] [--json]
    python groom.py --selftest

Half GithubMaster (its checks on agent repos: links, skill headers, hooks), half ruff (a code per finding, a comment
that excuses one line and is reported when it excuses nothing, plain exit codes; ruff is MIT, no code of it is here).
It adds what neither does: a dead link whose target still exists under another folder says where it is now.

    G101  a Python name that is read and that nothing binds (NameError when the line runs)
    G201  a markdown link to a file that is not there
    G301  a SKILL.md header that will not parse or has no description
    G401  a hook command naming a file that is not there
    G001  a `groom: ok` comment with nothing to excuse

Quiet on purpose, each from a false report on a real repo: quoted and local-variable annotations; modules using
exec, globals() or `import *`; CAPITAL names another file writes in; GitHub web links (../blob/..); files git
ignores; a link without its .md, to a built .html page, or from a translated page to the original's file; folders of
sample code (most files read unbound names); a skill family that never has headers; test, vendor and example folders.
`# groom: ok` on a Python line, or `<!-- groom: ok -->` on a markdown line, excuses it. --since REV reports only
what the files changed since REV broke. It reads and never writes. Exit 0 clean, 1 findings, 2 nothing to look at.
Cost: 0 at start; run on demand.
Measured (2027-01-01): 50 faults planted in copies of 7 repos it was not tuned on: groom 47, ruff's F821 20, nap.links'
link check 4. Names alone ruff caught 20 of 21 and groom 19 (a module that uses exec is left alone). On Python 3.13's own
library (542 files) groom gave 15 reports, all false (names an enum call writes into the module), ruff F821 gave 201.
Not measured: how many of its link reports on a repo are worth fixing (old design notes keep dead links).
"""

from __future__ import annotations

import ast
import builtins
import io
import json
import posixpath
import re
import subprocess
import symtable
import sys
import tempfile
import tokenize
import warnings
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

SKIP = re.compile(r"(^|/)(node_modules|tests?|__tests__|fixtures?|testdata|vendor|third_party|examples?|evals?|templates?|"
                  r"corpus|resources/(?:inline|valid|invalid)|archived?[^/]*|history|locales|i18n|\.repos|CHANGELOG[^/]*)(/|$)", re.I)
BOUND = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__builtins__", "__path__", "__cached__",
                              "__loader__", "__package__", "__module__", "__qualname__", "__class__", "__annotations__",
                              "__debug__", "WindowsError", "reveal_type", "__build_class__", "__dict__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)")
CODE = re.compile(r"^[ \t>]*(?P<f>```+|~~~+)[^\n]*\n.*?(?:^[ \t>]*(?P=f)[`~]*[ \t]*$|\Z)|(?P<t>`+)(?!`).+?(?<!`)(?P=t)(?!`)", re.S | re.M)
WEB = re.compile(r"^(?:\.\./)+(?:blob|tree|issues|pulls?|actions|releases|wiki|discussions|compare|commits?|security)(?:/|$)")
HOOK = re.compile(r"(?:\$\{?(?:CLAUDE_PLUGIN_ROOT|PLUGIN_ROOT|CLAUDE_PROJECT_DIR)\}?[\\\"']*/|(?<![\w./-])(?=\.claude/hooks/))"
                  r"([\w./-]+\.(?:js|cjs|mjs|py|sh|ts|cmd|ps1))\b")
OK_MD = re.compile(r"<!--\s*groom: ok\b")


def git(root: Path, *args: str, given: str | None = None) -> str:
    try:
        done = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *args], input=given, capture_output=True,
                              encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return done.stdout


def listed(root: Path) -> list[str]:
    """Tracked files and new ones git does not ignore; without git, every file."""
    names = git(root, "ls-files", "-z", "-co", "--exclude-standard").split("\0")
    if any(names):
        return sorted({n for n in names if n})
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)


class Unannotated(ast.NodeTransformer):
    """Drops the annotations Python never evaluates: a function's local ones, or all under `annotations`."""

    def __init__(self, future: bool) -> None:
        self.future, self.depth = future, 0

    def visit_FunctionDef(self, node):
        if self.future:
            node.returns = None
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_arg(self, node):
        if self.future:
            node.annotation = None
        return node

    def visit_TypeAlias(self, node):
        node.value = ast.Constant(None)     # read only when asked for, and it may see the class around it
        return node

    def visit_AnnAssign(self, node):
        if self.future or self.depth:
            node.annotation = ast.Constant(None)
        return self.generic_visit(node)


def names_read(tree: ast.AST):
    return (node for node in ast.walk(tree) if isinstance(node, ast.Name))


def unbound(text: str) -> list[tuple[int, str]]:
    """(line, name) for each name the module reads and nothing in it or in Python binds."""
    try:
        with warnings.catch_warnings():     # their bad escapes are not this report's business
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return []       # a template or another Python version: not a thing this can judge
    spared = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            return []
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("exec", "globals"):
            return []
        if isinstance(node, ast.Try) and any("NameError" in ast.dump(h.type) for h in node.handlers if h.type):
            spared |= {n.id for part in node.body for n in ast.walk(part) if isinstance(n, ast.Name)}
    future = any(isinstance(n, ast.ImportFrom) and n.module == "__future__" and any(a.name == "annotations" for a in n.names)
                 for n in tree.body)
    bare = Unannotated(future).visit(tree)
    try:
        top = symtable.symtable(ast.unparse(bare), "m", "exec")
    except (SyntaxError, ValueError, RecursionError):
        return []
    tables = [top]
    for table in tables:
        tables += table.get_children()
    binds = {s.get_name() for s in top.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    binds |= {s.get_name() for t in tables[1:] for s in t.get_symbols()
              if s.is_declared_global() and (s.is_assigned() or s.is_imported() or s.is_namespace())}
    wanted: dict[str, int] = {}     # name: where the first scope that reads it starts
    for table in tables:
        for s in table.get_symbols():
            # symtable calls every local of a function named `top` global (its own name for the module), so ask again
            free = s.is_global() and not (s.is_assigned() or s.is_parameter() or s.is_imported() or s.is_namespace())
            if s.is_referenced() and (table is top or free) and s.get_name() not in binds | BOUND | spared:
                start = 0 if table is top else table.get_lineno()
                wanted[s.get_name()] = min(start, wanted.get(s.get_name(), start))
    if "gettext" in text:
        wanted.pop("_", None)
    # symtable saw the unparsed text, whose lines differ: find the scope's start again by walking the same unparsed tree
    shown, real = ast.parse(ast.unparse(bare)), list(names_read(bare))
    seen = list(names_read(shown))
    first: dict[str, int] = {}
    for there, here in zip(seen, real, strict=True):
        name = there.id
        if name in wanted and there.lineno >= wanted[name]:
            first[name] = min(here.lineno, first.get(name, here.lineno))
    return sorted((line, name) for name, line in first.items())


def names(root: Path, path: str, text: str):
    for line, name in unbound(text):
        if name.isupper() and len(name) > 3:    # a launcher may write CAPITAL constants in front of the script
            writes = r"(^|[^A-Za-z0-9_.])%s([\"']\])?[ ]*=[^=]" % name
            if [f for f in git(root, "grep", "--untracked", "-lE", writes).splitlines() if f != path]:
                continue
        yield line, "G101", f"nothing binds `{name}`", ""


def links(path: str, text: str, have: set[str], folders: set[str], root: Path):
    blank = CODE.sub(lambda m: "\n" * m[0].count("\n"), text)
    blank = re.sub(r"<!--(?!\s*groom: ok).*?-->", lambda m: "\n" * m[0].count("\n"), blank, flags=re.S)
    for number, line in enumerate(blank.split("\n"), 1):
        for raw in LINK.findall(line):
            url = unquote(raw.split("#")[0].split("?")[0])
            if (not url or re.match(r"[a-zA-Z][\w+.-]*:|/|<|#", url) or re.search(r"[<>{}$*\\]|\.\.\.", url)
                    or url.lower() in ("url", "link", "path", "file") or WEB.match(url)
                    or re.fullmatch(r"[a-z]\w{0,3}", url)):       # p[i](u) is arithmetic, not a link
                continue
            url = re.sub(r":\d+(?:-\d+)?$", "", url)      # file.ts:569 names a line
            goal = posixpath.normpath(posixpath.join(posixpath.dirname(path), url))
            if goal == "." or goal.startswith("..") or goal in have or goal in folders or (root / goal).exists():
                continue
            stem = goal[:-5] if goal.endswith(".html") else goal
            if any(stem + tail in have for tail in (".md", ".mdx", ".html", "/index.md", "/README.md")):
                continue
            plain = re.sub(r"(^|/)(?:ja|ko|zh|fr|de|es|pt|ru)(?:-[A-Za-z]{2})?/", r"\1", goal, count=1)
            if plain != goal and (plain in have or plain in folders):
                continue        # a translated page falls back to the original's file
            base = posixpath.basename(goal).lower()
            same = [f for f in have if posixpath.basename(f).lower() == base]
            if not same and goal.endswith(".html"):
                continue        # a page the site build makes
            where = f"; there is one at {posixpath.relpath(same[0], posixpath.dirname(path) or '.')}" if len(same) == 1 and base not in ("readme.md", "index.md", "skill.md") else ""
            yield number, "G201", f"link to {url}: not there{where}", goal


def header(text: str) -> str | None:
    """What is wrong with a SKILL.md header: '' when it is missing altogether, None when it loads."""
    found = re.match(r"\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", text, re.S)
    if not found:
        return ""
    keys = set()
    for line in found[1].splitlines():
        pair = re.match(r"([\w.-]+):(?:[ \t]+(.*))?$", line)
        if pair:
            keys.add(pair[1])
            value = (pair[2] or "").strip()
            if value[:1] not in ("", '"', "'", "|", ">", "[", "{", "#", "&", "*") and re.search(r":(\s|$)", value.split(" #")[0]):
                return f"header does not parse: unquoted `: ` in {pair[1]}"
    return None if "description" in keys else "header has no description"


def skills(path: str, text: str, have: set[str], root: Path):
    wrong = header(text)
    if wrong == "":
        family = posixpath.dirname(posixpath.dirname(path))
        kin = [f for f in have if f != path and f.endswith("/SKILL.md") and posixpath.dirname(posixpath.dirname(f)) == family]
        with_header = sum((root / f).read_text(encoding="utf-8", errors="replace").startswith("---") for f in kin[:9])
        wrong = "no header, though the skills beside it have one" if with_header else None
    if wrong:
        yield 1, "G301", wrong, ""


def hooks(path: str, text: str, have: set[str], root: Path):
    folder = posixpath.dirname(path)
    homes = [folder, posixpath.dirname(folder), ""]
    for number, line in enumerate(text.split("\n"), 1):
        if re.search(r"(?:\[ +!? *-[fex]|\btest +!? *-[fex]|Test-Path)\b", line):
            continue        # the command looks for the file itself
        for name in HOOK.findall(line):
            name = name.lstrip("/")
            if not any(posixpath.normpath(posixpath.join(h, name)) in have or (root / h / name).exists() for h in homes):
                yield number, "G401", f"hook names {name}: not there", posixpath.normpath(name)


def excuses(path: str, text: str) -> set[int]:
    if path.endswith(".py"):
        try:
            return {t.start[0] for t in tokenize.generate_tokens(io.StringIO(text).readline)
                    if t.type == tokenize.COMMENT and re.match(r"#\s*groom: ok\b", t.string)}
        except (tokenize.TokenError, SyntaxError, ValueError):
            return set()
    blank = CODE.sub(lambda m: "\n" * m[0].count("\n"), text)
    return {n for n, line in enumerate(blank.split("\n"), 1) if OK_MD.search(line)}


def groom(root: Path, since: str = "") -> tuple[int, list[dict]]:
    """(files looked at, findings) for one repo."""
    files = listed(root)
    have = {f for f in files if (root / f).is_file()}
    folders = {p.as_posix() for f in have for p in Path(f).parents}
    found, looked = [], 0
    for path in files:
        base = posixpath.basename(path)
        hook = base == "hooks.json" or re.search(r"(^|/)\.claude/settings[\w.]*\.json$", path)
        if SKIP.search(path) or path not in have or (root / path).is_symlink() or not (hook or path.endswith((".py", ".md"))):
            continue
        try:
            text = (root / path).read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError):
            continue
        looked += 1
        if hook:
            here = list(hooks(path, text, have, root))
        elif path.endswith(".py"):
            here = list(names(root, path, text))
        else:
            here = list(links(path, text, have, folders, root))
            here += skills(path, text, have, root) if base == "SKILL.md" else []
        excused = excuses(path, text) if "groom: ok" in text else set()
        found += [{"file": path, "line": n, "code": c, "says": s, "goal": g} for n, c, s, g in here if n not in excused]
        found += [{"file": path, "line": n, "code": "G001", "says": "nothing here to excuse: drop the `groom: ok`", "goal": ""}
                  for n in sorted(excused - {f[0] for f in here})]
    # a folder where most Python files read unbound names holds sample code for a parser or a checker, not a program
    pythons = Counter(posixpath.dirname(f) for f in have if f.endswith(".py"))
    loose = Counter(posixpath.dirname(f) for f in {f["file"] for f in found if f["code"] == "G101"})
    found = [f for f in found if f["code"] != "G101" or loose[posixpath.dirname(f["file"])] < max(5, pythons[posixpath.dirname(f["file"])] / 2)]
    goals = [f["goal"] for f in found if f["goal"]]
    ignored = set(git(root, "check-ignore", "--stdin", given="\n".join(goals)).splitlines()) if goals else set()
    found = [f for f in found if f["goal"] not in ignored]
    if since:
        changed = set(git(root, "diff", "--name-only", "--no-renames", "--relative", since).splitlines())
        changed |= set(git(root, "ls-files", "-o", "--exclude-standard").splitlines())
        changed |= {re.sub(r"(/index|/README)?\.(md|mdx|html)$", "", c) for c in changed}     # a link may leave the .md off
        found = [f for f in found if f["file"] in changed or f["goal"] in changed]
    return looked, found


def main(argv: list[str]) -> int:
    rest, since = list(argv), ""
    if "--since" in rest:
        at = rest.index("--since")
        since = "".join(rest[at + 1:at + 2])
        del rest[at:at + 2]
        if not since:
            print("groom: --since needs a revision", file=sys.stderr)
            return 2
    as_json = "--json" in rest
    rest = [a for a in rest if a != "--json"]
    root = Path(rest[0] if rest else ".").resolve()
    if len(rest) > 1 or not root.is_dir() or (since and not git(root, "rev-parse", "--verify", "-q", since + "^{commit}")):
        print("usage: groom.py [REPO] [--since REV] [--json]", file=sys.stderr)
        return 2
    looked, found = groom(root, since)
    if as_json:
        print(json.dumps({"looked": looked, "findings": found}))
    else:
        for f in found:
            print(f"{f['file']}:{f['line']}: {f['code']} {f['says']}".encode("ascii", "backslashreplace").decode())
        print(f"groom: {len(found)} finding(s) in {looked} file(s)" if looked else "groom: nothing to look at")
    return 2 if not looked else 1 if found else 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory(prefix="groom-", ignore_cleanup_errors=True) as folder:
        root = Path(folder).resolve()

        def put(name: str, text: str) -> None:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")

        git(root, "init", "-q")
        git(root, "config", "core.autocrlf", "false")      # the machine's line-end settings make `git add` refuse a plain file
        git(root, "config", "core.safecrlf", "false")
        git(root, "config", "commit.gpgsign", "false")
        put(".gitignore", "out/\n")
        put("a.py", "import os\n\ndef f(x: 'Later') -> None:\n    seen: Set = x\n    print(json.dumps(seen), file=sys.stderr)\n\n"
                    "def g():\n    import sys\n    return os, LAUNCHED_BY, later(), __file__\n\ndef later():\n    global made\n    made = 1\n\n"
                    "def h():\n    return made\n")
        put("b.py", "def ok(url):\n    return url\n\ndef bad():\n    return url\n")
        put("c.py", "class C:\n    class P: pass\n    type Either = P | int\n")
        put("launch.ts", "const s = `LAUNCHED_BY = ${x}`\n")
        put("runs.py", "exec(source)\nprint(bound_by_exec)\n")
        put("ok.py", "print(wanted)  # groom: ok\nx = 1  # groom: ok\nS = '# groom: ok'\n")
        put("templates/t.py", "print(nope)\n")
        put("README.md", "[a](docs/guide.md) [b](guide.md) [c](docs/page) [d](../blob/main/x) [e](out/made.html)\n"
                         "`[f](no.md)`\n```\n[g](no.md)\n```\n[h](lost.md) <!-- groom: ok -->\nthen p[i](u) holds\n")
        put("docs/ja/p.md", "[i](../ja/guide.md) [j](built.html) [k](guide.md:12)\n")
        put("docs/sub/q.md", "[m](guide.md)\n")
        for n in range(5):
            put(f"samples_of_a_parser/s{n}.py", "print(loose)\n")
        put("docs/guide.md", "<!-- [old](gone.md) -->\n")
        put("docs/page.md", "x\n")
        put("skills/one/SKILL.md", "---\nname: one\ndescription: Does one thing\n---\n")
        put("skills/two/SKILL.md", "---\nname: two\ndescription: Use when: asked\n---\n")
        put("skills/three/SKILL.md", "# three\n")
        put("skills/four/SKILL.md", "---\nname: four\n---\n")
        put("bare/solo/SKILL.md", "# a family without headers\n")
        put(".claude/settings.json", '{"hooks": "python3 \\"$CLAUDE_PROJECT_DIR\\"/.claude/hooks/gone.py; python3 .claude/hooks/here.py"}\n')
        put(".claude/hooks/here.py", "")
        put("plug/hooks.json", '{"command": "[ -f \\"$CLAUDE_PROJECT_DIR/.claude/hooks/x.py\\" ] || sh run.sh"}\n')
        put("d.py", "def top(words=()):\n    split = len(words)\n    return [split for w in words]\n")
        looked, found = groom(root)
        got = sorted((f["file"], f["line"], f["code"]) for f in found)
        want = sorted([("a.py", 5, "G101"), ("a.py", 5, "G101"), ("ok.py", 2, "G001"), ("README.md", 1, "G201"),
                       ("skills/two/SKILL.md", 1, "G301"), ("skills/three/SKILL.md", 1, "G301"),
                       ("skills/four/SKILL.md", 1, "G301"), ("docs/sub/q.md", 1, "G201"), ("b.py", 5, "G101"), (".claude/settings.json", 1, "G401")])
        bad += [f"found {got}, wanted {want}"] * (got != want)
        says = " | ".join(f["says"] for f in found)
        bad += ["a moved file was not pointed at"] * ("there is one at docs/guide.md" not in says or "there is one at ../guide.md" not in says)
        bad += ["the unbound names are not json and sys"] * any(f"`{n}`" not in says for n in ("json", "sys"))
        git(root, "add", "-A")
        git(root, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "base")
        bad += ["--since HEAD reported what nothing changed"] * bool(groom(root, "HEAD")[1])
        (root / "docs/page.md").unlink()
        got = [(f["file"], f["code"]) for f in groom(root, "HEAD")[1]]
        bad += [f"--since did not report the link a deletion broke: {got}"] * (got != [("README.md", "G201")])
        empty = root / "out"
        empty.mkdir()
        bad += ["an empty folder was called clean"] * (groom(empty)[0] != 0)
    for item in bad:
        print("  " + item)
    print("GROOM FAILED" if bad else "GROOM OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
