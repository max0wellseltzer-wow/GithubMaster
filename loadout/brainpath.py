"""brainpath.py: the one place GithubMaster looks for the brain repo (Max's memory and skill library).

    python -B loadout/brainpath.py              where brain is, or "no library: ..." (exit 3)
    python -B loadout/brainpath.py find WORDS   brain's own finder, skill-library/librarian/find.py, with WORDS
    python -B loadout/brainpath.py --selftest

Order: SKILL_LIBRARY (the skill-library folder), then BRAIN (the brain checkout), then a brain folder beside the
working folder or beside GithubMaster, then the cloud path /home/user/brain. None of them: None, and callers say
so; nothing here guesses a drive letter. brain owns the library and its finder; GithubMaster only points at them
(2026-12-31: eight places each had their own order, one still named a long-gone Autotrade folder, and two
finders ranked apart).
Standard library only, so a hook run as `python -S` can import it.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

GM = Path(__file__).resolve().parents[1]
CLOUD = Path("/home/user/brain")
NO_LIB = ("no library: the brain repo is not here; attach it (cloud: /home/user/brain), put it beside this folder, "
          "or set SKILL_LIBRARY or BRAIN")


def brain(near: Path | None = None, env: dict | None = None, cloud: Path | None = CLOUD) -> Path | None:
    """The brain checkout, or None. `near` is the working folder (default: the current one)."""
    env = os.environ if env is None else env
    lib = env.get("SKILL_LIBRARY", "")
    if lib and Path(lib).is_dir():
        return Path(lib).resolve().parent
    if env.get("BRAIN", "") and Path(env["BRAIN"]).is_dir():
        return Path(env["BRAIN"]).resolve()
    near = Path.cwd() if near is None else Path(near)
    for top in (near, near.parent, GM.parent):
        if top.name == "brain" and (top / "skill-library").is_dir():
            return top.resolve()
        if (top / "brain" / "skill-library").is_dir():
            return (top / "brain").resolve()
    return cloud if cloud is not None and (cloud / "skill-library").is_dir() else None


def library(near: Path | None = None, env: dict | None = None, cloud: Path | None = CLOUD) -> Path | None:
    """brain's skill-library folder, or None. SKILL_LIBRARY wins as it is, whatever its folder is called."""
    env = os.environ if env is None else env
    if env.get("SKILL_LIBRARY", "") and Path(env["SKILL_LIBRARY"]).is_dir():
        return Path(env["SKILL_LIBRARY"]).resolve()
    top = brain(near, env, cloud)
    return top / "skill-library" if top is not None and (top / "skill-library").is_dir() else None


def finder(near: Path | None = None, env: dict | None = None, cloud: Path | None = CLOUD) -> Path | None:
    """brain's skill finder, skill-library/librarian/find.py, or None."""
    lib = library(near, env, cloud)
    return lib / "librarian" / "find.py" if lib is not None and (lib / "librarian" / "find.py").is_file() else None


def find(words: list, near: Path | None = None) -> tuple[int, str]:
    """(exit code, output) of brain's finder over WORDS; (3, NO_LIB) when there is no brain."""
    lib, path = library(near), finder(near)
    if path is None:
        return 3, NO_LIB
    run = subprocess.run([sys.executable, "-B", str(path), *words], capture_output=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "SKILL_LIBRARY": str(lib), "PYTHONIOENCODING": "utf-8"})   # the PC's pipe is cp1252 else
    return run.returncode, (run.stdout + run.stderr).strip()


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        none = t / "none"
        work, other = t / "ws" / "repo", t / "ws" / "brain"
        work.mkdir(parents=True)
        bad += ["no brain anywhere is not None"] * (brain(work, {}, none) is not None or library(work, {}, none) is not None)
        (other / "skill-library" / "librarian").mkdir(parents=True)
        (other / "skill-library" / "librarian" / "find.py").write_text("print('hit')\n", encoding="utf-8")
        bad += ["a brain beside the working folder is not found"] * (brain(work, {}, none) != other.resolve())
        bad += ["inside brain itself is not found"] * (brain(other, {}, none) != other.resolve())
        bad += ["the finder is not brain's"] * (finder(work, {}, none) != other.resolve() / "skill-library/librarian/find.py")
        lib = t / "elsewhere" / "skills"
        lib.mkdir(parents=True)
        bad += ["SKILL_LIBRARY does not win"] * (library(work, {"SKILL_LIBRARY": str(lib)}, none) != lib.resolve())
        bad += ["BRAIN does not win over the folder beside"] * (brain(work, {"BRAIN": str(t / "elsewhere")}, none)
                                                                != (t / "elsewhere").resolve())
        bad += ["a missing SKILL_LIBRARY is not passed over"] * (brain(work, {"SKILL_LIBRARY": str(none)}, none)
                                                                 != other.resolve())
        bad += ["the cloud path is not the last resort"] * (brain(t, {}, other) != other)
        (other / "skill-library" / "librarian" / "find.py").write_text(
            "import sys\nprint('\\u2192 \\u2014 ok ' + ' '.join(sys.argv[1:]))\n", encoding="utf-8")   # not in cp1252
        held = {k: os.environ.get(k) for k in ("SKILL_LIBRARY", "PYTHONIOENCODING", "PYTHONUTF8")}
        os.environ.update(SKILL_LIBRARY=str(other / "skill-library"), PYTHONIOENCODING="cp1252", PYTHONUTF8="0")  # the PC's pipe
        try:
            code, out = find(["x"], work)
        finally:
            for k, v in held.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        bad += [f"find: a finder printing outside cp1252 broke the pipe: {code} {out[-80:]!r}"] * (code != 0 or out != "\u2192 \u2014 ok x")
    src = Path(__file__).read_text(encoding="utf-8")
    bad += ["a drive-letter path to brain or the old Autotrade library came back"] * ("C:/" + "Autotrade" in src or "C:/" + "brain" in src)
    print("\n".join(bad) or "brainpath selftest OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["find"]:
        code, out = find(argv[1:])
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")     # a cp1252 console shows `?`, never a crash
        print(out)
        return code
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    top = brain()
    print(top if top is not None else NO_LIB)
    return 0 if top is not None else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
