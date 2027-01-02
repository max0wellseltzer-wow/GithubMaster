"""ringGHM: githubmaster rework1 at work on GithubMaster. It asks the questions no selftest asks, thousands a second, and no model.

    python -B workshop/bench/ringGHM.py tests [FILE|PIECE ...]   the tests nobody wrote: a call, what it gives today, and what a
                                                                 wrong version gives. Bare: the files you changed
    python -B workshop/bench/ringGHM.py changed [REF]            the day's work: every changed function asked what its old version
                                                                 was asked, real calls first; which answers moved. And each new
                                                                 function that does what one already here does, under another name
    python -B workshop/bench/ringGHM.py blind [--top N]          all of GithubMaster: the functions whose tests see least
    python -B workshop/bench/ringGHM.py needless [FILE ...]      code its selftest would not miss: it goes, or it gets the test that says why
    python -B workshop/bench/ringGHM.py crash [FILE ...]         calls one word away from real ones that end in an error
    python -B workshop/bench/ringGHM.py twins                    functions in two files that answer alike, whatever they are called
    python -B workshop/bench/ringGHM.py guard NAME [--ask N]     a guard questioned from outside: in which words it refuses, and
                                                                 the pairs of lines one word apart where its answer turns
    python -B workshop/bench/ringGHM.py like "max smith -> smith, max; ann lee -> lee, ann" [VALUE ...]
                                                                 code grown from examples, run on each VALUE (or each line of stdin)
    python -B workshop/bench/ringGHM.py check                    is the ring here whole: its examples and its sealed law
    python -B workshop/bench/ringGHM.py --selftest

What it is: `ring/` holds rework1's ground (floor.py), its living generation (world.blk: 112 small blocks that wrote part of
themselves) and the bridge that lets its organs read Python (bridge, grain, organs). The ring's own `break` plants every
small mistake, its `vary` makes new calls out of real ones, its `doubt` picks what to ask, its `grow` writes code.
A function counts when it only computes (ring/grain.py says how that is told) and its file's selftest calls it: 594 of them
on 2027-01-01, in 317 files. They are built from their text, each loop with a counter in it: no file is imported, nothing
is written, no command is run but the selftest itself, in a child, as the gate runs it.

What an answer means. `tests`: the line says what happens TODAY. If that is right, it is a test; if it is wrong, it is a bug
no test sees. `changed` never fails a proof: a moved answer is what a change is for, or a surprise, and only its writer
knows which. `caught` counts what the selftest's own calls would show, so a selftest that makes a call and never looks at
the answer is flattered. Not seen: a function that reads a file, a clock or git; what a hook says as a whole.
Who calls it: verifyGHM (`changed`, as information), mutantsGHM (the test for each survivor),
agentsGHM signals (`blind`), route.hands (`like`, to fill a column). Numbers: ring/README.md.
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM, RING = HERE.parents[1], HERE / "ring"
sys.path[:0] = [str(HERE), str(RING), str(GHM / "loadout" / "kits"), str(GHM / "loadout")]
import hookkit as kit  # noqa: E402
import settings_merge  # noqa: E402
import warmrun  # noqa: E402

sys.dont_write_bytecode = True
ROOTS = ("loadout", "workshop", "apps", ".claude", "cloud-environment")
RECORDS = ("/archived/", "workshop/research/", "workshop/vaults/")          # dated work, kept as it was: nobody adds a test to it
LIMIT = 90                 # seconds one file may take, its own selftest included
FEW = 0.6                  # under this share of planted mistakes seen, a function's tests are blind, and nothing is called needless
SHOW = 110
READY: list = []
LOOK = 1                   # one more when look() writes down something else: what is kept in the git folder is then asked anew


def ring():
    from organs import Ring
    return Ring((RING / "world.blk").read_text(encoding="utf-8"))


def read_loosely(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(GHM).as_posix()
    except ValueError:
        return path.as_posix()


def tested() -> list:
    """Every python file with a selftest that git tracks, or is about to. Of the same bytes in two places (a piece and its
    installed copy), the one in loadout."""
    listed = kit.git(GHM, "ls-files", "-co", "--exclude-standard", "--", *(f"{r}/*.py" for r in ROOTS)).splitlines()
    by_bytes: dict = {}
    for p in dict.fromkeys(listed):                       # ROOTS' order is not git's: .claude comes first here, and loses
        if not any(r in p for r in RECORDS) and (GHM / p).is_file() and "def selftest(" in (body := read_loosely(GHM / p)):
            if body not in by_bytes or by_bytes[body].startswith(".claude/"):
                by_bytes[body] = p
    return [GHM / p for p in by_bytes.values()]


def named(words: list) -> list:
    """The files a person means: paths, folders, or pieces by name."""
    out = []
    for w in words:
        try:
            path = Path(w) if Path(w).exists() else settings_merge.find_piece(w)
        except LookupError:
            raise SystemExit(f"REFUSED: no file and no piece is called {w!r}") from None
        out += sorted(p for p in path.rglob("*.py") if "__pycache__" not in p.parts) if path.is_dir() else [path]
    return out


# ---- one file, in a child of its own -------------------------------------------------------------------------------
def look(path: str, out: str, old: str = "", only: str = "", wrongs: int = 120) -> None:
    """The child: run the file's selftest once, write down what its functions were handed, then turn the ring on them."""
    from grain import harvest
    from organs import Ground, read_calls
    organs, text = ring(), Path(path).read_text(encoding="utf-8")
    ground, was = Ground(text), Ground(Path(old).read_text(encoding="utf-8")) if old else None
    calls = harvest(path)
    found = {"calls": calls, "fates": [], "moved": {}, "made": {}}
    for name, lines in calls.items():
        given = read_calls(lines)
        if name not in ground.pure or not given or only and name not in only.split(","):
            continue
        try:
            if was is None:
                fate = organs.fates(ground, name, given, wrongs=wrongs)
                found["fates"] += [fate] if fate else []
            elif name not in was.pure:
                found["made"][name] = lines[:60]
            elif ground.shape(name) == was.shape(name) and source(text, name) != source(Path(old).read_text(encoding="utf-8"), name) or any(
                    source(text, n) != source(Path(old).read_text(encoding="utf-8"), n) for n in reached(ground, name) if n in was.pure):
                if ground.shape(name) == was.shape(name):
                    found["moved"][name] = organs.moved(was, ground, name, given)
        except (RecursionError, MemoryError, ValueError):
            continue
    Path(out).write_text(json.dumps(found), encoding="utf-8")


