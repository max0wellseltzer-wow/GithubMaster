"""Start a new coding project: lay out the folders and starter files from skeleton/, then apply the `project` stack.
The stack is named in STACK below; loadout/stacks/project.txt lists its pieces. Nothing is committed or pushed.

    python <GithubMaster>/loadout/starts/project/project.base/new_project.py <folder> --purpose "<one sentence>" [--name <pkg>] [--no-graph]

<folder> must not exist yet, or be empty. --name is the Python package name (default: the folder's name).
Placeholders in skeleton/ (file text and file names): PROJNAME, PROJUPPER, PROJPURPOSE, PROJDATE, PROJTIME, PROJSTAMP,
PROJOWNER (what this PC's owner is called), PROJGHM (the folder GithubMaster is kept in on this PC).
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shlex
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
SKELETON = KIT / "skeleton"
G = KIT.parents[2]
STACK = "project"      # the pieces this start installs: loadout/stacks/project.txt


def fill(text: str, values: dict[str, str]) -> str:
    for key, value in values.items():   # PROJUPPER before PROJNAME is not needed: neither contains the other
        text = text.replace(key, value)
    return text


def lay_out(repo: Path, values: dict[str, str]) -> list[str]:
    made = []
    for src in sorted(SKELETON.rglob("*")):
        if not src.is_file() or "__pycache__" in src.parts or src.suffix == ".pyc":   # a run without -B leaves caches
            continue                                     # in skeleton/; laid out as text they crashed the start
        rel = fill(src.relative_to(SKELETON).as_posix(), values)
        dest = repo / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(fill(src.read_text(encoding="utf-8"), values), encoding="utf-8", newline="\n")
        made.append(rel)
    return made


def selftest() -> int:
    """Start a project in a temp folder: it lays out, applies the stack, passes its own tests, and refuses a folder
    that is not empty and a name that is no package name."""
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp()).resolve()   # the piece prints the real path of a folder behind a link
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    made = subprocess.run([*me, str(tmp / "demo"), "--purpose", "a selftest", "--no-graph"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    repo = tmp / "demo"
    bad += [f"the start failed: {made.returncode} {(made.stdout + made.stderr)[-200:]}"] * (made.returncode != 0 or f"PROJECT OK {repo}" not in made.stdout)
    for rel in ("README.md", "src/demo/demo.py", "tests/test_demo.py", "config/checks.txt", ".claude/settings.json", "docs/60-plans/ACTIVE.md"):
        bad += [f"{rel} was not laid out"] * (not (repo / rel).is_file())
    left = [p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git/" not in p.as_posix()
            and any(w in p.read_text(encoding="utf-8", errors="ignore") + p.name for w in ("PROJNAME", "PROJUPPER", "PROJPURPOSE", "PROJSTAMP"))]
    bad += [f"placeholders left in {left[:3]}"] * bool(left)
    bad += ["no CLAUDE.md may be written: only the owner writes one"] * (repo / "CLAUDE.md").exists()
    bad += ["the check list does not run the project's tests"] * ("python -I -B tests/test_demo.py" not in (repo / "config/checks.txt").read_text(encoding="utf-8"))
    bad += ["the purpose was not written"] * ("a selftest" not in (repo / "README.md").read_text(encoding="utf-8"))
    plants = lambda: subprocess.run([sys.executable, "-I", "-B", str(repo / "tests/plants.py")], capture_output=True, text=True, timeout=120)
    ran = plants()
    bad += [f"the planted bug was not caught: {(ran.stdout + ran.stderr)[-200:]}"] * (ran.returncode != 0 or "PLANTS PASS" not in ran.stdout)
    (repo / "tests" / "test_demo.py").write_text("raise RuntimeError('cannot run')\n", encoding="utf-8")
    ran = plants()
    bad += ["a test file that cannot run was said to catch the planted bug"] * (ran.returncode != 1 or "caught " in ran.stdout)
    bad += ["the start committed"] * bool(subprocess.run(["git", "log", "-1"], cwd=repo, capture_output=True).stdout)
    again = subprocess.run([*me, str(repo), "--purpose", "x", "--no-graph"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    bad += [f"a folder that is not empty was not refused: {again.returncode}"] * (again.returncode != 1 or "is not empty" not in again.stderr)
    named = subprocess.run([*me, str(tmp / "bad name"), "--purpose", "x", "--name", "Bad-Name", "--no-graph"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    bad += [f"a bad package name was not refused: {named.returncode}"] * (named.returncode != 1 or "not a Python package name" not in named.stderr or (tmp / "bad name").exists())
    for item in bad:
        print("  " + item)
    print("PROJECT BASE FAILED" if bad else "PROJECT BASE OK")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--purpose", required=True, help="one sentence: what the project is")
    ap.add_argument("--name", help="Python package name (default: the folder's name)")
    ap.add_argument("--no-graph", action="store_true", help="register graphify without building a graph")
    a = ap.parse_args()

    repo = a.repo.resolve()
    if repo.exists() and any(repo.iterdir()):
        print(f"REFUSED: {repo} is not empty. A new project starts in a new or empty folder.", file=sys.stderr)
        return 1
    sys.path.insert(0, str(G / "guards" / "dupes" / "dupes.graph"))
    import dupes_guard
    sys.path.insert(0, str(G))
    import settings_merge
    owner = settings_merge.owner()      # what this PC's owner is called: the skeleton's notes are written with it
    twin = dupes_guard.twin_workspace(repo)
    if twin:
        print(f"REFUSED: {repo.name} is a version of {twin}, which is already beside it. Work in {twin}. A rebuild "
              f"is {owner}'s decision: they add `{repo.name}` to {dupes_guard.MACHINE_ALLOWED}.", file=sys.stderr)
        return 1
    name = a.name or re.sub(r"\W", "_", repo.name.lower())
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        print(f"REFUSED: {name!r} is not a Python package name; pass --name.", file=sys.stderr)
        return 1

    now = dt.datetime.now()
    values = {"PROJUPPER": name.upper(), "PROJNAME": name, "PROJPURPOSE": a.purpose.strip(),
              "PROJDATE": now.strftime("%Y-%m-%d"), "PROJTIME": now.strftime("%H:%M"),
              "PROJSTAMP": now.strftime("%Y-%m-%d_%H%M"), "PROJOWNER": owner,
              "PROJGHM": G.parent.as_posix()}
    repo.mkdir(parents=True, exist_ok=True)
    made = lay_out(repo, values)
    print(f"laid out {len(made)} files")

    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)   # local only: no commit, no remote
    test = f"python -I -B tests/test_{name}.py"
    extra = ["--with", shlex.join(["checks/gate/gate.base", "--check", test])]   # this project's own test command
    if a.no_graph:
        extra += ["--with", "kits/find/graphify/graphify.base --no-graph"]
    subprocess.run([sys.executable, "-B", str(G / "applyGHM.py"), str(repo), STACK, *extra], check=True)

    res = subprocess.run(test.split(), cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(res.stdout.strip().splitlines()[-1] if res.stdout.strip() else res.stderr.strip())
    if res.returncode != 0:
        return 1
    print(f"PROJECT OK {repo}  (nothing committed; first read: README.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
