"""floor.py: the ground. The only part of rework1 a hand has to keep in Python.

It reads block text, gives blocks 40 plain tools (the prims) and runs them two independent ways:

    closures   this file walks the code itself (used to start up, and as the second opinion)
    spoken     the block `speak` turns blocks into Python text, and that text is run (used for everything else)

Everything interesting (the judge, the breaker, the shrinker, the compiler, the self-interpreter, the learner) is a
block in blocks/, written in the block language, so the ring can be turned on any part of itself.

Values: whole numbers, strings, true/false, symbols, lists (tuples here), functions. Only `false` and `()` count as no.
Every function call burns one unit of fuel, so any code, however broken, stops.
"""
import hashlib
import sys
import warnings
from functools import cmp_to_key

sys.setrecursionlimit(9000)
warnings.simplefilter("ignore", SyntaxWarning)       # wrong versions are full of calls to numbers; that is the point
BIG, WIDE = 2 ** 53, 400_000


class Sym:
    __slots__ = ("n",)
    known = {}

    def __repr__(self):
        return self.n

    def __reduce__(self):                  # a symbol sent to another process is still the one symbol of its name
        return S, (self.n,)


def S(name):
    s = Sym.known.get(name)
    if s is None:
        s = Sym.known[name] = Sym()
        s.n = name
    return s


class Oops(Exception):
    """A block failed on purpose or was handed something it cannot use."""


class Dry(Exception):
    """The fuel ran out."""


FUEL = [1 << 60]


def T():
    FUEL[0] -= 1
    if FUEL[0] < 0:
        raise Dry("fuel")


def N(x):
    return x is not False and x != ()


# ---- reading and showing -------------------------------------------------------------------------------------------
def forms_in(text):
    out, stack, i, n = [], [], 0, len(text)
    quotes = []                       # quotes[-1]: how many ' wait on the next value at this depth

    def put(v):
        while waiting[0]:
            waiting[0] -= 1
            v = (S("quote"), v)
        (stack[-1] if stack else out).append(v)
    waiting = [0]
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == ";":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "'":
            waiting[0] += 1
            i += 1
        elif c == "(":
            quotes.append(waiting[0])
            waiting[0] = 0
            stack.append([])
            i += 1
        elif c == ")":
            if not stack or waiting[0]:
                raise Oops("unbalanced )")
            v = tuple(stack.pop())
            waiting[0] = quotes.pop()
            put(v)
            i += 1
        elif c == '"':
            j, b = i + 1, []
            while True:
                if j >= n:
                    raise Oops("open string")
                if text[j] == "\\" and j + 1 < n:
                    b.append({"n": "\n", "t": "\t"}.get(text[j + 1], text[j + 1]))
                    j += 2
                elif text[j] == '"':
                    break
                else:
                    b.append(text[j])
                    j += 1
            put("".join(b))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in " \t\r\n;()\"'":
                j += 1
            w, i = text[i:j], j
            put(True if w == "true" else False if w == "false" else int(w) if w.lstrip("-").isdigit() and w.count("-") < 2 and w[-1] != "-" else S(w))
    if stack or waiting[0]:
        raise Oops("unbalanced (")
    return tuple(out)


def show(v):
    if v is True or v is False:
        return "true" if v else "false"
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'
    if isinstance(v, tuple):
        if len(v) == 2 and v[0] is S("quote"):
            return "'" + show(v[1])
        return "(" + " ".join(map(show, v)) + ")"
    if isinstance(v, (int, Sym)):
        return str(v)
    return "<fn>"


# ---- the prims -----------------------------------------------------------------------------------------------------
def same(a, b):
    if a is b:
        return True
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(map(same, a, b))
    return a == b


def num(x):
    if type(x) is not int:
        raise Oops("not a number")
    if not -BIG < x < BIG:
        raise Oops("too big")
    return x


def seq(x):
    if type(x) is not tuple and type(x) is not str:
        raise Oops("not a list or string")
    return x


def lst(x):
    if type(x) is not tuple:
        raise Oops("not a list")
    return x


def txt(x):
    if type(x) is not str:
        raise Oops("not a string")
    return x


