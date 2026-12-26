"""Finding problems without Claude, two ways.

quick()  reads every part and names what is wrong or risky on sight. Seconds. Each rule is a kind of bug that has a yes or
         no answer in the code; matters of taste are left out.
dig()    runs for as long as it is given. It takes the parts that matter most first, runs each one's own test, then plants
         one small bug at a time in a spare copy and runs the test again. A planted bug the test does not notice is a blind
         spot: a real bug in that place would go unseen too. The bugs planted are mutantsGHM's.

A finding keeps its id from run to run, so what the person marked done or not a problem stays marked.
"""
from __future__ import annotations

import ast
import hashlib
import os
import queue
import random
import re
import sys
import tempfile
import threading
import time
from collections import Counter, defaultdict

from wb_core import GHM, Refused, Repo, load, plain_text, run, save
from wb_parts import test_of

sys.path.insert(0, str(GHM / "workshop" / "bench"))
import mutantsGHM  # noqa: E402  (which bugs to plant, and where)
sys.path.pop(0)

RANK = {"broken": 0, "failing": 1, "bug": 2, "flaky": 3, "blind": 4, "hides": 5, "windows": 6, "twice": 7, "unused": 8, "untested": 9}
LABEL = {"broken": "Does not run", "failing": "Test fails", "bug": "Likely bug", "flaky": "Test is not steady", "blind": "Blind spot",
         "hides": "Hides errors", "windows": "Risky on Windows", "twice": "Same code twice", "unused": "Never used", "untested": "No test"}
LONGEST = 60           # seconds: a test slower than this is not repeated for planted bugs
AT_ONCE = 12           # planted bugs for a part in one round, then the next part has its turn


def finding(kind: str, path: str, line: int, says: str, code: str = "", do: str = "", **more) -> dict:
    told = [kind, path, code.strip() or says, str(more.get("now", ""))]
    twin = (more.get("nth", 1), more.get("turn", 0))
    if twin != (1, 0):
        told.append(str(twin))              # a second place on the line, or a second line that reads the same: a finding of its own
    mark = hashlib.sha256("|".join(told).encode("utf-8", "replace")).hexdigest()[:12]
    return {"id": mark, "kind": kind, "path": path, "line": line, "says": says, "code": code.strip()[:300], "do": do, **more}


# ---------------------------------------------------------------- on sight

def literal(node) -> object:
    return node.value if isinstance(node, ast.Constant) else node


