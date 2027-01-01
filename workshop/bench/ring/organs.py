"""organs: the ring's organs turned on code that is not its own.

A Python function crosses the bridge, the ring's own `break` plants every small mistake in it, and each wrong version
meets the ring's one law: a call that tells it apart is a test nobody wrote (missing); nothing tells it apart and it is
shorter, so the code may go (needless). The calls come from the function's own selftest (grain) and from the ring's own
`vary`, one thing changed at a time. Nothing is imported from the file and nothing it does can reach a disk: only functions
that just compute are built, each with a counter in every loop, so a wrong version that never ends is stopped.

    ring = Ring(the text of a world)
    ring.fates(ground, name, calls)       what its tests miss, in the fewest new examples; what nothing can tell is there
    ring.moved(old, new, name, calls)     calls that two versions of a function answer differently
    ring.same_job(ground, name, calls, others)    functions under other names that answer alike
    ring.question(teacher, yes, no, words, n)     asks a yes-or-no teacher what it is least sure of; what it learned
    ring.like(rows, wants)                code that turns each row into the wanted value, grown from the examples alone
"""
from __future__ import annotations

import ast
import copy
import random
import re
import time
import warnings
from os.path import commonprefix

import floor
from bridge import Bridge
from floor import FUEL, Oops, S, Sym, engine_from, space, world_in
from grain import MODS, SAFE, TOUCHES, free, plain, pure_in

KIN = (("<", "<="), ("<=", "<"), (">", ">="), (">=", ">"), ("eq", "ne"), ("ne", "eq"), ("in", "eq"), ("notin", "ne"), ("is", "isnt"), ("isnt", "is"),
       ("f:min", "f:max"), ("f:max", "f:min"), ("f:any", "f:all"), ("f:all", "f:any"), ("m:startswith", "m:endswith"),
       ("m:endswith", "m:startswith"), ("m:lstrip", "m:strip"), ("m:rstrip", "m:strip"), ("m:strip", "m:rstrip"), ("m:find", "m:rfind"),
       ("m:split", "m:rsplit"), ("m:partition", "m:rpartition"), ("m:rpartition", "m:partition"), ("f:re.search", "f:re.match"),
       ("f:re.match", "f:re.search"), ("f:re.fullmatch", "f:re.match"), ("f:sorted", "f:list"), ("+", "-"), ("-", "+"))
STEPS = [0]
PATIENCE = 20000            # loops and calls one answer may take


warnings.filterwarnings("ignore", category=FutureWarning)          # a set in somebody's pattern that Python may read otherwise one day
warnings.filterwarnings("ignore", category=SyntaxWarning)


class Stop(Exception):
    pass


def tick():
    STEPS[0] -= 1
    if STEPS[0] < 0:
        raise Stop()


class Fuel(ast.NodeTransformer):
    """A tick at the top of every loop and function."""
    def paid(self, node):
        self.generic_visit(node)
        node.body.insert(0, ast.Expr(ast.Call(ast.Name("__tick", ast.Load()), [], [])))
        return node
    visit_For = visit_While = visit_FunctionDef = paid


def built(node: ast.FunctionDef, names: dict):
    node = ast.fix_missing_locations(Fuel().visit(copy.deepcopy(node)))
    own = {**names, "__tick": tick}
    exec(compile(ast.Module([node], []), "<ring>", "exec"), own)
    return own[node.name]