def cat(*xs):
    if not xs:
        return ()
    kind = str if type(xs[0]) is str else tuple
    if any(type(x) is not kind for x in xs):
        raise Oops("cat of mixed kinds")
    if sum(map(len, xs)) > WIDE:
        raise Oops("too wide")
    if kind is str:
        return "".join(xs)
    out = []
    for x in xs:
        out.extend(x)
    return tuple(out)


def nth(x, i):
    if type(i) is not int or not 0 <= i < len(seq(x)):
        raise Oops("no such place")
    return x[i]


def cut(x, a, b):
    a, b = max(0, num(a)), max(0, num(b))
    return seq(x)[a:b]


def fold(f, a, xs):
    for x in lst(xs):
        a = f(a, x)
    return a


def seek(f, xs):
    for x in lst(xs):
        if N(f(x)):
            return (x,)
    return ()


def upto(n):
    if num(n) > WIDE:
        raise Oops("too wide")
    return tuple(range(n))


def pair_key(x):
    """A key that keeps true apart from 1 and never holds a function."""
    if type(x) is tuple:
        return tuple(map(pair_key, x))
    if type(x) is bool:
        return ("b", x)
    if callable(x):
        raise Oops("a function has no key")
    return x


def once(f, xs):
    seen, out = set(), []
    for x in lst(xs):
        k = pair_key(f(x))
        if k not in seen:
            seen.add(k)
            out.append(x)
    return tuple(out)


def get(pairs, k):
    for p in lst(pairs):
        if type(p) is tuple and len(p) == 2 and (p[0] is k or same(p[0], k)):
            return p[1]
    raise Oops("no entry " + show(k)[:60])


def has(xs, x):
    if type(xs) is str:
        return txt(x) in xs
    return any(same(y, x) for y in lst(xs))


def order(a, b):
    if type(a) is not type(b) or type(a) not in (int, str, tuple):
        raise Oops("no order")
    if type(a) is tuple:
        for x, y in zip(a, b):
            c = order(x, y)
            if c:
                return c
        return (len(a) > len(b)) - (len(a) < len(b))
    return (a > b) - (a < b)


def sort(f, xs):
    keyed = [(f(x), x) for x in lst(xs)]
    return tuple(x for _, x in sorted(keyed, key=cmp_to_key(lambda p, q: order(p[0], q[0]))))


def split(s, sep):
    if not txt(sep):
        return tuple(txt(s))
    return tuple(txt(s).split(sep))


def join(xs, sep):
    s = txt(sep).join(map(txt, lst(xs)))
    if len(s) > WIDE:
        raise Oops("too wide")
    return s


def kind(x):
    return ("yes-no" if type(x) is bool else "number" if type(x) is int else "string" if type(x) is str
            else "list" if type(x) is tuple else "symbol" if type(x) is Sym else "function")


def fail(why):
    raise Oops(txt(why))


def sym(s):
    return S(txt(s))


def name(s):
    if type(s) is not Sym:
        raise Oops("not a symbol")
    return s.n


def form_at(s):
    got = forms_in(txt(s))
    if len(got) != 1:
        raise Oops("not one value")
    return got[0]


def div(a, b):
    if num(b) == 0:
        raise Oops("divided by nothing")
    return num(a) // b


def mod(a, b):
    if num(b) == 0:
        raise Oops("divided by nothing")
    return num(a) % b


def less(a, b):
    return order(a, b) < 0


def call(f, args, fuel):
    return guarded(lambda: f(*lst(args)), fuel)


def host(s):
    if name(s) not in PRIMS:
        raise Oops("no prim " + s.n)
    return PRIMS[s.n]