def endless(body: list) -> list:
    """Statements that can never be reached: whatever follows a return, raise, continue or break in the same block."""
    for i, node in enumerate(body[:-1]):
        if isinstance(node, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
            later = body[i + 1]
            return [] if isinstance(later, ast.Expr) and isinstance(later.value, (ast.Yield, ast.Constant)) else [later]
    return []


def on_sight(path: str, text: str) -> list[dict]:
    tree, rows, out = ast.parse(text), text.splitlines(), []
    at = lambda node: rows[node.lineno - 1] if node.lineno <= len(rows) else ""      # noqa: E731

    def add(kind, node, says, do):
        out.append(finding(kind, path, node.lineno, says, at(node), do))
    text_names = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names} \
        | {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    tests = {id(n) for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and "test" in f.name for n in ast.walk(f)}
    bare = []
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list):
                for dead in endless(block):
                    add("bug", dead, "This line can never run: the one before it always leaves.", "Delete it, or move it above the line that leaves.")
                if isinstance(node, (ast.Module, ast.ClassDef)) and field == "body":
                    seen = {}
                    for f in block:
                        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                            if f.name in seen and not f.decorator_list and not seen[f.name].decorator_list:
                                add("bug", f, f"{f.name} is written twice here. Only this second one counts; the first, on line "
                                              f"{seen[f.name].lineno}, is ignored.", "Rename one, or delete the one you do not want.")
                            seen[f.name] = f
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            named = [a.arg for a in node.args.args][-len(node.args.defaults):] if node.args.defaults else []
            for name, given in [*zip(named, node.args.defaults), *((a.arg, d) for a, d in zip(node.args.kwonlyargs, node.args.kw_defaults) if d)]:
                if not name.startswith("_") and isinstance(given, (ast.List, ast.Dict, ast.Set)) and changes_it(node, name):
                    add("bug", given, f"{node.name} changes its own default for `{name}`, so what one call puts there is still there in the next.",
                        f"Use `{name}=None`, and make the empty one inside.")
        elif isinstance(node, ast.Assert) and isinstance(node.test, ast.Tuple) and node.test.elts:
            add("bug", node, "This check always passes: the brackets make it a pair, and a pair counts as true.", "Take the brackets off.")
        elif isinstance(node, ast.Compare):
            for op, right in zip(node.ops, node.comparators):
                if isinstance(op, (ast.Is, ast.IsNot)) and isinstance(literal(right), (str, int, float, bytes)) and not isinstance(literal(right), bool):
                    add("bug", node, "`is` asks if two things are the same object, not if they are equal. This can say no to equal values.",
                        "Use == or !=.")
            if len(node.ops) == 1 and isinstance(node.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.Gt, ast.LtE, ast.GtE)) \
                    and not isinstance(node.left, ast.Constant) and ast.dump(node.left) == ast.dump(node.comparators[0]) \
                    and not any(isinstance(n, ast.Call) for n in ast.walk(node.left)):
                add("bug", node, "This compares something with itself, so the answer is always the same.", "One side should probably be another name.")
        elif isinstance(node, ast.Dict):
            keys = Counter(repr(k.value) for k in node.keys if isinstance(k, ast.Constant))
            for k in {k for k, n in keys.items() if n > 1}:
                again = [x for x in node.keys if isinstance(x, ast.Constant) and repr(x.value) == k]
                add("bug", again[-1], f"The key {k[:40]} is here twice. Only the last one counts.", f"Delete one. The first is on line {again[0].lineno}.")
        elif isinstance(node, ast.ExceptHandler):
            broad = node.type is None or isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException")
            if broad and all(isinstance(b, ast.Pass) for b in node.body) and "#" not in at(node) + (at(node.body[0])):
                add("hides", node, "Any error at all is swallowed here without a word, so a real fault would look like nothing happened.",
                    "Name the error you expect, or say why in a comment.")
        elif isinstance(node, ast.Call) and id(node) not in tests and no_encoding(node, text_names):
            bare.append(node)
    if bare:
        first, more = min(bare, key=lambda n: n.lineno), sorted({n.lineno for n in bare})
        also = f" Also on line{'s' if len(more) > 2 else ''} {', '.join(map(str, more[1:9]))}{' and more' if len(more) > 9 else ''}." if more[1:] else ""
        add("windows", first, "Reads or writes text without saying which encoding. On Windows most Pythons do not use UTF-8 then, so an accent or an "
                              "arrow in the text breaks it." + also, 'Add encoding="utf-8".')
    return out


def no_encoding(node: ast.Call, imported: set) -> bool:
    """A call that reads or writes text and leaves the encoding to the machine. Plain English letters written out are no risk."""
    f, given = node.func, {k.arg: k.value for k in node.keywords}
    if "encoding" in given or None in given:
        return False
    if isinstance(f, ast.Attribute) and f.attr in ("read_text", "write_text"):
        if f.attr == "read_text":
            return not node.args
        said = node.args[0] if node.args else None
        dumped = isinstance(said, ast.Call) and isinstance(said.func, ast.Attribute) and said.func.attr == "dumps" and not any(k.arg == "ensure_ascii" for k in said.keywords)
        return len(node.args) == 1 and not dumped and not (isinstance(literal(said), str) and literal(said).isascii())
    if isinstance(f, ast.Name) and f.id == "open" and "open" not in imported and len(node.args) < 4:
        mode = given.get("mode", node.args[1] if len(node.args) > 1 else None)
        mode = "r" if mode is None else literal(mode)
        return isinstance(mode, str) and "b" not in mode
    return False


def changes_it(func: ast.AST, name: str) -> bool:
    """Whether a function changes the thing `name` holds in place (and never gives it a new one first)."""
    hit = False
    for n in ast.walk(func):
        if isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Store):
            return False
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == name \
                and n.func.attr in ("append", "add", "update", "extend", "insert", "setdefault", "pop", "clear", "remove"):
            hit = True
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, (ast.Store, ast.Del)) and isinstance(n.value, ast.Name) and n.value.id == name:
            hit = True
    return hit


def body_mark(node: ast.AST) -> str:
    """One mark for what a function does, whatever its own name, docstring and place are."""
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    return hashlib.sha256("\n".join(ast.dump(b) for b in body).encode("utf-8")).hexdigest() if body else ""


READ: dict = {}        # what one text says on sight, kept while the workbench runs: the second look is quick


