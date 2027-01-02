"""Check: the tests of what changed pass. Installed by lift.changed as .claude/hooks/changed_tests.py and run by the
gate (config/checks.txt) at session end (and before a commit only when gate.base --commits is installed too).
Standard library only.

    python changed_tests.py                   the files changed, new or deleted since the last commit, and the ones
                                              changed by commits not yet pushed (@{u}...HEAD, as the gate's Stop hook)
    python changed_tests.py --changed F ...   those files instead, to see what would run
    --dry                                     name the tests, run none

A test is a file named test_*.py among the files git lists (outside git: every file under the folder
but hidden folders and node_modules). It is run when it changed itself, or when it imports a changed file's module
by its name (`import land`, `from land import x`, `import pkg.land as L`, `from pkg import land, other`; a
package's __init__.py counts as the package's name), or a module that imports it, at any depth (not through a name
two files share). A changed conftest.py runs the tests under its folder; a changed pyproject.toml, pytest.ini,
tox.ini, setup.cfg, lock or requirements file runs them all. Only Python imports are read. The repo root is git's top folder,
never the current folder (outside git: the current folder). Paths come from git with -z, so non-ASCII names match. Each
test runs alone from the repo root: `python -m pytest -q <file>` when
pytest is there and collects a test in it, else `python <file>`. Exit 1 names each test that failed and the changed
file it imports, then only what fixing it needs: each failing test once with its message, the lines it failed at,
the count (pytest --tb=line), or a script's exception and its frame (brief_pytest, brief_script).
Run from GithubMaster's loadout/ with two tests or more, the pytest runs fork from loadout/warmrun.py's pytest server.
"""
from __future__ import annotations

import functools
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

FROM = re.compile(r"^\s*from\s+[\w.]+\s+import\s+(?:\(([^)]*)\)|([^\n#;]*))", re.M)
IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+(?:\s+as\s+\w+)?(?:\s*,\s*[\w.]+(?:\s+as\s+\w+)?)*))", re.M)
TAIL = 15
# a change to one of these can change what any test does
EVERY = re.compile(r"^(pyproject\.toml|setup\.cfg|pytest\.ini|tox\.ini|uv\.lock|poetry\.lock|Pipfile\.lock|requirements.*\.txt)$")


def git(*args: str, where: Path | None = None) -> list[str] | None:
    """git's -z output split on NUL (no quoting), or None when git fails or is missing."""
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=where or ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None
    return [p for p in done.stdout.split("\0") if p] if done.returncode == 0 else None


def root() -> Path:
    found = git("rev-parse", "--show-toplevel", where=Path.cwd())
    return Path(found[0].strip()) if found else Path.cwd()


ROOT = root()


def changed() -> list[str]:
    """Uncommitted (staged, unstaged, deleted, untracked) plus what commits not yet pushed changed."""
    found = set(git("diff", "--name-only", "--no-renames", "-z", "HEAD") or git("diff", "--name-only", "-z", "--cached") or [])
    found |= set(git("ls-files", "-z", "-o", "--exclude-standard") or [])
    found |= set(git("diff", "--name-only", "--no-renames", "-z", "@{u}...HEAD") or [])
    return sorted(found)


@functools.cache                                          # asked more than once a run: one git call
def python_files() -> list[Path]:
    listed = git("ls-files", "-z", "-co", "--exclude-standard")
    paths = [Path(p) for p in listed] if listed is not None else [
        p.relative_to(ROOT) for p in ROOT.rglob("*.py") if not any(part.startswith(".") or part == "node_modules"
                                                                   for part in p.relative_to(ROOT).parts)]
    return sorted(p for p in paths if p.suffix == ".py")


def tests() -> list[Path]:
    return [p for p in python_files() if p.name.startswith("test_")]


def real(path: Path) -> str:
    """git's UTF-8 name as the file system takes it: under an ASCII locale the name itself cannot be encoded."""
    return os.fsdecode(str(path).encode("utf-8", "surrogateescape"))


def module(path: Path) -> str:
    return path.parent.name if path.name == "__init__.py" else path.stem


