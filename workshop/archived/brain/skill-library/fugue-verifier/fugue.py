"""fugue - two independent checks of one claim run side by side; their disagreement is the finding.

Voice A and voice B are commands (or saved outputs, '@file') that print numbers as `key = value` / `key: value`
lines (series as key[i] = value). The tool:
  1. checks independence: script files named on both command lines, identical script bytes, or a local module
     both scripts import (a .py beside each script with the same name and bytes) -> SHARED-CODE (the voices are
     in unison, not counterpoint: agreement proves less)
  2. runs both, compares every common key within tolerance (|a-b| <= tol + rtol*max(|a|,|b|))
  3. reports CONSONANT (all common keys agree), DISSONANT with the FIRST disagreeing key in voice A's order (for a
     series, the first index where they part), or NO-COMMON-KEYS; keys only one voice printed are listed.

    python fugue.py --a "python check_fast.py" --b "python check_slow.py" [--tol 1e-9] [--rtol 0]
    python fugue.py --a @saved_a.txt --b "python recount.py"
    python fugue.py --selftest
Exit 0 CONSONANT, 3 DISSONANT, 4 NO-COMMON-KEYS / a voice failed; SHARED-CODE is printed beside the verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shlex
import subprocess
import sys
from pathlib import Path

KV = re.compile(r"^\s*([A-Za-z_][\w.\-]*(?:\[\d+\])?)\s*[=:]\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?inf|nan)\s*$")
IMPORT = re.compile(r"^\s*(?:from\s+([A-Za-z_]\w*)|import\s+([A-Za-z_]\w*))", re.M)


def parse(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = KV.match(line)
        if m and m.group(1) not in out:
            out[m.group(1)] = float(m.group(2))
    return out


def _argv(cmd: str) -> list:
    a = shlex.split(cmd)
    if a and a[0] in ("python", "python.exe", "py"):
        a[0] = sys.executable
    return a


def _scripts(cmd: str, cwd: Path) -> list:
    if cmd.startswith("@"):
        return []
    out = []
    for tok in shlex.split(cmd)[1:]:
        p = (cwd / tok) if not Path(tok).is_absolute() else Path(tok)
        if p.is_file():
            out.append(p.resolve())
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def shared_code(cmd_a: str, cmd_b: str, cwd: Path) -> list:
    sa, sb = _scripts(cmd_a, cwd), _scripts(cmd_b, cwd)
    found = []
    for p in set(sa) & set(sb):
        found.append(f"same file on both command lines: {p.name}")
    ha = {_sha(p): p for p in sa}
    for p in sb:
        if _sha(p) in ha and ha[_sha(p)] != p:
            found.append(f"identical bytes: {ha[_sha(p)].name} == {p.name}")

    def local_imports(scripts):
        mods = {}
        for s in scripts:
            if s.suffix != ".py":
                continue
            for m in IMPORT.finditer(s.read_text(encoding="utf-8", errors="replace")):
                name = m.group(1) or m.group(2)
                f = s.parent / f"{name}.py"
                if f.is_file():
                    mods[_sha(f)] = name
        return mods

    ia, ib = local_imports(sa), local_imports(sb)
    for h in set(ia) & set(ib):
        found.append(f"both import local module {ia[h]}.py (same bytes)")
    return found


def voice(cmd: str, cwd: Path, timeout: int) -> tuple:
    if cmd.startswith("@"):
        return True, Path(cmd[1:]).read_text(encoding="utf-8")
    try:
        pr = subprocess.run(_argv(cmd), cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    if pr.returncode != 0:
        return False, f"exit {pr.returncode}: {pr.stderr.strip()[-300:]}"
    return True, pr.stdout


def compare(a: dict, b: dict, tol: float = 1e-9, rtol: float = 0.0) -> dict:
    common = [k for k in a if k in b]
    rows = []
    for k in common:
        x, y = a[k], b[k]
        agree = (x == y) or abs(x - y) <= tol + rtol * max(abs(x), abs(y))
        rows.append({"key": k, "a": x, "b": y, "agree": agree})
    bad = [r for r in rows if not r["agree"]]
    if not common:
        verdict = "NO-COMMON-KEYS"
    else:
        verdict = "DISSONANT" if bad else "CONSONANT"
    return {"rows": rows, "verdict": verdict, "first": bad[0] if bad else None,
            "only_a": [k for k in a if k not in b], "only_b": [k for k in b if k not in a]}


def render(res: dict, shared: list) -> str:
    out = []
    for r in res["rows"]:
        out.append(f"  {r['key']:<28} A {r['a']:<16.10g} B {r['b']:<16.10g} {'agree' if r['agree'] else 'DISAGREE'}")
    if res["only_a"]:
        out.append(f"  only in A: {', '.join(res['only_a'][:12])}")
    if res["only_b"]:
        out.append(f"  only in B: {', '.join(res['only_b'][:12])}")
    v = res["verdict"]
    if res["first"]:
        f = res["first"]
        v += f" - first dissonance at {f['key']}: A {f['a']:.10g} vs B {f['b']:.10g}"
    out.append("VERDICT: " + v)
    out.append("INDEPENDENCE: " + ("SHARED-CODE (unison, not counterpoint): " + "; ".join(shared) if shared
                                   else "no shared script or local module found"))
    return "\n".join(out)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    import tempfile
    ck(parse("mean = 1.5\r\nx[0]: 2\nx[1] = -3e-2\njunk = abc\n") == {"mean": 1.5, "x[0]": 2.0, "x[1]": -0.03},
       "parses key=value, key: value, series keys; CRLF; skips non-numbers")
    r = compare({"m": 1.0, "x[0]": 1.0, "x[1]": 2.0, "x[2]": 3.0}, {"m": 1.0, "x[0]": 1.0, "x[1]": 2.5, "x[2]": 9.0})
    ck(r["verdict"] == "DISSONANT" and r["first"]["key"] == "x[1]", "first dissonance is the first diverging index (x[1])")
    ck(compare({"a": 100.0}, {"a": 100.5}, rtol=0.01)["verdict"] == "CONSONANT", "relative tolerance honoured")
    ck(compare({"a": 1.0}, {"b": 1.0})["verdict"] == "NO-COMMON-KEYS", "no shared keys is not agreement")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "data.txt").write_text("3 1 4 1 5 9 2 6\n", encoding="utf-8")
        (d / "sum_loop.py").write_text(
            "v=[float(x) for x in open('data.txt').read().split()]\nt=0\nfor x in v: t+=x\n"
            "print('total = %r' % t)\nprint('n = %d' % len(v))\n", encoding="utf-8")
        (d / "sum_builtin.py").write_text(
            "v=list(map(float, open('data.txt').read().split()))\nprint('total: %r' % sum(v))\nprint('n: %d' % len(v))\n",
            encoding="utf-8")
        (d / "sum_buggy.py").write_text(
            "v=list(map(float, open('data.txt').read().split()))\nprint('total = %r' % sum(v[1:]))\nprint('n = %d' % len(v))\n",
            encoding="utf-8")
        oka, ta = voice("python sum_loop.py", d, 60)
        okb, tb = voice("python sum_builtin.py", d, 60)
        r = compare(parse(ta), parse(tb))
        ck(oka and okb and r["verdict"] == "CONSONANT", "two independent sums of the same data agree")
        ck(shared_code("python sum_loop.py", "python sum_builtin.py", d) == [], "different scripts: no shared code flagged")
        _, tc = voice("python sum_buggy.py", d, 60)
        r = compare(parse(ta), parse(tc))
        ck(r["verdict"] == "DISSONANT" and r["first"]["key"] == "total", "a dropped first row is caught at 'total'")
        ck(shared_code("python sum_loop.py", "python sum_loop.py", d) != [], "the same script twice is SHARED-CODE")
        (d / "helper.py").write_text("def f(v): return sum(v)\n", encoding="utf-8")
        (d / "va.py").write_text("import helper\nprint('t = 1')\n", encoding="utf-8")
        (d / "vb.py").write_text("from helper import f\nprint('t = 1')\n", encoding="utf-8")
        ck(any("helper" in s for s in shared_code("python va.py", "python vb.py", d)),
           "both voices importing the same local helper is SHARED-CODE")
        rc = main(["--a", "python sum_loop.py", "--b", "python sum_buggy.py", "--cwd", str(d)])
        ck(rc == 3, "CLI exits 3 on DISSONANT")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--rtol", type=float, default=0.0)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not (a.a and a.b):
        ap.error("give --a and --b (commands or @files), or --selftest")
    cwd = Path(a.cwd)
    shared = shared_code(a.a, a.b, cwd)
    oka, ta = voice(a.a, cwd, a.timeout)
    okb, tb = voice(a.b, cwd, a.timeout)
    if not (oka and okb):
        print(f"VOICE FAILED: {'A ' + ta if not oka else ''} {'B ' + tb if not okb else ''}".strip())
        return 4
    res = compare(parse(ta), parse(tb), a.tol, a.rtol)
    print(render(res, shared))
    return {"CONSONANT": 0, "DISSONANT": 3}.get(res["verdict"], 4)


if __name__ == "__main__":
    sys.exit(main())
