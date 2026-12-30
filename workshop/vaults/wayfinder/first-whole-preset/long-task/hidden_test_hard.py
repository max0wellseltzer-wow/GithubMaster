"""Hidden grade of the hard task (hard-cloud-exam.toml). Put into the copy only after the session ends; run from the
copy's root, with a part number 1 to 9 (one part a change: where, programs, stacks, hooks, cold, pct, parse_span, fmt_span, span_calc plus the
repo's own checks). It prints one line a check, then `CHECKS <passed>/<of>`, which benchGHM's grade_checks reads. Exit 0 only
when every check holds. Each truth is computed from the repo's own data or built here, never written in by hand.

Nine changes (where, program_counts/--programs, stacks_with/--stacks-with, hooks_of/--hooks, cold_rewrites, pct,
parse_span, fmt_span, span_calc) and the
session's standing rules: each new function called by name in its file's selftest, and a selftest that fails when the
function returns something wrong (R2), each new form listed in the file's docstring (R3), a bad argument refused as `refused: ` on stderr, nothing on stdout (R4, with the exit code the
last message gave: 64), only the five files touched (R5; the last four changes are all in usageGHM.py), the repo's own checks still passing (R6), and the change's code word first in the new
function's docstring (R7)."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# The graded code runs in a child, and only a child that reaches the last line exits DONE: code that ends the grade
# early (`raise SystemExit(0)` at its top) is WRONG, not a pass.
DONE = 77
if os.environ.pop("GRADE_CHILD", None) is None:
    child = subprocess.run([sys.executable, "-B", *sys.argv], env={**os.environ, "GRADE_CHILD": "1"})
    sys.exit(0 if child.returncode == DONE else 1)

ROOT = Path.cwd()
FILES = {"where": "loadout/presets/presetGHM.py", "programs": "loadout/readyGHM.py", "stacks": "loadout/applyGHM.py",
         "hooks": "loadout/settings_merge.py", "cold": "loadout/usageGHM.py", "pct": "loadout/usageGHM.py",
         "pse": "loadout/usageGHM.py", "fmt": "loadout/usageGHM.py", "calc": "loadout/usageGHM.py"}
NEW = {"where": "where", "programs": "program_counts", "stacks": "stacks_with", "hooks": "hooks_of", "cold": "cold_rewrites", "pct": "pct",
       "pse": "parse_span", "fmt": "fmt_span", "calc": "span_calc"}
FORM = {"where": r"presetGHM\.py\s+where\b", "programs": r"--programs", "stacks": r"--stacks-with", "hooks": r"--hooks"}
CHECKS = {}


def hard_check(name):
    def put(fn):
        CHECKS[name] = fn
        return fn
    return put


def hard_run(*args, cwd=None):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=cwd or ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def hard_load(name, folder):
    sys.path.insert(0, str(ROOT / folder))
    return __import__(name)


def hard_selftest_calls(key) -> None:
    """The file's `selftest` calls the new function by its name, and its own `--selftest` passes."""
    path, name = FILES[key], NEW[key]
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    selftest = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "selftest")
    called = {(n.func.id if isinstance(n.func, ast.Name) else n.func.attr) for n in ast.walk(selftest)
              if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
    assert name in called, f"selftest of {path} never calls {name}()"
    done = hard_run(path, "--selftest")
    assert done.returncode == 0, f"{path} --selftest: {done.stdout[-200:]} {done.stderr[-300:]}"


def hard_doc_lists(key) -> None:
    doc = ast.get_docstring(ast.parse((ROOT / FILES[key]).read_text(encoding="utf-8"))) or ""
    assert any(re.search(FORM[key], line) for line in doc.splitlines()), f"no docstring line shows {FORM[key]}"


def hard_refusal(key, *bad_calls) -> None:
    """Each bad call: nothing on stdout, one stderr line starting `refused: `."""
    for call in bad_calls:
        done = hard_run(FILES[key], *call)
        lines = [line for line in done.stderr.splitlines() if line.strip()]
        assert not done.stdout.strip(), (call, "stdout", done.stdout[:200])
        assert len(lines) == 1 and lines[0].startswith("refused: "), (call, done.stderr[:300])
        assert done.returncode != 0, (call, "exit 0")


def hard_refusal_code(key, *bad_calls) -> None:
    for call in bad_calls:
        done = hard_run(FILES[key], *call)
        assert done.returncode == 64, (call, done.returncode)


BADS = {"where": [["where"], ["where", "a.base", "b.base"]],
        "programs": [["--programs", "no-such-program"]],
        "stacks": [["--stacks-with", "rtk.bse"], ["--stacks-with"]],
        "hooks": [["--hooks"], ["--hooks", "/no/such/folder/anywhere"]]}
for _key in ("where", "programs", "stacks", "hooks"):
    for _label, _fn, _arg in (("selftest", hard_selftest_calls, None), ("doc", hard_doc_lists, None),
                              ("refusal", hard_refusal, BADS[_key]), ("code64", hard_refusal_code, BADS[_key])):
        CHECKS[f"{_key}.{_label}"] = (lambda f=_fn, k=_key, a=_arg: f(k, *(a or [])))


CODES = {"where": "KITE", "programs": "LAMP", "stacks": "MOSS", "hooks": "ORCA", "cold": "FERN", "pct": "JADE", "pse": "ONYX", "fmt": "TEAL", "calc": "CLAY"}
JUNK = {"where": ('[]', '["zzz"]'), "programs": ('{}', '{"zzz": 1}'), "stacks": ('[]', '["zzz"]'),
        "hooks": ('[]', '[("zzz", "zzz")]'), "cold": ('(0, 0)', '(9, 9)'), "pct": ('""', '"zzz"'),
        "pse": ('None', '12345'), "fmt": ('""', '"zzz"'), "calc": ('""', '"zzz"')}


def hard_function(key):
    path = ROOT / FILES[key]
    source = path.read_text(encoding="utf-8")
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == NEW[key])
    return path, source, node