class Ground:
    """A file's functions that only compute, and the constants they read. The file itself is never run or imported."""
    def __init__(self, text: str):
        tree = ast.parse(text)
        self.pure, self.names = pure_in(tree), {"__tick": tick}
        known = SAFE | set(self.pure)
        for n in tree.body:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                root = n.module or "" if isinstance(n, ast.ImportFrom) else n.names[0].name
                good = root.split(".")[0] in MODS and (isinstance(n, ast.ImportFrom) or all(a.name.split(".")[0] in MODS for a in n.names))
            elif isinstance(n, ast.FunctionDef):
                good = n.name in self.pure
                n = ast.fix_missing_locations(Fuel().visit(copy.deepcopy(n))) if good else n
            elif isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
                reads = {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)}
                made = {x.id for x in ast.walk(n.value) if isinstance(x, (ast.Name,)) and isinstance(x.ctx, ast.Store)} | {x.arg for x in ast.walk(n.value) if isinstance(x, ast.arg)}
                good = reads <= known | made and not {x.attr for x in ast.walk(n.value) if isinstance(x, ast.Attribute)} & TOUCHES
            else:
                good = False
            if good:
                STEPS[0] = PATIENCE
                try:
                    exec(compile(ast.fix_missing_locations(ast.Module([n], [])), "<ground>", "exec"), self.names)
                except Exception:  # noqa: BLE001  (a constant that cannot be had here: who reads it is left out below)
                    continue
                known |= set(self.names)
        self.pure = {name: fn for name, fn in self.pure.items() if (free(fn)[0] or set()) - SAFE <= set(self.names)}

    def shape(self, name: str) -> int:
        a = self.pure[name].args
        return len(a.posonlyargs) + len(a.args)


def answer(f, args: tuple) -> tuple:
    """What a call gives, with what it did to the things it was handed; or the kind of error it ended in."""
    STEPS[0] = PATIENCE
    handed = copy.deepcopy(args)
    try:
        v = f(*handed)
        v = list(v) if type(v).__name__ in ("generator", "map", "filter", "zip", "dict_keys", "dict_values", "dict_items") else v
    except Stop:
        return ("never ends",)
    except RecursionError:
        return ("too deep",)
    except Exception as e:  # noqa: BLE001  (the error is the answer)
        return ("raises", type(e).__name__)
    return ("gives", v, handed) if plain(v) else ("gives", "a " + type(v).__name__, handed)


def alike(x, y) -> bool:
    if type(x) in (set, frozenset) and type(x) is type(y):
        return x == y
    if type(x) is tuple and type(y) is tuple and len(x) == len(y):
        return all(map(alike, x, y))
    return repr(x) == repr(y) or (type(x) is type(y) is dict and x == y)


def size(e) -> int:
    return 1 if type(e) is not tuple else 1 + sum(map(size, e))


def read_calls(calls: list) -> list:
    out = []
    for text in calls:
        try:
            out.append(ast.literal_eval(text))
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            continue
    return out


def food_in(*fns) -> list:
    """The words a function's own code holds: what it looks for is what it should be shown."""
    return sorted({n.value for fn in fns for n in ast.walk(fn) if isinstance(n, ast.Constant) and type(n.value) is str and 0 < len(n.value) < 30})[:12]


def words_heard(calls: list) -> tuple:
    """(the words, the whole strings) the calls already use: a change made with one of these is a call somebody could make."""
    words, whole = {}, {}

    def walk(v):
        if type(v) is str:
            whole[v] = 1
            words.update(dict.fromkeys(v.split(" ")[:40], 1))
        elif type(v) in (list, tuple, set, frozenset, dict):
            for x in (v.values() if type(v) is dict else v):
                walk(x)
    walk(tuple(calls))
    return [w for w in words if 0 < len(w) < 40][:80], list(whole)[:80]


