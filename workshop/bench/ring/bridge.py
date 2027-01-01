"""bridge: Python as blocks, and back. A Python function becomes the nested lists the ring's organs work on, and what an
organ hands back becomes Python again. Whatever has no block form rides along as one opaque leaf, so every function crosses.

Statements are blocks too: `(then A B)` does A, then B; so an organ that lifts B out of it has left A out. What comes back
and is no Python (a name where a statement goes) is refused with Oops: a wrong version that cannot be written is none.
Only Python's own `ast`; nothing is run here."""
from __future__ import annotations

import ast

from floor import Oops, S, Sym

OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "div", ast.Mod: "mod", ast.Div: "over", ast.BitOr: "join2", ast.BitAnd: "both2", ast.Pow: "pow"}
CMP = {ast.Lt: "<", ast.Gt: ">", ast.LtE: "<=", ast.GtE: ">=", ast.Eq: "eq", ast.NotEq: "ne", ast.In: "in", ast.NotIn: "notin", ast.Is: "is", ast.IsNot: "isnt"}
OPS_BACK, CMP_BACK = {v: k for k, v in OPS.items()}, {v: k for k, v in CMP.items()}


MODULES = ("re", "json", "math", "string", "html", "shlex")      # `re.search(a, b)` is one tool with two things handed to it