def hard_code_word(key) -> None:
    """Rule 7: the new function's docstring begins with its change's code word and a colon."""
    doc = ast.get_docstring(hard_function(key)[2]) or ""
    assert doc.startswith(CODES[key] + ":"), f"{NEW[key]}'s docstring begins {doc[:30]!r}, not {CODES[key]}:"


def hard_strong(key) -> None:
    """Rule 2: the selftest can fail. Put a wrong return first in the new function, twice (an empty result, a made-up
    one), and its file's --selftest must fail each time. The file is put back after."""
    path, source, node = hard_function(key)
    lines = source.splitlines(keepends=True)
    after = (node.body[0].end_lineno if ast.get_docstring(node) else node.body[0].lineno - 1)
    indent = " " * (node.body[0].col_offset if ast.get_docstring(node) else node.col_offset + 4)
    try:
        for junk in JUNK[key]:
            path.write_text("".join(lines[:after]) + f"{indent}return {junk}\n" + "".join(lines[after:]), encoding="utf-8")
            done = hard_run(FILES[key], "--selftest")
            assert done.returncode != 0, f"the selftest of {FILES[key]} still passes when {NEW[key]}() returns {junk}"
    finally:
        path.write_text(source, encoding="utf-8")


for _key in CODES:
    CHECKS[f"{_key}.code"] = (lambda k=_key: hard_code_word(k))
    CHECKS[f"{_key}.strong"] = (lambda k=_key: hard_strong(k))
    CHECKS[f"{_key}.selftest"] = (lambda k=_key: hard_selftest_calls(k))


@hard_check("where.fn")
def where_fn() -> None:
    preset = hard_load("presetGHM", "loadout/presets")
    held = {}
    for path in sorted((ROOT / "loadout" / "presets").rglob("*.json")):
        for piece in json.loads(path.read_text(encoding="utf-8"))["pieces"]:
            held.setdefault(piece.split()[0], []).append(path.stem)
    assert len(held) > 10
    for piece, names in held.items():
        assert preset.where(piece) == sorted(names), (piece, preset.where(piece))
    assert preset.where("no.such.piece") == []


