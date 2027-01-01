"""Deny rules for what cannot be taken back: secrets read into the transcript, rewritten or deleted
GitHub history, thrown-away uncommitted work. Deny rules run before auto mode and cannot be
overridden by it. Three ask rules: every `git commit`, `git push` and `claude plugin ...` waits for
Max's yes, in every permission mode.

    python <GithubMaster>/loadout/kits/limit/deny/deny.base/install.py <repo>
    python install.py --selftest

Stacks on anything; merged with any deny and ask rules already there.
No repo, a flag (`--help`) or a path that is no folder is refused: nothing is written and the two lines above are
printed (selftest).
"""

import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

PROTECT = ["data/records/**"]      # one path or glob per line; each becomes its Edit and Write rule
DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .)", "Bash(git checkout -- . *)",
    "Bash(git checkout -- ./)", "Bash(git checkout -- ./ *)", "Bash(git checkout -- ..)", "Bash(git checkout -- .. *)",
    "Bash(git checkout -- ../)", "Bash(git restore .)", "Bash(git restore . *)", "Bash(git restore ./)",
    "Bash(git restore ./ *)", "Bash(git restore ..)", "Bash(git restore .. *)", "Bash(git restore ../)",
    "Bash(git stash drop*)", "Bash(git stash clear*)", "Bash(git filter-branch*)", "Bash(git filter-repo*)",
    "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
] + settings_merge.protect(PROTECT)
# `git add -A` / `--all` were denied here until 2026-12-19: staging is undone by `git restore --staged`, so it is not
# what this piece is for, and the rule refused whole commands that were fine. Secrets are kept out by .gitignore and
# the staged-secret-scan skill. RETIRED lists rules this piece once wrote, so a re-apply takes them out.
# `git restore .*` and `git checkout -- .*` were meant for the whole folder and also refused one file (`git restore
# ./docs/a.md`, `.gitignore`); since 2026-12-24 they name the whole folder only: `.`, `./` and `..` (the folder above,
# from a subfolder), alone or with more words after them (`git restore ./ --worktree`). A shell glob (`git restore ./*`)
# is left: a rule's `*` matches any text, so no rule refuses `./*` and lets `./docs/a.md` through (2027-01-01).
RETIRED = ["Bash(git add -A*)", "Bash(git add --all*)", "Bash(git checkout -- .*)", "Bash(git restore .*)"]
# settings_merge writes every rule here in every form. `claude plugin` installs, removes and switches plugins
# for the whole PC. Max, 2026-11-17, asked whether a session can do that without him. It could. Now it asks.
ASK = ["Bash(git commit*)", "Bash(git push*)", "Bash(claude plugin*)"]


FORCED = "Bash(rm -rf*)"           # refused the owner's own "delete the build folder" too (a session of 2026-12-31)


def guarded(repo: Path) -> bool:
    """guard.rmroot is in place here: it reads the owner's words, which a rule cannot."""
    return any((repo / ".claude" / folder / "guard_rmroot.py").is_file() for folder in ("hooks", "moments"))


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    by_guard = guarded(repo)
    settings_merge.merge(repo, deny=[rule for rule in DENY if not (by_guard and rule == FORCED)], ask=ASK)
    if by_guard:
        settings_merge.unpermit(repo, "deny", settings_merge.forms([FORCED]))
        settings_merge.env(repo, {"GHM_RM_RF": "guard"}, replace=True)
    settings_merge.unpermit(Path(repo).resolve(), "deny", settings_merge.forms(RETIRED))


def selftest() -> int:
    import json
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    settings_merge.merge(repo, deny=["Read(**/.venv/**)"] + RETIRED)
    install(repo)
    install(repo)
    rules = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
    for kind, mine in (("deny", DENY), ("ask", ASK)):
        held = rules.get(kind, [])
        bad += [f"{kind} lacks {rule}" for rule in settings_merge.forms(mine) if rule not in held]
        bad += [f"a {kind} rule was written twice"] * (len(held) != len(set(held)))
    bad += [f"retired rule still denied: {r}" for r in settings_merge.forms(RETIRED) if r in rules.get("deny", [])]
    bad += ["the repo's own deny rule was lost"] * ("Read(**/.venv/**)" not in rules.get("deny", []))
    bad += ["generated deny differs from the old literal list"] * (DENY[-2:] != ["Edit(data/records/**)", "Write(data/records/**)"] or len(DENY) != 40)
    (repo / ".claude" / "moments").mkdir()
    (repo / ".claude" / "moments" / "guard_rmroot.py").write_text("", encoding="utf-8")
    install(repo)
    now = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["beside guard.rmroot the rm -rf rule stayed, or the guard was not told"] * (
        FORCED in now["permissions"]["deny"] or now.get("env", {}).get("GHM_RM_RF") != "guard" or len(rules["deny"]) <= len(now["permissions"]["deny"]))
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/settings.json
    for item in bad:
        print("  " + item)
    print("DENY BASE FAILED" if bad else f"DENY BASE OK ({len(DENY)} deny rules, {len(ASK)} ask rules)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.base installed")
