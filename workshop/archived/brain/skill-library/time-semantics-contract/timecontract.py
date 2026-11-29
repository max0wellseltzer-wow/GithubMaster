"""timecontract.py - lint the time traps behind 19 errata, and list every time field so each one gets a contract row.

    python timecontract.py lint PATH [PATH ...] [--json]
    python timecontract.py fields PATH [PATH ...]          # every *_utc / as_of / known_time / observed / sealed ... field
    python timecontract.py template > TIME_CONTRACT.md     # the contract table to fill: which instant, whose clock
    python timecontract.py --selftest

Lint rules:
  TC-STRCMP     <, <=, >, >= on ISO time STRINGS (a record field like r["as_of"], .get("bar_utc"), or an ISO literal):
                "Z" vs "+00:00", seconds vs none and local offsets all order wrongly (tv-ledger E2)
  TC-NAIVE      datetime.now()/today() without tz, utcnow(), utcfromtimestamp(), fromtimestamp(x) without tz
  TC-CALLER     a record-writing function (append/record/seal/register/grant/observe...) that takes the record's own
                time from its caller (known_time=, as_of=, observed_at=...): a caller can backdate (tv-harvest E1)
  TC-MONTH      timedelta(days=28..31) standing in for a month, or a fixture day loop range(1, 26..29) that never
                reaches the month's end (tv-forge E37: 25-day months skipped 144 bars in every fixture)
Findings are places to look; read each one.
"""
from __future__ import annotations

import ast
import json
import re
import sys
import tempfile
from pathlib import Path

TIME_FIELD = re.compile(r"(^|_)(utc|ts|time|at|as_of|asof|known|observed|sealed|stamp|when|date|day|bar_open|"
                        r"bar_close|open_time|close_time|started|ended|fetched)($|_)", re.I)
# fields that hold an INSTANT as text (date-only YYYY-MM-DD strings order correctly; *_s epoch seconds are numbers)
STAMP_FIELD = re.compile(r"(_utc|_at|_time|_ts|_iso|^as_of|^asof|^known_time|^observed|^sealed|^time|^timestamp)$", re.I)
ISO = re.compile(r"^\d{4}-\d\d-\d\d([T ]\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:?\d\d)?)?$")
WRITERS = re.compile(r"^_?(append|record|seal|register|grant|observe|publish|log_|add_|write_record|stamp)", re.I)
CALLER_TIME = re.compile(r"^(known_time|known_at|as_of|asof|observed|observed_at|observed_utc|sealed_at|sealed_utc|"
                         r"recorded_at|recorded_utc|time_utc|at_utc|created_at|ts|timestamp)$", re.I)
PARSERS = ("parse", "fromisoformat", "strptime", "to_datetime", "parse_utc", "datetime", "Timestamp")


def _key_of(node: ast.AST) -> str | None:
    """The string key a node reads a field by: r["as_of"], r.get("as_of"), e["body"]["bar_utc"] -> the last key."""
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
        return node.slice.value
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args \
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
        return node.args[0].value
    return None