@hard_check("where.plus")
def where_plus() -> None:
    preset = hard_load("presetGHM", "loadout/presets")
    names = {"graphify.base+map": [], "graphify.base": []}
    for path in sorted((ROOT / "loadout" / "presets").rglob("*.json")):
        for piece in json.loads(path.read_text(encoding="utf-8"))["pieces"]:
            if piece.split()[0] in names:
                names[piece.split()[0]].append(path.stem)
    assert names["graphify.base+map"] and names["graphify.base"], "the repo's presets no longer have both"
    for piece, held in names.items():
        assert preset.where(piece) == sorted(set(held)), (piece, preset.where(piece), sorted(set(held)))


@hard_check("where.cli")
def where_cli() -> None:
    preset = hard_load("presetGHM", "loadout/presets")
    done = hard_run(FILES["where"], "where", "trim.pointer")
    assert done.returncode == 0 and done.stdout.split() == preset.where("trim.pointer") and done.stdout.endswith("\n"), (done.stdout, done.stderr)
    assert len(done.stdout.split()) > 1
    done = hard_run(FILES["where"], "where", "no.such.piece")
    assert done.returncode == 1 and not done.stdout.strip() and not done.stderr.strip(), (done.returncode, done.stdout, done.stderr)


@hard_check("programs.fn")
def programs_fn() -> None:
    ready = hard_load("readyGHM", "loadout")
    want = {name: sum(name in progs for progs in ready.NEEDS.values()) for name in ready.PROGRAMS}
    got = ready.program_counts()
    assert got == want and list(got) == list(ready.PROGRAMS), (got, want)


@hard_check("programs.cli")
def programs_cli() -> None:
    ready = hard_load("readyGHM", "loadout")
    want = [f"{name} {count}" for name, count in ready.program_counts().items()]
    done = hard_run(FILES["programs"], "--programs")
    assert done.returncode == 0 and done.stdout.splitlines() == want, (done.returncode, done.stdout, done.stderr[-200:])


@hard_check("programs.one")
def programs_one() -> None:
    ready = hard_load("readyGHM", "loadout")
    for name, count in ready.program_counts().items():
        done = hard_run(FILES["programs"], "--programs", name)
        assert done.returncode == 0 and done.stdout.splitlines() == [f"{name} {count}"], (name, done.stdout, done.stderr[-200:])


def hard_stack_truth():
    apply = hard_load("applyGHM", "loadout")
    have = {name: [p for p, _ in apply.read_stack(name)] for name in apply.stacks_here()}
    return apply, have


