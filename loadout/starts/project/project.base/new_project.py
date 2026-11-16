"""Start a new coding project: lay out the folders and starter files from skeleton/, then install the guards
and kits listed in PIECES below, each from C:/GithubMaster/loadout/<piece>/install.py. Nothing is committed or pushed.

    python C:/GithubMaster/loadout/starts/project/project.base/new_project.py <folder> --purpose "<one sentence>" [--name <pkg>] [--no-graph]

<folder> must not exist yet, or be empty. --name is the Python package name (default: the folder's name).
Placeholders in skeleton/ (file text and file names): PROJNAME, PROJUPPER, PROJPURPOSE, PROJDATE, PROJTIME, PROJSTAMP.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
SKELETON = KIT / "skeleton"
G = KIT.parents[2]
# The pieces this start stacks, in order. Each is C:/GithubMaster/loadout/<piece>/install.py <repo> <args>.
PIECES = [
    ("guards/layout/layout.repokit", []),
    ("checks/gate/gate.base", ["--check", "TEST"]),
    ("checks/sweep/sweep.repokit", []),
    ("guards/rules/rules.base", []),
    ("kits/deny/deny.base", []),
    ("kits/templates/templates.base", ["--dest", "docs/00-templates"]),
    ("kits/obsidian/obsidian.base", ["--templates", "docs/00-templates", "--new-notes", "docs/70-research/ideas",
                                     "--hide", "data"]),
    ("kits/graphify/graphify.base", []),
    ("guards/dupes/dupes.graph", []),          # no second copy of what the repo has
    ("checks/dupes/dupes.clones", []),
    ("checks/rebuild/rebuild.island", []),     # new code that uses nothing the repo had is reported as a rebuild
]


def fill(text: str, values: dict[str, str]) -> str:
    for key, value in values.items():   # PROJUPPER before PROJNAME is not needed: neither contains the other
        text = text.replace(key, value)
    return text


def lay_out(repo: Path, values: dict[str, str]) -> list[str]:
    made = []
    for src in sorted(SKELETON.rglob("*")):
        if not src.is_file():
            continue
        rel = fill(src.relative_to(SKELETON).as_posix(), values)
        dest = repo / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(fill(src.read_text(encoding="utf-8"), values), encoding="utf-8", newline="\n")
        made.append(rel)
    return made


def main() -> int:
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
    twin = dupes_guard.twin_workspace(repo)
    if twin:
        print(f"REFUSED: {repo.name} is a version of {twin}, which is already beside it. Work in {twin}. A rebuild "
              f"is Max's decision: he adds `{repo.name}` to {dupes_guard.MACHINE_ALLOWED}.", file=sys.stderr)
        return 1
    name = a.name or re.sub(r"\W", "_", repo.name.lower())
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        print(f"REFUSED: {name!r} is not a Python package name; pass --name.", file=sys.stderr)
        return 1
    missing = [p for p, _ in PIECES if not (G / p / "install.py").is_file()]
    if missing:
        print(f"REFUSED: pieces missing from {G}: {missing}", file=sys.stderr)
        return 1

    now = dt.datetime.now()
    values = {"PROJUPPER": name.upper(), "PROJNAME": name, "PROJPURPOSE": a.purpose.strip(),
              "PROJDATE": now.strftime("%Y-%m-%d"), "PROJTIME": now.strftime("%H:%M"),
              "PROJSTAMP": now.strftime("%Y-%m-%d_%H%M")}
    repo.mkdir(parents=True, exist_ok=True)
    made = lay_out(repo, values)
    print(f"laid out {len(made)} files")

    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)   # local only: no commit, no remote
    test = f"python -I -B tests/test_{name}.py"
    for piece, args in PIECES:
        args = [test if x == "TEST" else x for x in args]
        if piece.endswith("graphify.base") and a.no_graph:
            args = args + ["--no-graph"]
        subprocess.run([sys.executable, "-B", str(G / piece / "install.py"), str(repo), *args], check=True)

    res = subprocess.run(test.split(), cwd=repo, capture_output=True, text=True)
    print(res.stdout.strip().splitlines()[-1] if res.stdout.strip() else res.stderr.strip())
    if res.returncode != 0:
        return 1
    print(f"PROJECT OK {repo}  (nothing committed; first read: README.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
