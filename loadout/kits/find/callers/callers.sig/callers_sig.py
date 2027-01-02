"""callers.sig: a session that changed a Python function and stops with a call that no longer fits it is sent back once.

    Stop hook:  python -S -B .claude/hooks/callers_sig.py --hook
    python callers_sig.py --diff <old file> <new file> [repo]     the same for two versions of a file, by hand
    python callers_sig.py --selftest

At a stop, each .py file changed since the session began (committed or not) is read as it was and as it is, and every
function whose parameters changed so that some call could break is compared with the calls the repo makes: a parameter
taken away, renamed, moved or added without a default, or the function itself renamed or gone. A call is named only when
it does not fit the new parameters, counted as Python would count them, or hands a value to a place that is another
parameter's now (two swapped: it would run, and be wrong):
    [callers.sig] parse(text, *, strict) no longer fits 2 calls: src/cli.py:41 parse(line) misses strict; ...
Silent when every call fits (the session put them right, which is nearly always), when a call passes *args or **kwargs,
and on a name this cannot tie to the changed file. A call is tied to it when it is in the same file, when its file
imports the name from that module (or the module, called as module.name), or, for a method, when the repo defines that
name exactly once and no built-in type has it. Each set of broken calls is said once a session.

Why: Deck's `callers` brace listed the places holding NAME( after every parameter change. Tried so (each edit answered
with its broken calls), helpers doing one job of three such changes did no better than without, in 7 and 4 calls against
3 and 3: they look for the callers themselves. What is left is the call they miss, so this waits for the stop. In 400
commits of real history that is one call, real, hidden by a bare except: workshop/research/2026-12-24_deck-ideas/edits.md.
Cost: 0 bytes at start, one python -S run a stop (a git diff; a git grep only when a signature changed); no tokens unless
a call is left broken. Not caught: a name passed about as a value, getattr, a call built in a string.
Standard library only.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, SHOWN, FILES, BIG = "callers-sig.json", 8, 200, 2_000_000
COMMON = {n for t in (str, bytes, list, dict, set, tuple, int, float, type(re.compile("")), type(sys.stdin), Path, subprocess.Popen)
          for n in dir(t)} | {"run", "get", "main", "start", "stop", "send", "save", "load"}


class Sig:
    """A function's parameters as a caller meets them."""

    def __init__(self, node, method: bool):
        a = node.args
        names = [p.arg for p in a.posonlyargs + a.args]
        static = any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in node.decorator_list)
        self.bound = method and not static and bool(names)
        self.names = names[1:] if self.bound else names
        self.only = len([p for p in a.posonlyargs]) - (1 if self.bound and a.posonlyargs else 0)
        self.need = max(0, len(names) - len(a.defaults) - (1 if self.bound else 0))
        self.kw = {p.arg: d is not None for p, d in zip(a.kwonlyargs, a.kw_defaults)}       # name -> has a default
        self.star, self.stars = a.vararg is not None, a.kwarg is not None
        self.plain = all(isinstance(d, ast.Name) and d.id in ("staticmethod", "classmethod") for d in node.decorator_list)

    def key(self) -> tuple:
        return tuple(self.names), self.only, self.need, tuple(sorted(self.kw.items())), self.star, self.stars

    def text(self, name: str) -> str:
        parts = [n if i < self.need else n + "=..." for i, n in enumerate(self.names)]
        parts += ["*args"] if self.star else ["*"] if self.kw else []
        parts += [n + ("=..." if has else "") for n, has in self.kw.items()] + (["**kwargs"] if self.stars else [])
        return f"{name}({', '.join(parts)})"

    def misfit(self, call: ast.Call, old: Sig) -> str:
        """Why this call no longer fits, "" when it does or nobody can say. A value whose place now belongs to another
        parameter is the worst kind: the call still runs."""
        if any(isinstance(x, ast.Starred) for x in call.args) or any(k.arg is None for k in call.keywords):
            return ""
        given, keys = len(call.args), [k.arg for k in call.keywords]
        if given > len(self.names) and not self.star:
            return f"passes {given}, it takes {len(self.names)}"
        for k in keys:
            if k in self.names[self.only:]:
                if self.names.index(k) < given:
                    return f"gives {k} twice"
            elif k not in self.kw and not self.stars:
                return f"has no {k}"
        for i, (was, now) in enumerate(zip(old.names[:given], self.names)):
            if was != now and was in self.names:
                return f"gives {was} where {now} is now"
        missing = [n for i, n in enumerate(self.names[:self.need]) if i >= given and n not in keys]
        missing += [n for n, has in self.kw.items() if not has and n not in keys]
        return "misses " + ", ".join(missing) if missing else ""