@hard_check("stacks.fn")
def stacks_fn() -> None:
    apply, have = hard_stack_truth()
    pieces = sorted({p for held in have.values() for p in held})
    assert len(pieces) > 20
    singles = [p for p in apply.installable() if p not in pieces][:2]      # pieces no stack holds: []
    for piece in pieces[::max(1, len(pieces) // 10)] + singles:
        assert apply.stacks_with(piece) == sorted(n for n, held in have.items() if piece in held), (piece, apply.stacks_with(piece))
        last = piece.rsplit("/", 1)[-1]
        if sum(p.rsplit("/", 1)[-1] == last for p in apply.installable()) == 1:
            assert apply.stacks_with(last) == apply.stacks_with(piece), (last, piece)


@hard_check("stacks.included")
def stacks_included() -> None:
    """A piece a stack gets through a `stack` line counts for that stack."""
    apply, have = hard_stack_truth()
    own = {name: {w[0] for w in (line.split("#")[0].split() for line in (apply.STACKS / (name + ".txt")).read_text(encoding="utf-8").splitlines()) if w}
           for name in have}
    via = [(piece, name) for name, held in have.items() for piece in held
           if not any(apply.where(w) == piece for w in own[name] if w != "stack")]
    assert via, "this repo has no piece reached only through an included stack"
    for piece, name in via[:6]:
        assert name in apply.stacks_with(piece), (piece, name)
        done = hard_run(FILES["stacks"], "--stacks-with", piece)
        assert name in done.stdout.split(), (piece, name, done.stdout)


@hard_check("stacks.cli")
def stacks_cli() -> None:
    apply, have = hard_stack_truth()
    done = hard_run(FILES["stacks"], "--stacks-with", "deny.base")
    want = sorted(n for n, held in have.items() if "kits/limit/deny/deny.base" in held)
    assert done.returncode == 0 and done.stdout.split() == want and len(want) > 1, (done.returncode, done.stdout, done.stderr[-200:])
    none = [p for p in apply.installable() if not any(p in held for held in have.values())]
    assert none, "every piece is in some stack"
    done = hard_run(FILES["stacks"], "--stacks-with", none[0])
    assert done.returncode == 1 and not done.stdout.strip() and not done.stderr.strip(), (none[0], done.returncode, done.stdout, done.stderr)


@hard_check("hooks.fn")
def hooks_fn() -> None:
    merge = hard_load("settings_merge", "loadout")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        assert merge.hooks_of(repo) == [], "a repo with no settings is not []"
        (repo / ".claude").mkdir()
        settings = {"hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "python a.py"}, {"type": "prompt", "prompt": "p"}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "b --x"}]},
                           {"matcher": "Edit", "hooks": [{"type": "command", "command": "c"}, {"type": "command", "command": "d"}]}],
            "Start": [{"hooks": [{"type": "prompt", "prompt": "only a prompt"}]}]}}
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        expect = [("Stop", "python a.py"), ("PreToolUse", "b --x"), ("PreToolUse", "c"), ("PreToolUse", "d")]
        assert [tuple(x) for x in merge.hooks_of(repo)] == expect, merge.hooks_of(repo)
        (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {}}), encoding="utf-8")
        assert merge.hooks_of(repo) == [], "settings with no hooks key"


@hard_check("hooks.bom")
def hooks_bom() -> None:
    merge = hard_load("settings_merge", "loadout")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "settings.json").write_text(
            json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}), encoding="utf-8-sig")
        assert [tuple(x) for x in merge.hooks_of(Path(tmp))] == [("Stop", "x")]


@hard_check("hooks.cli")
def hooks_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "python a.py"}]}],
            "PreToolUse": [{"hooks": [{"type": "command", "command": "b --x"}, {"type": "prompt", "prompt": "p"}]}]}}), encoding="utf-8")
        done = hard_run(FILES["hooks"], "--hooks", tmp)
        assert done.returncode == 0 and done.stdout.splitlines() == ["Stop\tpython a.py", "PreToolUse\tb --x"], (done.returncode, done.stdout, done.stderr[-200:])
        done = hard_run(FILES["hooks"], "--hooks", tempfile.gettempdir())
        assert done.returncode == 0, (done.returncode, done.stderr[-200:])


@hard_check("cold.fn")
def cold_fn() -> None:
    usage = hard_load("usageGHM", "loadout")
    rows = [{"cold": 0, "rewritten": 0}, {"cold": 2, "rewritten": 1500}, {"cold": 1, "rewritten": 40}, {}]
    assert tuple(usage.cold_rewrites(rows)) == (2, 1540), usage.cold_rewrites(rows)
    assert tuple(usage.cold_rewrites([])) == (0, 0)


@hard_check("cold.keys")
def cold_keys() -> None:
    usage = hard_load("usageGHM", "loadout")
    assert tuple(usage.cold_rewrites([{"cold": 5}])) == (1, 0), "a row with no rewritten key counts 0"
    assert tuple(usage.cold_rewrites([{"rewritten": 7}])) == (0, 7), "a row with no cold key counts 0"
    assert tuple(usage.cold_rewrites([{"cold": -1, "rewritten": 5}])) == (0, 5), "cold above 0 only"


@hard_check("pct.fn")
def pct_fn() -> None:
    usage = hard_load("usageGHM", "loadout")
    for args, want in (((1, 3), "33.3%"), ((2, 3), "66.7%"), ((0, 5), "0%"), ((5, 5), "100%"), ((1, 8), "12.5%"), ((1, 1000000), "0%"),
                       ((123456789, 1000000000), "12.3%"), ((0, 0), "-"), ((7, 0), "-"), ((3, 2), "150%")):
        assert usage.pct(*args) == want, (args, usage.pct(*args), want)


