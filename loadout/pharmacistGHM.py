"""pharmacistGHM, GithubMaster's pharmacist (GHM marks a tool that lives in GithubMaster). Checks a Python
workspace's prescriptions: the dependencies it declares against what is installed and what its code imports. It
reads only: it changes nothing, ever.

    python <GithubMaster>/loadout/pharmacistGHM.py <repo> [<repo> ...]   one line per finding, exit 1 if any
    python <GithubMaster>/loadout/pharmacistGHM.py --start <repo>        the same for a SessionStart hook: silent
                                                                       when nothing is found, never exit 1, a
                                                                       finding told to one session and not again
                                                                       for a day
    python <GithubMaster>/loadout/pharmacistGHM.py --selftest

The doctor (doctorGHM.py) asks whether GithubMaster's pieces work; the acupuncturist asks whether work and usage
flow. The pharmacist asks whether what a Python workspace says it needs is what it has and what it uses. A wrong
prescription costs a session a failed import, a failed run, or a hunt for why "it works here".

Manifests read: pyproject.toml ([project] dependencies, optional-dependencies, [dependency-groups]) and
requirements*.txt at the repo root (options, -r/-e lines, comments and URLs are skipped). Optional dependencies and
requirements files named dev/test/lint/doc count as declared but are never called `unused`. A repo with no manifest
gets no findings. Files read: those `git ls-files '*.py'` lists (else every .py outside .venv, venv, node_modules,
.git); a file that does not parse is skipped, and so is code kept aside (ASIDE: archive, vendor, fixtures,
evals, examples, scratch, hidden; and hidden_test_*.py, an exam grader that runs in another repo's copy). An import under `try:` that catches ImportError is optional by design, never `undeclared`; so is a
module that is not installed and is imported by a file that puts a folder on sys.path (it imports its neighbours).

Findings (each line reads `<point>  <what is wrong>  needle: <command>`):
  undeclared  a third-party module imported by tracked .py files (not stdlib, not relative, not the repo's own
              files or packages) that no manifest declares
  unused      a declared, non-dev dependency that no tracked .py file imports (distribution -> import names come
              from importlib.metadata when installed, else the name lowercased with '-' as '_', plus COMMON)
  missing     declared and not installed (where: below)
  mismatch    an exact pin (==X) differs from the installed version

The installed set is that of .venv or venv in the repo (a worktree: in its main checkout) or of the environment the
session has turned on (VIRTUAL_ENV), read from its files; with none of these, the running interpreter's. Where poetry
or pipenv keep the environment elsewhere there are no findings: what it holds, and under which names, cannot be seen.
Cost to a session: 0 bytes while the prescriptions are right; one line per finding, once a day.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acupuncturistGHM import git  # noqa: E402   the clinic's one git helper

COMMON = {"pyyaml": "yaml", "beautifulsoup4": "bs4", "pillow": "PIL", "scikit_learn": "sklearn",
          "python_dateutil": "dateutil", "opencv_python": "cv2", "opencv_python_headless": "cv2",
          "attrs": "attr", "pyjwt": "jwt", "protobuf": "google", "python_dotenv": "dotenv"}
DEV_FILE = re.compile(r"dev|test|lint|doc", re.I)    # a requirements file with this in its name is dev
SKIP_DIRS = {".venv", "venv", "node_modules", ".git"}
OPTIONAL_CATCH = {"ImportError", "ModuleNotFoundError", "Exception", "BaseException"}
ASIDE = {"archive", "archived", "vendor", "third_party", "fixtures", "evals", "examples",   # code kept, not run: not examined
         "scratch", "hidden"}         # scratch: tried once, not maintained; hidden: graders run in another repo's copy
HIDDEN = re.compile(r"hidden_test_.*\.py$")   # an exam's hidden grader beside its sheet: it runs in the copy, never here
TOLD = "pharmacist-told.json"    # in the repository's shared git folder, so its worktrees share it
REMIND = 24 * 3600




def gitdir(repo: Path) -> Path | None:
    out, code = git(repo, "rev-parse", "--absolute-git-dir")
    return Path(out) if code == 0 and out else None


def common(repo: Path) -> Path | None:
    """The git folder every worktree of the repository shares: where what was told is kept."""
    out, code = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(out) if code == 0 and out else gitdir(repo)


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name).lower()


def parse_req(text: str, dev: bool, source: str, into: dict) -> None:
    """One requirement string -> into[normalized name] = (name, exact pin, dev, source). A non-dev mention wins."""
    line = text.split(" #")[0].strip()
    if not line or line.startswith(("-", "#")) or "://" in line.split(" @ ")[0]:
        return
    hit = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*([^;]*)", line)
    if not hit:
        return
    pin = re.search(r"(?<![=!<>~])==\s*([^\s,;]+)", hit.group(2))
    key = norm(hit.group(1))
    old = into.get(key)
    if old is None or (old[2] and not dev):
        into[key] = (hit.group(1), pin.group(1) if pin else "", dev, source)


def manifests(repo: Path) -> dict | None:
    """Declared dependencies, or None when the repo has no manifest."""
    found, any_file = {}, False
    pyproject = repo / "pyproject.toml"
    if pyproject.is_file():
        any_file = True
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        project = data.get("project", {})
        for req in project.get("dependencies", []) or []:
            parse_req(str(req), False, "pyproject.toml", found)
        for reqs in (project.get("optional-dependencies", {}) or {}).values():
            for req in reqs or []:
                parse_req(str(req), True, "pyproject.toml", found)
        for reqs in (data.get("dependency-groups", {}) or {}).values():
            for req in reqs or []:
                if isinstance(req, str):
                    parse_req(req, True, "pyproject.toml", found)
    for path in sorted(repo.glob("requirements*.txt")):
        any_file = True
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            parse_req(line, bool(DEV_FILE.search(path.name)), path.name, found)
    return found if any_file else None


def tracked_py(repo: Path) -> list[Path]:
    out, code = git(repo, "ls-files", "-z", "*.py")
    if code == 0:
        files = [repo / p for p in out.split("\0") if p]
    else:
        files = [p for p in repo.rglob("*.py") if not SKIP_DIRS & set(p.relative_to(repo).parts)]
    return [p for p in files if not ASIDE & set(p.relative_to(repo).parts[:-1]) and not HIDDEN.match(p.name)]


def imports(repo: Path) -> tuple[dict, set]:
    """({top-level module: first file importing it}, the repo's own module names)."""
    used, own = {}, set()
    for path in tracked_py(repo):
        rel = path.relative_to(repo)
        own.add(rel.parts[0].removesuffix(".py"))
        own.add(path.stem)
        if rel.parts[0] == "src" and len(rel.parts) > 2:
            own.add(rel.parts[1])
        if path.name == "__init__.py" and len(rel.parts) > 1:      # a package anywhere (tests/test_x/) is the repo's own
            own.add(rel.parts[-2])
        try:
            tree = ast.parse(path.read_bytes())
        except (OSError, SyntaxError, ValueError, RecursionError):
            continue
        nodes = list(ast.walk(tree))      # one walk of the tree, shared by the four scans below
        if path.name == "install.py":   # a module a piece's installer writes ("focus.py") is the repo's own once installed
            own |= {n.value[:-3] for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and re.fullmatch(r"[A-Za-z_]\w*\.py", n.value)}
        optional = set()      # imports under `try:` that catch ImportError: the code runs without them
        for node in nodes:
            if isinstance(node, ast.Try) and any(h.type is None or any(isinstance(n, ast.Name) and n.id in OPTIONAL_CATCH
                                                                       for n in ast.walk(h.type)) for h in node.handlers):
                optional |= {id(n) for part in node.body for n in ast.walk(part)}
            if isinstance(node, ast.If) and "TYPE_CHECKING" in {getattr(n, "id", getattr(n, "attr", "")) for n in ast.walk(node.test)}:
                optional |= {id(n) for part in node.body for n in ast.walk(part)}      # read by a type checker, never run
        # a file that puts a folder on sys.path imports its neighbours by name: one not installed is taken as theirs
        paths_edited = any(isinstance(n, ast.Attribute) and n.attr in ("insert", "append") and isinstance(n.value, ast.Attribute)
                           and n.value.attr == "path" for n in nodes)
        for node in nodes:
            if id(node) in optional:
                continue
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if paths_edited and top not in sys.stdlib_module_names and importlib.util.find_spec(top) is None:
                    continue
                used.setdefault(top, rel.as_posix())
    return used, own


_INSTALLED: dict = {}       # the last answer, under the sys.path folders' state it was read from


def installed_modules() -> dict:
    """import name -> distributions, for what is installed. Reading every distribution costs ~0.5 s, so the answer
    is kept while no folder on sys.path has changed (an install or a removal changes its folder's mtime)."""
    try:
        seen = [os.getcwd()]        # "" on sys.path is the folder a run is in
    except OSError:
        seen = [None]
    for folder in sys.path:
        try:
            seen.append((folder, os.stat(folder or ".").st_mtime_ns))
        except OSError:
            seen.append((folder, None))
    key = tuple(seen)
    if key not in _INSTALLED:
        try:
            found = dict(metadata.packages_distributions())
        except Exception:
            found = {}
        _INSTALLED.clear()
        _INSTALLED[key] = found
    return {mod: list(dists) for mod, dists in _INSTALLED[key].items()}


def environment(repo: Path) -> Path | None:
    """The project's own Python environment: .venv or venv here, or in the main checkout when this is a worktree,
    else the one the session has turned on. None: the running interpreter's."""
    shared = common(repo)
    for top in dict.fromkeys([repo] + ([shared.parent] if shared and shared.name == ".git" else [])):
        for name in (".venv", "venv"):
            if (top / name / "pyvenv.cfg").is_file():
                return top / name
    active = Path(os.environ.get("VIRTUAL_ENV") or os.devnull)
    return active if (active / "pyvenv.cfg").is_file() else None


def held_in(env: Path) -> tuple[dict, dict]:
    """({import name: distributions}, {normalized distribution: version}) of an environment's site-packages, read from
    its files: its Python is not started."""
    sites = [str(p) for p in (*env.glob("lib/python*/site-packages"), *env.glob("Lib/site-packages"))]
    mods, versions = {}, {}
    for dist in metadata.distributions(path=sites) if sites else []:
        name = dist.metadata["Name"]
        if not name:
            continue
        versions.setdefault(norm(name), dist.version)
        tops = (dist.read_text("top_level.txt") or "").split() or \
            {f.parts[0].split(".")[0] for f in dist.files or [] if f.suffix in (".py", ".so", ".pyd") and f.parts[0] != ".."}
        for top in tops:
            mods.setdefault(top, []).append(name)
    try:
        shares = re.search(r"include-system-site-packages\s*=\s*true", (env / "pyvenv.cfg").read_text(encoding="utf-8"), re.I)
    except OSError:
        shares = None
    if shares:
        for mod, dists in installed_modules().items():
            mods.setdefault(mod, dists)
            for dist in dists:
                try:
                    versions.setdefault(norm(dist), metadata.version(dist))
                except metadata.PackageNotFoundError:
                    pass
    return mods, versions


def findings(repo: Path) -> list[str]:
    repo = Path(repo).resolve()
    declared = manifests(repo)
    if declared is None:
        return []
    env = environment(repo)
    if env is None and any((repo / f).is_file() for f in ("poetry.lock", "Pipfile", "Pipfile.lock")):
        return []       # poetry and pipenv keep the environment in a folder of their own: what it holds, and under which names, is not seen
    used, own = imports(repo)
    mods, versions = held_in(env) if env else (installed_modules(), None)
    pip = "pip install"
    if env:
        tool = next((env / d / n for d, n in (("bin", "pip"), ("Scripts", "pip.exe")) if (env / d / n).is_file()), None)
        pip = f"{tool.relative_to(repo) if tool.is_relative_to(repo) else tool} install" if tool else f"uv pip install --python {env}"
    names_of: dict = {key: {key, COMMON.get(key, key)} for key in declared}
    for mod, dists in mods.items():
        for dist in dists:
            if norm(dist) in names_of:
                names_of[norm(dist)].add(mod)
    owner = {n: key for key, names in names_of.items() for n in names}
    found = []
    in_toml = (repo / "pyproject.toml").is_file() and not list(repo.glob("requirements*.txt"))
    for mod, where in sorted(used.items()):
        if mod in sys.stdlib_module_names or mod in own or mod in owner or norm(mod) in owner:
            continue
        dist = mods.get(mod, [mod])[0]
        found.append(f"undeclared  {mod} is imported by {where} and no manifest declares it  "
                     + (f'needle: add "{dist}" to dependencies in pyproject.toml' if in_toml else f"needle: `echo {dist} >> requirements.txt`"))
    for key, (name, pin, dev, source) in sorted(declared.items()):
        if not dev and not any(n in used for n in names_of[key]):
            edit = f"`sed -i '/^{name}/d' {source}`" if source.endswith(".txt") else f'delete "{name}" from {source}'
            found.append(f"unused      {name} is declared in {source} and no .py file imports it  needle: {edit}")
        try:
            have = metadata.version(name) if versions is None else versions.get(key)
        except metadata.PackageNotFoundError:
            have = None
        except Exception:
            continue
        if have is None:
            found.append(f"missing     {name} is declared in {source} and not installed {f'in {env.name}' if env else 'here'}  needle: `{pip} {name}`")
            continue
        if pin and pin != have:
            found.append(f"mismatch    {name} is pinned =={pin} in {source} and {have} is installed  "
                         f"needle: `{pip} {name}=={pin}`")
    return found


def report(repo: Path, found: list[str], now: float | None = None) -> str:
    """What a session start is told: each finding once, and again after REMIND if it is still there."""
    now = time.time() if now is None else now
    keep = common(repo)
    try:
        told = json.loads((keep / TOLD).read_text(encoding="utf-8")) if keep else {}
    except (OSError, ValueError):
        told = {}
    told = {k: at for k, at in told.items() if isinstance(at, (int, float)) and now - at < REMIND} if isinstance(told, dict) else {}
    new = [line for line in found if line not in told]
    if new and keep:
        try:
            (keep / (TOLD + ".tmp")).write_text(json.dumps({**told, **{line: now for line in new}}, indent=1), encoding="utf-8")
            os.replace(keep / (TOLD + ".tmp"), keep / TOLD)
        except OSError:
            pass                       # what cannot be remembered is told again next time: the safe way round
    if not new:
        return ""
    return "\n".join([f"pharmacistGHM: {len(new)} PRESCRIPTION FINDING{'S' if len(new) > 1 else ''}. Name them to the owner "
                      "in one line; run a needle only when the owner agrees or it is plainly safe:"]
                     + ["  " + line for line in new])


def start() -> int:
    """The SessionStart hook. The checkout examined is the one holding the session's folder (the event's cwd)."""
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (ValueError, OSError):
        event = {}
    event = event if isinstance(event, dict) else {}
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    try:
        at = Path(event.get("cwd") or (args[0] if args else os.getcwd()))
        repo = Path(git(at, "rev-parse", "--show-toplevel")[0] or at).resolve()
        said = report(repo, findings(repo))
    except Exception as error:                   # never stops a session from starting
        said = f"pharmacistGHM: could not examine this workspace: {type(error).__name__}: {error}"
    if said:
        print(said)
    return 0


def selftest() -> int:
    """Each finding planted in a throwaway repo is found alone; a clean one shows none; a start tells once."""
    os.environ.pop("VIRTUAL_ENV", None)
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    import tempfile
    cases, have = [], []
    pd = installed_modules()
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        mod = next((m for m, ds in pd.items() if name in ds and m.isidentifier() and norm(m) == norm(name)), None)
        if name and mod and norm(name) not in {norm(h[0]) for h in have}:
            have.append((name, dist.version, mod))
        if len(have) == 2:
            break
    if len(have) < 2:
        print("PHARMACIST FAILED\n  needs two installed distributions", file=sys.stderr)
        return 1
    (a, av, am), (b, bv, bm) = have
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        names = lambda: [line.split()[0] for line in findings(repo)]
        add = lambda: git(repo, "add", "-A")
        (repo / "helper.py").write_text("X = 1\n")
        (repo / "app.py").write_text(f"import os\nimport helper\nfrom . import sib\nimport {am}\n")
        (repo / "broken.py").write_text("def (:\n")
        add()
        cases.append(("a repo with no manifest gets no findings", names() == []))
        (repo / "requirements.txt").write_text(f"# c\n-r other.txt\n{a}>=0\n")
        cases.append(("a clean repo shows no finding", names() == []))
        (repo / "late.py").write_text("import zz_undeclared_mod\n")
        add()
        cases.append(("an undeclared import is found", names() == ["undeclared"]))
        (repo / "late.py").write_text("try:\n    import zz_undeclared_mod\nexcept ImportError:\n    pass\n")
        add()
        cases.append(("an import under try/except ImportError is optional, not undeclared", names() == []))
        (repo / "late.py").write_text("import typing as t\nif t.TYPE_CHECKING:\n    import zz_undeclared_mod\nfrom zz_tests.help import x\n")
        (repo / "tests" / "zz_tests").mkdir(parents=True)
        (repo / "tests" / "zz_tests" / "__init__.py").write_text("")
        add()
        cases.append(("an import only a type checker reads, and a package in tests/, are not undeclared", names() == []))
        (repo / "late.py").write_text("import zz_written_mod\n")
        (repo / "install.py").write_text("from pathlib import Path\nPath('hooks', 'zz_written_mod.py').write_text('')\n")
        add()
        cases.append(("a module an installer writes is the repo's own, not undeclared", names() == []))
        (repo / "install.py").unlink()
        (repo / "late.py").write_text("import sys\nsys.path.insert(0, 'x')\nimport zz_undeclared_mod\n")
        add()
        cases.append(("a file that edits sys.path imports its neighbours, not undeclared packages", names() == []))
        (repo / "late.py").write_text("import zz_undeclared_mod\n")
        add()
        cases.append(("archived code is not examined", names() == ["undeclared"]))
        (repo / "archive").mkdir()
        git(repo, "mv", "late.py", "archive/late.py")
        cases[-1] = ("archived code is not examined", cases[-1][1] and names() == [])
        git(repo, "rm", "-qf", "archive/late.py")
        for kept in ("scratch/late.py", "hidden/late.py", "exam/hidden_test_late.py"):     # a grader run in another repo's copy
            (repo / kept).parent.mkdir(exist_ok=True)
            (repo / kept).write_text("import zz_undeclared_mod\n")
            git(repo, "add", kept)
            cases.append((kept + " is kept aside, not examined", names() == []))
            git(repo, "rm", "-qf", kept)
        (repo / "requirements.txt").write_text(f"{a}>=0\n{b}\n")
        add()
        cases.append(("an unused dependency is found", names() == ["unused"]))
        (repo / "requirements.txt").write_text(f"{a}>=0\n")
        (repo / "requirements-dev.txt").write_text(f"{b}\n")
        cases.append(("a dev dependency is never unused", names() == []))
        (repo / "requirements-dev.txt").unlink()
        (repo / "requirements.txt").write_text(f"{a}>=0\nzz-not-installed-pkg\n")
        (repo / "late.py").write_text("import zz_not_installed_pkg\n")
        add()
        cases.append(("a dependency that is not installed is found", names() == ["missing"]))
        git(repo, "rm", "-qf", "late.py")
        (repo / "requirements.txt").write_text(f"{a}=={av}.zz0\n")
        cases.append(("a pin that differs from the installed version is found", names() == ["mismatch"]))
        (repo / "requirements.txt").unlink()
        (repo / "pyproject.toml").write_text(
            f'[project]\nname="t"\nversion="0"\ndependencies=["{a}=={av}"]\n[project.optional-dependencies]\nx=["{b}"]\n')
        cases.append(("pyproject dependencies and extras are read", names() == []))
        # a project with its own environment is judged by that one, not by the Python that runs the hook
        site = repo / ".venv" / "lib" / "python3.12" / "site-packages"
        def put(name, version, module):
            (site / f"{name}-{version}.dist-info").mkdir(parents=True)
            (site / f"{name}-{version}.dist-info" / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
            (site / f"{name}-{version}.dist-info" / "RECORD").write_text(f"{module}/__init__.py,,\n{name}-{version}.dist-info/METADATA,,\n../../../bin/{module},,\n")
        put("zz-own-pkg", "2.0", "zz_own_import")
        (site / "zz_own_import").mkdir()
        (site / "zz_own_import" / "__init__.py").write_text("")
        (repo / ".venv" / ".gitignore").write_text("*\n")
        (repo / ".venv" / "pyvenv.cfg").write_text("include-system-site-packages = false\n")
        (repo / "pyproject.toml").write_text('[project]\nname="t"\nversion="0"\ndependencies=["zz-own-pkg==2.0"]\n')
        (repo / "app.py").write_text("import zz_own_import\n")
        add()
        cases.append(("what .venv holds is installed, under the names it is imported by", names() == []))
        (repo / "pyproject.toml").write_text(f'[project]\nname="t"\nversion="0"\ndependencies=["zz-own-pkg==3.0", "{a}"]\n')
        (repo / "app.py").write_text(f"import zz_own_import\nimport {am}\n")
        add()
        got = findings(repo)
        cases.append(("what only the hook's own Python holds is missing from .venv, and a pin is read against .venv",
                      sorted(g.split()[0] for g in got) == ["mismatch", "missing"] and "2.0 is installed" in "".join(got)))
        wt = Path(tmp) / "wt"
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "x", "--", "app.py", "pyproject.toml")
        git(repo, "worktree", "add", "-q", str(wt))
        cases.append(("a worktree is judged by the main checkout's .venv", [g.split()[0] for g in findings(wt)] == [g.split()[0] for g in got]))
        __import__("shutil").rmtree(repo / ".venv")
        (repo / "poetry.lock").write_text("")
        cases.append(("an environment poetry keeps elsewhere is not guessed at", names() == []))
        (repo / "poetry.lock").unlink()
        found = [f"x  y  needle: z {i}" for i in range(2)]
        first, second = report(repo, found), report(repo, found)
        later = report(repo, found, now=time.time() + REMIND + 1)
        cases.append(("a start tells a finding once, and again a day later", bool(first) and second == "" and bool(later)))
        plain = Path(tmp) / "plain"
        plain.mkdir()
        cases.append(("a folder that is no git checkout is examined without error", findings(plain) == []))
        gone = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(Path(tmp) / "gone")], capture_output=True, text=True, timeout=120)
        cases.append(("a folder that is not there is refused, not called healthy",
                      gone.returncode == 2 and gone.stdout.startswith("REFUSED:")))
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PHARMACIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--start" in sys.argv:
        sys.exit(start())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    gone = [arg for arg in args if not Path(arg).is_dir()]
    if gone:
        print(f"REFUSED: {gone[0]} is not a folder")
        sys.exit(2)
    total = 0
    for folder in map(Path, args):
        found = findings(folder)
        total += len(found)
        state = ("no manifest" if manifests(folder.resolve()) is None
                 else "prescriptions right" if not found else f"{len(found)} findings")
        print(f"{folder}: {state}")
        print("".join(f"    {line}\n" for line in found), end="")
    print(__doc__ if not args else f"{'RIGHT' if not total else 'OFF'}: {total} findings")
    sys.exit(1 if total else 0)
