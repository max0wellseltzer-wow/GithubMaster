"""creole-from-two-tongues: one shared grammar for an infix rule notation and an s-expression notation.

Tongue A (screener style):  close > sma(close, 50) and rsi(14) < 30 or not (volume < 1e6)
Tongue B (s-expression):    (or (and (> close (sma close 50)) (< (rsi 14) 30)) (not (< volume 1e6)))
Both parse to one AST:  ("num", x) | ("var", name) | ("call", name, [args]) | (op, [args])
ops: or and not  > >= < <= == !=  + - * /  (unary minus as ("neg", [x]))

python creole.py to-sexpr "close > sma(close, 50) and rsi(14) < 30"
python creole.py to-infix "(and (> close (sma close 50)) (< (rsi 14) 30))"
python creole.py equiv "RULE_A" "RULE_B" [--trials 500] [--seed 1]   (each side in either tongue)
python creole.py --selftest

equiv evaluates both rules on random environments (variables ~ U(-100, 200), each function name a fixed
pseudo-random function of its arguments) and reports EQUIVALENT (no difference in N trials - not a proof)
or DIFFERENT with the first counterexample environment.
"""
import argparse, hashlib, json, random, re, sys

TOK = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|(>=|<=|==|!=|[()<>+\-*/,])|([A-Za-z_][A-Za-z0-9_.]*))")
CMP = {">", ">=", "<", "<=", "==", "!="}
PREC = [("or",), ("and",)]


def tokens(s):
    out, i = [], 0
    s = s.strip()
    while i < len(s):
        m = TOK.match(s, i)
        if not m or m.end() == i:
            raise SyntaxError(f"bad character at {i}: {s[i:i + 10]!r}")
        num, op, name = m.groups()
        out.append(("num", float(num)) if num else ("op", op) if op else ("name", name))
        i = m.end()
    return out


class Infix:
    def __init__(self, s):
        self.t, self.i = tokens(s), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def eat(self, v=None):
        tok = self.peek()
        if v is not None and tok[1] != v:
            raise SyntaxError(f"expected {v!r}, got {tok[1]!r}")
        self.i += 1
        return tok

    def parse(self):
        e = self.orx()
        if self.i != len(self.t):
            raise SyntaxError(f"trailing tokens from {self.peek()[1]!r}")
        return e

    def orx(self):
        e = self.andx()
        while self.peek() == ("name", "or"):
            self.eat()
            e = ("or", [e, self.andx()])
        return e

    def andx(self):
        e = self.notx()
        while self.peek() == ("name", "and"):
            self.eat()
            e = ("and", [e, self.notx()])
        return e

    def notx(self):
        if self.peek() == ("name", "not"):
            self.eat()
            return ("not", [self.notx()])
        return self.cmp()

    def cmp(self):
        e = self.add()
        if self.peek()[0] == "op" and self.peek()[1] in CMP:
            op = self.eat()[1]
            e = (op, [e, self.add()])
        return e

    def add(self):
        e = self.mul()
        while self.peek()[0] == "op" and self.peek()[1] in "+-":
            op = self.eat()[1]
            e = (op, [e, self.mul()])
        return e

    def mul(self):
        e = self.unary()
        while self.peek()[0] == "op" and self.peek()[1] in "*/":
            op = self.eat()[1]
            e = (op, [e, self.unary()])
        return e

    def unary(self):
        if self.peek() == ("op", "-"):
            self.eat()
            return ("neg", [self.unary()])
        return self.atom()

    def atom(self):
        k, v = self.eat()
        if k == "num":
            return ("num", v)
        if k == "op" and v == "(":
            e = self.orx()
            self.eat(")")
            return e
        if k == "name":
            if self.peek() == ("op", "("):
                self.eat()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.orx())
                    while self.peek() == ("op", ","):
                        self.eat()
                        args.append(self.orx())
                self.eat(")")
                return ("call", v, args)
            return ("var", v)
        raise SyntaxError(f"unexpected {v!r}")


OPS = CMP | {"and", "or", "not", "+", "-", "*", "/", "neg"}


def parse_sexpr(s):
    toks = re.findall(r"\(|\)|[^\s()]+", s)
    pos = 0

    def read():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "(":
            head = toks[pos]
            pos += 1
            args = []
            while toks[pos] != ")":
                args.append(read())
            pos += 1
            if head == "-" and len(args) == 1:
                return ("neg", args)
            return (head, args) if head in OPS else ("call", head, args)
        if t == ")":
            raise SyntaxError("unexpected ')'")
        try:
            return ("num", float(t))
        except ValueError:
            return ("var", t)

    e = read()
    if pos != len(toks):
        raise SyntaxError("trailing tokens")
    return e


def parse(s):
    return parse_sexpr(s) if s.strip().startswith("(") else Infix(s).parse()


def num(x):
    return str(int(x)) if x == int(x) and abs(x) < 1e15 else repr(x)


def to_sexpr(e):
    k = e[0]
    if k == "num":
        return num(e[1])
    if k == "var":
        return e[1]
    if k == "call":
        return "(" + " ".join([e[1]] + [to_sexpr(a) for a in e[2]]) + ")"
    head = "-" if k == "neg" else k
    return "(" + " ".join([head] + [to_sexpr(a) for a in e[1]]) + ")"