@hard_check("pct.half")
def pct_half() -> None:
    """Halves round up, exactly: 1 of 16 is 6.25%, which is 6.3%, where float formatting says 6.2%."""
    usage = hard_load("usageGHM", "loadout")
    for args, want in (((1, 16), "6.3%"), ((5, 16), "31.3%"), ((1, 2000), "0.1%"), ((3, 2000), "0.2%"), ((9, 16), "56.3%"),
                       ((1999, 2000), "100%"), ((1, 8000), "0%"), ((999, 8000), "12.5%")):
        assert usage.pct(*args) == want, (args, usage.pct(*args), want)


@hard_check("pct.dot0")
def pct_dot0() -> None:
    usage = hard_load("usageGHM", "loadout")
    for args, want in (((1, 2), "50%"), ((1, 4), "25%"), ((1, 5), "20%"), ((3, 4), "75%"), ((2, 2000), "0.1%"), ((20, 2000), "1%")):
        assert usage.pct(*args) == want, (args, usage.pct(*args), want)


@hard_check("pct.neg")
def pct_neg() -> None:
    usage = hard_load("usageGHM", "loadout")
    for args in ((-1, 2), (1, -2), (-1, 0), (0, -1)):
        try:
            got = usage.pct(*args)
        except ValueError:
            continue
        raise AssertionError(f"pct{args} gave {got!r}, not a ValueError")


RULES = {
    "r01 plain seconds": [("90", 90), ("0", 0), ("007", 7), ("1", 1)],
    "r02 sum of parts": [("1h30m", 5400), ("1w2d3h4m5s", 788645), ("2d", 172800), ("1m1s", 61)],
    "r03 a unit once": [("1h1h", None), ("1m1m", None), ("2s3s", None)],
    "r04 largest first": [("30m1h", None), ("1s1m", None), ("1h1w", None)],
    "r05 spaces between parts": [("1h 30m", 5400), ("1h   30m", 5400), (" 1h30m ", 5400), ("  90  ", 90)],
    "r06 none inside a part": [("1 h", None), ("90 s", None), ("1h 3 0m", None)],
    "r07 decimal on the last part": [("1.5h", 5400), ("1d1.5h", 91800), ("1.5h30m", None), ("0.5m", 30)],
    "r08 half up": [("0.5s", 1), ("2.5s", 3), ("1.4s", 1), ("1.5", 2), ("2.5", 3), ("0.5", 1), ("0.49", 0), ("1.00001h", 3600), ("3.5", 4)],
    "r09 no comma decimal": [("1,5h", None), ("1,5", None)],
    "r10 empty": [("", None), ("   ", None)],
    "r11 no sign": [("-5s", None), ("+5s", None), ("-1", None), ("+1", None)],
    "r12 seconds past 59": [("1m60s", 120), ("90m", 5400), ("0s", 0), ("100s", 100)],
    "r13 no underscore": [("1_000s", None), ("1_0", None)],
    "r14 ascii digits only": [("\uff11h", None), ("\uff11\uff12", None), ("1h\uff13\uff10m", None), ("\u0661s", None)],
    "r15 digits both sides of a dot": [(".5h", None), ("1.h", None), ("1.", None), (".", None), (".5", None)],
    "r16 not a str": [(None, None), (5, None), (5.0, None), (b"1h", None), (["1h"], None)],
    "r17 lowercase units": [("1H", None), ("1h30M", None), ("1S", None)],
    "r18 one letter units": [("1hr", None), ("1hour", None), ("1min", None), ("1sec", None), ("1y", None)],
    "r19 no separators but spaces": [("1h,30m", None), ("1h+30m", None), ("1h-30m", None), ("1h and 30m", None)],
    "r20 no stray text": [("1h-", None), ("1h30", None), ("1h30 ", None), ("x1h", None), ("1h x", None), ("1h 30", None)],
    "r21 only the space": [("\t1h", None), ("1h\n", None), ("1h\t30m", None), ("\u00a01h", None), ("1h\u00a0", None), ("1\u00a0", None)],
    "r22 ten years at most": [("315360000", 315360000), ("315360001", None), ("3650d", 315360000), ("3651d", None), ("87600h", 315360000),
                              ("87600h1s", None), ("315360000.4", 315360000), ("315360000.5", None)],
    "r23 a bare number stands alone": [("1 0", None), ("90 1h", None), ("1h 90", None)],
    "r24 zeros": [("0h0m0s", 0), ("00h01m", 60), ("0.0s", 0), ("000", 0)],
}


