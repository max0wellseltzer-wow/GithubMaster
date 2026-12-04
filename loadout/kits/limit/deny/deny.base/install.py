"""Deny rules for what cannot be taken back: secrets read into the transcript, rewritten or deleted
GitHub history, thrown-away uncommitted work. Deny rules run before auto mode and cannot be
overridden by it. Three ask rules: every `git commit`, `git push` and `claude plugin ...` waits for
Max's yes, in every permission mode.

    python <GithubMaster>/loadout/kits/limit/deny/deny.base/install.py <repo>
    python install.py --selftest

Stacks on anything; merged with any deny and ask rules already there.
"""

import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .*)", "Bash(git restore .*)",
    "Bash(git stash drop*)", "Bash(git stash clear*)", "Bash(git filter-branch*)", "Bash(git filter-repo*)",
    "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
    "Bash(git add -A*)", "Bash(git add --all*)",
    "Edit(data/records/**)", "Write(data/records/**)",
]
# settings_merge writes every rule here in every form. `claude plugin` installs, removes and switches plugins
# for the whole PC. Max, 2026-11-17, asked whether a session can do that without him. It could. Now it asks.
ASK = ["Bash(git commit*)", "Bash(git push*)", "Bash(claude plugin*)"]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=DENY, ask=ASK)


def selftest() -> int:
    """Installed into a throwaway git repo that has rules of its own: every deny rule in every shell form, the three
    ask rules, the repo's own rules kept, no hook written and no plain `git status` denied, a second install changes
    nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".claude").mkdir()
        (repo / ".claude/settings.json").write_text(json.dumps({"permissions": {"deny": ["Read(./mine)"], "ask": ["Bash(make deploy*)"]}}), encoding="utf-8")
        install(repo)
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        deny, ask = settings["permissions"].get("deny", []), settings["permissions"].get("ask", [])
        bad += [f"not denied: {sorted(set(settings_merge.forms(DENY)) - set(deny))}"] * (not set(settings_merge.forms(DENY)) <= set(deny))
        bad += ["`git -C <folder> reset --hard` and PowerShell's are not denied"] * (not {"Bash(git -C * reset --hard*)", "PowerShell(git reset --hard*)"} <= set(deny))
        bad += [f"not asked: {sorted(set(settings_merge.forms(ASK)) - set(ask))}"] * (not set(settings_merge.forms(ASK)) <= set(ask))
        bad += ["the repo's own rules were lost"] * ("Read(./mine)" not in deny or "Bash(make deploy*)" not in ask)
        bad += ["a hook was written"] * ("hooks" in settings)
        bad += ["a plain git status or a commit is denied"] * any(rule in deny for rule in ("Bash(git status*)", "Bash(git commit*)"))
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
    for item in bad:
        print("  " + item)
    print("DENY.BASE FAILED" if bad else "DENY.BASE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.base installed")
