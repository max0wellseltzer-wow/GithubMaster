"""prototype - a folder and one file, for an idea that may not outlive the afternoon.

    python <GithubMaster>/loadout/starts/prototype/prototype.base/prototype.py C:/<folder> --purpose "<one sentence>"
    python <GithubMaster>/loadout/starts/prototype/prototype.base/prototype.py --selftest

Nothing else lands: no git, no guard, no hook, no settings, no layout. A prototype exists to answer one
question, and rules cost more than a throwaway is worth; a guard that fires on a throwaway also teaches a
session to work around guards. The one file is <name>.py. Its docstring holds the purpose, the question
it must answer, and how to promote it.

It refuses a folder that is not empty, and a folder that is a version of the one beside it: the one rule
every start keeps, because a prototype named `thing.2` is how a rebuild begins.

Promoting one that earned it (Max, 2026-11-15: "Yes that works great"): seed a fresh folder and copy the
code in. A prototype is never upgraded in place. The workspace with rules starts clean, and the prototype
stays what it was: the record of the question and its answer.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]      # loadout/
SEED = G / "starts" / "seed" / "seed.base" / "seed.py"
FILE = '''"""{name}: {purpose}

A prototype: it exists to answer one question. No tests, no layout and no rules apply in this folder.

Question it must answer:
Answer (fill in when known):

Worth keeping? Do not grow this folder. Start a real workspace and copy the code in:
    python {seed} C:/<new folder> --purpose "{purpose}"
"""


def main() -> None:
    print("{name}: nothing yet")


if __name__ == "__main__":
    main()
'''


def start(folder: Path, purpose: str, name: str = "") -> str:
    """Make the prototype. Returns '' when done, or why it was refused."""
    folder = folder.resolve()
    if folder.exists() and any(folder.iterdir()):
        return f"{folder} is not empty. A prototype starts in a new or empty folder."
    sys.path.insert(0, str(G / "guards" / "dupes" / "dupes.graph"))
    import dupes_guard
    sys.path.insert(0, str(G))
    import settings_merge
    twin = dupes_guard.twin_workspace(folder)
    if twin:
        return (f"{folder.name} is a version of {twin}, which is already beside it. Work in {twin}. A rebuild is "
                f"{settings_merge.owner()}'s decision: they add `{folder.name}` to {dupes_guard.MACHINE_ALLOWED}.")
    derived = not name
    name = name or re.sub(r"\W", "_", folder.name.lower())
    if derived and name[:1].isdigit():         # a legal folder name such as 2024-app: a package name cannot start with a digit
        name = "p_" + name
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        return f"{name!r} is not a Python module name; pass --name."
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.py").write_text(FILE.format(name=name, purpose=purpose.strip(), seed=SEED.as_posix()),
                                       encoding="utf-8", newline="\n")
    return ""


def selftest() -> int:
    import subprocess
    import tempfile
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp) / "idea"
        if start(folder, "try a thing"):
            problems.append("a new folder was refused")
        if [p.name for p in folder.rglob("*")] != ["idea.py"]:
            problems.append("more than the one file landed: " + str(sorted(p.name for p in folder.rglob("*"))))
        if subprocess.run([sys.executable, "-I", "-B", str(folder / "idea.py")], capture_output=True).returncode:
            problems.append("the starting file does not run")
        if "not empty" not in start(folder, "again"):
            problems.append("a folder that is not empty was not refused")
        if "version of" not in start(Path(tmp) / "idea.2", "a rebuild"):
            problems.append("a version of the folder beside it was not refused")
        if start(Path(tmp) / "2024-app", "a digit folder") or not (Path(tmp) / "2024-app" / "p_2024_app.py").is_file():
            problems.append("a folder whose name starts with a digit was refused, or not named with the p_ prefix")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PROTOTYPE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--purpose", required=True, help="one sentence: the question this prototype answers")
    ap.add_argument("--name", default="", help="the file's name (default: the folder's)")
    a = ap.parse_args()
    refused = start(a.folder, a.purpose, a.name)
    if refused:
        print("REFUSED: " + refused, file=sys.stderr)
        return 1
    print(f"PROTOTYPE OK {a.folder.resolve()}  (one file; no git, no guard, no hook)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