def functions(text: str) -> dict | None:
    """'name' or 'Class.name' -> Sig, for the module's own functions and its classes' methods. None if it does not parse.
    A name defined twice (an if/else, an overload) or decorated by anything but static/classmethod is left out."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return None
    out, twice = {}, set()
    for owner, body in [("", tree.body)] + [(c.name + ".", c.body) for c in tree.body if isinstance(c, ast.ClassDef)]:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = owner + node.name
                twice |= {name} if name in out else set()
                out[name] = Sig(node, bool(owner))
    top = {n.id for s in tree.body if isinstance(s, (ast.Assign, ast.If, ast.Try)) for n in ast.walk(s) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    top |= {(a.asname or a.name).split(".")[0] for s in ast.walk(tree) if isinstance(s, (ast.Import, ast.ImportFrom)) for a in s.names}
    top |= {n.name for s in tree.body if isinstance(s, (ast.If, ast.Try)) for n in ast.walk(s) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    out["\0names"] = top | {c.name for c in tree.body if isinstance(c, ast.ClassDef)}         # what else the module's names are
    for name in twice:
        out[name] = None
    return out


def riskier(old: Sig, new: Sig) -> bool:
    """Could a call that fitted old not fit new?"""
    if old.key() == new.key():
        return False
    keep = min(len(old.names), len(new.names))
    grew = old.names[:keep] == new.names[:keep] and len(new.names) >= len(old.names) and new.need <= old.need and new.only <= old.only
    kw = all(k in new.kw or k in new.names[new.only:] or new.stars for k in old.kw) and all(has or k in old.kw and not old.kw[k] for k, has in new.kw.items())
    return not (grew and kw and new.star >= old.star and new.stars >= old.stars)


def changed(before: str, after: str) -> list:
    """[(name, old Sig, new Sig or None when it is gone)] of the functions of which a call may break."""
    old, new = functions(before), functions(after)
    if old is None or new is None:
        return []
    out = []
    others = new.pop("\0names")
    old.pop("\0names")
    for name, sig in old.items():
        if sig is None or name in new and new[name] is None:
            continue
        if name not in new:
            klass = name.partition(".")[0] if "." in name else ""
            if (not klass and name in others) or (klass and klass not in others) or name.rpartition(".")[2].startswith("__"):
                continue                             # imported or built another way now; a class gone is not its methods' news
            out.append((name, sig, None))
        elif new[name].plain and riskier(sig, new[name]):
            out.append((name, sig, new[name]))
    return out


def tied(tree: ast.AST, own: bool, stem: str, package: str, name: str) -> tuple:
    """(the plain names that are this function here, the names of its module here)."""
    plain, modules = ({name} if own else set()), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            last = (node.module or "").rpartition(".")[2]
            for a in node.names:
                if a.name == name and (last == stem or stem == "__init__" and last == package):
                    plain.add(a.asname or a.name)
                elif a.name == stem:
                    modules.add(a.asname or a.name)
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.rpartition(".")[2] == stem:
                    modules.add(a.asname or a.name)
    if own is False and any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name for n in ast.walk(tree)):
        plain.discard(name)                          # this file has one of its own
    return plain, modules


def dotted(node: ast.AST) -> str:
    return node.id if isinstance(node, ast.Name) else f"{dotted(node.value)}.{node.attr}" if isinstance(node, ast.Attribute) else "?"


def broken(top: Path, path: Path, name: str, old: Sig, sig: Sig | None, base: str) -> list:
    """['src/cli.py:41 parse(line) misses strict', ...] for the repo's calls of name that do not fit."""
    word, method = name.rpartition(".")[2], "." in name
    module = path.parent.name if path.stem == "__init__" else path.stem
    both = ["-e", word] if method or module == word else ["--all-match", "-e", word, "-e", module]     # an importer names both
    listed = kit.git(top, "grep", "-l", "-w", "-F", "--untracked", *both, "--", "*.py").splitlines()
    own_name = path.resolve().relative_to(top.resolve()).as_posix()
    listed = [own_name] * (not method or own_name in listed) + [x for x in listed if x != own_name][:FILES]
    if method:
        if word in COMMON or word.startswith("__"):
            return []
        defs = kit.git(top, "grep", "-h", "-w", "--untracked", "-E", "-e", rf"(def|class) {word}", "--", "*.py").splitlines()
        if len(defs) > (1 if sig else 0):
            return []
    out = []
    for rel in listed:
        file = top / rel
        try:
            if file.stat().st_size > BIG:
                continue
            text = file.read_text(encoding="utf-8")
            tree, lines = ast.parse(text), text.splitlines()
        except (OSError, SyntaxError, ValueError, RecursionError):
            continue
        own = file.resolve() == path.resolve()
        plain, modules = (set(), set()) if method else tied(tree, own, path.stem, path.parent.name, word)
        local = {id(n) for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
                 and word in {a.arg for a in ast.walk(f.args) if isinstance(a, ast.arg)} | ({n.id for n in ast.walk(f) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
                                                                                            | {n.name for n in ast.walk(f) if n is not f and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))})
                 for n in ast.walk(f)} if plain else set()      # inside a function where the name is something else
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or id(node) in local:
                continue
            f = node.func
            hit = isinstance(f, ast.Name) and f.id in plain or isinstance(f, ast.Attribute) and f.attr == word and (
                method and not (isinstance(f.value, ast.Name) and f.value.id == name.partition(".")[0]) or dotted(f.value) in modules)
            why = (sig.misfit(node, old) if sig else "is gone") if hit else ""
            if " where " in why and lines[node.lineno - 1] not in kit.git(top, "show", f"{base}:{rel}").splitlines():
                why = ""                             # this call was written since: for the new order
            if why:
                try:
                    call = " ".join(ast.unparse(node).split())
                except (ValueError, RecursionError):
                    call = word + "(...)"
                out.append(f"{rel}:{node.lineno} {call if len(call) <= 60 else call[:57] + '...'} {why}")
    return out


