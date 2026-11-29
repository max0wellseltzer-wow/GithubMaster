"""declared_count - a parser must reproduce a declared count or halt (backs the declared-count skill).

From Max's math work: "EXPECTED_DIALS: 247 - any parser MUST reproduce this count or halt". A file declares
how many records it holds in a header line `EXPECTED_<NAME>: <n>` (comment prefixes # // ; % -- allowed), or
the caller passes the number. A counter counts what was actually read; a mismatch raises DeclaredCountError
carrying both numbers. Silent drops (a skipped last line, a regex that misses one variant) become loud.

    from declared_count import read_declaration, verify_file, count_regex, declared
    verify_file("dials.txt", count_regex(r"^DIAL "))          # declaration read from the header
    @declared(name="DIALS")                                    # wrap any parse(path_or_text) -> list
    def parse(path): ...
    python declared_count.py FILE (--regex PAT | --jsonl | --csv | --table | --lines) [--expect N] [--name X]
    python declared_count.py --selftest
"""
from __future__ import annotations

import csv
import functools
import io
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
DECL = re.compile(r"^\s*(?:#+|//|;+|%+|--)?\s*EXPECTED_([A-Z0-9_]+)\s*:\s*(\d+)\s*$")


class DeclaredCountError(ValueError):
    def __init__(self, name, declared, actual, where=""):
        self.name, self.declared, self.actual = name, declared, actual
        super().__init__(f"EXPECTED_{name or '?'}: declared {declared}, counted {actual} "
                         f"({actual - declared:+d}){' in ' + where if where else ''} - halting")


def _text(src) -> str:
    if isinstance(src, Path) or (isinstance(src, str) and "\n" not in src and len(src) < 1024
                                  and Path(src).is_file()):
        return Path(src).read_text(encoding="utf-8", errors="replace")
    return str(src)


def read_declaration(src, name=None, head_lines=50):
    """(name, n) from the first head_lines; error if none, or several and no name chosen."""
    found = {}
    for line in _text(src).splitlines()[:head_lines]:
        m = DECL.match(line)
        if m:
            found.setdefault(m.group(1), int(m.group(2)))
    if name is not None:
        if name not in found:
            raise ValueError(f"no EXPECTED_{name} declaration in the first {head_lines} lines")
        return name, found[name]
    if len(found) != 1:
        raise ValueError(f"need exactly one EXPECTED_<NAME> declaration, found {sorted(found) or 'none'}")
    return next(iter(found.items()))


def strip_declarations(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not DECL.match(ln))


# ---- counters: text -> int (declaration lines never count as records)
def count_regex(pattern, flags=re.M):
    rx = re.compile(pattern, flags)
    return lambda text: len(rx.findall(strip_declarations(text)))


def count_lines(text):
    return sum(1 for ln in strip_declarations(text).splitlines() if ln.strip())


def count_jsonl(text):
    n = 0
    for i, ln in enumerate(strip_declarations(text).splitlines(), 1):
        if ln.strip():
            json.loads(ln)                      # a broken row is an error, not a skipped row
            n += 1
    return n


def count_csv(text, header=True):
    rows = [r for r in csv.reader(io.StringIO(strip_declarations(text))) if any(c.strip() for c in r)]
    return max(0, len(rows) - (1 if header else 0))


def count_table(text):
    """Markdown/pipe table data rows: lines starting with |, minus header and |---| separator."""
    rows = [ln.strip() for ln in strip_declarations(text).splitlines() if ln.strip().startswith("|")]
    seps = [i for i, r in enumerate(rows) if re.fullmatch(r"\|[\s:|-]+\|?", r)]
    return len(rows) - 2 if seps else len(rows)


def check(declared_n, actual_n, name=None, where=""):
    if int(declared_n) != int(actual_n):
        raise DeclaredCountError(name, int(declared_n), int(actual_n), where)
    return int(actual_n)


def verify_file(path, counter, expect=None, name=None):
    text = _text(Path(path))
    if expect is None:
        name, expect = read_declaration(text, name)
    return check(expect, counter(text), name, str(path))


def declared(expect=None, name=None, count=len, source_arg=0):
    """Decorator: the parse result's count(result) must equal the declaration (argument or file header)."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            result = fn(*args, **kwargs)
            n_decl, nm = expect, name
            if n_decl is None:
                nm, n_decl = read_declaration(_text(args[source_arg]), name)
            check(n_decl, count(result), nm, fn.__name__)
            return result
        return wrapper
    return deco


def _selftest() -> bool:
    import shutil
    import tempfile
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="declcount_"))
    try:
        dials = "# EXPECTED_DIALS: 3\nDIAL a 1\nDIAL b 2\nnote: ignore\nDIAL c 3\n"
        f = tmp / "dials.txt"
        f.write_text(dials, encoding="utf-8")
        ok["header declaration is read (name, n)"] = read_declaration(f) == ("DIALS", 3)
        ok["a regex counter that matches the declaration passes"] = verify_file(f, count_regex(r"^DIAL ")) == 3
        try:
            verify_file(f, count_regex(r"^DIAL [ab]"))
            ok["a short count halts with both numbers"] = False
        except DeclaredCountError as e:
            ok["a short count halts with both numbers"] = (e.declared, e.actual) == (3, 2) and "declared 3" in str(e)
        ok["JSONL, CSV (header) and pipe-table counters ignore the declaration line"] = (
            count_jsonl('EXPECTED_ROWS: 2\n{"a":1}\n\n{"a":2}\n') == 2
            and count_csv("EXPECTED_ROWS: 2\nx,y\n1,2\n3,4\n") == 2
            and count_table("EXPECTED_ROWS: 2\n| a | b |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n") == 2)

        def parse(path):
            return [ln for ln in Path(path).read_text().splitlines() if ln.startswith("DIAL")]

        def parse_drops_last(path):                 # planted bug: off-by-one slice
            return parse(path)[:-1]
        ok["decorator lets a correct parser through"] = len(declared()(parse)(f)) == 3
        try:
            declared()(parse_drops_last)(f)
            ok["decorator halts a parser that silently drops a record"] = False
        except DeclaredCountError as e:
            ok["decorator halts a parser that silently drops a record"] = e.actual == 2
        ok["explicit expect= overrides the header"] = len(declared(expect=3)(parse)(f)) == 3
        try:
            read_declaration("EXPECTED_A: 1\nEXPECTED_B: 2\n")
            amb = False
        except ValueError:
            amb = read_declaration("EXPECTED_A: 1\nEXPECTED_B: 2\n", name="B") == ("B", 2)
        try:
            read_declaration("no header here\n")
            none = False
        except ValueError:
            none = True
        ok["two declarations need a name; none at all is an error"] = amb and none
        try:
            count_jsonl('{"a":1}\n{broken\n')
            ok["a corrupt JSONL row raises instead of being skipped"] = False
        except ValueError:
            ok["a corrupt JSONL row raises instead of being skipped"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path, rest = argv[0], argv[1:]
    opt = lambda k: rest[rest.index(k) + 1] if k in rest else None
    counter = (count_regex(opt("--regex")) if "--regex" in rest else count_jsonl if "--jsonl" in rest
               else count_csv if "--csv" in rest else count_table if "--table" in rest else count_lines)
    expect = opt("--expect")
    try:
        n = verify_file(path, counter, int(expect) if expect else None, opt("--name"))
    except (DeclaredCountError, ValueError) as e:
        print("HALT", e)
        return 1
    print(f"OK {n} records match the declaration")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
