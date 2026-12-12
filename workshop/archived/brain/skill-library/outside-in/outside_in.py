"""outside_in - stand outside a python module with only its public interface (top-level names without a leading
underscore) and list what a caller can never observe or control from there: no return value, side effects (print,
files, network, globals, mutated arguments), inputs hardwired inside (paths, clocks, unseeded randomness, env vars),
swallowed exceptions, and private functions no public one reaches (backs the outside-in skill).

    python outside_in.py <module.py> [--json]
    python outside_in.py --selftest
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"code"}
EFFECT = {"print": "writes to stdout", "open": "touches the file system", "write": "writes a file or stream",
          "system": "runs a shell command", "run": "runs a subprocess", "urlopen": "goes to the network",
          "get": None, "post": "goes to the network", "remove": "deletes something", "unlink": "deletes a file",
          "mkdir": "creates a directory", "write_text": "writes a file", "append": None}
HIDDEN = {"now": "reads the clock", "time": "reads the clock", "today": "reads the clock",
          "random": "draws unseeded randomness", "randint": "draws unseeded randomness", "choice": "draws randomness",
          "getenv": "reads an environment variable", "input": "reads the keyboard", "read_text": "reads a file",
          "read": "reads a file or stream"}


def _name(call: ast.Call):
    f = call.func
    return f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)


def inspect(src: str) -> dict:
    tree = ast.parse(src)
    top = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for c in (n for n in tree.body if isinstance(n, ast.ClassDef)):
        top.update({f"{c.name}.{m.name}": m for m in c.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))})
    info = {}
    for name, node in top.items():
        effects, hidden, calls = set(), set(), set()
        args = {a.arg for a in node.args.args}
        returns = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(node))
        for n in ast.walk(node):
            if isinstance(n, ast.Call):
                nm = _name(n)
                calls.add(nm)
                if EFFECT.get(nm):
                    effects.add(EFFECT[nm])
                if nm in ("append", "extend", "update", "pop") and isinstance(n.func, ast.Attribute) and \
                        isinstance(n.func.value, ast.Name) and n.func.value.id in args:
                    effects.add(f"mutates its argument '{n.func.value.id}'")
                if HIDDEN.get(nm):
                    hidden.add(HIDDEN[nm])
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                effects.add("rebinds module state " + ",".join(n.names))
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and " " not in n.value and (
                    "/" in n.value or "\\" in n.value or n.value.rsplit(".", 1)[-1] in ("csv", "json", "txt", "db", "py")):
                hidden.add(f"hardwired path {n.value!r}")
            elif isinstance(n, ast.ExceptHandler) and all(isinstance(b, ast.Pass) for b in n.body):
                hidden.add("swallows an exception (except: pass)")
            elif isinstance(n, ast.Attribute) and n.attr == "environ":
                hidden.add("reads an environment variable")
        info[name] = {"public": not name.split(".")[-1].startswith("_"), "returns": returns,
                      "effects": sorted(effects), "hidden": sorted(hidden),
                      "calls": sorted(c for c in calls if c and (c in top or any(k.endswith("." + c) for k in top)))}
    return info


def apply(subject, kind=None, **opts) -> dict:
    kind, src = load_subject(subject, kind or ("code" if isinstance(subject, str) and "def " in subject else None))
    if kind not in KINDS:
        raise ValueError(f"outside-in reads python code, not {kind}")
    try:
        info = inspect(src)
    except SyntaxError as e:
        raise ValueError(f"not parseable python: {e}") from e
    if not info:
        raise ValueError("no functions in the module")
    pub = [n for n, d in info.items() if d["public"]]
    reach, frontier = set(pub), list(pub)
    while frontier:
        n = frontier.pop()
        for c in info[n]["calls"]:
            tgt = next((k for k in info if k == c or k.endswith("." + c)), None)
            if tgt and tgt not in reach:
                reach.add(tgt)
                frontier.append(tgt)
    f = []
    for n in pub:
        d = info[n]
        blind = d["effects"] + d["hidden"] + ([] if d["returns"] else ["returns nothing - only side effects show"])
        verdict = "fully testable from outside" if not blind else f"{len(blind)} thing(s) a caller cannot see or steer"
        f.append({"what": f"{n}(): {verdict}" + (": " + "; ".join(blind) if blind else ""), "function": n,
                  "blind": blind})
    for n in sorted(set(info) - reach):
        f.append({"what": f"{n}(): private and unreachable from any public function - no outside test can touch it",
                  "function": n, "blind": ["unreachable"]})
    n_blind = sum(1 for x in f if x["blind"])
    summary = (f"{len(pub)} public function(s); {n_blind} carry behaviour invisible from the interface; "
               f"{len(set(info) - reach)} unreachable private(s)")
    return view("outside-in", kind, f, summary, public=pub, opaque=n_blind, unreachable=sorted(set(info) - reach))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["code"], kind="code")
    by = {x["function"]: x for x in v["findings"]}
    ok["probe code: score() is fully testable from outside"] = by["score"]["blind"] == []
    ok["probe code: main() prints, returns nothing and hardwires 'x.csv'"] = (
        "writes to stdout" in by["main"]["blind"] and any("x.csv" in b for b in by["main"]["blind"])
        and any("returns nothing" in b for b in by["main"]["blind"]))
    ok["probe code: load() touches the file system"] = "touches the file system" in by["load"]["blind"]
    planted = ("import random\n\ndef api(x):\n    try:\n        return _calc(x) + random.random()\n"
               "    except ValueError:\n        pass\n\ndef _calc(x):\n    return x * 2\n\ndef _orphan():\n    return 1\n")
    p = apply(planted, kind="code")
    ok["planted unseeded randomness and except-pass are hidden behaviour"] = {
        "draws unseeded randomness", "swallows an exception (except: pass)"} <= set(p["findings"][0]["blind"])
    ok["planted _orphan is unreachable, _calc is reached through api"] = p["stats"]["unreachable"] == ["_orphan"]
    mut = apply("def add(xs, v):\n    xs.append(v)\n    return len(xs)\n", kind="code")
    ok["planted argument mutation is flagged"] = any("mutates its argument 'xs'" in b for b in mut["findings"][0]["blind"])
    refused = []
    for bad, kw in ((PROBES["series"], {}), ("def broken(:\n", {"kind": "code"})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (a series, unparseable code) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("outside-in", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
