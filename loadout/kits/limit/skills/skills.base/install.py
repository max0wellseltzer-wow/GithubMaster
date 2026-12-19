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
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --skill. Sessions cannot edit this file."], repo=repo)
    settings_merge.append_lines(repo / FILE, [f"library = {library.as_posix()}", *skills], repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE], repo=repo)
    settings_merge.allow_new(repo, [FILE], "skills.base")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])



def selftest() -> int:
    """Installed into a throwaway git repo with a throwaway library: a skill the library lacks is refused with nothing
    written; then skills_start.py and its hook, config/skills.txt naming the library and the skill, the file
    protected, a second install changes nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        settings = lambda: json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        library = Path(tmp) / "library"
        (library / "alpha").mkdir(parents=True)
        (library / "alpha" / "SKILL.md").write_text("---\nname: alpha\ndescription: a test skill\n---\n", encoding="utf-8")
        try:
            install(repo, ["alpha", "nosuch"], library)
            bad.append("a skill the library lacks was taken")
        except SystemExit as refusal:
            bad += ["the refusal does not name the missing skill"] * ("nosuch" not in str(refusal))
        bad += ["a refused install wrote files"] * bool(tree(repo))
        install(repo, ["alpha"], library)
        copied = repo / ".claude" / "hooks" / "skills_start.py"
        bad += ["skills_start.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "skills_start.py").read_bytes())
        lines = (repo / FILE).read_text(encoding="utf-8").splitlines()
        bad += ["config/skills.txt does not name the library and the skill"] * (f"library = {library.resolve().as_posix()}" not in lines or "alpha" not in lines)
        bad += ["config/skills.txt is not in config/do-not-edit.txt"] * (FILE not in (repo / "config/do-not-edit.txt").read_text(encoding="utf-8").splitlines())
        bad += ["sessions may edit config/skills.txt"] * (f"Edit({FILE})" not in settings().get("permissions", {}).get("deny", []))
        bad += ["the SessionStart hook is missing"] * (HOOK not in [h["command"] for g in settings()["hooks"].get("SessionStart", []) for h in g["hooks"]])
        before = tree(repo)
        install(repo, ["alpha"], library)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        said = subprocess.run([sys.executable, "-S", "-B", str(copied)], capture_output=True, text=True, encoding="utf-8").stdout
        bad += ["the installed hook does not name the skill with its description"] * ("alpha - a test skill" not in said)
        # opt-in BRAIN_REPO mode, folded in from skills.librarian (2026-12-18)
        brain = Path(tmp) / "brain"
        (brain / "skill-library" / "librarian").mkdir(parents=True)
        (brain / "skill-library" / "librarian" / "find.py").write_text(
            "print('0.9  gamma  /p/gamma  - g')\nprint('0.8  delta  /p/delta  - d')\nprint('0.7  eps  /p/eps  - e')\nprint('0.1  zeta  /p  - z')\n", encoding="utf-8")
        (repo / "README.md").write_text("# t\n\nA workspace for sessions that check their own claims.\n", encoding="utf-8")
        run = lambda **env: subprocess.run([sys.executable, "-S", "-B", str(copied)], capture_output=True, text=True, encoding="utf-8",
                                           env={**__import__("os").environ, "BRAIN_REPO": "", **env}).stdout
        bad += ["BRAIN_REPO unset still named brain skills"] * ("[librarian]" in run())
        said = run(BRAIN_REPO=str(brain))
        bad += [f"BRAIN_REPO set did not name three skills: {said!r}"] * ("[librarian] skills for this repo's work: gamma, delta, eps" not in said or "zeta" in said)
        bad += ["BRAIN_REPO mode dropped the pinned skill"] * ("alpha - a test skill" not in said)
        bad += [f"a BRAIN_REPO with no find.py was not refused: {run(BRAIN_REPO=str(Path(tmp) / 'none'))!r}"] * ("REFUSED" not in run(BRAIN_REPO=str(Path(tmp) / "none")))
    for item in bad:
        print("  " + item)
    print("SKILLS.BASE FAILED" if bad else "SKILLS.BASE OK")
    return 1 if bad else 0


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