def _stringy_time(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and ISO.match(node.value):
        return f"literal {node.value!r}"
    k = _key_of(node)
    if k and STAMP_FIELD.search(k):
        return f"field {k!r}"
    return None


def lint_source(path: str, src: str) -> list[tuple[str, str, int, str]]:
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and any(isinstance(o, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for o in n.ops):
            sides = [n.left, *n.comparators]
            hits = [_stringy_time(s) for s in sides]
            if any(hits):
                out.append(("TC-STRCMP", path, n.lineno, f"orders ISO strings ({next(h for h in hits if h)}): "
                                                          "parse both to aware datetimes first"))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            t = ast.unparse(n.func)
            has_tz = bool(n.args) or any(k.arg in ("tz", "tzinfo") for k in n.keywords)
            if t.endswith(("utcnow", "utcfromtimestamp")):
                out.append(("TC-NAIVE", path, n.lineno, f"{t}() returns a NAIVE datetime: use now(UTC) / "
                                                        "fromtimestamp(x, UTC)"))
            elif t.endswith(("datetime.now", "datetime.today")) and not has_tz:
                out.append(("TC-NAIVE", path, n.lineno, f"{t}() without tz: local, naive time"))
            elif t.endswith("fromtimestamp") and len(n.args) < 2 and not any(k.arg == "tz" for k in n.keywords):
                out.append(("TC-NAIVE", path, n.lineno, f"{t}(x) without tz: LOCAL time of the PC"))
            elif t.endswith("timedelta") or t == "timedelta":
                pass
        if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "timedelta":
            for k in n.keywords:
                if k.arg == "days" and isinstance(k.value, ast.Constant) and k.value.value in (28, 29, 30, 31):
                    out.append(("TC-MONTH", path, n.lineno, f"timedelta(days={k.value.value}) as a month: months "
                                                            "differ; step the calendar instead"))
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and WRITERS.match(n.name):
            for a in n.args.args + n.args.kwonlyargs:
                ann = ast.unparse(a.annotation) if a.annotation is not None else ""
                if CALLER_TIME.match(a.arg) and "Callable" not in ann:
                    out.append(("TC-CALLER", path, n.lineno, f"{n.name}() takes the record's time `{a.arg}` from its "
                                                             "caller: stamp it from the writer's own clock (or "
                                                             "check it against that clock)"))
    for fn in [x for x in ast.walk(tree) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ListComp,
                                                            ast.GeneratorExp))]:
        text = ast.unparse(fn).lower()
        if "day" not in text:
            continue
        for c in ast.walk(fn):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "range" and len(c.args) >= 2 \
                    and isinstance(c.args[0], ast.Constant) and c.args[0].value == 1 \
                    and isinstance(c.args[1], ast.Constant) and c.args[1].value in (26, 27, 28, 29):
                out.append(("TC-MONTH", path, c.lineno, f"range(1, {c.args[1].value}) of days: months of "
                                                        f"{c.args[1].value - 1} days skip every month's end"))
    return sorted(set(out), key=lambda f: (f[1], f[2], f[0]))


def _files(paths: list[Path]):
    for p in paths:
        yield from (sorted(p.rglob("*.py")) if p.is_dir() else [p])


def lint(paths: list[Path]) -> list[tuple[str, str, int, str]]:
    out = []
    for f in _files(paths):
        out += lint_source(str(f), f.read_text(encoding="utf-8", errors="replace"))
    return out


def fields(paths: list[Path]) -> dict[str, dict[str, int]]:
    """field name -> {file: count}, from string keys, keyword args and attributes that look like times."""
    out: dict[str, dict[str, int]] = {}
    for f in _files(paths):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            continue
        for n in ast.walk(tree):
            names = []
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"[a-z][a-z0-9_]{1,30}", n.value):
                names.append(n.value)
            elif isinstance(n, ast.keyword) and n.arg:
                names.append(n.arg)
            elif isinstance(n, ast.Attribute):
                names.append(n.attr)
            for nm in names:
                if TIME_FIELD.search(nm) and not nm.startswith("__"):
                    d = out.setdefault(nm, {})
                    d[f.name] = d.get(f.name, 0) + 1
    return out


TEMPLATE = """# TIME_CONTRACT - one row per time field a record carries (fill it before writing the code that stamps it)

Why: the same stamp was "fixed" four times (tv-tests E6 -> E8 -> E18 -> E19: bar open vs chain time vs bar close),
because nobody had written down WHICH instant the field means. Each row answers the five questions once, and names
the test that pins it.

| field | record / kind | which instant (bar OPEN, bar CLOSE, fetch, our append, decision, publish) | whose clock (exchange, our writer, the caller) | tz-aware UTC? | resolution (s / min) | set by (code / caller - and checked how) | test that pins it |
|---|---|---|---|---|---|---|---|
| bar_utc | NOTE tick | bar OPEN | exchange bar grid | yes | minute | code (last_closed_bar) | test_... |
| known_time | OBSERVATION | when WE first had it | our writer's clock | yes | second | code - never the caller | test_... |

Rules that go with it:
1. Compare times as aware datetimes, never as strings (TC-STRCMP).
2. A record's own time is stamped by the writer; a caller-supplied time is data, checked against the writer's clock.
3. "Decision time" = the earliest instant the signal could have existed (a bar's CLOSE for a bar signal).
4. Fixtures cover a full calendar: month ends, a weekend, a holiday gap, a DST change in local-time sources.
"""