class Ring:
    def __init__(self, text: str):
        kin = (S("fn"), (), (S("quote"), tuple((S(a), S(b)) for a, b in KIN)))
        self.world = world_in(text)
        pythons = tuple((w, tuple((k, kin if k.n == "code" else v) for k, v in b) if w.n == "kin" else b) for w, b in self.world)
        floor.ENGINE[0] = engine_from(pythons)
        self.space, self.mangle = space(pythons), floor.ENGINE[0].mangle

    def ask(self, who: str, *args):
        """One of the ring's blocks, called."""
        FUEL[0] = 1 << 50
        return self.space["b_" + self.mangle(who)](*args)

    # ---- new calls out of old ones
    def vary(self, v, food: list, depth: int = 0) -> list:
        if type(v) in (str, int, bool):
            if type(v) is int and abs(v) > 10 ** 12:
                return []
            return [x for x in self.ask("vary", v) if type(x) is type(v)] + ([*food, *(f"{v} {f}" for f in food[:6])] if type(v) is str else [])
        if type(v) in (list, tuple):
            kids = tuple(x if type(x) in (str, int, bool) else S(f"#{i}") for i, x in enumerate(v))
            out = [type(v)(v[int(x.n[1:])] if type(x) is Sym and x.n[:1] == "#" else x for x in k) for k in self.ask("vary", kids) if type(k) is tuple]
            for i, x in enumerate(v[:4] if depth < 2 else ()):
                out += [type(v)([*v[:i], y, *v[i + 1:]]) for y in (self.vary(x, food, depth + 1)[:12] if type(x) in (list, tuple, dict) else ())]
            return [x for x in out if type(v) is list or len(x) == len(v)]          # a tuple of three has three places, always
        if type(v) is dict:
            out = [{k: x for k, x in v.items() if k != gone} for gone in list(v)[:8]]
            for k in list(v)[:8] if depth < 2 else ():
                out += [{**v, k: y} for y in self.vary(v[k], food, depth + 1)[:8]]
            return [*out, {}]
        return []

    def crossed(self, v, words: list, whole: list, rnd) -> list:
        """A value with one of its words taken from another call: what the ring's `food` is for a block."""
        out = []
        parts = v.split(" ") if type(v) is str and " " in v else list(v) if type(v) in (list, tuple) and v and all(type(x) is str for x in v) else []
        glue = (lambda ws: " ".join(ws)) if type(v) is str else type(v)
        for i in range(min(len(parts), 8)):
            out.append(glue(parts[:i] + parts[i + 1:]))
            for w in rnd.sample(words, min(4, len(words))):
                out += [glue([*parts[:i], w, *parts[i + 1:]]), glue([*parts[:i], w, *parts[i:]])]
        out = [x for x in out if type(v) is not tuple or len(x) == len(v)]
        return out + (rnd.sample(whole, min(6, len(whole))) if type(v) is str else [])

    def more(self, calls: list, food: list, seed: int, most: int = 900) -> tuple:
        """(new calls, how many of them look like calls somebody could make: those come first)."""
        rnd = random.Random(seed)
        words, whole = words_heard(calls)
        words = list(dict.fromkeys(words + [f for f in food if " " not in f]))
        near, far, seen = [], [], {repr(c) for c in calls}

        def put(into, call):
            if repr(call) not in seen and plain(call):
                seen.add(repr(call))
                into.append(call)
        for c in calls:
            for i, a in enumerate(c):
                for v in [*self.crossed(a, words, whole, rnd), *(d[i] for d in calls[:20] if i < len(d) and type(d[i]) is type(a))]:
                    put(near, (*c[:i], v, *c[i + 1:]))
        for c in calls:
            for i, a in enumerate(c):
                for v in self.vary(a, food):
                    put(far, (*c[:i], v, *c[i + 1:]))
        rnd.shuffle(near)
        rnd.shuffle(far)
        near = near[:most * 2 // 3]
        return near + far[:most - len(near)], len(near)

    # ---- the law
    def wrongs(self, fn: ast.FunctionDef, names: dict, most: int, seed: int):
        """(what was done, its source, how much shorter, the function) for each wrong version that is Python at all."""
        b = Bridge()
        code = b.cross(fn)
        ways, seen = list(self.ask("break", code)), {ast.unparse(ast.Module(b.home(fn, code).body, []))}
        random.Random(seed).shuffle(ways)
        for _, what, new in ways:
            try:
                node = b.home(fn, new)
                src = ast.unparse(ast.Module(node.body, []))
                if src in seen:
                    continue
                f = built(node, names)
            except (Oops, SyntaxError, TypeError, ValueError, RecursionError, KeyError, AttributeError):
                continue
            seen.add(src)
            yield what, src, size(code) - size(new), f
            most -= 1
            if not most:
                return

    def fates(self, ground: Ground, name: str, calls: list, wrongs: int = 120, seed: int = 1, seconds: float = 6.0):
        """None when the function will not answer the same twice. Else a report: tried, caught (by the calls its selftest
        makes), lines (the fewest new examples that see most of the rest), needless, crash, endless."""
        began, fn = time.time(), ground.pure[name]
        own = ground.names[name]
        base = [answer(own, c) for c in calls]
        if not calls or not alike(tuple(answer(own, c) for c in calls), tuple(base)) or any(x[1:2] == ("NameError",) for x in base):
            return None
        fresh, near = self.more(calls, food_in(fn), seed)
        told = [answer(own, c) for c in fresh]
        out = {"name": name, "line": fn.lineno, "calls": len(calls), "tried": 0, "caught": 0, "lines": [], "needless": [],
               "crash": [[x[1], repr(c)] for c, x in zip(fresh[:near], told) if x[0] == "raises"],
               "endless": [[x[0], repr(c)] for c, x in zip(fresh, told) if x[0] in ("never ends", "too deep")]}
        loose = []
        for what, src, less, f in self.wrongs(fn, ground.names, wrongs, seed):
            out["tried"] += 1
            if any(not alike(answer(f, c), x) for c, x in zip(calls, base)):
                out["caught"] += 1
            else:
                seen = {}
                for i, (c, x) in enumerate(zip(fresh, told)):
                    if x[0] == "gives" and not alike(y := answer(f, c), x):
                        seen[i] = y
                if seen:
                    loose.append(seen)
                elif less > 0:
                    out["needless"].append([less, what, src])
            if time.time() - began > seconds:
                break
        out["missing"], out["needless"] = len(loose), sorted(out["needless"], reverse=True)
        while loose and len(out["lines"]) < 6:
            count: dict = {}
            for seen in loose:
                for i in seen:
                    count[i] = count.get(i, 0) + 1
            best = min(count, key=lambda i: (-count[i] * (2 if i < near else 1), len(repr(fresh[i])), i))
            wrong = next(seen[best] for seen in loose if best in seen)
            out["lines"].append({"sees": count[best], "call": repr(fresh[best]), "gives": repr(told[best][1]),
                                 "wrong": repr(wrong[1]) if wrong[0] == "gives" else " ".join(wrong)})
            loose = [seen for seen in loose if best not in seen]
        return out

    def moved(self, old: Ground, new: Ground, name: str, calls: list, seed: int = 1) -> list:
        """The day's work: the same calls to the old and the new version, real ones first. [[call, old answer, new answer], ...]"""
        f, g = old.names[name], new.names[name]
        say = lambda x: repr(x[1]) if x[0] == "gives" else " ".join(x)
        fresh, _ = self.more(calls, food_in(old.pure[name], new.pure[name]), seed, 600)
        out = []
        for c in [*calls, *fresh]:
            x, y = answer(f, c), answer(g, c)
            if "NameError" in (x[1:2] + y[1:2]):
                return []
            if not alike(x[:2], y[:2]):
                out.append([repr(c), say(x), say(y)])
        return out

    def same_job(self, ground: Ground, name: str, calls: list, others: list, seed: int = 1) -> list:
        """Functions of other files that answer as this one does. Only telling calls count: not an error, not the input handed
        back, not the answer it gives to nearly everything. others: (where, Ground)."""
        own = ground.names[name]
        calls = [*calls, *self.more(calls, [], seed, 60)[0]]
        told = [answer(own, c) for c in calls]
        common = max((repr(x[:2]) for x in told), key=[repr(x[:2]) for x in told].count, default="")
        squeezed = lambda v: "".join(v.split()) if type(v) is str else repr(v)
        live = [(c, x) for c, x in zip(calls, told) if x[0] == "gives" and repr(x[:2]) != common and not any(squeezed(x[1]) == squeezed(a) for a in c)]
        if len(live) < 6 or len({repr(x[1]) for _, x in live}) < 3:
            return []
        found, stop = [], time.time() + 5
        for where, g in others:
            for other in g.pure:
                if g.shape(other) != len(calls[0]) or time.time() > stop:
                    continue
                f, same, began = g.names.get(other), 0, time.time()
                for k, (c, x) in enumerate(live):
                    same += alike(answer(f, c)[:2], x[:2])
                    if k + 1 - same > 0.1 * len(live) or time.time() - began > 0.5:          # no longer nine in ten, or too slow to tell
                        break
                if same >= 0.9 * len(live):
                    found.append([where, other, same, len(live)])
        return found

    # ---- questions
    def question(self, teacher, yes: list, no: list, words: list, most: int, hear=lambda c: c) -> dict:
        """Ask a yes-or-no teacher (a guard: does it refuse this line?) what the ring is least sure of, and learn from each
        answer. `hear` is how the ring hears a line: GithubMaster's own shell reader, where there is one."""
        good, bad, asked = [hear(c) for c in yes], [hear(c) for c in no], [(c, True) for c in yes] + [(c, False) for c in no]
        for q in range(most):
            line = self.ask("doubt", tuple(good), tuple(bad), tuple(words), q)
            if not line:
                break
            heard = hear(line)
            if heard in good or heard in bad:
                continue
            said = bool(teacher(line))
            (good if said else bad).append(heard)
            asked.append((line, said))
        edges = []                                   # two lines one word apart, one refused and one not
        for a, x in asked:
            for b, y in asked:
                p, q = a.split(), b.split()
                if x and not y and abs(len(p) - len(q)) <= 1:
                    k = len(commonprefix([p, q]))
                    if p[k + (len(p) >= len(q)):] == q[k + (len(q) >= len(p)):]:
                        edges.append((a, b))
        return {"rules": [[[m[0], str(m[1])] for m in rule] for rule in self.ask("learn", tuple(good), tuple(bad))], "asked": asked, "edges": edges}

    # ---- growing
    def like(self, rows: list, wants: list, biggest: int = 6, seconds: float = 5.0):
        """(the code as text, a function) that gives each row its wanted value, or None. The examples feed it: the marks that
        stand in every row, what every answer starts or ends with, what stands between its parts."""
        tool = lambda text, n: (tuple(S(w) for w in text.split()), n)
        strings = any(type(x) is not int for r in rows for x in r)
        kit = tuple(tool(t, n) for t, n in ((("first", 1), ("last", 1), ("split", 2), ("cat", 2), ("rest", 1), ("len", 1), ("join", 2), ("rev", 1), ("nth", 2))
                                            if strings else (("+", 2), ("-", 2), ("*", 2), ("div", 2), ("mod", 2))))
        texts, outs = [x for r in rows for x in r if type(x) is str], [w for w in wants if type(w) is str]
        food = [m for m in dict.fromkeys(re.findall(r"[\W_]", " ".join(texts))) if all(m in t for t in texts)][:5]
        if len(outs) == len(wants):
            marks = [m for m in dict.fromkeys(re.findall(r"[\W_]+", " ".join(outs))) if all(m in w for w in outs)][:3]
            food += [x for x in (commonprefix(outs), commonprefix([w[::-1] for w in outs])[::-1], *marks) if x]
        names = [S(c) for c in "abcd"[:len(rows[0])]]
        shelf = [(n, tuple(r[i] for r in rows)) for i, n in enumerate(names)] + [(k, (k,) * len(rows)) for k in [*([0, 1] if strings else [0, 1, 2, 10]), *dict.fromkeys(food)]]
        shelves, seen, began, hit = ((), tuple(shelf)), {repr(v) for _, v in shelf}, time.time(), None
        while hit is None:
            hit = next((code for s in shelves for code, v in s if alike(v, tuple(wants))), None)
            if hit is None:
                if len(shelves) > biggest or time.time() - began > seconds or sum(map(len, shelves)) > 20000:
                    return None
                new = []
                for code, v in self.ask("grow-step", self.world, shelves, len(shelves), kit):
                    if repr(v) not in seen:
                        seen.add(repr(v))
                        new.append((code, v))
                shelves = (*shelves, tuple(new))
        code = (S("fn"), tuple(names), hit)
        return floor.show(code), floor.run(self.world, code, 1000)[1]
