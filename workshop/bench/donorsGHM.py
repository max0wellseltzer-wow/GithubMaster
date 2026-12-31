"""donorsGHM: before a piece is deleted for good, its best trick and the tests only it passes find a home, or are let go in words.

    python -B workshop/bench/donorsGHM.py [--dying]      what this work deletes (against the main branch): exit 1 while an organ
                                                         has neither a home nor a word
    python -B workshop/bench/donorsGHM.py NAME           what a living piece alone holds, and who could carry it
    python -B workshop/bench/donorsGHM.py --graves [N]   the N best tricks that died with a piece and live nowhere today
    python -B workshop/bench/donorsGHM.py --selftest

Nobody has to remember it. A shell command that deletes a piece config/renames.txt does not name is refused by the layout
guard as before, and the refusal now says what would die with it, so whoever decides sees the price. And the gate (benchGHM
--selftests, so every commit and CI) runs this check: no piece dies with an organ unsettled.
An organ is one of
    a trick   its longest function (LEAST statements or more) whose code lives nowhere else, names and texts set aside
              (planaria.py). Moved into a living file under any name it is found by its shape, and nothing need be written
    a test    a past mistake in incidents.txt that only this piece stops (antibodies.py). Settled when another piece stops it
What was changed on its way, or is not worth keeping, takes one line in config/organs.txt:
    piece.name | function -> path/of/file.py::function
    piece.name | function or mistake -> (let go) why, in a few words
Limits: it knows copied code, not the same idea written anew; longest is not always best, so it names two runners-up.
Cost: no model, no tokens unless a piece is dying; a gate where none is: one git diff.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "workshop" / "research" / "2026-12-23_strange-wave")]
import ghosts  # noqa: E402
import planaria  # noqa: E402
import scarsGHM  # noqa: E402

LEAST, SETTLED = 12, "config/organs.txt"
SKIP = ("/evals/", "/archive", "/install.py", "/.claude/", "/memory/", "/workshop/research/", "/plugins/", "/test_")   # planaria's


def marks(text: str) -> list[set]:
    """Per long function of a script, the attribute names in it: a copy has every one, so a file that lacks one has no copy."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    return [{a.attr for a in ast.walk(n) if isinstance(a, ast.Attribute)} for n in tree.body
            if isinstance(n, ast.FunctionDef) and sum(isinstance(x, ast.stmt) for x in ast.walk(n)) > LEAST]


def living(repo, like: list[set] | None = None) -> dict[str, set]:
    """{the shape of a function: the files here that hold it}; with `like`, only of files that could hold a copy of one of those."""
    out: dict[str, set] = {}
    for path in scarsGHM.git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "*.py").splitlines():
        if not any(s in f"/{path}" for s in SKIP) and (Path(repo) / path).is_file():
            text = (Path(repo) / path).read_text(encoding="utf-8", errors="replace")
            if like is not None and not any(all(word in text for word in one) for one in like):
                continue
            for _, what, _ in planaria.functions(text):
                out.setdefault(what, set()).add(path)
    return out


def sources(repo, home: str, commit: str) -> dict[str, str]:
    """A piece's scripts as a commit held them; its installer only when that is all there is."""
    paths = [p for p in scarsGHM.git(repo, "ls-tree", "-r", "--name-only", commit, "--", home + "/").splitlines() if p.endswith(".py") and "/evals/" not in p]
    scripts = [p for p in paths if not p.endswith("/install.py")]
    return {p: scarsGHM.git(repo, "show", f"{commit}:{p}") for p in scripts or paths}


def tricks(repo, home: str, commit: str, alive: dict[str, set]) -> list[tuple[str, int]]:
    """[(function, statements)] found nowhere outside the piece, the longest first."""
    own = [f for text in sources(repo, home, commit).values() for f in planaria.functions(text)]
    return sorted({(name, size) for name, what, size in own if size >= LEAST and not {p for p in alive.get(what, ()) if not p.startswith(home + "/")}},
                  key=lambda f: (-f[1], f[0]))


def dying(repo, base: str) -> dict[str, str]:
    """{piece: its folder} of pieces the base has and this work deletes. A piece that moved, or was renamed, has not died."""
    out = {}
    for line in scarsGHM.git(repo, "diff", "--name-status", "-M", base, "--", "loadout").splitlines():
        cols = line.split("\t")
        if cols[0] == "D" and cols[1].endswith("/install.py") and scarsGHM.unit(cols[1]) != cols[1] and not re.search(r"/(evals|archive)/", cols[1]):
            home = cols[1].rsplit("/", 1)[0]
            out[home.rsplit("/", 1)[1]] = home
    here = {p.parent.name for p in (Path(repo) / "loadout").rglob("install.py")} if out else set()
    return {n: h for n, h in out.items() if n not in here}