# ----------------------------------------------------------------------------------------------------- selftest
PLANT = '''from datetime import datetime, timedelta, UTC
def newer(a, b):
    return a["as_of"] > b["as_of"]
def stamp():
    return datetime.utcnow()
def local():
    return datetime.now()
def month_back(t):
    return t - timedelta(days=30)
def append_observation(chain, value, known_time):
    chain.append({"value": value, "known_time": known_time})
def fixture_days():
    return [f"2026-01-{day:02d}" for day in range(1, 26)]
def after_cutoff(r):
    return r.get("bar_utc") >= "2026-10-09T00:00:00Z"
def from_epoch(s):
    return datetime.fromtimestamp(s)
def before_lock(stamp):
    return stamp < "2026-10-09T00:00:00+00:00"
'''
CLEAN = '''from datetime import datetime, timedelta, UTC
from typing import Callable
def newer(a, b):
    return parse_utc(a["as_of"]) > parse_utc(b["as_of"])
def stamp():
    return datetime.now(UTC)
def week_back(t):
    return t - timedelta(days=7)
def append_observation(chain, value, clock: Callable[[], datetime] = None):
    chain.append({"value": value, "known_time": (clock or (lambda: datetime.now(UTC)))()})
def fixture_days():
    return [f"2026-01-{day:02d}" for day in range(1, 32)]
def from_epoch(s):
    return datetime.fromtimestamp(s, UTC)
def count(rows):
    return len(rows) > 3
'''


def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    fp = lint_source("plant.py", PLANT)
    lines = {(r, ln) for r, _, ln, _ in fp}
    check("TC-STRCMP: a['as_of'] > b['as_of'] (string order, tv-ledger E2)", ("TC-STRCMP", 3) in lines)
    check("TC-STRCMP: .get('bar_utc') >= an ISO literal", ("TC-STRCMP", 15) in lines)
    check("TC-NAIVE: utcnow(), now() without tz, fromtimestamp without tz",
          {("TC-NAIVE", 5), ("TC-NAIVE", 7), ("TC-NAIVE", 17)} <= lines)
    check("TC-MONTH: timedelta(days=30) and range(1, 26) days (tv-forge E37)",
          ("TC-MONTH", 9) in lines and ("TC-MONTH", 13) in lines)
    check("TC-CALLER: append_observation(..., known_time) (tv-harvest E1)", ("TC-CALLER", 10) in lines)
    check("TC-STRCMP: a plain name ordered against an ISO literal", ("TC-STRCMP", 19) in lines)
    check("exactly 9 findings on the plant", len(fp) == 9)
    if len(fp) != 9:
        print("   ", sorted(lines))
    fc = lint_source("clean.py", CLEAN)
    check("clean twins (parsed compare, now(UTC), 7 days, an injected clock, 31 days, tz fromtimestamp): 0", fc == [])
    if fc:
        print("   ", fc)
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "m.py").write_text(PLANT, encoding="utf-8")
        fl = fields([Path(td)])
        check("fields: as_of, known_time and bar_utc are inventoried", {"as_of", "known_time", "bar_utc"} <= set(fl))
    check("template: has the five questions", all(w in TEMPLATE for w in ("which instant", "whose clock", "tz-aware",
                                                                         "resolution", "set by")))
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "template":
        print(TEMPLATE)
        return 0
    paths = [Path(a) for a in argv[1:] if not a.startswith("--")]
    if argv[0] == "lint":
        found = lint(paths)
        if "--json" in argv:
            print(json.dumps([dict(zip(("rule", "path", "line", "why"), f)) for f in found], indent=1))
        else:
            for r, p, ln, why in found:
                print(f"{r:10} {p}:{ln}  {why}")
            print(f"{len(found)} finding(s)")
        return 1 if found else 0
    if argv[0] == "fields":
        for name, where in sorted(fields(paths).items(), key=lambda kv: -sum(kv[1].values())):
            print(f"{name:24} {sum(where.values()):4}  " + ", ".join(f"{k}:{v}" for k, v in sorted(where.items())[:6]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