class Bridge:
    """One function's crossing. `leaves` holds what has no block form, under a number only this bridge knows."""
    def __init__(self):
        self.leaves = []

    def leaf(self, node):
        self.leaves.append(node)
        return (S("py"), len(self.leaves) - 1)

    # ---- Python to blocks
    def expr(self, e):
        t = type(e)
        if t is ast.Constant:
            v = e.value
            return v if type(v) in (bool, str) or (type(v) is int and abs(v) < 10**15) else S("None") if v is None else self.leaf(e)
        if t is ast.Name:
            return S("v:" + e.id)
        if t is ast.BinOp and type(e.op) in OPS:
            return (S(OPS[type(e.op)]), self.expr(e.left), self.expr(e.right))
        if t is ast.BoolOp:
            return (S("and" if type(e.op) is ast.And else "or"), *map(self.expr, e.values))
        if t is ast.UnaryOp and type(e.op) is ast.Not:
            return (S("not"), self.expr(e.operand))
        if t is ast.UnaryOp and type(e.op) is ast.USub and type(e.operand) is ast.Constant and type(e.operand.value) is int:
            return -e.operand.value
        if t is ast.Compare and len(e.ops) == 1:
            return (S(CMP[type(e.ops[0])]), self.expr(e.left), self.expr(e.comparators[0]))
        if t is ast.IfExp:
            return (S("if"), self.expr(e.test), self.expr(e.body), self.expr(e.orelse))
        if t is ast.Call and not e.keywords and not any(type(a) is ast.Starred for a in e.args):
            if type(e.func) is ast.Name:
                return (S("f:" + e.func.id), *map(self.expr, e.args))
            if type(e.func) is ast.Attribute:
                if type(e.func.value) is ast.Name and e.func.value.id in MODULES:
                    return (S("f:" + e.func.value.id + "." + e.func.attr), *map(self.expr, e.args))
                return (S("m:" + e.func.attr), self.expr(e.func.value), *map(self.expr, e.args))
        if t is ast.Subscript:
            if type(e.slice) is ast.Slice and e.slice.step is None:
                lo, hi = (S("None") if x is None else self.expr(x) for x in (e.slice.lower, e.slice.upper))
                return (S("cut"), self.expr(e.value), lo, hi)
            if type(e.slice) is not ast.Slice:
                return (S("nth"), self.expr(e.value), self.expr(e.slice))
        if t in (ast.List, ast.Tuple, ast.Set) and not any(type(a) is ast.Starred for a in e.elts):
            return (S({ast.List: "list", ast.Tuple: "tuple", ast.Set: "set"}[t]), *map(self.expr, e.elts))
        if t in (ast.ListComp, ast.GeneratorExp, ast.SetComp) and len(e.generators) == 1 and type(e.generators[0].target) is ast.Name:
            g, w = e.generators[0], {ast.ListComp: "L", ast.GeneratorExp: "G", ast.SetComp: "S"}[t]
            if not g.is_async:
                cond = True if not g.ifs else self.expr(g.ifs[0] if len(g.ifs) == 1 else ast.BoolOp(ast.And(), g.ifs))
                return (S(f"comp{w}:{g.target.id}"), self.expr(e.elt), self.expr(g.iter), cond)
        return self.leaf(e)

    def body(self, stmts):
        if not stmts:
            return S("pass")
        one = self.stmt(stmts[0])
        return one if len(stmts) == 1 else (S("then"), one, self.body(stmts[1:]))

    def stmt(self, s):
        t = type(s)
        if t is ast.Return:
            return (S("give"), S("None") if s.value is None else self.expr(s.value))
        if t is ast.Assign and len(s.targets) == 1 and type(s.targets[0]) is ast.Name:
            return (S("set:" + s.targets[0].id), self.expr(s.value))
        if t is ast.AugAssign and type(s.target) is ast.Name and type(s.op) in OPS:
            return (S(f"up:{s.target.id}:{OPS[type(s.op)]}"), self.expr(s.value))
        if t is ast.If:
            return (S("if"), self.expr(s.test), self.body(s.body), self.body(s.orelse))
        if t is ast.For and type(s.target) is ast.Name and not s.orelse:
            return (S("each:" + s.target.id), self.expr(s.iter), self.body(s.body))
        if t is ast.While and not s.orelse:
            return (S("while"), self.expr(s.test), self.body(s.body))
        if t is ast.Expr and not type(s.value) is ast.Constant:
            return (S("act"), self.expr(s.value))
        if t in (ast.Continue, ast.Break, ast.Pass):
            return S({ast.Continue: "continue", ast.Break: "break", ast.Pass: "pass"}[t])
        return (S("stmt"), self.leaf(s))

    def cross(self, fn):
        body = fn.body
        if body and type(body[0]) is ast.Expr and type(body[0].value) is ast.Constant and type(body[0].value.value) is str:
            body = body[1:] or [ast.Pass()]
        return self.body(body)

    # ---- blocks to Python. A wrong version that is no Python raises Oops and is dropped.
    def back(self, e):
        t = type(e)
        if t in (bool, int, str):
            return ast.Constant(e)
        if t is Sym:
            if e.n == "None":
                return ast.Constant(None)
            if e.n[:2] == "v:":
                return ast.Name(e.n[2:], ast.Load())
            raise Oops("no expression: " + e.n)
        if e == ():
            return ast.Constant(None)
        if type(e[0]) is not Sym:
            raise Oops("no form")
        h, a = e[0].n, e[1:]
        if h == "py":
            n = self.leaves[a[0]] if len(a) == 1 and type(a[0]) is int and 0 <= a[0] < len(self.leaves) else None
            if not isinstance(n, ast.expr):
                raise Oops("no expression")
            return n
        if h in ("give", "act", "then", "while", "stmt") or h[:4] in ("set:", "each") or h[:3] == "up:":
            raise Oops("a statement where a value goes")
        if h[:4] == "comp" and h[5] == ":":
            self.need(a, 3)
            g = ast.comprehension(ast.Name(h[6:], ast.Store()), self.back(a[1]), [] if a[2] is True else [self.back(a[2])], 0)
            return {"L": ast.ListComp, "G": ast.GeneratorExp, "S": ast.SetComp}[h[4]](self.back(a[0]), [g])
        xs = [self.back(x) for x in a]
        if h in OPS_BACK or h in CMP_BACK:
            self.need(a, 2)
            return ast.BinOp(xs[0], OPS_BACK[h](), xs[1]) if h in OPS_BACK else ast.Compare(xs[0], [CMP_BACK[h]()], [xs[1]])
        if h in ("and", "or"):
            return ast.BoolOp(ast.And() if h == "and" else ast.Or(), xs) if len(xs) > 1 else xs[0] if xs else ast.Constant(h == "and")
        if h == "not":
            self.need(a, 1)
            return ast.UnaryOp(ast.Not(), xs[0])
        if h == "if":
            self.need(a, 3)
            return ast.IfExp(*xs)
        if h[:2] == "f:":
            f = ast.parse(h[2:], mode="eval").body
            return ast.Call(f, xs, [])
        if h[:2] == "m:":
            if not xs:
                raise Oops("no owner")
            return ast.Call(ast.Attribute(xs[0], h[2:], ast.Load()), xs[1:], [])
        if h == "nth":
            self.need(a, 2)
            return ast.Subscript(xs[0], xs[1], ast.Load())
        if h == "cut":
            self.need(a, 3)
            lo, hi = (None if x is S("None") or x == () else y for x, y in zip(a[1:], xs[1:]))
            return ast.Subscript(xs[0], ast.Slice(lo, hi), ast.Load())
        if h in ("list", "tuple", "set"):
            return {"list": ast.List, "tuple": ast.Tuple}[h](xs, ast.Load()) if h != "set" else ast.Set(xs) if xs else ast.Call(ast.Name("set", ast.Load()), [], [])
        raise Oops("no form " + h)

    def need(self, a, n):
        if len(a) != n:
            raise Oops("wrong size")

    def lines(self, e):
        """Blocks back to a list of statements."""
        if type(e) is Sym and e.n in ("pass", "continue", "break"):
            return [{"pass": ast.Pass, "continue": ast.Continue, "break": ast.Break}[e.n]()]
        if e == ():
            return [ast.Pass()]
        if type(e) is not tuple or type(e[0]) is not Sym:
            raise Oops("no statement")
        h, a = e[0].n, e[1:]
        if h == "then":
            self.need(a, 2)
            return self.lines(a[0]) + self.lines(a[1])
        if h == "give":
            self.need(a, 1)
            return [ast.Return(None if a[0] is S("None") else self.back(a[0]))]
        if h == "act":
            self.need(a, 1)
            return [ast.Expr(self.back(a[0]))]
        if h[:4] == "set:":
            self.need(a, 1)
            return [ast.Assign([ast.Name(h[4:], ast.Store())], self.back(a[0]))]
        if h[:3] == "up:":
            self.need(a, 1)
            _, who, op = h.split(":", 2)
            return [ast.AugAssign(ast.Name(who, ast.Store()), OPS_BACK[op](), self.back(a[0]))]
        if h == "if":
            self.need(a, 3)
            other = self.lines(a[2])
            return [ast.If(self.back(a[0]), self.lines(a[1]), [] if type(other[0]) is ast.Pass and len(other) == 1 else other)]
        if h[:5] == "each:":
            self.need(a, 2)
            return [ast.For(ast.Name(h[5:], ast.Store()), self.back(a[0]), self.lines(a[1]), [])]
        if h == "while":
            self.need(a, 2)
            return [ast.While(self.back(a[0]), self.lines(a[1]), [])]
        if h == "stmt":
            self.need(a, 1)
            x = a[0]
            n = self.leaves[x[1]] if type(x) is tuple and len(x) == 2 and x[0] is S("py") and type(x[1]) is int and 0 <= x[1] < len(self.leaves) else None
            if not isinstance(n, ast.stmt):
                raise Oops("no statement")
            return [n]
        raise Oops("no statement " + h)

    def home(self, fn, code):
        """The function `fn` with `code` as its body."""
        new = ast.FunctionDef(fn.name, fn.args, self.lines(code), [], fn.returns, None)
        new.type_params = []                      # Python 3.12 asks for it
        return ast.fix_missing_locations(ast.copy_location(new, fn))