def reading(path: str, text: str) -> tuple:
    mark = (path, hashlib.sha256(text.encode("utf-8", "replace")).digest())
    if mark not in READ:
        twins, defined = [], []
        for f in ast.parse(text).body:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                size = (f.end_lineno or f.lineno) - f.lineno + 1
                if size >= 8:
                    twins.append((body_mark(f), (path, f.name, f.lineno, size)))
                if not f.decorator_list and f.name not in ("main", "selftest") and not re.match(r"test|__|visit_|do_[A-Z]|setup|teardown|pytest_", f.name):
                    defined.append((path, f.name, f.lineno, size))
        READ[mark] = (on_sight(path, text), twins, defined)
    return READ[mark]


def quick(repo: Repo, parts: dict, tell=lambda *_: None) -> list[dict]:
    out, twins, words, defined = [], defaultdict(list), Counter(), []
    paths = [n for n in parts]
    for i, path in enumerate(paths):
        part = parts[path]
        if i % 50 == 0:
            tell(i, len(paths), "Reading every part")
        text = (repo.draft / path).read_text(encoding="utf-8", errors="replace")
        words.update(re.findall(r"[A-Za-z_]\w+", text))
        if part["broken"]:
            out.append(finding("broken", path, int(re.sub(r"\D", "", part["broken"].split(":")[0]) or 1), f"Python cannot read this file: {part['broken']}",
                               "", "Open it at that line."))
            continue
        if part["kind"] != "python" or part["is_test"]:
            continue
        seen, same, made = reading(path, text)
        out += seen
        defined += made
        for mark, spot in same:
            twins[mark].append(spot)
    # a name is looked for everywhere a person could have written it, pages and settings included
    others = [n for n in every_file(repo) if n not in parts and re.search(r"\.(md|txt|json|ya?ml|toml|html|js|cfg|ini|cmd|bat|flow|py|sh|ps1)$", n)]
    wanted = {name for _, name, _, _ in defined if words[name] == 1}
    if wanted:
        tell(len(paths), len(paths), "Looking for each name everywhere else")
        for rel in others:
            if not wanted:
                break
            try:
                path = repo.draft / rel
                if path.stat().st_size < 2_000_000:
                    wanted -= set(re.findall(r"[A-Za-z_]\w+", path.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                pass
    for path, name, line, size in defined:
        if name in wanted:
            out.append(finding("unused", path, line, f"Nothing in this repo names {name} but the line that makes it ({size} lines).", f"def {name}",
                               "Take it out and run the test. If all is well, keep it out."))
    for spots in twins.values():
        if len({s[0] for s in spots}) > 1:
            path, name, line, size = spots[0]
            rest = ", ".join(f"{n} in {p}:{at}" for p, n, at, _ in spots[1:4])
            out.append(finding("twice", path, line, f"{name} ({size} lines) is the same code as {rest}{' and more' if len(spots) > 4 else ''}. A fix to one will miss the other.",
                               f"def {name}", "Keep one and have the others use it."))
    live = sorted((p for p in parts.values() if not p["is_test"] and p["kind"] == "python" and not p["test"] and p["funcs"] and p["fixes"] >= 2
                   and not p["path"].endswith("/install.py")), key=lambda p: -p["heat"])
    for p in live[:40]:
        out.append(finding("untested", p["path"], 1, f"Changed {p['changes']} times and mended {p['fixes']} times in half a year, and the workbench finds no test that runs it.", p["path"],
                           "Write one test for the thing that broke last."))
    return out


def every_file(repo: Repo) -> list[str]:
    from wb_core import git
    return [n for n in git(repo.draft, "ls-files", "-z").split("\0") if n]


# ---------------------------------------------------------------- the notebook of findings

class Book:
    """Every finding so far, and what the person said of each. One file, saved after every part."""

    def __init__(self, repo: Repo):
        self.path, self.lock = repo.data / "findings.json", threading.Lock()
        got = load(self.path, {})
        self.found, self.said, self.dug = got.get("found", {}), got.get("said", {}), got.get("dug", {})

    def save(self) -> None:
        save(self.path, {"found": self.found, "said": self.said, "dug": self.dug})

    def sweep(self, kinds: tuple, new: list, path: str = "") -> None:
        """Replace all findings of these kinds (of one part, or everywhere) with the new ones."""
        with self.lock:
            self.found = {k: f for k, f in self.found.items() if not (f["kind"] in kinds and (not path or f["path"] == path))}
            self.found.update({f["id"]: f for f in new})
            self.save()

    def mark(self, ident: str, word: str) -> None:
        with self.lock:
            if ident not in self.found:
                raise Refused("That finding is gone: the code it was about has changed.")
            self.said.pop(ident, None)
            if word in ("done", "not a problem"):
                self.said[ident] = word
            self.save()

    def rows(self, parts: dict) -> list[dict]:
        out = [{**f, "label": LABEL[f["kind"]], "said": self.said.get(k, ""), "part": parts[f["path"]]["name"], "heat": parts[f["path"]]["heat"]}
               for k, f in list(self.found.items()) if f["path"] in parts]
        return sorted(out, key=lambda f: (RANK[f["kind"]], -f["heat"], f["path"], f["line"]))


QUICK = ("broken", "bug", "hides", "windows", "twice", "unused", "untested")


# ---------------------------------------------------------------- planted bugs

def in_words(kind: str, was: str, now: str) -> str:
    was = " ".join(was.split())
    was = was if len(was) < 60 else was[:57] + "..."
    return {"cmp": f"`{was}` could be `{now}`", "num": f"{was} could be {now}", "andor": f"`{was}` could be `{now}`", "not": "the `not` could be missing",
            "retnone": f"this could give back nothing instead of `{was}`", "stmt": f"`{was}` could be missing",
            "cond": f"`{was}` could always say {'yes' if now == 'True' else 'no'}"}[kind] + ", and the test would still pass."


def sites(text: str) -> list[tuple]:
    """Where a bug can be planted, in one steady shuffled order, so a part dug twice goes on where it stopped."""
    try:
        spots = mutantsGHM.sites_of(text)
    except (SyntaxError, ValueError, RecursionError):
        return []
    tree = ast.parse(text)
    starts = [0]
    for row in text.splitlines(True):
        starts.append(starts[-1] + len(row))
    tests = [(starts[f.lineno - 1], starts[min(f.end_lineno or f.lineno, len(starts) - 1)]) for f in ast.walk(tree)
             if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and "test" in f.name]
    spots = [s for s in spots if not any(a <= s[0] < b for a, b in tests)]              # a bug in the test itself says nothing
    spots = [s for s in spots if not re.match(r"(print|sys\.exit|log\w*\.)", text[s[0]:s[1]])]
    random.Random(hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()).shuffle(spots)
    return sorted(spots, key=lambda s: s[2] == "num")          # a number off by one is the least telling: those come last


def places_before(text: str, spots: list, spot: tuple) -> int:
    """How many places before this one, on its own line, would be changed to the same words."""
    row = text.rfind("\n", 0, spot[0])
    return sum(1 for s in spots if s[3] == spot[3] and row < s[0] and s[:2] < spot[:2])


def plant(text: str, spot: tuple) -> str | None:
    start, end, _, now = spot
    made = text[:start] + now + text[end:]
    try:
        compile(made, "planted", "exec")
    except (SyntaxError, ValueError):
        return None
    return made


def run_its_test(repo: Repo, part: dict, folder, timeout: float, stop=None, scratch: str = "") -> dict:
    command, _ = test_of(repo, part)
    if not command:
        raise Refused(f"Nothing tests {part['name']} yet.")
    env = repo.env(folder)
    if scratch:
        env.update(TMPDIR=scratch, TEMP=scratch, TMP=scratch)
    return run(command, folder, env, timeout, stop=stop)


def tail(done: dict, most: int = 900) -> str:
    return (done["out"] + ("\n" if done["out"] and done["err"] else "") + done["err"]).strip()[-most:]


def dig_part(repo: Repo, part: dict, lane, start: int, stop: threading.Event, most: int = AT_ONCE, scratch: str = "") -> dict:
    """One part's turn: its test as it is (twice), then up to `most` planted bugs from number `start` on."""
    path = part["path"]
    file = lane / path
    text, newline = plain_text(file)
    out, tried, caught, seen = [], 0, 0, set()
    first = run_its_test(repo, part, lane, LONGEST * 3, stop, scratch)
    if stop.is_set():
        return {"stopped": True}
    second = run_its_test(repo, part, lane, LONGEST * 3, stop, scratch) if first["secs"] < LONGEST else first
    if stop.is_set():
        return {"stopped": True}
    ok = first["code"] == 0
    if ok != (second["code"] == 0):
        bad = first if not ok else second
        out.append(finding("flaky", path, 1, "The same test on the same code passed once and failed once.", path, "Run it a few times and read what differs.", output=tail(bad)))
    elif not ok:
        says = f"Its test did not finish in {LONGEST * 3} seconds." if first["late"] else "Its test fails on the code as it is."
        out.append(finding("failing", path, 1, says, path, "Read the end of the output, then run the test yourself.", output=tail(first)))
    spots = sites(text)
    at = start if start < len(spots) else 0
    if ok and second["code"] == 0 and first["secs"] < LONGEST:
        limit = max(10.0, first["secs"] * 4)
        rows = text.split("\n")
        try:
            while at < len(spots) and tried < most and not stop.is_set():
                spot, at = spots[at], at + 1
                made = plant(text, spot)
                if made is None:
                    continue
                file.write_bytes(made.replace("\n", newline).encode("utf-8"))
                got = run_its_test(repo, part, lane, limit, stop, scratch)
                if stop.is_set():
                    at -= 1
                    break
                tried += 1
                line = text.count("\n", 0, spot[0]) + 1
                was = text[spot[0]:spot[1]]
                planted = finding("blind", path, line, in_words(spot[2], was, spot[3]), rows[line - 1], "Add a check to the test that fails when this is wrong, then press Check again.",
                                   was=was, now=spot[3], bug=spot[2], nth=rows[:line].count(rows[line - 1]), turn=places_before(text, spots, spot), col=spot[0] - (text.rfind("\n", 0, spot[0]) + 1))
                if got["code"]:
                    caught += 1
                    seen.add(planted["id"])
                else:
                    out.append(planted)
        finally:
            file.write_bytes(text.replace("\n", newline).encode("utf-8"))
    return {"found": out, "seen": seen, "tried": tried, "caught": caught, "next": at, "of": len(spots), "secs": first["secs"], "ok": ok,
            "mark": hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:12]}


def order(parts: dict, book: Book, only: str = "") -> list[dict]:
    """Whose turn it is: least dug first, and among equals the ones that change, break and branch the most.
    `only`: one part, or every part in one folder."""
    fit = [p for p in parts.values() if p["test"] and p["kind"] == "python" and not p["is_test"] and not p["broken"] and p["path"].rsplit("/", 1)[-1] != "install.py"]
    if only:
        fit = [p for p in fit if p["path"] == only or p["path"].startswith(only.rstrip("/") + "/")]
    return sorted(fit, key=lambda p: (book.dug.get(p["path"], {}).get("rounds", 0), -p["heat"]))


def dig(repo: Repo, parts: dict, book: Book, minutes: float, stop: threading.Event, tell=lambda *_: None, only: str = "", most: int = AT_ONCE, hands: int = 0) -> dict:
    """Work through the parts, turn after turn, until the time is up, the person stops it, or no place is left to plant a bug.
    Everything found is saved as it is found."""
    rows = order(parts, book, only)
    if only and not rows:
        raise Refused("Nothing tests this yet, so there is no test to check. Write a small one first.")
    if not rows:
        raise Refused("No part of this repo has a test the workbench can run, so there is nothing to dig into. The quick look still works.")
    hands = min(len(rows), hands or max(1, min(6, (os.cpu_count() or 2) // 2)))
    end, line, sums, lock = time.time() + minutes * 60, queue.SimpleQueue(), Counter(), threading.Lock()
    for part in rows:
        line.put(part)
    over = threading.Event()
    faults, turned = [], set()

    def clock() -> None:
        while not over.wait(0.5):
            if time.time() > end or stop.is_set():
                over.set()

    def work(number: int) -> None:
        try:
            lane = repo.lane(number)
            while not over.is_set():
                try:
                    part = line.get_nowait()
                except queue.Empty:
                    return
                before = book.dug.get(part["path"], {})
                text = plain_text(lane / part["path"])[0]
                same = before.get("mark") == hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:12]
                # a test ended halfway leaves its temporary files behind: they go when the turn is over
                with tempfile.TemporaryDirectory(prefix="wb-", ignore_cleanup_errors=True) as scratch:
                    got = dig_part(repo, part, lane, before.get("next", 0) if same else 0, over, most, scratch)
                if got.get("stopped"):
                    return
                kept = {f["id"]: f for f in list(book.found.values()) if same and f["path"] == part["path"] and f["kind"] == "blind"}
                missed = {f["id"] for f in got["found"] if f["kind"] == "blind"}
                book.sweep(("blind", "failing", "flaky"), [*(f for i, f in kept.items() if i not in got["seen"]), *got["found"]], part["path"])
                tried, caught = got["tried"] + (before.get("tried", 0) if same else 0), got["caught"] + (before.get("caught", 0) if same else 0)
                whole = same and before.get("whole", False)
                if whole:                                # every place was tried before: this goes over them again, and counts none twice
                    tried, caught = before["tried"], before["caught"] + len(got["seen"] & set(kept)) - len(missed - set(kept))
                with lock:
                    book.dug[part["path"]] = {"mark": got["mark"], "next": got["next"], "of": got["of"], "secs": got["secs"], "ok": got["ok"], "when": time.time(),
                                              "rounds": before.get("rounds", 0) + 1, "tried": tried, "caught": caught,
                                              "whole": whole or bool(got["of"]) and got["next"] >= got["of"]}
                    turned.add(part["path"])
                    sums["parts"] = len(turned)
                    sums.update(tried=got["tried"], caught=got["caught"], found=len(got["found"]))
                    tell(sums["parts"], len(rows), f"{part['name']}: {got['caught']} of {got['tried']} planted bugs caught" if got["tried"] else f"{part['name']}: looked at",
                         dict(sums))
                if got["tried"] and got["next"] < got["of"]:
                    line.put(part)                       # more places left: it has another turn after the others
        except Exception as error:                      # one lane's fault must reach the person, not die in a thread
            faults.append(error)
            over.set()
    crew = [threading.Thread(target=work, args=(n + 1,), daemon=True) for n in range(hands)]
    threading.Thread(target=clock, daemon=True).start()
    for one in crew:
        one.start()
    for one in crew:
        one.join()
    over.set()
    book.save()
    if faults:
        raise faults[0]
    return {**{k: sums[k] for k in ("parts", "tried", "caught", "found")}, "left": line.qsize()}


def again(repo: Repo, parts: dict, book: Book, ident: str, stop: threading.Event) -> dict:
    """One finding, asked again of the draft as it is now: has the person's work closed it?"""
    f = book.found.get(ident)
    if not f:
        raise Refused("That finding is gone: the code it was about has changed.")
    part = parts.get(f["path"])
    if part is None:
        return {"closed": True, "says": "That file is gone, and the finding with it."}
    if f["kind"] in ("failing", "flaky"):
        runs = [run_its_test(repo, part, repo.draft, LONGEST * 3, stop) for _ in range(1 if f["kind"] == "failing" else 5)]
        good = all(r["code"] == 0 for r in runs)
        closed, says = good, "The test passes now." if good and len(runs) == 1 else f"It passed {sum(r['code'] == 0 for r in runs)} of {len(runs)} times."
        out = tail(runs[-1])
    elif f["kind"] == "blind":
        plain = run_its_test(repo, part, repo.draft, LONGEST * 3, stop)
        if plain["code"]:
            return {"closed": False, "says": "The test fails even without the planted bug. Get it passing first.", "output": tail(plain)}
        lane = repo.lane(0)
        text, newline = plain_text(lane / f["path"])
        lines, seen, made = text.split("\n"), 0, None
        for i, row in enumerate(lines):
            if row.strip()[:300] == f["code"]:
                seen += 1
                if seen == f["nth"] or lines.count(row) == 1:
                    start = sum(len(x) + 1 for x in lines[:i]) + f["col"]
                    if text[start:start + len(f["was"])] == f["was"]:
                        made = plant(text, (start, start + len(f["was"]), f["bug"], f["now"]))
                    break
        if made is None:
            closed, says, out = True, "That line has changed, so this finding no longer fits. Dig into this part again to check the new code.", ""
        else:
            write = lane / f["path"]
            write.write_bytes(made.replace("\n", newline).encode("utf-8"))
            got = run_its_test(repo, part, lane, max(10.0, plain["secs"] * 4), stop)
            closed = bool(got["code"])
            says = "The planted bug makes the test fail now, as it should." if closed else "With the bug planted, the test still passes."
            out = tail(got)
    else:
        now = {x["id"] for x in quick(repo, parts)} if f["kind"] in ("twice", "unused", "untested") else \
            {x["id"] for x in ([] if part["broken"] else on_sight(f["path"], (repo.draft / f["path"]).read_text(encoding="utf-8", errors="replace")))}
        closed = ident not in now and not (f["kind"] == "broken" and part["broken"])
        says, out = ("It is no longer there.", "") if closed else ("It is still there.", "")
    if closed:
        book.mark(ident, "done")
    return {"closed": closed, "says": says, "output": out}
