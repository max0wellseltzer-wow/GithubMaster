"""Deny rules for what cannot be taken back: secrets read into the transcript, rewritten or deleted
GitHub history, thrown-away uncommitted work. Deny rules run before auto mode and cannot be
overridden by it. One ask rule: every `claude plugin ...` waits for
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
# git commit and push asked too until 2026-12-06: in cloud sessions no approval card reached Max, sessions
# stalled, and about 25 of his replies in 78 sessions were about it. Max, 2026-12-06: remove them.
ASK = ["Bash(claude plugin*)"]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=DENY, ask=ASK)


def selftest() -> int:
    import json
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    settings_merge.merge(repo, deny=["Read(**/.venv/**)"])
    install(repo)
    install(repo)
    rules = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]
    for kind, mine in (("deny", DENY), ("ask", ASK)):
        held = rules.get(kind, [])
        bad += [f"{kind} lacks {rule}" for rule in settings_merge.forms(mine) if rule not in held]
        bad += [f"a {kind} rule was written twice"] * (len(held) != len(set(held)))
    bad += ["the repo's own deny rule was lost"] * ("Read(**/.venv/**)" not in rules.get("deny", []))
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