def imports(path: Path) -> set:
    """The names a file's import lines say; empty when it cannot be read."""
    try:
        text = (ROOT / real(path)).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    said = {part for a, b in IMPORT.findall(text) for item in (a or b).split(",")
            for part in item.split(" as ")[0].strip().split(".")}
    return said | {item.split(" as ")[0].strip() for a, b in FROM.findall(text) for item in (a or b).replace("\n", ",").split(",")} - {""}


def reached(by_name: dict) -> dict:
    """by_name with the modules that import a changed one, and those that import these: a test of `a` covers `b` when
    `a` imports `b`. A name two files share is not followed further: every install.py would stand for every other."""
    shared = {name for name, files in Counter(map(module, python_files())).items() if files > 1}
    rest = [(module(p), imports(p)) for p in python_files()
            if not p.name.startswith("test_") and p.name != "conftest.py" and module(p) not in shared]
    grew = bool(by_name)
    while grew:
        grew = False
        for name, said in rest:
            why = {f for n in said & by_name.keys() for f in by_name[n]} - set(by_name.get(name, ()))
            if why:
                by_name[name] = sorted({*by_name.get(name, ()), *why})
                grew = True
    return by_name


BECAUSE: dict = {}      # {test: the changed files it was chosen for}, filled by chosen(), named in a failure


def chosen(files: list[str]) -> list[Path]:
    by_name: dict = {}
    for f in files:
        if f.endswith(".py") and Path(f).name != "conftest.py":
            by_name.setdefault(module(Path(f)), []).append(f)
    by_name = reached(by_name)
    picked = []
    for test in tests():
        said = imports(test) & by_name.keys()
        why = {f for name in said for f in by_name[name]} | {
            f for f in files if f == test.as_posix() or EVERY.match(Path(f).name)
            or (Path(f).name == "conftest.py" and test.is_relative_to(Path(f).parent))}
        if why:
            picked.append(test)
            BECAUSE[test] = sorted(why)
    return picked


def warm_runner():
    """GithubMaster's warmrun pytest server (loadout/warmrun.py, by its path) when this file runs from GithubMaster's
    loadout/; None in an installed copy (.claude/hooks/), which runs pytest plainly."""
    found = [p / "warmrun.py" for p in Path(__file__).resolve().parents if p.name == "loadout" and (p / "warmrun.py").is_file()]
    if not found:
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("warmrun", found[0])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.shared("pytest")
    except Exception:
        return None


PYTEST: dict = {}       # {"there": bool}, once known: asked only when a pytest run says nothing and exits 1


def pytest_imports() -> bool:
    if "there" not in PYTEST:
        PYTEST["there"] = subprocess.run([sys.executable, "-c", "import pytest"], capture_output=True).returncode == 0
    return PYTEST["there"]


def run(test: Path, runner=None) -> tuple[bool, str]:
    """`python -m pytest -q <test>` (warm through RUNNER when given), else `python <test>`: when it collects no test
    (exit 5), or pytest cannot be imported. That used to be asked first, every time (`python -c "import pytest"`,
    ~0.13 s); now only when a pytest run exits 1 with nothing on stdout, which pytest itself never does."""
    done = None
    if PYTEST.get("there", True):
        command = [sys.executable, "-B", "-m", "pytest", "-q", "--tb=line", "-rfE", "-p", "no:cacheprovider", real(test)]
        done = runner.run(command, cwd=str(ROOT), capture=True) if runner else \
            subprocess.run(command, cwd=ROOT, capture_output=True, text=True, errors="replace")
        if done.returncode == 1 and not done.stdout.strip() and not pytest_imports():
            done = None
        done = None if done and done.returncode == 5 else done        # 5: no test collected, so it is a script
        if done is not None:
            return done.returncode == 0, brief_pytest(done.stdout + done.stderr)
    done = subprocess.run([sys.executable, "-B", real(test)], cwd=ROOT, capture_output=True, text=True, errors="replace")
    return done.returncode == 0, brief_script(done.stdout, done.stderr)


def short(path: str) -> str:
    """A path pytest or a traceback printed, from the repo root where it is inside it."""
    try:
        return Path(path).resolve().relative_to(ROOT.resolve()).as_posix() if os.path.isabs(path) else path
    except (ValueError, OSError):
        return path


