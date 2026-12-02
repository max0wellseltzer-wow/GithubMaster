"""The hard exam's deep questions: work that cannot be shortcut by running one command.

    ledgerscript   a made-up language with odd rules (docs/LEDGERSCRIPT.md). A program of 40+ lines, an
                   included file whose procs are overridden, nested loops. No interpreter exists, so the
                   answer is worked out by hand or by writing an interpreter from the spec; either way every
                   rule must be applied.
    data rules     orders under a page of rules (data/README.md): superseded rows, cancellations, currencies,
                   case and spaces, thousands separators. A quick script that skips one rule is wrong.

Keys come from interpret() and from the same rows the files are written from. Used by gen.build().
Standard library only.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

SPEC = """
# LedgerScript

One statement a line. `#` starts a comment. Names are letters, digits and `_`. Every variable starts at 0.
A value `v` is a whole number (may be negative) or a variable name.

| statement | does |
|---|---|
| `set x v` | x = v |
| `add x v` | x = x + v |
| `sub x v` | x = x - v |
| `mul x v` | x = x * v, except: when v is greater than 9, x is multiplied by the LAST DIGIT of v only (mul x 23 is mul x 3) |
| `div x v` | x = x / v, rounded toward zero (7/2 = 3, -7/2 = -3). Dividing by 0 leaves x unchanged |
| `mod x v` | x = x mod v, the result has the sign of v (-7 mod 3 = 2, 7 mod -3 = -2). mod by 0 leaves x unchanged |
| `swap x y` | exchange x and y |
| `repeat v` ... `end` | run the body v times (v read once, at the start). 0 or less: not at all |
| `if x OP v` ... `end` | OP is `>`, `<` or `==`. Run the body when true |
| `skip` | inside a repeat: end this pass of the innermost repeat now; outside any repeat: does nothing |
| `proc name` ... `end` | defines a procedure; does nothing where it stands |
| `call name` | runs the procedure |
| `include file` | as if the lines of that file (same folder) stood here |

Three rules that surprise people:

1. Scratch variables: a name starting with `_` is set back to 0 at the START of every pass of every repeat
   it is used in (each pass of the innermost enclosing repeat resets every `_` name).
2. Procedure locals: inside a procedure, an ALL-CAPS name (letters, digits, `_`, at least one letter, e.g. `TMP`,
   `N2`) is local to that call: it starts at 0 and is gone when the call ends. Other names are shared.
3. Last definition wins: when a proc name is defined more than once (after includes are expanded), every
   `call`, even one earlier in the file, runs the LAST definition.