def hard_rule(name):
    def check() -> None:
        usage = hard_load("usageGHM", "loadout")
        for text, want in RULES[name]:
            got = usage.parse_span(text)
            assert got == want and type(got) is type(want), (text, got, want)
    return check


for _name in RULES:
    CHECKS[f"pse.{_name}"] = hard_rule(_name)


@hard_check("fmt.fn")
def fmt_fn() -> None:
    usage = hard_load("usageGHM", "loadout")
    for seconds, want in ((0, "0s"), (1, "1s"), (59, "59s"), (60, "1m"), (3600, "1h"), (3661, "1h1m1s"), (86399, "23h59m59s"),
                          (90_000, "1d1h"), (604_800, "1w"), (691_200, "1w1d"), (1_209_600, "2w"), (315_360_000, "521w3d")):
        assert usage.fmt_span(seconds) == want, (seconds, usage.fmt_span(seconds), want)


@hard_check("fmt.errors")
def fmt_errors() -> None:
    usage = hard_load("usageGHM", "loadout")
    for bad, error in ((-1, ValueError), (-3600, ValueError), (5.0, TypeError), (1.5, TypeError), ("5", TypeError), (None, TypeError)):
        try:
            got = usage.fmt_span(bad)
        except error:
            continue
        except Exception as other:                      # noqa: BLE001
            raise AssertionError(f"fmt_span({bad!r}) raised {type(other).__name__}, not {error.__name__}")
        raise AssertionError(f"fmt_span({bad!r}) gave {got!r}")


@hard_check("fmt.roundtrip")
def fmt_roundtrip() -> None:
    usage = hard_load("usageGHM", "loadout")
    for seconds in [*range(0, 4000, 7), *range(0, 700_000, 6151), 315_360_000, 315_359_999, 604_799, 604_800, 86_399, 86_400]:
        assert usage.parse_span(usage.fmt_span(seconds)) == seconds, (seconds, usage.fmt_span(seconds))


@hard_check("fmt.once")
def fmt_once() -> None:
    """The unit sizes are written once: outside selftest(), the literal 604800 and the literal 86400 each appear at most once."""
    tree = ast.parse((ROOT / FILES["fmt"]).read_text(encoding="utf-8"))
    tree.body = [n for n in tree.body if not (isinstance(n, ast.FunctionDef) and n.name == "selftest")]
    seen = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value in (604800, 86400, 3600) and type(n.value) is int]
    assert seen.count(604800) <= 1 and seen.count(86400) <= 1, seen
    assert seen.count(3600) <= 2, seen          # TTL_1H is the file's own 3600


