"""Which lines of a human document did a regex extractor silently skip?

    python coverage.py --doc PLAN.md --trigger "depends|lands after|amends" --extractor plans/card_audit.py:depends
    python coverage.py --doc PLAN.md --trigger "depends" --pattern "depends(?: on)?:? ([^\\n]+)" [--pattern ...]
        [--scope-heading "^### (GT\\d+|H-)"] [--ignore "^\\|"] [--allow N] [--show 40] [--json]
    python coverage.py --selftest

A trigger line is any line matching --trigger (case-insensitive) inside the scope. It is CAPTURED when some match the
extractor made covers the trigger word on that line; otherwise it is UNCAPTURED and printed - the forms nobody
declared (a `depends:` the parser reads only as `depends on`, an alias, a hybrid).

--extractor FILE.py:FUNC loads FILE (no bytecode written), records every match made through the `re` module while
FUNC(doc_text) runs (re.search/match/fullmatch/findall/finditer/sub/subn/split and patterns from re.compile, including
module-level ones compiled at import), and counts those as the extractor's captures. --pattern instead takes the
extractor's regexes directly (MULTILINE). Exit 1 when more than --allow trigger lines are uncaptured.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

_ORIG = {n: getattr(re, n) for n in ("search", "match", "fullmatch", "findall", "finditer", "sub", "subn", "split",
                                     "compile")}


class _Recorder:
    def __init__(self) -> None:
        self.hits: list[str] = []

    def add(self, m) -> None:
        if m is not None and m.group(0):
            self.hits.append(m.group(0))


class _Pattern:
    """A compiled pattern that records its matches; anything else goes to the real pattern."""

    def __init__(self, pat, rec: _Recorder) -> None:
        self._p, self._rec = pat, rec

    def __getattr__(self, name):
        return getattr(self._p, name)

    def search(self, *a, **k):
        m = self._p.search(*a, **k)
        self._rec.add(m)
        return m

    def match(self, *a, **k):
        m = self._p.match(*a, **k)
        self._rec.add(m)
        return m

    def fullmatch(self, *a, **k):
        m = self._p.fullmatch(*a, **k)
        self._rec.add(m)
        return m

    def finditer(self, *a, **k):
        for m in self._p.finditer(*a, **k):
            self._rec.add(m)
            yield m

    def findall(self, *a, **k):
        for m in self._p.finditer(*a, **k):
            self._rec.add(m)
        return self._p.findall(*a, **k)

    def sub(self, repl, string, *a, **k):
        for m in self._p.finditer(string):
            self._rec.add(m)
        return self._p.sub(repl, string, *a, **k)

    def subn(self, repl, string, *a, **k):
        for m in self._p.finditer(string):
            self._rec.add(m)
        return self._p.subn(repl, string, *a, **k)

    def split(self, string, *a, **k):
        for m in self._p.finditer(string):
            self._rec.add(m)
        return self._p.split(string, *a, **k)


def _patched(rec: _Recorder) -> dict:
    comp = _ORIG["compile"]

    def P(pattern, flags=0):
        return pattern if isinstance(pattern, _Pattern) else _Pattern(comp(pattern, flags), rec)

    def unwrap(p, flags):
        return p._p if isinstance(p, _Pattern) else comp(p, flags)

    return {
        "compile": P,
        "search": lambda p, s, flags=0: _Pattern(unwrap(p, flags), rec).search(s),
        "match": lambda p, s, flags=0: _Pattern(unwrap(p, flags), rec).match(s),
        "fullmatch": lambda p, s, flags=0: _Pattern(unwrap(p, flags), rec).fullmatch(s),
        "findall": lambda p, s, flags=0: _Pattern(unwrap(p, flags), rec).findall(s),
        "finditer": lambda p, s, flags=0: _Pattern(unwrap(p, flags), rec).finditer(s),
        "sub": lambda p, r, s, count=0, flags=0: _Pattern(unwrap(p, flags), rec).sub(r, s, count),
        "subn": lambda p, r, s, count=0, flags=0: _Pattern(unwrap(p, flags), rec).subn(r, s, count),
        "split": lambda p, s, maxsplit=0, flags=0: _Pattern(unwrap(p, flags), rec).split(s, maxsplit),
    }


def run_extractor(spec: str, text: str) -> tuple[list[str], object]:
    """Load FILE.py, call FUNC(text) with the re module patched; return (every matched text, FUNC's result)."""
    file, _, func = spec.rpartition(":")
    if not file or not func:
        raise SystemExit(f"--extractor wants FILE.py:FUNC, got {spec!r}")
    rec = _Recorder()
    old_dwb = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    for name, fn in _patched(rec).items():
        setattr(re, name, fn)
    try:
        sp = importlib.util.spec_from_file_location(f"_cov_{Path(file).stem}", file)
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
        rec.hits.clear()                       # import-time matches are not the extractor's work on this text
        result = getattr(mod, func)(text)
        if hasattr(result, "__next__"):
            result = list(result)
    finally:
        for name, fn in _ORIG.items():
            setattr(re, name, fn)
        sys.dont_write_bytecode = old_dwb
    return rec.hits, result


def pattern_hits(patterns: list[str], text: str) -> list[str]:
    return [m.group(0) for p in patterns for m in _ORIG["compile"](p, re.M).finditer(text) if m.group(0)]


def coverage(text: str, trigger: str, hits: list[str], scope_heading: str | None = None,
             ignore: str | None = None, max_lines: int = 3) -> dict:
    """A match longer than max_lines lines is a container (a regex that cuts out a whole card or section), not a
    reader of the trigger, so it captures nothing; otherwise every card body would count as read."""
    trig = _ORIG["compile"](trigger, re.I)
    pieces = {piece.strip() for h in hits if h.count("\n") < max_lines
              for piece in h.split("\n") if piece.strip() and trig.search(piece)}
    scope = _ORIG["compile"](scope_heading) if scope_heading else None
    ign = _ORIG["compile"](ignore) if ignore else None
    in_scope = scope is None
    trig_lines, unc = [], []
    for i, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("#"):
            in_scope = scope is None or bool(scope.search(ln))
            if scope is not None:
                continue
        if not in_scope or (ign and ign.search(ln)) or not trig.search(ln):
            continue
        trig_lines.append(i)
        if not any(p in ln for p in pieces):
            unc.append((i, ln.strip()))
    n = len(trig_lines)
    return {"trigger_lines": n, "captured": n - len(unc), "uncaptured": unc,
            "coverage": round(100.0 * (n - len(unc)) / n, 1) if n else 100.0}


def _selftest() -> bool:
    import tempfile
    ok: list[bool] = []
    doc = ("# intro\nThis plan depends on nothing.\n"
           "### GT1: a\n- repo: r · depends on GT2\n"
           "### GT2: b\n- repo: r · depends: GT3\n"
           "### GT3: c\n- lands after GT1 and GT2\n- amends: GT1\n"
           "| GT9 | x | depends GT1 |\n")
    # an extractor that only knows 'depends on'
    narrow = pattern_hits([r"depends on ([^\n]+)"], doc)
    c = coverage(doc, r"depends|lands after|amends", narrow, scope_heading=r"^### GT")
    ok.append(c["trigger_lines"] == 5 and [i for i, _ in c["uncaptured"]] == [6, 8, 9, 10])
    wide = pattern_hits([r"depends(?: on)?:? ([^\n]+)", r"(?:lands after|amends:) ([^\n]+)"], doc)
    c2 = coverage(doc, r"depends|lands after|amends", wide, scope_heading=r"^### GT", ignore=r"^\|")
    ok.append(c2["trigger_lines"] == 4 and c2["uncaptured"] == [] and c2["coverage"] == 100.0)
    cont = pattern_hits([r"^### GT\d+:[^\n]*\n(?:(?!###)[^\n]*\n)*"], doc)   # cuts out whole cards only
    c5 = coverage(doc, r"depends|lands after|amends", cont + narrow, scope_heading=r"^### GT", max_lines=2)
    ok.append([i for i, _ in c5["uncaptured"]] == [6, 8, 9, 10] and any(h.count("\n") >= 2 for h in cont))
    c3 = coverage(doc, r"depends", narrow)               # no scope: the intro line counts too
    ok.append(c3["trigger_lines"] == 4 and 2 not in [i for i, _ in c3["uncaptured"]])
    with tempfile.TemporaryDirectory() as td:
        ex = Path(td) / "ex.py"
        ex.write_text("import re\nDEP = re.compile(r'depends:? (GT\\d+)')\n\n"
                      "def deps(t):\n    out = [m.group(1) for m in DEP.finditer(t)]\n"
                      "    out += re.findall(r'lands after (GT\\d+)', t)\n    return out\n", encoding="utf-8")
        hits, res = run_extractor(f"{ex}:deps", doc)
        ok.append(sorted(res) == ["GT1", "GT1", "GT3"])
        c4 = coverage(doc, r"depends|lands after|amends", hits, scope_heading=r"^### GT")
        ok.append([i for i, _ in c4["uncaptured"]] == [4, 9])     # 'depends on' and 'amends:' never read
        ok.append(re.search is _ORIG["search"] and re.compile is _ORIG["compile"]
                  and not (Path(td) / "__pycache__").exists())
        ex.write_text("def broken(t):\n    raise ValueError('boom')\n", encoding="utf-8")
        try:
            run_extractor(f"{ex}:broken", doc)
            ok.append(False)
        except ValueError:
            ok.append(re.search is _ORIG["search"])         # patch undone even when the extractor raises
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv: list[str], flag: str, default: str | None = None) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    doc, trig = _opt(argv, "--doc"), _opt(argv, "--trigger")
    if not doc or not trig:
        print("need --doc and --trigger")
        return 2
    text = Path(doc).read_text(encoding="utf-8")
    pats = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--pattern"]
    result = None
    if _opt(argv, "--extractor"):
        hits, result = run_extractor(_opt(argv, "--extractor"), text)
    elif pats:
        hits = pattern_hits(pats, text)
    else:
        print("need --extractor FILE.py:FUNC or --pattern REGEX")
        return 2
    c = coverage(text, trig, hits, _opt(argv, "--scope-heading"), _opt(argv, "--ignore"),
                 int(_opt(argv, "--max-lines", "3")))
    if "--json" in argv:
        print(json.dumps(c, indent=1))
    else:
        show = int(_opt(argv, "--show", "40"))
        for i, ln in c["uncaptured"][:show]:
            print(f"UNCAPTURED {Path(doc).name}:{i}: {ln[:150]}")
        if len(c["uncaptured"]) > show:
            print(f"... {len(c['uncaptured']) - show} more (--show N)")
        extra = f"; extractor returned {len(result)} items" if hasattr(result, "__len__") else ""
        print(f"COVERAGE {c['captured']}/{c['trigger_lines']} trigger lines captured ({c['coverage']}%), "
              f"uncaptured {len(c['uncaptured'])}; {len(hits)} matches recorded{extra}")
    return 1 if len(c["uncaptured"]) > int(_opt(argv, "--allow", "0")) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
