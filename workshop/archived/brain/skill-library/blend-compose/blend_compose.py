"""blend_compose - lint a typed-knob TOML (a .blend.toml or any config table) against a schema (backs blend-compose).

Schema (TOML or JSON):
    [question]            allowed = ["timing", "premium"]          # optional: the file must declare one of these
    [knobs.lookback]      type = "int"    min = 2   max = 500   required = true
    [knobs.threshold]     type = "float"  min = 0   max = 1
    [knobs.side]          type = "enum"   values = ["long", "short"]
    [knobs.weight]        type = "position"                         # a float quantised to 1/1000
    [knobs.channels]      type = "list[str]"
    [knobs.on]            type = "bool"
The file's knobs live in its [knobs] table (or --table NAME, dotted for nested); `question = "..."` at top level.
Type lattice bool < int < float. Findings:
  UNKNOWN_KNOB    not in the schema (with a did-you-mean)            -> error
  AMBIGUOUS       bool given where a number is wanted, a numeric string, a non-integral float for an int -> error
  BAD_TYPE        any other type mismatch, or a list with a wrong element type                         -> error
  BAD_VALUE       enum value not allowed (did-you-mean)                                                -> error
  OUT_OF_RANGE    outside min / max                                                                    -> error
  UNQUANTISED     a position that is not a multiple of 1/1000 (the quantised value is shown)           -> error
  MISSING_KNOB    a required knob is absent; NO_QUESTION / BAD_QUESTION for the question line          -> error
  COERCION        a widening the lattice allows (int -> float, an integral float -> int), named          -> info
--emit prints the normalised knobs (coercions applied, positions quantised) as TOML lines.

    python blend_compose.py FILE.toml --schema SCHEMA.toml [--table knobs] [--emit]
    python blend_compose.py --selftest
Exit 0 clean (info allowed), 1 errors, 2 bad arguments.
"""
from __future__ import annotations

import difflib
import json
import sys
import tempfile
import tomllib
from pathlib import Path


def load(p: Path) -> dict:
    t = p.read_text(encoding="utf-8")
    return json.loads(t) if p.suffix.lower() == ".json" else tomllib.loads(t)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_value(name, v, spec):
    """Return (findings, normalised value)."""
    t = spec.get("type", "float")
    out = []
    if t in ("int", "float", "position"):
        if isinstance(v, bool):
            return [("AMBIGUOUS", name, f"bool {v} given for {t}")], v
        if isinstance(v, str):
            try:
                float(v)
                return [("AMBIGUOUS", name, f"numeric string {v!r} for {t}; write the number")], v
            except ValueError:
                return [("BAD_TYPE", name, f"string {v!r} for {t}")], v
        if not _num(v):
            return [("BAD_TYPE", name, f"{type(v).__name__} for {t}")], v
        if t == "int":
            if isinstance(v, float):
                if not v.is_integer():
                    return [("AMBIGUOUS", name, f"{v} is not an integer")], v
                out.append(("COERCION", name, f"float {v} -> int {int(v)} (lossless)"))
                v = int(v)
        else:
            if isinstance(v, int):
                out.append(("COERCION", name, f"int {v} -> float"))
                v = float(v)
            if t == "position":
                q = round(v * 1000) / 1000
                if abs(q * 1000 - v * 1000) > 1e-6:
                    out.append(("UNQUANTISED", name, f"{v} is not a multiple of 1/1000 (quantised {q:.3f})"))
                v = q
        lo, hi = spec.get("min"), spec.get("max")
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            out.append(("OUT_OF_RANGE", name, f"{v} outside [{lo}, {hi}]"))
        return out, v
    if t == "bool":
        if not isinstance(v, bool):
            kind = "AMBIGUOUS" if v in (0, 1, "true", "false", "yes", "no") else "BAD_TYPE"
            return [(kind, name, f"{v!r} for bool; write true/false")], v
        return [], v
    if t == "enum":
        vals = spec.get("values", [])
        if v not in vals:
            near = difflib.get_close_matches(str(v), [str(x) for x in vals], n=1)
            return [("BAD_VALUE", name, f"{v!r} not in {vals}" + (f" (did you mean {near[0]!r}?)" if near else ""))], v
        return [], v
    if t.startswith("list[") and t.endswith("]"):
        inner = t[5:-1]
        if not isinstance(v, list):
            return [("BAD_TYPE", name, f"{type(v).__name__} for {t}")], v
        want = {"str": str, "int": int, "float": (int, float)}.get(inner, object)
        bad = [x for x in v if not isinstance(x, want) or isinstance(x, bool)]
        if bad:
            return [("BAD_TYPE", name, f"elements {bad[:3]} are not {inner}")], v
        return [], v
    if t == "str":
        return ([] if isinstance(v, str) else [("BAD_TYPE", name, f"{type(v).__name__} for str")]), v
    return [("BAD_TYPE", name, f"schema type {t!r} unknown")], v


def lint(doc: dict, schema: dict, table: str = "knobs") -> dict:
    rows = []
    q = schema.get("question")
    if q:
        if "question" not in doc:
            rows.append(("NO_QUESTION", "question", f"declare one of {q.get('allowed')}"))
        elif doc["question"] not in q.get("allowed", []):
            rows.append(("BAD_QUESTION", "question", f"{doc['question']!r} not in {q.get('allowed')}"))
    knobs = doc
    for part in table.split("."):
        knobs = knobs.get(part, {}) if isinstance(knobs, dict) else {}
    specs = schema.get("knobs", {})
    norm = {}
    for name, v in knobs.items():
        if name not in specs:
            near = difflib.get_close_matches(name, list(specs), n=1)
            rows.append(("UNKNOWN_KNOB", name, "not in the schema" + (f" (did you mean {near[0]!r}?)" if near else "")))
            continue
        f, nv = check_value(name, v, specs[name])
        rows.extend(f)
        norm[name] = nv
    for name, s in specs.items():
        if s.get("required") and name not in knobs:
            rows.append(("MISSING_KNOB", name, "required"))
    errors = [r for r in rows if r[0] != "COERCION"]
    return {"ok": not errors, "rows": rows, "normalised": norm}


def toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    if isinstance(v, float):
        return repr(round(v, 12))
    return str(v)


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args, o = list(argv), {}
    try:
        for f in ("--schema", "--table"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
        emit = "--emit" in args
        args = [a for a in args if a != "--emit"]
        if len(args) != 1 or "--schema" not in o:
            raise ValueError("need FILE.toml and --schema")
        r = lint(load(Path(args[0])), load(Path(o["--schema"])), o.get("--table", "knobs"))
    except (ValueError, OSError, tomllib.TOMLDecodeError, json.JSONDecodeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    for kind, name, detail in r["rows"]:
        print(f"{kind:<13} {name:<16} {detail}")
    if emit:
        print(f"[{o.get('--table', 'knobs')}]")
        for k, v in r["normalised"].items():
            print(f"{k} = {toml_value(v)}")
    n_err = sum(1 for k, _, _ in r["rows"] if k != "COERCION")
    print("CLEAN" if r["ok"] else f"REFUSED: {n_err} error(s)")
    return 0 if r["ok"] else 1


def _selftest() -> bool:
    ok = {}
    schema = tomllib.loads(
        '[question]\nallowed = ["timing", "premium"]\n'
        '[knobs.lookback]\ntype = "int"\nmin = 2\nmax = 500\nrequired = true\n'
        '[knobs.threshold]\ntype = "float"\nmin = 0\nmax = 1\n'
        '[knobs.side]\ntype = "enum"\nvalues = ["long", "short"]\n'
        '[knobs.weight]\ntype = "position"\n'
        '[knobs.channels]\ntype = "list[str]"\n'
        '[knobs.on]\ntype = "bool"\n')
    good = tomllib.loads('question = "timing"\n[knobs]\nlookback = 20\nthreshold = 1\nside = "long"\n'
                        'weight = 0.125\nchannels = ["sse"]\non = true\n')
    r = lint(good, schema)
    ok["a clean blend passes, int -> float is named as COERCION"] = r["ok"] and r["rows"] == [
        ("COERCION", "threshold", "int 1 -> float")]
    bad = tomllib.loads('question = "vibes"\n[knobs]\nlookbak = 20\nthreshold = true\nside = "lnog"\n'
                        'weight = 0.1234\nchannels = ["sse", 3]\non = 1\n')
    rb = {(k, n) for k, n, _ in lint(bad, schema)["rows"]}
    ok["a misspelt knob is UNKNOWN_KNOB with a did-you-mean"] = ("UNKNOWN_KNOB", "lookbak") in rb and any(
        "lookback" in d for k, n, d in lint(bad, schema)["rows"] if k == "UNKNOWN_KNOB")
    ok["the required knob is then MISSING_KNOB"] = ("MISSING_KNOB", "lookback") in rb
    ok["a bool for a number is AMBIGUOUS"] = ("AMBIGUOUS", "threshold") in rb
    ok["an enum typo is BAD_VALUE"] = ("BAD_VALUE", "side") in rb
    ok["a position off the 1/1000 grid is UNQUANTISED"] = ("UNQUANTISED", "weight") in rb
    ok["a list with a wrong element type is BAD_TYPE"] = ("BAD_TYPE", "channels") in rb
    ok["1 for a bool is AMBIGUOUS"] = ("AMBIGUOUS", "on") in rb
    ok["an unknown question is BAD_QUESTION"] = ("BAD_QUESTION", "question") in rb
    r3 = lint(tomllib.loads('question = "premium"\n[knobs]\nlookback = 20.0\nthreshold = 2\n'), schema)
    k3 = {(k, n) for k, n, _ in r3["rows"]}
    ok["an integral float for an int is a named lossless COERCION, out of range is caught"] = (
        ("COERCION", "lookback") in k3 and ("OUT_OF_RANGE", "threshold") in k3 and r3["normalised"]["lookback"] == 20)
    r4 = lint(tomllib.loads('question = "timing"\n[knobs]\nlookback = "20"\n'), schema)
    ok["a numeric string is AMBIGUOUS"] = any(k == "AMBIGUOUS" for k, _, _ in r4["rows"])
    r5 = lint(tomllib.loads('question = "timing"\n[knobs]\nlookback = 20.5\n'), schema)
    ok["a non-integral float for an int is AMBIGUOUS"] = any(k == "AMBIGUOUS" for k, _, _ in r5["rows"])
    with tempfile.TemporaryDirectory() as td:
        f, s = Path(td) / "b.toml", Path(td) / "s.json"
        f.write_text('[defaults]\ncooldown_s = 900\n', encoding="utf-8")
        s.write_text(json.dumps({"knobs": {"cooldown_s": {"type": "float", "min": 0}}}), encoding="utf-8")
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([str(f), "--schema", str(s), "--table", "defaults", "--emit"])
        ok["--table and --emit print the normalised table (exit 0)"] = rc == 0 and "cooldown_s = 900.0" in buf.getvalue()
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