def settled(repo) -> dict[tuple[str, str], str]:
    path, out = Path(repo) / SETTLED, {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        name, bar, rest = line.partition(" | ")
        organ, arrow, to = rest.rpartition(" -> ")
        if bar and arrow and not line.startswith("#"):
            out[(name.strip(), organ.strip())] = to.strip()
    return out


def wrong(repo, to: str) -> str:
    """Why a line of organs.txt settles nothing, "" when it does."""
    if to.startswith("(let go)"):
        return "" if len(to.removeprefix("(let go)").split()) >= 3 else "say why it is let go, in three words or more"
    path, _, function = to.partition("::")
    try:
        tree = ast.parse((Path(repo) / path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return f"there is no Python file {path}"
    return "" if any(isinstance(n, ast.FunctionDef) and n.name == function for n in ast.walk(tree)) else f"{path} has no function {function or '(none named)'}"


def host(repo, name: str, home: str, commit: str) -> str:
    """The living piece whose own description is nearest to this one's, "" when none is near."""
    texts = {p.parent.name: f"{p.parent.name.replace('.', ' ')}. {ghosts.about(p.read_text(encoding='utf-8', errors='replace'))}"
             for p in (Path(repo) / "loadout").rglob("install.py") if "." in p.parent.name and not {"evals", "archive"} & set(p.parts)}
    texts[name] = f"{name.replace('.', ' ')}. {ghosts.about(scarsGHM.git(repo, 'show', f'{commit}:{home}/install.py'))}"
    vecs, _ = ghosts.vectors(texts)
    if name not in vecs:
        return ""
    near = max(((ghosts.cos(vecs[name], v), n) for n, v in vecs.items() if n != name), default=(0, ""))
    return near[1] if near[0] >= 0.1 else ""


def lost_stops(repo, names: dict[str, str], base: str) -> dict[str, list[str]]:
    """{dying piece: the past mistakes it alone stopped and nothing stops now}."""
    if not any(re.search(r"PreToolUse|permissions", "".join(sources(repo, h, base).values()) + scarsGHM.git(repo, "show", f"{base}:{h}/install.py")) for h in names.values()):
        return {}
    import json
    with tempfile.TemporaryDirectory(prefix="ghm-donor-", ignore_cleanup_errors=True) as tmp:
        now = scarsGHM.clone(repo, Path(tmp) / "now", base)
        scarsGHM.git(now, "read-tree", "-u", "--reset", scarsGHM.snapshot(repo))
        copies = [scarsGHM.clone(repo, Path(tmp) / "then", base), now]
        ask = lambda copy: subprocess.run([sys.executable, "-B", "workshop/research/2026-12-23_strange-wave/antibodies.py", "--json"],  # noqa: E731
                                          cwd=copy, capture_output=True, text=True, encoding="utf-8").stdout
        with ThreadPoolExecutor(2) as pool:
            try:
                then, today = (json.loads(got)["stops"] for got in pool.map(ask, copies))
            except (ValueError, KeyError):
                return {}
    return {n: got for n in names if (got := [what for what, by in then.items() if n in by and not today.get(what)])}


def unsettled(repo=ROOT, base: str = "", stops=lost_stops) -> list[str]:
    base = base or scarsGHM.where_it_left(repo)
    dead = dying(repo, base) if base else {}
    if not dead:
        return []
    alive, words, faults = living(repo), settled(repo), []
    lost = stops(repo, dead, base)
    for name, home in sorted(dead.items()):
        held = tricks(repo, home, base, alive)
        if held and not any((name, f) in words and not wrong(repo, words[(name, f)]) for f, _ in held[:3]):
            said = next((f" ({wrong(repo, words[(name, f)])})" for f, _ in held[:3] if (name, f) in words), "")
            first, near = held[0], host(repo, name, home, base)
            faults.append(f"{name} dies with {first[0]}() ({first[1]} statements), which lives nowhere else{said}. Move it"
                          + (f", say into {near}," if near else "") + f" or add to {SETTLED}: {name} | {first[0]} -> (let go) <why>"
                          + (f". Next best: {', '.join(f + '()' for f, _ in held[1:3])}, either will do instead" if held[1:] else ""))
        for what in lost.get(name, []):
            if (name, what) not in words or wrong(repo, words[(name, what)]):
                faults.append(f"{name} alone stopped a past mistake: {what}. Let another piece stop it, or add to {SETTLED}: {name} | {what} -> (let go) <why>")
    return faults


def in_short(name: str, repo=ROOT, home: str = "") -> str:
    """One clause for the guard's refusal and the blackout's report; "" when nothing is held alone."""
    home = home or next((p.parent.relative_to(repo).as_posix() for p in (Path(repo) / "loadout").rglob("install.py") if p.parent.name == name), "")
    like = [m for text in sources(repo, home, "HEAD").values() for m in marks(text)] if home else []
    held = tricks(repo, home, "HEAD", living(repo, like)) if home else []
    if not held:
        return ""
    near = host(repo, name, home, "HEAD")
    return f": it alone holds {', '.join(f'{f}() ({n} statements)' for f, n in held[:2])}" + (f"; nearest living piece: {near}" if near else "")


def graves(most: int) -> list[str]:
    alive, rows = living(ROOT), []
    for name, (path, commit, _) in ghosts.dead().items():
        for function, size in tricks(ROOT, path.rsplit("/", 1)[0], commit, alive)[:1]:
            rows.append((size, name, function, path.rsplit("/", 1)[0], commit))
    return [f"{size:4} statements  {name}: {function}()   git show {commit[:9]}^:{home}/" for size, name, function, home, commit in sorted(rows, reverse=True)[:most]]


def selftest() -> int:
    bad = []
    body = "def {}(rows):\n    out = []\n" + "".join(f"    for r in rows:\n        out.append(r * {n})\n" for n in range(6)) + "    return out\n"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"

        def put(rel, text):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8", newline="\n")

        def run(*args):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        put("loadout/kits/a/a.old/old.py", body.format("weigh"))
        put("loadout/kits/a/a.old/install.py", '"""Weigh each parcel and its label.\n"""\n')
        put("loadout/kits/a/a.near/near.py", "x = 1\n")
        put("loadout/kits/a/a.near/install.py", '"""Print a label for each parcel.\n"""\n')
        put("loadout/kits/a/a.far/install.py", '"""Count commits by weekday.\n"""\n')
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        for args in (("config", "user.name", "t"), ("config", "user.email", "t@example.invalid"), ("config", "core.autocrlf", "false"), ("config", "core.safecrlf", "false"), ("config", "commit.gpgsign", "false"),
                     ("config", "core.hooksPath", os.devnull), ("add", "-A"), ("commit", "-qm", "one"), ("checkout", "-qb", "work")):
            run(*args)
        none = lambda *_: {}  # noqa: E731
        bad += ["spoke with nothing dying"] * bool(unsettled(repo, stops=none))
        bad += [f"wrong price: {in_short('a.old', repo)}"] * ("weigh() (14 statements)" not in in_short("a.old", repo) or "a.near" not in in_short("a.old", repo))
        run("mv", "loadout/kits/a/a.old", "loadout/kits/a/a.new")
        bad += ["a renamed piece was called dead"] * bool(unsettled(repo, stops=none))
        run("reset", "-q", "--hard")
        run("rm", "-rq", "loadout/kits/a/a.old")
        got = unsettled(repo, stops=none)
        bad += [f"a dying trick was not named, or without a host: {got}"] * (len(got) != 1 or "weigh()" not in got[0] or "into a.near," not in got[0])
        put("loadout/kits/a/a.near/near.py", "x = 1\n" + body.format("scale").replace("rows", "items"))
        bad += ["a trick moved under another name was not found"] * bool(unsettled(repo, stops=none))
        put("loadout/kits/a/a.near/near.py", "x = 1\ndef scale(): pass\n")
        for line, fine in (("a.old | weigh -> (let go)", False), ("a.old | weigh -> (let go) the parcels are gone", True), ("a.old | weigh -> loadout/kits/a/a.near/near.py::nothing", False),
                           ("a.old | weigh -> loadout/kits/a/a.near/near.py::scale", True), ("a.old | other -> (let go) not its trick at all", False)):
            put(SETTLED, "# note -> x\n" + line + "\n")
            bad += [f"{line!r}: settled should be {fine}"] * (bool(unsettled(repo, stops=none)) == fine)
        put(SETTLED, "a.old | weigh -> (let go) the parcels are gone\n")
        lost = lambda *_: {"a.old": ["Bash: rm -rf /"]}  # noqa: E731
        bad += ["a mistake nothing stops any more was let through"] * (len(unsettled(repo, stops=lost)) != 1)
        put(SETTLED, "a.old | weigh -> (let go) the parcels are gone\na.old | Bash: rm -rf / -> (let go) the shell refuses it itself\n")
        bad += ["a mistake let go in words was held"] * bool(unsettled(repo, stops=lost))
    print("\n".join("  " + b for b in bad) + "\nDONORS FAILED" if bad else "DONORS OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    argv = [] if argv == ["--dying"] else argv           # the gate's own word for the bare check
    if argv[:1] == ["--graves"] and len(argv) < 3:
        print("\n".join(graves(int(argv[1]) if argv[1:] else 20)))
        return 0
    if len(argv) > 1 or argv and argv[0].startswith("-"):
        print(__doc__)
        return 2
    if argv:
        name = argv[0].replace("\\", "/").rstrip("/")
        print(f"{name.rsplit('/', 1)[-1]}{in_short(name.rsplit('/', 1)[-1]) or ': nothing here lives only in it'}")
        return 0
    faults = unsettled()
    print("\n".join(faults) or "no piece dies with an organ unsettled")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