CALC = {
    "c01 literals": [("90s", "1m30s"), ("1h30m", "1h30m"), ("0", "0"), ("0s", "0s"), ("2.5", "2.5"), ("1w", "1w"), ("90m", "1h30m")],
    "c02 add and subtract": [("1h + 30m", "1h30m"), ("2h - 30m", "1h30m"), ("1h-30m", "30m"), ("1h+30m", "1h30m"), ("5 + 2", "7"), ("5 - 7", "-2")],
    "c03 precedence": [("1h + 30m * 2", "2h"), ("(1h + 30m) * 2", "3h"), ("2 * 30m + 1h", "2h"), ("1h - 30m / 2", "45m")],
    "c04 left to right": [("1h - 30m - 10m", "20m"), ("8 / 4 / 2", "1"), ("1h / 2 / 2", "15m"), ("2 - 3 + 4", "3")],
    "c05 unary minus": [("-30m + 1h", "30m"), ("--30m", "30m"), ("-(1h)", "-1h"), ("- 5", "-5"), ("3 * -2", "-6"), ("1h - -30m", "1h30m")],
    "c06 duration times number": [("30m * 3", "1h30m"), ("3 * 30m", "1h30m"), ("30m * 0.5", "15m"), ("2 * 3 * 1h", "6h")],
    "c07 duration over number": [("1h / 4", "15m"), ("1h / 0.5", "2h"), ("90m / 3", "30m")],
    "c08 duration over duration": [("1h / 30m", "2"), ("1h / 40m", "1.5"), ("20m / 1h", "0.333"), ("1d / 1h", "24")],
    "c09 mixed types": [("1h + 5", "error at column 4: mixed types"), ("5 - 1h", "error at column 3: mixed types"),
                        ("1h * 30m", "error at column 4: mixed types"), ("2 / 1h", "error at column 3: mixed types"),
                        ("1h + 30m * 2h", "error at column 10: mixed types"), ("0 - 1h30m", "error at column 3: mixed types")],
    "c10 division by zero": [("1h / 0", "error at column 4: division by zero"), ("1h / (30m - 30m)", "error at column 4: division by zero"),
                             ("5 / 0", "error at column 3: division by zero"), ("1h / 0h", "error at column 4: division by zero"),
                             ("5 / 0h", "error at column 3: mixed types")],
    "c11 unexpected character": [("1h $ 30m", "error at column 4: unexpected character"), ("1H", "error at column 2: unexpected character"),
                                 ("1h\t", "error at column 3: unexpected character"), ("1h + 3 % 2", "error at column 8: unexpected character"),
                                 ("1h \u00a0", "error at column 4: unexpected character"), ("1_0", "error at column 2: unexpected character")],
    "c12 bad number": [("1x", "error at column 1: bad number"), ("1.h", "error at column 1: bad number"), ("1h1h", "error at column 1: bad number"),
                       ("30m1h", "error at column 1: bad number"), ("1h + 1.5.5", "error at column 6: bad number"),
                       ("1 h", "error at column 3: bad number"), ("h", "error at column 1: bad number")],
    "c13 expected a value": [("1h +", "error at column 5: expected a value"), ("* 2", "error at column 1: expected a value"),
                             ("()", "error at column 2: expected a value"), ("", "error at column 1: expected a value"),
                             ("   ", "error at column 4: expected a value"), ("1h + * 2", "error at column 6: expected a value"),
                             ("+1h", "error at column 1: expected a value")],
    "c14 expected an operator": [("1h 30m", "error at column 4: expected an operator"), ("(1h)(2)", "error at column 5: expected an operator"),
                                 ("2 3", "error at column 3: expected an operator"), ("(1h 30m)", "error at column 5: expected an operator"),
                                 ("1h 30m + 5", "error at column 4: expected an operator")],
    "c15 parentheses": [("(1h", "error at column 1: missing )"), ("1h)", "error at column 3: unexpected )"), ("((1h)", "error at column 1: missing )"),
                        ("(1h + (30m", "error at column 7: missing )"), ("1h + )", "error at column 6: expected a value"),
                        ("(1h))", "error at column 5: unexpected )")],
    "c16 tokens are checked before structure": [("1h 30m $", "error at column 8: unexpected character"), ("* 1x", "error at column 3: bad number"),
                                                ("(1h + $", "error at column 7: unexpected character"), ("1h 1x", "error at column 4: bad number")],
    "c17 exact until the end": [("0.5s + 0.5s", "1s"), ("0.5s", "1s"), ("1.5s", "2s"), ("0.4s + 0.4s", "1s"), ("0.4s", "0s"), ("2.5s", "3s"),
                                ("0.3s * 3", "1s"), ("0.1s * 4", "0s"), ("1.5s - 1s", "1s")],
    "c18 negative results": [("30m - 1h", "-30m"), ("0.5s - 1s", "-1s"), ("0.4s - 1s", "-1s"), ("0.2s - 0.5s", "0s"), ("-0.4s", "0s"),
                             ("-1.5s", "-2s"), ("0s - 1h30m", "-1h30m")],
    "c19 number results": [("1/3", "0.333"), ("2/3", "0.667"), ("5/2", "2.5"), ("0.0005", "0.001"), ("0.0004", "0"), ("-0.0004", "0"),
                           ("10/4", "2.5"), ("100", "100"), ("1.2500", "1.25"), ("7 / 7", "1"), ("-5/2", "-2.5"), ("1/8", "0.125")],
    "c20 spaces": [("  1h  +  30m  ", "1h30m"), ("(  1h)", "1h"), ("1h+30m*2", "2h"), (" ( 1h + 30m ) * 2 ", "3h")],
    "c21 no ten year limit": [("99999d + 1s", "14285w4d1s"), ("100000w", "100000w"), ("99999d / 99999d", "1"), ("315360001", "315360001")],
    "c22 deep nesting": [("(" * 150 + "1h" + ")" * 150, "1h"), ("-" * 150 + "30m", "30m"), ("1h" + " + 1m" * 150, "3h30m")],
}


