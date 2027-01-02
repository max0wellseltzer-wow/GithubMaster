"""librarian_install.py: put one brain skill-library skill into a workspace's .claude/skills for this session (idea #20).
Cost: not measured. Writes only <repo>/.claude/skills/<name>/ and the list <repo>/.claude/skills/.session-installed.

    python -B librarian_install.py find WORDS...            the top hits of brain's finder (skill-library/librarian/find.py)
    python -B librarian_install.py add NAME [--repo DIR]    copy that skill's folder in; refuses [found] skills and
                                                            a name already there
    python -B librarian_install.py remove-session [--repo DIR]   take out every skill this script put in
    python -B librarian_install.py --selftest

brain and its finder are found by loadout/brainpath.py, the one resolver (SKILL_LIBRARY or BRAIN, then a brain folder
beside, then /home/user/brain). No library (a cloud session without the brain repo): exit 3 with how to get it,
nothing written. GithubMaster's old copy of the finder (.claude/skills/librarian/find.py) is not used.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

GM = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(GM / "loadout"))
import brainpath  # noqa: E402  the one place brain is looked for

LIST = ".session-installed"
NO_LIB = ("no skill library here: attach the brain repo (cloud: /home/user/brain) or set SKILL_LIBRARY; "
          "nothing installed")


def find(*words: str) -> tuple[int, str]:
    """(exit code, output) of brain's finder; (3, NO_LIB) when there is no brain."""
    if brainpath.finder() is None:
        return 3, NO_LIB
    return brainpath.find(list(words))


def add(name: str, repo: Path) -> int:
    code, out = find("--name", name)
    if code == 3 and out == NO_LIB:
        print(NO_LIB)
        return 3
    if out.startswith("[found]"):
        print(f"refused: {name} is a found skill (read it, do not install it): {out}")
        return 1
    if not out.startswith("Read and follow "):
        print(out or f"NO SKILL named {name}")
        return 1
    src = Path(out[len("Read and follow "):].strip()).parent
    dest = repo / ".claude" / "skills" / name
    if dest.exists():
        print(f"already there: {dest}")
        return 1
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("evals", "__pycache__"))
    with open(repo / ".claude" / "skills" / LIST, "a", encoding="utf-8") as f:
        f.write(name + "\n")
    print(f"installed {name} -> {dest} (a session started after this lists it; remove-session takes it out)")
    return 0


def remove_session(repo: Path) -> int:
    lst = repo / ".claude" / "skills" / LIST
    names = [n for n in (lst.read_text(encoding="utf-8").split() if lst.is_file() else []) if n and "/" not in n]
    for n in names:
        shutil.rmtree(repo / ".claude" / "skills" / n, ignore_errors=True)
    lst.unlink(missing_ok=True)
    print(f"removed {len(names)}: {' '.join(names) or 'none'}")
    return 0


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        lib = t / "lib" / "skill-library" / "foo-bar"
        (lib / "evals").mkdir(parents=True)
        (lib / "SKILL.md").write_text("---\nname: foo-bar\ndescription: does foo things\n---\nbody\n")
        finder = brainpath.finder()            # brain's own finder, run over the scratch library
        if finder is None:
            print("librarian_install selftest: no brain here, only the no-library path is checked")
        else:
            (lib.parent / "librarian").mkdir()
            shutil.copy2(finder, lib.parent / "librarian" / "find.py")
            for extra in ("rank.py", "routes.py"):
                if (finder.parent / extra).is_file():
                    shutil.copy2(finder.parent / extra, lib.parent / "librarian" / extra)
        repo = t / "repo"
        (repo / ".claude" / "skills").mkdir(parents=True)
        old = os.environ.get("SKILL_LIBRARY")
        os.environ["SKILL_LIBRARY"] = str(lib.parent)
        try:
            if finder is not None:
                assert add("foo-bar", repo) == 0 and (repo / ".claude/skills/foo-bar/SKILL.md").is_file()
                assert not (repo / ".claude/skills/foo-bar/evals").exists()
                assert add("foo-bar", repo) == 1                       # twice: refused
                assert add("nope", repo) == 1
                assert remove_session(repo) == 0 and not (repo / ".claude/skills/foo-bar").exists()
            os.environ["SKILL_LIBRARY"] = str(t / "missing")
            if brainpath.finder() is None:
                assert add("foo-bar", repo) == 3 and not (repo / ".claude/skills/foo-bar").exists()
        finally:
            os.environ.pop("SKILL_LIBRARY", None) if old is None else os.environ.__setitem__("SKILL_LIBRARY", old)
    print("librarian_install selftest OK")
    return 0


def main(argv: list[str]) -> int:
    repo = Path(argv[argv.index("--repo") + 1]) if "--repo" in argv else Path.cwd()
    args = [a for i, a in enumerate(argv) if a != "--repo" and (i == 0 or argv[i - 1] != "--repo")]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--selftest":
        return selftest()
    if args[0] == "find":
        code, out = find(*args[1:])
        print(out)
        return code
    if args[0] == "add" and len(args) == 2:
        return add(args[1], repo)
    if args[0] == "remove-session":
        return remove_session(repo)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
