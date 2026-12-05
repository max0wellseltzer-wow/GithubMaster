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
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        assert [p.name for p in repo.iterdir()] == [".claude"] and [p.name for p in (repo / ".claude").iterdir()] == ["settings.json"]
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        perms = json.loads(first)["permissions"]
        lit_deny = ["Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)", "Read(**/*.pem)", "Read(**/*.key)",
                    "Read(~/.ssh/**)", "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)",
                    "Bash(git push * -f*)", "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push --mirror*)",
                    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .*)", "Bash(git restore .*)",
                    "Bash(git stash drop*)", "Bash(git stash clear*)", "Bash(git filter-branch*)", "Bash(git filter-repo*)",
                    "Bash(gh repo delete*)", "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)", "Bash(git add -A*)",
                    "Bash(git add --all*)", "Edit(data/records/**)", "Write(data/records/**)"]
        lit_ask = ["Bash(git commit*)", "Bash(git push*)", "Bash(claude plugin*)"]
        assert len(lit_deny) == 30 and len(set(lit_deny)) == 30 and len(DENY) == 30
        for rule in lit_deny:
            assert rule in perms["deny"], rule
        for rule in lit_ask:
            assert rule in perms["ask"], rule
        assert len(perms["deny"]) == len(set(perms["deny"])) == len(set(settings_merge.forms(lit_deny)))
        assert len(perms["ask"]) == len(set(perms["ask"])) == len(set(settings_merge.forms(lit_ask)))
        assert not set(perms["deny"]) & set(perms["ask"])
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and sorted(p.name for p in Path(t).iterdir()) == ["r"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("deny.base installed")