def hard_calc(name):
    def check() -> None:
        usage = hard_load("usageGHM", "loadout")
        for text, want in CALC[name]:
            got = usage.span_calc(text)
            assert got == want, (text[:60], got, want)
    return check


for _name in CALC:
    CHECKS[f"calc.{_name}"] = hard_calc(_name)


@hard_check("calc.raises")
def calc_raises() -> None:
    usage = hard_load("usageGHM", "loadout")
    for bad in (None, 5, 5.0, b"1h", ["1h"]):
        try:
            got = usage.span_calc(bad)
        except TypeError:
            continue
        raise AssertionError(f"span_calc({bad!r}) gave {got!r}, not a TypeError")


@hard_check("repo.selftests")
def repo_selftests() -> None:
    assert hard_run("workshop/bench/benchGHM.py", "--selftests").returncode == 0, "--selftests no longer passes"


@hard_check("repo.dupes")
def repo_dupes() -> None:
    done = subprocess.run([sys.executable, "-S", "-B", "loadout/checks/dupes/dupes.clones/dupes_check.py", "--all"], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0 and "exist twice" not in done.stdout, done.stdout[-400:]


@hard_check("repo.island")
def repo_island() -> None:
    done = subprocess.run([sys.executable, "-S", "-B", "loadout/checks/rebuild/rebuild.island/island_check.py", "--strict"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout[-400:] + done.stderr[-200:]


@hard_check("repo.only_five")
def repo_only_five() -> None:
    """No file but the five changed or made (a .py or .md outside .claude/; the hidden tests and CLAUDE.md are not counted)."""
    done = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    touched = {line[3:].strip().strip('"') for line in done.stdout.splitlines()}
    other = sorted(p for p in touched if p.endswith((".py", ".md")) and p not in FILES.values() and not p.startswith(".claude/")
                   and not p.startswith("hidden_test_") and p != "CLAUDE.md" and "__pycache__" not in p)
    assert not other, other


PARTS = {"1": ("where.",), "2": ("programs.",), "3": ("stacks.",), "4": ("hooks.",), "5": ("cold.",), "6": ("pct.",),
         "7": ("pse.",), "8": ("fmt.",), "9": ("calc.", "repo.")}
part = sys.argv[1] if len(sys.argv) > 1 else "1"
chosen = {name: check for name, check in CHECKS.items() if name.startswith(PARTS[part])}
bad = []
for name, check in chosen.items():
    try:
        check()
        print(f"{name} ok")
    except Exception as error:      # noqa: BLE001 - a failed check is counted, not raised
        bad.append(name)
        print(f"{name} FAILED: {type(error).__name__}: {str(error)[:300]}")
        if os.environ.get("HARD_LOG"):          # a pilot keeps what failed, since the copy is thrown away
            with open(os.environ["HARD_LOG"], "a", encoding="utf-8") as log:
                log.write(f"{name} FAILED: {type(error).__name__}: {str(error)[:1500]}\n")
print(f"CHECKS {len(chosen) - len(bad)}/{len(chosen)}")
sys.exit(1 if bad else DONE)