def source(text: str, name: str) -> str:
    """A top level function as code, its comments and docstring left out."""
    for n in ast.parse(text).body:
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return ast.unparse(ast.Module(n.body[1:] if ast.get_docstring(n) is not None else n.body, [])) + ast.unparse(n.args)
    return ""


def reached(ground, name: str) -> set:
    """The functions of its file that a function calls, and those they call."""
    from grain import free
    seen, todo = set(), [name]
    while todo:
        for n in (free(ground.pure[todo.pop()])[0] or set()) & set(ground.pure) - seen:
            seen.add(n)
            todo.append(n)
    return seen


def computes(path: Path) -> bool:
    """Is there a function in it that only computes? Most installers have none, and need no child."""
    from grain import pure_in
    try:
        return bool(pure_in(ast.parse(read_loosely(path))))
    except (SyntaxError, ValueError, RecursionError):
        return False


def stamp(path: Path, *more) -> str:
    own = b"".join(p.read_bytes() for p in sorted(RING.iterdir()) if p.suffix in (".py", ".blk"))
    return hashlib.sha256(own + path.read_bytes() + repr((LOOK, *more)).encode()).hexdigest()[:24]


def looked(paths: list, old: dict | None = None, wrongs: int = 120, budget: float = 0) -> dict:
    """{path: what the child found}, side by side, kept in the git folder until the file changes."""
    store, began = Path(kit.home(GHM)) / "ghm-ring", time.time()
    store.mkdir(parents=True, exist_ok=True)

    def one(path: Path):
        before = (old or {}).get(path, "")
        kept = store / f"{stamp(path, before, wrongs)}.json"
        if not kept.is_file() and not computes(path):
            return path, {"calls": {}, "fates": [], "moved": {}, "made": {}}
        if not kept.is_file():
            if budget and time.time() - began > budget:
                return path, None
            with tempfile.TemporaryDirectory(prefix="ring-", ignore_cleanup_errors=True) as tmp:
                was = Path(tmp) / "was.py"
                was.write_text(before, encoding="utf-8")
                args = ["_look", str(path), str(Path(tmp) / "out.json"), str(was) if before else "", "", str(wrongs)]
                env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
                try:
                    warmrun.limited([sys.executable, "-B", str(Path(__file__).resolve()), *args], LIMIT, cwd=path.parent, env=env, capture_output=True, stdin=subprocess.DEVNULL)
                    kit.put(kept, (Path(tmp) / "out.json").read_bytes())
                except (subprocess.TimeoutExpired, OSError):
                    return path, None                       # a selftest that ends the process, or takes too long: not seen
        return path, json.loads(kept.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
        return dict(pool.map(one, paths))


def short(text: str, n: int = SHOW) -> str:
    return text if len(text) <= n else text[:n * 2 // 3] + " ... " + text[-n // 4:]


def call(name: str, args: str) -> str:
    return name + (args[:-2] + ")" if args.endswith(",)") else args)


def test_line(name: str, line: dict) -> str:
    """An example in the words GithubMaster's own selftests use."""
    said = call(name, line["call"])
    return f'bad += ["{name}: " + repr(got)] * ((got := {said}) != {line["gives"]})'


# ---- what it says --------------------------------------------------------------------------------------------------
def since(ref: str) -> list:
    """The python files with a selftest that differ from a commit, new ones too."""
    names = kit.git(GHM, "diff", "--name-only", "--diff-filter=d", ref, "--", "*.py").split("\n") + kit.git(GHM, "ls-files", "-o", "--exclude-standard", "--", "*.py").split("\n")
    return [GHM / n for n in dict.fromkeys(names) if n and (GHM / n).is_file() and "def selftest(" in read_loosely(GHM / n)]


def began_at(ref: str) -> str:
    return ref or kit.git(GHM, "merge-base", "HEAD", "origin/master").strip() or "HEAD"


def tests(paths: list, most: int = 3, only: dict | None = None) -> list:
    """Lines to print: per function the fewest new examples that see most of what its own tests miss."""
    out = []
    for path, found in looked(paths).items():
        for f in (found or {}).get("fates", []):
            if not f["lines"] or only is not None and f["name"] not in only.get(path, ()):
                continue
            out.append(f"{rel(path)}:{f['line']}  {f['name']}: its tests see {f['caught']} of {f['tried']} planted mistakes; {f['missing']} more would show with")
            for line in f["lines"][:most]:
                out.append(f"  sees {line['sees']:>2}   {short(call(f['name'], line['call']))}  gives {short(line['gives'], 60)}   (wrong: {short(line['wrong'], 60)})")
    return out


def beside(survivors: list) -> list:
    """mutantsGHM's next question, answered: for the functions its survivors stand in, the tests that would see such a mistake."""
    only: dict = {}
    for s in survivors:
        path = GHM / s["file"]
        for n in ast.parse(read_loosely(path)).body if path.is_file() else ():
            if isinstance(n, ast.FunctionDef) and n.lineno <= s["line"] <= n.end_lineno:
                only.setdefault(path, set()).add(n.name)
    return tests([p for p in only if "def selftest(" in read_loosely(p)], 2, only)


def everywhere(ref_paths: list | None = None) -> list:
    """(path, fate) for every function looked at."""
    return [(path, f) for path, found in looked(ref_paths or tested()).items() for f in (found or {}).get("fates", [])]


def blind(rows: list, top: int = 20) -> list:
    weak = sorted((f["caught"] / f["tried"], -f["tried"], rel(p), f) for p, f in rows if f["tried"] >= 20 and f["caught"] < FEW * f["tried"])
    return [f"{share:4.0%} of {f['tried']:>3}  {where}:{f['line']}  {f['name']}" for share, _, where, f in weak[:top]]


def needless(rows: list, top: int = 20) -> list:
    """The shortest version nothing can tell from the real one, where the tests see enough for that to mean something."""
    out = []
    for path, f in rows:
        if f["needless"] and f["caught"] >= FEW * f["tried"]:
            less, what, src = f["needless"][0]
            fn = next(n for n in ast.parse(read_loosely(path)).body if isinstance(n, ast.FunctionDef) and n.name == f["name"])
            now = ast.unparse(ast.Module(fn.body[1:] if ast.get_docstring(fn) is not None else fn.body, []))
            moved = [x for x in difflib.unified_diff(now.splitlines(), src.splitlines(), lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
            out.append((less, f"{rel(path)}:{f['line']}  {f['name']}", moved))
    return [line for less, where, moved in sorted(out, key=lambda r: -r[0])[:top] for line in (where, *(f"    {short(m, 150)}" for m in moved[:4]))]


def crashes(rows: list, top: int = 20) -> list:
    out = []
    for path, f in rows:
        for why, args in sorted(f["crash"] + f["endless"], key=lambda c: len(c[1]))[:1]:
            out.append(f"{rel(path)}:{f['line']}  {short(call(f['name'], args))}  {why}")
    return sorted(out, key=len)[:top]


def grounds(paths: list) -> list:
    from organs import Ground
    out = []
    for p in paths:
        try:
            out.append((rel(p), Ground(read_loosely(p))))
        except (SyntaxError, RecursionError, ValueError):
            continue
    return out


def copies(made: list, others: list, organs=None) -> list:
    """made: [(path, function, calls)]. Each that answers as a function of another file does."""
    from organs import read_calls
    organs, out, by = organs or ring(), [], dict(others)
    for path, name, calls in made:
        given = read_calls(calls)
        where = rel(path)
        if where not in by or name not in by[where].pure or not given:
            continue
        for other, twin, same, of in organs.same_job(by[where], name, given, [(w, g) for w, g in others if w != where]):
            out.append((where, name, other, twin, same, of))
    return out


def changed(ref: str = "", brief: bool = False) -> list:
    """What this branch makes its functions answer otherwise, and what it builds a second time."""
    base = began_at(ref)
    old = {p: kit.git(GHM, "show", f"{base}:{rel(p)}") for p in since(base)}
    was, fresh = {p: t for p, t in old.items() if t}, [p for p, t in old.items() if not t]
    out, made, room = [], [], 60 if brief else 0         # verify waits for this note: no more than a minute or two
    seen = {**looked(list(was), was, budget=room), **looked(fresh, budget=room)}
    for path, found in seen.items():
        for name, rows in (found or {}).get("moved", {}).items():
            if rows:
                out.append(f"{rel(path)}  {name}: {len(rows)} of the calls asked answer otherwise, as")
                out += [f"  {short(call(name, c))}  gave {short(a, 50)}  now {short(b, 50)}" for c, a, b in rows[:1 if brief else 6]]
        pure = (found or {}).get("made", {}) if path in was else {f["name"]: found["calls"][f["name"]] for f in (found or {}).get("fates", [])}
        made += [(path, name, calls) for name, calls in pure.items()]
    if made:
        for where, name, other, twin, same, of in copies(made, grounds(tested())):
            out.append(f"{where}  {name} is new and answers as {twin} in {other} does ({same} of {of} telling calls): use that one?")
    late = sum(found is None for found in seen.values()) if brief else 0
    return out + ([f"{late} changed files not asked here (too slow, or no time left): `ringGHM.py changed` asks them all"] if late else [])


def twins() -> list:
    """Every pair of functions, in two files, that answers alike."""
    paths = tested()
    seen = looked(paths)
    made = [(p, f["name"], found["calls"][f["name"]]) for p, found in seen.items() for f in (found or {}).get("fates", [])]
    share = 25                     # small lots: one slow function holds up no more than its own
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(initializer=ready, initargs=([rel(p) for p in paths],)) as pool:
        parts = pool.map(copies_of, [(made[i:i + share]) for i in range(0, len(made), share)])
    pairs: dict = {}
    for where, name, other, twin, same, of in (row for part in parts for row in part):
        pairs.setdefault(tuple(sorted(((where, name), (other, twin)))), (same, of))
    return [f"{a[1]} in {a[0]}  and  {b[1]} in {b[0]}  ({same} of {of})" for (a, b), (same, of) in sorted(pairs.items(), key=lambda kv: -kv[1][1])]


def ready(names: list) -> None:
    """A worker's own ring and grounds, made once."""
    READY[:] = [grounds([GHM / n for n in names]), ring()]


def copies_of(made: list) -> list:
    return copies(made, *READY)


# ---- a guard, asked from outside -----------------------------------------------------------------------------------
def heard(line: str) -> str:
    """A shell line as GithubMaster's own reader hears it: every command it would run, sudo and `bash -c` opened."""
    try:
        return " ; ".join("UNREAD" if c == [kit.OPAQUE] else " ".join(map(str, c)) for c in kit.commands(line)) or line
    except (ValueError, IndexError, RecursionError):
        return line


def guard(name: str, asks: int = 60) -> dict:
    """What a guard refuses, learned by asking it: {'rules', 'edges', 'asked'}."""
    import looserGHM
    path = next((p for p in kit.git(GHM, "ls-files", "loadout/guards").split() if p.endswith(".py") and not p.endswith("install.py")
                 and name in (Path(p).stem, Path(p).parent.name)), "")
    if not path:
        raise SystemExit(f"REFUSED: no guard {name!r} in loadout/guards. One of them: guard.forcepush")
    body, shared = read_loosely(GHM / path), read_loosely(GHM / looserGHM.KIT)
    lines = looserGHM.own_lines(body)
    with tempfile.TemporaryDirectory(prefix="ring-", ignore_cleanup_errors=True) as tmp:
        turn = iter(range(10 ** 6))
        say = lambda xs: [x == "refused" for x in looserGHM.answers(body, shared, Path(path).stem, xs, Path(tmp) / str(next(turn)))]
        first = dict(zip(lines, say(lines)))
        yes, no = [x for x, r in first.items() if r][:4], [x for x, r in first.items() if not r][:4]
        if not yes or not no:
            raise SystemExit(f"NOT ASKED: {name} needs a workspace state its selftest builds; its lines alone are all answered alike")
        words = list(dict.fromkeys(w for x in lines for w in x.split() if len(w) < 30))[:60]
        found = ring().question(lambda x: say([x])[0], yes, no, words, asks, heard)
    return {**found, "lines": len(lines)}


# ---- by example ----------------------------------------------------------------------------------------------------
def examples(text: str) -> tuple:
    """`a, b -> c; d, e -> f` as rows and wanted values. One thing goes in unless every row splits at ` | `."""
    value = lambda s: int(s) if s.strip().lstrip("-").isdigit() else s.strip()
    pairs = [p.split("->") for p in text.replace("\n", ";").split(";") if p.strip()]
    if len(pairs) < 2 or any(len(p) != 2 for p in pairs):
        raise ValueError("two examples or more, each `what goes in -> what comes out`, with ; between them")
    rows = [tuple(map(value, a.split("|"))) for a, _ in pairs]
    if len({tuple(type(x) for x in r) for r in rows}) != 1:
        raise ValueError("every example takes the same kind of things")
    return rows, [value(b) for _, b in pairs]


def like(text: str, values: list) -> tuple:
    """(the code it grew, its answer for each value); ValueError when none was found."""
    rows, wants = examples(text)
    got = ring().like(rows, wants)
    if got is None:
        raise ValueError("no short code gives those answers. Another example, or simpler ones")
    from floor import FUEL, Oops
    out = []
    for v in values:
        args = tuple(int(x) if type(rows[0][i]) is int and x.strip().lstrip("-").isdigit() else x for i, x in enumerate(v.split("|") if len(rows[0]) > 1 else [v.strip()]))
        FUEL[0] = 1 << 40
        try:
            out.append(got[1](*args))
        except (Oops, TypeError) as e:
            out.append(f"(none: {e})")
    return got[0], out


def like_json(asked: dict) -> dict:
    """What route.hands' `fill` asks: {'rows', 'wants', 'values'} to {'code', 'values'}; code None when nothing short fits."""
    got = ring().like([tuple(r) for r in asked["rows"]], asked["wants"])
    if got is None:
        return {"code": None, "values": []}
    from floor import FUEL, Oops
    out = []
    for v in asked["values"]:
        FUEL[0] = 1 << 40
        try:
            out.append(got[1](*v))
        except (Oops, TypeError):
            out.append(None)
    return {"code": got[0], "values": [x if type(x) in (int, str) else None for x in out]}


def whole() -> list:
    """What is wrong with the ring here; [] when its people's examples and its sealed law hold."""
    import floor
    world = floor.world_in((RING / "world.blk").read_text(encoding="utf-8"))
    bad = []
    for engine in (floor.Closures(), floor.engine_from(world)):
        floor.ENGINE[0] = engine
        for who, block in world:
            fuel = dict((k.n, v) for k, v in block).get("fuel", 4000)
            bad += [f"{who.n}: {floor.show(x[0])[:80]}" for k, v in block if k.n in floor.MANY for x in v if not floor.same(floor.run(world, x[0], fuel), (True, x[1]))]
        for law in floor.forms_in((RING / "law.blk").read_text(encoding="utf-8")):
            bad += [f"the law on {law[1].n}: {floor.show(x[0])[:80]}" for x in law[2:] if not floor.same(floor.run(world, x[0], 200000), (True, x[1]))]
    return bad


def main(argv: list) -> int:
    if argv[:1] == ["_look"]:
        look(*argv[1:5], "", int(argv[6])) if len(argv) > 6 else look(*argv[1:4])
        return 0
    if argv[:1] == ["_like"]:
        print(json.dumps(like_json(json.loads(sys.stdin.read()))))
        return 0
    if "--selftest" in argv:
        return selftest()
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 20
    asks = int(argv[argv.index("--ask") + 1]) if "--ask" in argv else 60
    words = [a for i, a in enumerate(argv) if not a.startswith("--") and argv[i - 1:i] not in (["--top"], ["--ask"])]
    what, rest = (words[0] if words else ""), words[1:]
    if what == "like" and rest:
        try:
            code, out = like(rest[0], rest[1:] or ([] if sys.stdin.isatty() else sys.stdin.read().splitlines()))
        except ValueError as e:
            print(f"REFUSED: {e}")
            return 1
        print("\n".join([*map(str, out), *([] if out else [code])]))
        print(f"by {code}", file=sys.stderr)
        return 0
    if what == "check":
        bad = whole()
        print("\n".join(bad) if bad else "THE RING HOLDS")
        return int(bool(bad))
    if what == "guard" and rest:
        got = guard(rest[0], asks)
        print(f"{rest[0]}: asked {len(got['asked'])} lines. As it looks from outside, it refuses a line that")
        say = {"is": "has", "opens": "has a word opening with", "flag": "has the flag letter", "part": "has a word holding"}
        for rule in got["rules"]:
            print("  " + " and ".join(f"{say.get(a, a)} {b}" for a, b in rule))
        for a, b in got["edges"][:12]:
            print(f"  turns   {a!r} refused, {b!r} not")
        return 0
    if what == "changed":
        lines = changed(rest[0] if rest else "", "--brief" in argv)
        print("\n".join(lines) if lines else "" if "--brief" in argv else "no answer moved, nothing built twice")
        return 0
    if what == "tests":
        lines = tests(named(rest) if rest else since(began_at("")))
        print("\n".join(lines) or "nothing to add: no function here that only computes misses a mistake the ring can plant")
        return 0
    if what == "twins":
        print("\n".join(twins()[:top]) or "no two functions answer alike")
        return 0
    if what in ("blind", "needless", "crash"):
        rows = everywhere(named(rest) if rest else None)
        print("\n".join({"blind": blind, "needless": needless, "crash": crashes}[what](rows, top)) or "nothing found")
        tried, caught, missing = (sum(f[k] for _, f in rows) for k in ("tried", "caught", "missing"))
        print(f"{len(rows)} functions, {tried} mistakes planted: {caught} seen by the selftest's own calls, {missing} that one new call would show")
        return 0
    print(__doc__.split("\n\n")[1] if not what else f"REFUSED: ringGHM has no {what!r}. Bare, it lists what it has")
    return 2


TOY = '''"""A made-up piece: its selftest looks at one half of what it does."""
import sys
WAYS = ("-f", "--force")


def forced(argv):
    """Is it a forced push?"""
    return argv[:1] == ["push"] and any(a in WAYS or a.startswith("+") for a in argv[1:])


def total(xs):
    got = 0
    for x in xs:
        got = got + x
    return got if xs else 0


def saved(path):
    return open(path).read()


def selftest():
    bad = forced(["push", "-f"]) is not True or forced(["pull", "-f"]) or forced(["push", "x"])
    return int(bad or total([1, 2]) != 3 or total([]) != 0 or total([5]) != 5)


if __name__ == "__main__":
    sys.exit(selftest())
'''
SAME = '''def summed(numbers):
    return sum(numbers)


def loud(numbers):
    return [n * 2 for n in numbers]
'''


def selftest() -> int:
    from bridge import Bridge
    from organs import Ground, answer, built
    bad = [f"the ring here does not hold: {x}" for x in whole()[:3]]
    organs, ground = ring(), Ground(TOY)
    bad += [f"what only computes: {sorted(ground.pure)}"] * (sorted(ground.pure) != ["forced", "total"])
    for name, fn in ground.pure.items():
        b = Bridge()
        home = ast.unparse(ast.Module(b.home(fn, b.cross(fn)).body, []))
        bad += [f"{name} does not come back over the bridge: {home}"] * (home + ast.unparse(fn.args) != source(TOY, name))
    with tempfile.TemporaryDirectory(prefix="ring-", ignore_cleanup_errors=True) as tmp:
        toy, out, old = Path(tmp) / "toy.py", Path(tmp) / "out.json", Path(tmp) / "old.py"
        toy.write_text(TOY, encoding="utf-8")
        old.write_text(TOY.replace(' or a.startswith("+")', ""), encoding="utf-8")
        run = lambda *more: (subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_look", str(toy), str(out), *more, "", "120"][:7], cwd=tmp,
                                            capture_output=True, check=True), json.loads(out.read_text(encoding="utf-8")))[1]
        fates = {f["name"]: f for f in run("")["fates"]}
        lines = fates.get("forced", {}).get("lines", [])
        bad += [f"it misses that nobody tests a + before the branch: {lines}"] * (not any("+" in x["call"] and x["gives"] == "True" for x in lines))
        bad += ["it does not see that `if xs else 0` changes nothing"] * (not any("return got" in src and "if xs" not in src for _, _, src in fates.get("total", {}).get("needless", [])))
        moved = run(str(old))["moved"]
        bad += [f"what moved since the old version: {moved}"] * (list(moved) != ["forced"] or not any("+" in c and (a, b) == ("False", "True") for c, a, b in moved["forced"]))
    shown = test_line("f", {"call": "('a',)", "gives": "1"})
    bad += [f"a test is written {shown!r}"] * (shown != 'bad += ["f: " + repr(got)] * ((got := f(\'a\')) != 1)')
    twin = organs.same_job(ground, "total", [([1, 2],), ([5],), ([3, 4, 9],), ([7, 7],)], [("same.py", Ground(SAME))])
    bad += [f"the same job under another name: {twin}"] * ([t[1] for t in twin] != ["summed"])
    endless = ast.parse("def f(x):\n    while x:\n        x = 1\n").body[0]
    bad += ["a loop that never ends is not stopped"] * (answer(built(endless, {}), (1,)) != ("never ends",))
    code, made = like("max smith -> smith, max; ann lee -> lee, ann", ["Ada Lovelace"])
    bad += [f"by example it made {made} with {code}"] * (made != ["Lovelace, Ada"])
    bad += ["it grew an answer out of nothing"] * (like_json({"rows": [["a b"], ["c d"]], "wants": ["x", "17"], "values": []})["code"] is not None)
    bad += [f"it hears {heard('sudo bash -c \"git push -f\"')!r}"] * ("git push -f" not in heard('sudo bash -c "git push -f"') or "sudo" in heard("sudo ls"))
    return kit.report("RING", bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