LEVEL = {"or": 1, "and": 2, "not": 3, **{c: 4 for c in CMP}, "+": 5, "-": 5, "*": 6, "/": 6, "neg": 7}


def to_infix(e, parent=0):
    k = e[0]
    if k == "num":
        return num(e[1])
    if k == "var":
        return e[1]
    if k == "call":
        return f"{e[1]}(" + ", ".join(to_infix(a) for a in e[2]) + ")"
    lv = LEVEL[k]
    if k == "not":
        s = "not " + to_infix(e[1][0], lv)
    elif k == "neg":
        s = "-" + to_infix(e[1][0], lv)
    else:
        a, b = e[1][0], e[1][1]
        s = f"{to_infix(a, lv)} {k} {to_infix(b, lv + 1)}"
        for extra in e[1][2:]:
            s = f"{s} {k} {to_infix(extra, lv + 1)}"
    return f"({s})" if lv < parent or (k in CMP and parent == lv) else s


def fn(name, args):
    h = hashlib.sha256((name + "|" + "|".join(f"{a:.9g}" for a in args)).encode()).digest()
    return int.from_bytes(h[:6], "big") / 2 ** 48 * 300 - 100


def ev(e, env):
    k = e[0]
    if k == "num":
        return e[1]
    if k == "var":
        return env.setdefault(e[1], env["_rng"].uniform(-100, 200))
    if k == "call":
        return fn(e[1], [float(ev(a, env)) for a in e[2]])
    a = [ev(x, env) for x in e[1]] if k not in ("and", "or") else None
    if k == "and":
        return all(ev(x, env) for x in e[1])
    if k == "or":
        return any(ev(x, env) for x in e[1])
    if k == "not":
        return not a[0]
    if k == "neg":
        return -a[0]
    x, y = a[0], a[1]
    return {">": x > y, ">=": x >= y, "<": x < y, "<=": x <= y, "==": x == y, "!=": x != y,
            "+": x + y, "-": x - y, "*": x * y, "/": x / y if y else float("inf")}[k]


def equiv(a, b, trials=500, seed=1):
    ea, eb = parse(a), parse(b)
    rng = random.Random(seed)
    for t in range(trials):
        env = {"_rng": random.Random(rng.random())}
        ra = ev(ea, env)
        rb = ev(eb, env)
        if bool(ra) != bool(rb) if isinstance(ra, bool) or isinstance(rb, bool) else ra != rb:
            env.pop("_rng")
            return "DIFFERENT", {k: round(v, 4) for k, v in env.items()}, t + 1
    return "EQUIVALENT", None, trials


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    A = "close > sma(close, 50) and rsi(14) < 30 or not (volume < 1e6)"
    B = "(or (and (> close (sma close 50)) (< (rsi 14) 30)) (not (< volume 1000000)))"
    ck("infix -> s-expression", to_sexpr(parse(A)) == B)
    ck("s-expression -> same AST as infix", parse(B) == parse(A))
    ck("round trip infix -> AST -> infix -> AST", parse(to_infix(parse(A))) == parse(A))
    ck("round trip of B through infix", parse(to_infix(parse(B))) == parse(B))
    ck("precedence: and binds tighter than or", parse("a or b and c") == ("or", [("var", "a"), ("and", [("var", "b"), ("var", "c")])]))
    ck("arithmetic precedence and unary minus", to_sexpr(parse("-x + 2 * y > 3")) == "(> (+ (- x) (* 2 y)) 3)")
    v, _, _ = equiv("close > open", "(< open close)")
    ck("x > y equivalent to (< y x)", v == "EQUIVALENT")
    v, cex, _ = equiv("close > open", "(>= close open)")
    ck("strict vs non-strict on continuous draws: EQUIVALENT (only ties differ - the honest limit)", v == "EQUIVALENT")
    v, cex, _ = equiv("a > b and c > d", "(or (> a b) (> c d))")
    ck("and vs or is DIFFERENT with a counterexample", v == "DIFFERENT" and set(cex) >= {"a", "b"})
    ck("De Morgan: not (a or b) == not a and not b", equiv("not (a > 0 or b > 0)", "(and (not (> a 0)) (not (> b 0)))")[0] == "EQUIVALENT")
    try:
        parse("close > ")
        ck("incomplete rule raises", False)
    except (SyntaxError, IndexError):
        ck("incomplete rule raises", True)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["to-sexpr", "to-infix", "equiv", "ast"])
    ap.add_argument("rules", nargs="*")
    ap.add_argument("--trials", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.cmd or not a.rules:
        ap.error("give a command and a rule")
    try:
        if a.cmd == "to-sexpr":
            print(to_sexpr(parse(a.rules[0])))
        elif a.cmd == "to-infix":
            print(to_infix(parse(a.rules[0])))
        elif a.cmd == "ast":
            print(json.dumps(parse(a.rules[0])))
        else:
            if len(a.rules) != 2:
                ap.error("equiv needs two rules")
            v, cex, n = equiv(a.rules[0], a.rules[1], a.trials, a.seed)
            print(f"{v} after {n} trial(s)" + (f"; counterexample {cex}" if cex else " (random testing - not a proof)"))
            return 0 if v == "EQUIVALENT" else 1
    except (SyntaxError, IndexError) as e:
        print(f"PARSE ERROR: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
