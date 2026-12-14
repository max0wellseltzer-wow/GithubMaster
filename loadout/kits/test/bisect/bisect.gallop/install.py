"""Give a repo's sessions a tool that finds the commit that broke a command, by code, in one call (the first-bad skill).

    python <GithubMaster>/loadout/kits/test/bisect/bisect.gallop/install.py <repo>
    python install.py --selftest

Writes one skill, .claude/skills/first-bad/: first_bad.py (its docstring says how it searches and what it assumes)
and the SKILL.md below, which is all a session is told: when to run it and how to read its answer. No hook. The
skill's name and one-sentence description ride in every session's skill list; the rest is read only when it is used.
Needs a git repo with history; with none the tool says so. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FOLDER = ".claude/skills/first-bad"
SKILL = """---
name: first-bad
description: Find the commit that broke a test or command, by code, in one call. Use when something that passed before fails now and the cause is not in sight.
---

Run, from the repo:

    python .claude/skills/first-bad/first_bad.py "<the failing command>"

It runs the command in a throwaway worktree at HEAD, then 1, 2, 4, 8 ... commits back until it passes, then
halves the gap. Your folder is not touched. Read the first line of the answer:

- `FIRST BAD: <commit>`: the commit that broke it, the files it changed and the failure's last lines. Read that
  commit's diff (`git show <commit>`) before anything else.
- `PASSES AT HEAD`: the break is in uncommitted work. Look at `git diff`.
- `FAILS IN EVERY COMMIT`: it never passed, or it needs a file git does not track (a virtual environment, .env).
- `COULD NOT RUN`: the reason follows.

Give the narrowest command that shows the failure (one test, not the suite): it is run once per step.
`--timeout SECONDS` bounds one run (600 by default). A command that fails at random gives a wrong commit.
"""


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / FOLDER
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "first_bad.py", dest / "first_bad.py")
    (dest / "SKILL.md").write_text(SKILL, encoding="utf-8", newline="\n")
    settings_merge.allow_new(repo, [FOLDER + "/*"], "bisect.gallop")


def selftest() -> int:
    import tempfile
    want = {
        '.claude/skills/first-bad/SKILL.md': 'first-bad',
        '.claude/skills/first-bad/first_bad.py': 'S:first_bad.py',
        'config/allowed-new.txt': '# added by bisect.gallop',
    }
    with tempfile.TemporaryDirectory() as tmp:
        ghost = Path(tmp) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(tmp).iterdir())   # nothing created
        repo = Path(tmp) / "repo"
        repo.mkdir()
        install(repo)
        made = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert made == sorted(want), made
        for rel, how in want.items():
            text = (repo / rel).read_bytes()
            if how.startswith(("S:", "K:")):
                src = (HERE if how[0] == "S" else settings_merge.LOADOUT / "kits") / how[2:]
                assert text == src.read_bytes() and text, rel
            else:
                assert how.encode() in text, (rel, how)
        before = {rel: (repo / rel).read_bytes() for rel in want}
        install(repo)   # again: same files, same bytes, nothing doubled
        after = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert after == made and {rel: (repo / rel).read_bytes() for rel in want} == before
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bisect.gallop installed")