def began(ev: dict, top: Path) -> str:
    """The commit this session started from: the newest one on this branch older than the transcript's first row."""
    try:
        with open(str(ev.get("transcript_path") or ""), encoding="utf-8") as rows:
            first = next((hit[1] for hit in (re.search(r'"timestamp":\s*"([^"]+)"', row) for row, _ in zip(rows, range(50))) if hit), "")
    except OSError:
        first = ""
    return first and kit.git(top, "rev-list", "-1", "--first-parent", f"--before={first}", "HEAD").strip() or "HEAD"


def say(top: Path, path: Path, before: str, after: str, base: str = "HEAD") -> list:
    out = []
    for name, old, sig in changed(before, after)[:12]:
        calls = broken(top, path, name, old, sig, base)
        if calls:
            head = f"{sig.text(name)} no longer fits" if sig else f"{name} is gone or renamed, and still used by"
            out.append((name, f"{head} {len(calls)} call{'s' * (len(calls) != 1)}: " + "; ".join(calls[:SHOWN])
                        + (f"; and {len(calls) - SHOWN} more" if len(calls) > SHOWN else "")))
    return out


def edited_sources(top: Path, base: str) -> list:
    """[(name at base, name now)] of the Python files changed since base, a `git mv` with edits among them."""
    fields = iter(kit.git(top, "diff", "--name-status", "--diff-filter=MR", "-M", "-z", base, "--", "*.py").split("\0"))
    out = []
    for status in fields:
        if status:
            old = next(fields, "")
            out.append((old, next(fields, "") if status.startswith("R") else old))
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "x")
    base = began(ev, top)
    names = edited_sources(top, base)
    told = kit.load(top, STATE)
    seen, new = told.pop(sid, []), []
    for old, name in names[:FILES]:
        try:
            after = (top / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        except (OSError, ValueError):
            continue
        before = kit.git(top, "show", f"{base}:{old}")
        for path in dict.fromkeys((name, old)):      # a moved file: callers may import it by the new name or the old
            new += [text for _, text in say(top, top / path, before, after, base) if text not in seen and text not in new]
    if not new:
        return None
    kit.save(top, STATE, dict([*list(told.items())[-20:], (sid, (seen + new)[-50:])]))
    return kit.block("\n".join(f"[callers.sig] {text}" for text in new) + "\nPut these calls right, or say why they are meant to stay.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    files = {
        "src/lib.py": "def parse(text, sep=','):\n    return text.split(sep)\n\n\ndef area(w, h):\n    return w * h\n\n\nclass Pay:\n    def charge_card(self, who, sum):\n        return who, sum\n\n    def get(self, k):\n        return k\n",
        "src/cli.py": "from src.lib import parse, area as size\nimport src.lib as lib\n\nprint(parse('a'), size(1, 2), lib.area(h=1, w=2), lib.parse(*['a']))\n",
        "src/own.py": "def area(w, h, d):\n    return w * h * d\n\n\nprint(area(1, 2, 3))\n",
        "src/shadow.py": "from src.lib import parse\n\n\ndef f(parse):\n    return parse(1, 2, 3)\n",
        "src/shop.py": "from src.lib import Pay\n\n\ndef buy(p):\n    p.get(1, 2)\n    return p.charge_card('ann', 5)\n",
        "notes.md": "area(1, 2)\n"}
    for rel, text in files.items():
        (top / rel).parent.mkdir(exist_ok=True)
        (top / rel).write_text(text, encoding="utf-8")
    kit.git(top, "add", "-A")
    kit.git(top, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")
    lib = top / "src/lib.py"

    ev = {"hook_event_name": "Stop", "cwd": str(top)}

    def edit(old: str, new: str, sid: str, **more) -> str:
        lib.write_text(files["src/lib.py"].replace(old, new), encoding="utf-8")
        return (reply({**ev, "session_id": sid, **more}) or {}).get("reason", "")

    def want(what: str, got: str, *parts: str, calls: int = -1) -> None:
        if not all(p in got for p in parts) or (not parts and got) or (calls >= 0 and got.count(".py:") != calls):
            bad.append(f"{what}: {got!r}")

    want("a parameter with a default", edit("def parse(text, sep=',')", "def parse(text, sep=',', limit=0)", "a"))
    want("a new body", edit("return w * h", "return h * w", "b"))
    want("a needed parameter", edit("def parse(text, sep=',')", "def parse(text, sep=',', *, strict)", "c"), "parse(text, sep=..., *, strict) no longer fits 1 call:",
         "src/cli.py:4 parse('a') misses strict", calls=1)
    want("a renamed parameter", edit("def area(w, h)", "def area(width, h)", "d"), "src/cli.py:4 lib.area(h=1, w=2) has no w", calls=1)
    want("a parameter taken away", edit("def area(w, h)", "def area(w)", "e"), "size(1, 2) passes 2, it takes 1", "lib.area(h=1, w=2) has no h", calls=2)
    want("two parameters swapped", edit("def parse(text, sep=',')", "def parse(sep=',', text='')", "s"), "parse('a') gives text where sep is now", calls=1)
    (top / "src/cli.py").write_text(files["src/cli.py"].replace("parse('a')", "parse(',', 'a')"), encoding="utf-8")
    want("two swapped, the call already put right", edit("def parse(text, sep=',')", "def parse(sep=',', text='')", "s2"))
    (top / "src/cli.py").write_text(files["src/cli.py"], encoding="utf-8")
    for i in range(FILES + 5):                       # a name the whole repo uses: its importers are still found
        (top / f"src/a{i:03}.py").write_text("def area(q):\n    return q\n", encoding="utf-8")
    want("a common name", edit("def area(w, h)", "def area(w)", "m"), "size(1, 2) passes 2, it takes 1", calls=2)
    want("a renamed function", edit("def area(w, h)", "def surface(w, h)", "f"), "area is gone or renamed, and still used by 2 calls", calls=2)
    want("a method", edit("def charge_card(self, who, sum)", "def charge_card(self, who, sum, currency)", "g"), "Pay.charge_card(who, sum, currency)", "src/shop.py:6 p.charge_card('ann', 5) misses currency", calls=1)
    want("a method any type may have", edit("def get(self, k)", "def get(self)", "h"))
    want("the same told twice", edit("def area(w, h)", "def area(w)", "e"))
    bad += ["spoke with stop_hook_active"] * bool(edit("def area(w, h)", "def area(w)", "y", stop_hook_active=True))
    log = top / "t.jsonl"
    log.write_text('{"type":"mode"}\n{"type":"user","timestamp":"2099-01-01T00:00:00Z"}\n', encoding="utf-8")
    want("committed before this session", edit("def area(w, h)", "def area(w, h)", "z", transcript_path=str(log)))
    edit("def area(w, h)", "def area(w)", "z")
    kit.git(top, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y", given={"GIT_COMMITTER_DATE": "2098-01-01T00:00:00Z"})
    want("committed, no transcript", edit("def area(w, h)", "def area(w)", "q"))
    log.write_text('{"type":"user","timestamp":"2097-01-01T00:00:00Z"}\n', encoding="utf-8")
    want("committed in this session", edit("def area(w, h)", "def area(w)", "r", transcript_path=str(log)), "2 calls")
    lib.write_text("def area(w:\n", encoding="utf-8")
    bad += ["a file that does not parse spoke"] * (reply({**ev, "session_id": "p", "transcript_path": str(log)}) is not None)
    (top / "src/cli.py").write_text("from src.lib import size\n", encoding="utf-8")
    for old, new, risky in (("a", "a, b=1", False), ("a, b=1", "a, b", True), ("a", "a, *b", False), ("*, a", "*, a=1", False), ("a, b", "b, a", True),
                            ("a", "a, /", True), ("a, **k", "a", True), ("*, k=1", "k=1", False), ("a, b=1", "a, c=1, b=1", True)):
        got = changed(f"def f({old}): pass", f"def f({new}): pass")
        bad += [f"({old}) -> ({new}) read as {'safe' if risky else 'a break'}"] * (bool(got) != risky)
    bad += ["an if/else definition was judged"] * bool(changed("def f(a): pass", "if x:\n    def f(a, b): pass\nelse:\n    def f(a): pass"))
    lib.write_text(files["src/lib.py"], encoding="utf-8")
    (top / "src/cli.py").write_text(files["src/cli.py"], encoding="utf-8")   # earlier cases rewrote it
    kit.git(top, "add", "-A")
    kit.git(top, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--no-verify", "-qm", "put back")
    kit.git(top, "mv", "src/lib.py", "src/lib2.py")
    (top / "src/lib2.py").write_text(files["src/lib.py"].replace("def area(w, h)", "def area(w, h, unit)"), encoding="utf-8")
    want("a needed parameter, the file moved too", (reply({**ev, "session_id": "mv"}) or {}).get("reason", ""), "misses unit", calls=2)
    (top / "src/cli.py").write_text(files["src/cli.py"].replace("src.lib ", "src.lib2 "), encoding="utf-8")        # importers already moved over
    want("the same, the importers follow the new name", (reply({**ev, "session_id": "mv2"}) or {}).get("reason", ""), "misses unit", calls=2)
    return kit.report("CALLERS.SIG", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--diff"] and len(sys.argv) in (4, 5):
        old_, new_ = (Path(p).read_text(encoding="utf-8") for p in sys.argv[2:4])
        for _, line in say(Path(sys.argv[4] if len(sys.argv) == 5 else ".").resolve(), Path(sys.argv[3]).resolve(), old_, new_):
            print(line)
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