PRIMS = {
    "+": lambda a, b: num(num(a) + num(b)), "-": lambda a, b: num(num(a) - num(b)),
    "*": lambda a, b: num(num(a) * num(b)), "div": div, "mod": mod, "<": less,
    "eq": same, "not": lambda x: not N(x),
    "list": lambda *xs: xs, "first": lambda x: nth(x, 0), "rest": lambda x: seq(x)[1:], "nth": nth,
    "len": lambda x: len(seq(x)), "cat": cat, "cut": cut, "upto": upto,
    "map": lambda f, xs: tuple([f(x) for x in lst(xs)]), "keep": lambda f, xs: tuple([x for x in lst(xs) if N(f(x))]),
    "fold": fold, "seek": seek, "sort": sort, "once": once, "get": get, "has": has,
    "split": split, "join": join, "show": show, "read": form_at, "sym": sym, "name": name, "kind": kind, "fail": fail,
    "sha": lambda s: hashlib.sha256(txt(s).encode()).hexdigest(),
    "run": lambda world, expr, fuel: run(world, expr, fuel), "watch": lambda world, who, expr, fuel: watch(world, who, expr, fuel),
    "call": call, "host": host,
}


# ---- running code inside code --------------------------------------------------------------------------------------
def guarded(job, fuel):
    """(true value) or (false why), and the outer fuel pays for what the inner run burned."""
    saved = FUEL[0]
    limit = FUEL[0] = max(0, min(num(fuel), saved))
    try:
        got = (True, job())
    except Dry:
        got = (False, "fuel")
    except RecursionError:
        got = (False, "deep")
    except Oops as e:
        got = (False, str(e))
    except (TypeError, AttributeError, NameError, KeyError, SyntaxError, ValueError, MemoryError) as e:
        got = (False, "broken: " + type(e).__name__)
    FUEL[0] = saved - (limit - max(0, FUEL[0]))
    if FUEL[0] <= 0:
        raise Dry("fuel")
    return got


QUOTE, IF, AND, OR, LET, FN = map(S, ("quote", "if", "and", "or", "let", "fn"))


def mean(e, scope):
    """Closures: code to a function of (locals, globals). Locals are one Python list per call, linked."""
    if type(e) is Sym:
        depth = 0
        for frame in scope:
            if e in frame:
                i = frame.index(e)
                if depth == 0:
                    return lambda L, G: L[0][i]
                if depth == 1:
                    return lambda L, G: L[1][0][i]

                def far(L, G, depth=depth, i=i):
                    for _ in range(depth):
                        L = L[1]
                    return L[0][i]
                return far
            depth += 1

        def free(L, G, e=e):
            try:
                return G[e.n]
            except KeyError:
                raise Oops("unknown " + e.n) from None
        return free
    if type(e) is not tuple or e == ():
        return lambda L, G: e
    h, n = e[0], len(e)
    if h is QUOTE and n == 2:
        return lambda L, G, v=e[1]: v
    if h is IF and n == 4:
        c, a, b = (mean(x, scope) for x in e[1:])
        return lambda L, G: a(L, G) if N(c(L, G)) else b(L, G)
    if h is AND or h is OR:
        parts, stop = [mean(x, scope) for x in e[1:]], h is OR

        def both(L, G):
            for p in parts:
                if N(p(L, G)) is stop:
                    return stop
            return not stop
        return both
    if h is LET and n == 3 and type(e[1]) is tuple and len(e[1]) % 2 == 0:
        if not e[1]:
            return mean(e[2], scope)
        who, v = e[1][0], mean(e[1][1], scope)
        body = mean((LET, e[1][2:], e[2]), [(who,)] + scope)
        return lambda L, G: body(((v(L, G),), L), G)
    if h is FN and n == 3:
        many = type(e[1]) is Sym
        body = mean(e[2], [(e[1],) if many else e[1]] + scope)
        want = -1 if many else len(e[1])

        def make(L, G):
            def f(*args):
                T()
                if want < 0:
                    args = (args,)
                elif len(args) != want:
                    raise Oops("wrong number of things handed over")
                return body((args, L), G)
            return f
        return make
    if h in (QUOTE, IF, LET, FN):
        raise Oops("bad " + h.n)
    f, args = mean(h, scope), [mean(x, scope) for x in e[1:]]
    return lambda L, G: f(L, G)(*[a(L, G) for a in args])