def brief_pytest(out: str) -> str:
    """What a session needs to fix a failure and nothing to scroll past (2026-12-14, usage): each failing test once
    with its first message (a parametrized test's other cases counted, not listed), the lines they failed at
    (--tb=line), the `E` lines of an error pytest met collecting, and the count line. Was the output's last 15
    lines: rules and one traceback, which on 5 failing cases left out the place and 4 of the messages."""
    lines = [line.rstrip() for line in out.splitlines() if line.strip()]
    tests: dict = {}
    for line in lines:
        found = re.match(r"^(FAILED|ERROR) (\S+?)(\[[^\]]*\])?(?: - (.*))?$", line)
        if found:
            tests.setdefault((found[1], found[2]), []).append(found[4] or "")
    places = []
    for line in lines:
        found = re.match(r"^(.+?\.py):(\d+): (.*)$", line)     # a folder may have a space
        if found and not line.startswith(("FAILED", "ERROR")):
            place = f"{short(found[1])}:{found[2]}"
            places += [place] * (place not in places and not os.path.isabs(place))   # the repo's own lines only
    said = [f"{kind} {name}" + (f" (+{len(msgs) - 1} more cases)" if len(msgs) > 1 else "") + (f": {msgs[0]}" if msgs[0] else "")
            for (kind, name), msgs in tests.items()]
    said += [f"at {', '.join(places[:4])}" + (f" (+{len(places) - 4})" if len(places) > 4 else "")] * bool(places)
    said += [line.strip() for line in lines if line.lstrip().startswith("E ")][:3] if not any(m[0] for m in tests.values()) else []
    said += [re.sub(r" in [\d.]+s", "", lines[-1].strip("= "))] if lines else []
    return "\n".join("  " + line[:240] for line in said[:12])


def brief_script(out: str, err: str) -> str:
    """A script test's failure: its exception and the frame it was raised in (the last), and its last printed line."""
    rows = [line.rstrip() for line in err.splitlines() if line.strip(" ^~")]      # no caret underlines
    frames = [i for i, line in enumerate(rows) if re.match(r'^\s*File "', line)]
    said = [line for line in out.splitlines() if line.strip()][-1:]
    if frames:
        found = re.match(r'^\s*File "([^"]+)", line (\d+)', rows[frames[-1]])
        said += [f"at {short(found[1])}:{found[2]}"] if found else []
        said += rows[frames[-1] + 1:][-3:]
    else:
        said += rows[-TAIL:]
    return "\n".join("  " + line.strip()[:240] for line in said)


def rel(name: str) -> str:
    """A name given on the command line, as a path from the repo root."""
    path = Path(os.path.realpath(name))
    try:
        found = path.relative_to(os.path.realpath(ROOT)).as_posix()
    except ValueError:
        found = Path(name).as_posix()
    return os.fsencode(found).decode("utf-8", "surrogateescape")      # as git's names are read


if __name__ == "__main__":
    import argparse
    for stream in (sys.stdout, sys.stderr):     # UTF-8 on every PC (Windows wrote cp1252, and its reader, UTF-8 as
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")   # Claude Code's is, could not read café.py)
    ap = argparse.ArgumentParser()
    ap.add_argument("--changed", nargs="+", metavar="FILE")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    files = [rel(f) for f in a.changed] if a.changed else changed()
    picked = chosen(files)
    print(f"lift.changed: {len(files)} changed, {len(picked)} of {len(tests())} tests import them: "
          + (" ".join(p.as_posix() for p in picked) or "none"))
    if a.dry or not picked:
        sys.exit(0)
    start, failed = time.time(), []
    runner = warm_runner() if len(picked) > 1 else None     # one test: a server would cost what it saves
    for test in picked:
        ok, tail = run(test, runner)
        why = ", ".join(f for f in BECAUSE.get(test, []) if f != test.as_posix())
        failed += [] if ok else [f"FAILED {test.as_posix()}" + (f" (imports changed {why})" if why else "") + f"\n{tail}"]
    print("\n".join(failed) or f"all {len(picked)} passed", f"({time.time() - start:.1f} s)")
    sys.exit(1 if failed else 0)