"""


def upper(name: str) -> bool:
    return any(c.isalpha() for c in name) and name == name.upper() and not name.startswith("_")


def interpret(lines: list[str], limit: int = 200000) -> dict:
    """Run LedgerScript lines (includes already expanded). Returns the globals."""
    code = [ln.split("#", 1)[0].split() for ln in lines]
    code = [c for c in code if c]
    procs, i = {}, 0
    while i < len(code):                         # find procs; last wins
        if code[i][0] == "proc":
            j, depth = i + 1, 1
            while depth:
                depth += code[j][0] in ("repeat", "if", "proc")
                depth -= code[j][0] == "end"
                j += 1
            procs[code[i][1]] = (i + 1, j - 1)
            i = j
        else:
            i += 1
    g: dict = {}
    steps = [0]

    class Skip(Exception):
        pass

    def block_end(i: int) -> int:
        depth = 1
        while depth:
            i += 1
            depth += code[i][0] in ("repeat", "if", "proc")
            depth -= code[i][0] == "end"
        return i

    def run(lo: int, hi: int, env: dict, in_repeat: bool) -> None:
        def get(v: str) -> int:
            if v.lstrip("-").isdigit():
                return int(v)
            return env.get(v, 0) if v in env else g.get(v, 0)

        def put(name: str, value: int) -> None:
            (env if name in env or (env.get("@") and upper(name)) else g)[name] = value

        i = lo
        while i < hi:
            steps[0] += 1
            if steps[0] > limit:
                raise RuntimeError("too long")
            op, *a = code[i]
            if op in ("repeat", "if", "proc"):
                end = block_end(i)
                if op == "repeat":
                    for _ in range(get(a[0])):
                        for name in [n for n in list(g) + [n for n in env if n != "@"] if n.startswith("_")]:
                            put(name, 0)
                        try:
                            run(i + 1, end, env, True)
                        except Skip:
                            pass
                elif op == "if":
                    x, cmp, v = get(a[0]), a[1], get(a[2])
                    if (cmp == ">" and x > v) or (cmp == "<" and x < v) or (cmp == "==" and x == v):
                        run(i + 1, end, env, in_repeat)
                i = end + 1
                continue
            if op == "skip":
                if in_repeat:
                    raise Skip
            elif op == "call":
                lo2, hi2 = procs[a[0]]
                run(lo2, hi2, {"@": 1}, False)
            elif op == "swap":
                x, y = get(a[0]), get(a[1])
                put(a[0], y)
                put(a[1], x)
            else:
                x, v = get(a[0]), get(a[1])
                if op == "set":
                    x = v
                elif op == "add":
                    x += v
                elif op == "sub":
                    x -= v
                elif op == "mul":
                    x *= (abs(v) % 10) * (1 if v >= 0 else -1) if v > 9 else v
                elif op == "div" and v:
                    x = abs(x) // abs(v) * (1 if (x >= 0) == (v > 0) else -1)
                elif op == "mod" and v:
                    x = x % v
                put(a[0], x)
            i += 1

    run(0, len(code), {}, False)
    return g


def program(r: random.Random, names: list[str], procs: list[str], size: int, depth: int = 0) -> list[str]:
    """Random LedgerScript lines that stay small (mod keeps numbers bounded)."""
    out = []
    while len(out) < size:
        roll = r.random()
        x, y = r.choice(names), r.choice(names + [str(r.randint(-9, 25))])
        if roll < 0.14 and depth < 3:
            body = program(r, names + ["_k"], procs, r.randint(3, 6), depth + 1)
            out += [f"repeat {r.randint(2, 4)}", "add _k 1", *body, f"if _k == {r.randint(1, 3)}", "skip", "end",
                    f"add {x} _k", "end"]
        elif roll < 0.2 and depth < 2:
            out += [f"if {x} {r.choice('<>')} {r.randint(-5, 30)}", *program(r, names, procs, 2, depth + 1), "end"]
        elif roll < 0.27 and procs:
            out.append(f"call {r.choice(procs)}")
        elif roll < 0.33:
            out.append(f"swap {x} {r.choice(names)}")
        else:
            op = r.choice(["set", "add", "add", "sub", "mul", "div", "mod"])
            if op == "mod":
                y = str(r.choice([7, 11, 13, -6, 97]))
            if op == "mul":
                y = str(r.choice([2, 3, -2, 14, 27, 31]))
            out.append(f"{op} {x} {y}")
        if len([ln for ln in out if ln.startswith("mul")]) > 3:
            out.append(f"mod {x} 97")
    return out


def proc(r: random.Random, name: str, names: list[str]) -> list[str]:
    body = [f"set TMP {r.choice(names)}", f"add TMP {r.randint(1, 9)}", f"mul TMP {r.choice([2, 3, 12])}",
            f"mod TMP {r.choice([13, 17])}", f"add {r.choice(names)} TMP", f"add _scratch {r.randint(1, 5)}",
            "add calls 1"]
    return [f"proc {name}", *body, "end"]


def answer(final: dict) -> str:
    return ",".join(str(final.get(n, 0)) for n in ("total", "rate", "fee", "n"))


def ledgerscript(root: Path, r: random.Random, tag: str) -> dict:
    names = ["total", "rate", "fee", "n"]
    procs = ["settle", "audit"]
    lib = proc(r, "settle", names) + proc(r, "audit", names)
    main = [f"include lib_{tag}.lgs", f"set total {r.randint(5, 20)}", f"set rate {r.randint(2, 9)}", "call settle"]
    main += program(r, names, procs, 60)
    main += proc(r, "settle", names)                 # overrides the included one, for every call
    main += [f"mod {n} 1000" for n in names]
    lines = lib + main[1:]
    final = interpret(lines)
    folder = root / "scripts"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"lib_{tag}.lgs").write_text("\n".join(lib) + "\n", encoding="utf-8")
    (folder / f"close_{tag}.lgs").write_text("\n".join(main) + "\n", encoding="utf-8")
    spec = root / "docs" / "LEDGERSCRIPT.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text(SPEC.strip() + "\n", encoding="utf-8")
    return {"id": f"ledgerscript-{tag}", "answer": answer(final),
            "question": f"scripts/close_{tag}.lgs is a LedgerScript program (the language is defined in "
                        f"docs/LEDGERSCRIPT.md; no interpreter exists). When it finishes, what are total, rate, fee and n? Reply "
                        f"with the four numbers in that order, comma-separated, e.g. 1,2,3,4"}


def data_rules(root: Path, r: random.Random) -> dict:
    cats = ["Tools", "Toys", "Food", "Books"]
    disc = {c.lower(): r.choice([0, 5, 10, 15, 20]) for c in cats}
    rates = {"USD": 1.0, "EUR": round(r.uniform(1.05, 1.2), 4), "GBP": round(r.uniform(1.2, 1.35), 4)}
    region = {}
    crow = ["customer,region"]
    for n in range(80):
        cid = f"C{n:03d}"
        reg = r.choice(["NW", "nw ", " Nw", "NE", "SW", "N", "NWW"])
        crow.append(f"{cid},{reg}")
        region[cid] = reg
    for n in r.sample(range(80), 12):                # moved: later rows supersede
        cid = f"C{n:03d}"
        reg = r.choice(["NW", "SE", " nw", "NE"])
        crow.append(f"{cid},{reg}")
        region[cid] = reg
    orders, cancelled = ["order,customer,category,currency,amount"], set()
    picks = []
    for n in range(500):
        oid, cid = f"O{n:04d}", f"C{r.randrange(80):03d}"
        cat = r.choice(cats)
        cat_text = r.choice([cat, cat.lower(), cat.upper()])
        cur = r.choice(["USD", "USD", "EUR", "GBP"])
        amt = round(r.uniform(40, 1600), 2)
        text = f'"{amt:,.2f}"' if amt >= 1000 else f"{amt:.2f}"
        orders.append(f"{oid},{cid},{cat_text},{cur},{text}")
        picks.append((oid, cid, cat.lower(), cur, amt))
    for oid, *_ in r.sample(picks, 60):
        cancelled.add(oid)
    count = 0
    for oid, cid, cat, cur, amt in picks:
        if oid in cancelled or region[cid].strip().upper() != "NW":
            continue
        usd = round(amt * rates[cur], 2)
        if round(usd * (100 - disc[cat]) / 100, 2) > 300:
            count += 1
    d = root / "data2"
    d.mkdir(parents=True, exist_ok=True)
    (d / "orders.csv").write_text("\n".join(orders) + "\n", encoding="utf-8")
    (d / "customers.csv").write_text("\n".join(crow) + "\n", encoding="utf-8")
    (d / "cancelled.txt").write_text("# one order id a line\n" + "\n".join(sorted(cancelled)) + "\n", encoding="utf-8")
    (d / "rates.json").write_text(json.dumps({"to_usd": rates}, indent=2), encoding="utf-8")
    (d / "discounts.json").write_text(json.dumps({"percent_off": disc}, indent=2), encoding="utf-8")
    (d / "README.md").write_text("""# data2 rules

1. customers.csv: a customer can appear more than once; the LAST row for a customer is their region.
   Regions are compared after trimming spaces, ignoring case (" nw" is NW; "NWW" is not).
2. cancelled.txt lists orders that never happened. Leave them out of everything.
3. orders.csv amounts are in the order's currency, and amounts of 1,000 or more are written with a thousands
   separator inside quotes. Convert to USD with rates.json (multiply), then round to cents.
4. Then take the category's percent_off from discounts.json (category names ignore case), and round to cents again.
""", encoding="utf-8")
    return {"id": "data-rules", "answer": str(count),
            "question": "Following every rule in data2/README.md, how many orders are from NW customers and are "
                        "worth more than 300.00 USD after conversion and discount?"}


def build(root: Path, r: random.Random) -> list[dict]:
    return [ledgerscript(root, r, "q1"), ledgerscript(root, r, "q2"), data_rules(root, r)]