class Closures:
    """Engine one: this file walks the code."""
    def __init__(self):
        self.kept = {}

    def part(self, code):
        hit = self.kept.get(id(code))
        if hit is None:
            if len(self.kept) > 6000:
                self.kept.clear()
            hit = self.kept[id(code)] = (code, mean(code, []))
        return hit[1]

    def space(self, world):
        G = dict(PRIMS)
        for who, block in world:
            G[who.n] = self.part(get(block, S("code")))(None, G)
        return G

    def value(self, G, expr):
        return mean(expr, [])(None, G)

    def wrap(self, G, who, wrapper):
        G[who] = wrapper(G[who])


class Spoken:
    """Engine two: the block `speak` says the code in Python and Python runs that."""
    def __init__(self, speak, mangle):
        self.kept, self.speak, self.mangle = {}, speak, mangle
        self.base = {"T": T, "N": N, "S": S, **{"p_" + mangle(k): f for k, f in PRIMS.items()}}

    def text(self, code, names):
        saved, FUEL[0] = FUEL[0], 1 << 60          # speaking is the machine's cost, not the block's
        try:
            return self.speak(code, names)
        finally:
            FUEL[0] = saved

    def part(self, code, names):
        k = (id(code), id(names))
        hit = self.kept.get(k)
        if hit is None:
            if len(self.kept) > 6000:
                self.kept.clear()
            hit = self.kept[k] = (code, names, compile(self.text(code, names), "block", "eval"))
        return hit[2]

    def space(self, world):
        G = dict(self.base)
        names = self.names(world)
        for who, block in world:
            G["b_" + self.mangle(who.n)] = eval(self.part(get(block, S("code")), names), G)
        G["__names"] = names
        return G

    seen_names = {}

    def names(self, world):
        t = tuple(w for w, _ in world)
        return self.seen_names.setdefault(t, t)

    def value(self, G, expr):
        return eval(self.text(expr, G["__names"]), G)

    def wrap(self, G, who, wrapper):
        k = "b_" + self.mangle(who)
        G[k] = wrapper(G[k])


ENGINE = [Closures()]
SPACES = {}


def space(world):
    hit = SPACES.get(id(world))
    if hit is None or hit[0] is not world or hit[2] is not ENGINE[0]:
        if len(SPACES) > 64:
            SPACES.clear()
        hit = SPACES[id(world)] = (world, ENGINE[0].space(lst(world)), ENGINE[0])
    return hit[1]


def run(world, expr, fuel):
    return guarded(lambda: ENGINE[0].value(space(world), expr), fuel)


def watch(world, who, expr, fuel):
    """Run expr and return the lists of arguments the block `who` was handed (functions in them left out)."""
    calls = []

    def plain(v):
        return all(map(plain, v)) if type(v) is tuple else not callable(v)

    def wrapper(f):
        def g(*args):
            if len(calls) < 200 and plain(args):
                calls.append(args)
            return f(*args)
        return g

    def job():
        G = ENGINE[0].space(world)
        ENGINE[0].wrap(G, name(who), wrapper)
        return ENGINE[0].value(G, expr)
    guarded(job, fuel)
    return tuple(calls)


# ---- blocks as files -----------------------------------------------------------------------------------------------
MANY = ("said", "seen")


def block_in(form):
    if form[0] is not S("block"):
        raise Oops("not a block: " + show(form)[:80])
    return (form[1], tuple((e[0], e[1:] if e[0].n in MANY else e[1]) for e in form[2:]))


def world_in(text):
    return tuple(block_in(f) for f in forms_in(text))


def engine_from(world):
    """The spoken engine: `speak` started up by closures, so no generated file has to be trusted."""
    first = Closures()
    G = first.space(world)
    table = {}

    def mangle(s):
        if s not in table:
            table[s] = G["mangle"](s)
        return table[s]
    slow = Spoken(lambda code, names: G["speak"](G["py"](), names, code), mangle)
    text = {who.n: slow.text(get(b, S("code")), slow.names(world)) for who, b in world}
    H = dict(slow.base)
    for who, t in text.items():
        H["b_" + mangle(who)] = eval(t, H)
    speak, py = H["b_speak"], H["b_py"]()
    return Spoken(lambda code, names: speak(py, names, code), mangle)
