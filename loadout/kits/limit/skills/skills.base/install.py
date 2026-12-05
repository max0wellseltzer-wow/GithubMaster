"""Connect a repo to the skill library GithubMaster holds: the skills its work needs are named to every session.

    python <GithubMaster>/loadout/kits/limit/skills/skills.base/install.py <repo> [--skill <name> ...] [--library <folder>]
    python install.py --selftest

The library is GithubMaster's own clone, workshop/vendor/skill-libraryGHM (Max, 2026-11-17: clone it, and
let it drift from the one it was cloned from). It is not installed in Claude Code, so it costs no context;
the price is that a session never uses a skill it was not told about. This kit keeps the telling in one
protected list, config/skills.txt, and skills_start.py prints it at session start with each skill's own
description and the library's finder (findGHM.py beside it, else its own librarian/find.py). With no skill
named, the finder line alone is printed: that line (the "lamp") took a median run -32%, 4 of 5 right, against
nothing, 5 v 5 (wayfinder 22, wave 3). --skill adds a name, and refuses one the
library does not have: that is how a stack says which skills its kind of work needs. Max adds a line for
one he wants. Sessions cannot edit the file. Where the library is, is a line of that file, written here
from where this GithubMaster is (--library names another, as on a PC whose library is elsewhere).
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = "config/skills.txt"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/skills_start.py"'
LIBRARY = G.parent / "workshop" / "vendor" / "skill-libraryGHM"


def install(repo: Path, skills: list, library: Path = LIBRARY) -> None:
    repo, library = settings_merge.repo_folder(repo).resolve(), Path(library).resolve()
    missing = [name for name in skills if not (library / name / "SKILL.md").is_file()]
    if missing:
        raise SystemExit(f"REFUSED: not in {library}: {', '.join(missing)}.")
    dest = repo / ".claude" / "hooks" / "skills_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "skills_start.py", dest)
    settings_merge.append_lines(repo / FILE, ["# One skill name per line, from the library named below. Named to every session here.",
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --skill. Sessions cannot edit this file."])
    settings_merge.append_lines(repo / FILE, [f"library = {library.as_posix()}", *skills])
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE])
    settings_merge.allow_new(repo, [FILE], "skills.base")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo, lib = Path(t) / "r", Path(t) / "lib"
        repo.mkdir()
        for n in ("alpha", "beta"):
            (lib / n).mkdir(parents=True)
            (lib / n / "SKILL.md").write_text(f"---\nname: {n}\n---\n", encoding="utf-8")

        def files() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*") if p.is_file()}

        try:
            install(repo, ["nope"], lib)
        except SystemExit as e:
            assert str(e).startswith("REFUSED") and "nope" in str(e), e
        else:
            raise AssertionError("a skill the library lacks was not refused")
        assert files() == {}
        install(repo, ["alpha", "beta"], lib)
        first = files()
        assert (repo / ".claude" / "hooks" / "skills_start.py").read_bytes() == (HERE / "skills_start.py").read_bytes()
        lines = (repo / FILE).read_text(encoding="utf-8").splitlines()
        assert lines.count("alpha") == 1 and lines.count("beta") == 1 and f"library = {lib.resolve().as_posix()}" in lines
        assert FILE in (repo / "config" / "do-not-edit.txt").read_text(encoding="utf-8").splitlines()
        assert "config/skills.txt" in (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8").splitlines()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert "Edit(config/skills.txt)" in cfg["permissions"]["deny"] and "Write(config/skills.txt)" in cfg["permissions"]["deny"]
        hooks = cfg["hooks"]
        assert list(hooks) == ["SessionStart"] and "skills_start.py" in hooks["SessionStart"][0]["hooks"][0]["command"]
        install(repo, ["alpha", "beta"], lib)
        assert files() == first   # twice is safe
        ghost = Path(t) / "ghost"
        try:
            install(ghost, ["alpha", "beta"], lib)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and sorted(p.name for p in Path(t).iterdir()) == ["lib", "r"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--skill", action="append", default=[], help="a library skill this repo's work needs")
    ap.add_argument("--library", type=Path, default=LIBRARY, help="the skill library folder, if not GithubMaster's own")
    a = ap.parse_args()
    install(a.repo, a.skill, a.library)
    print("skills.base installed")
