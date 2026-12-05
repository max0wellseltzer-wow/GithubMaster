"""rule_mirror - the forms one Bash permission rule takes, and which of them a repo's settings hold.

    python -B <GithubMaster>/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "<rule>"              # read only
    python -B <GithubMaster>/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "<rule>" --add deny  # writes
    python -B <GithubMaster>/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "<rule>" --add ask   # writes
    python -B <GithubMaster>/loadout/skills/setup/permission-rule-mirror/rule_mirror.py --selftest

Claude Code matches a rule against the command as typed, so one Bash rule needs four forms: Bash and PowerShell,
each also as `git -C <folder>` for a git rule. settings_merge.forms() writes all of them. --add goes through
settings_merge.merge(), which appends only, and it also sets the owner's name in the file's env if it is not set.
Standard library only.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

FILE = Path(".claude") / "settings.json"


def read_lists(repo: Path) -> tuple[list, list]:
    """The deny and ask lists the repo's settings hold now."""
    settings = json.loads((repo / FILE).read_text(encoding="utf-8-sig")) if (repo / FILE).is_file() else {}
    perms = settings.get("permissions", {})
    return perms.get("deny", []), perms.get("ask", [])


def table(rule: str, deny: list, ask: list) -> list[tuple[str, str]]:
    """Each form of the rule, and where it is: deny, ask, both, or MISSING."""
    rows = []
    for form in settings_merge.forms([rule]):
        where = [name for name, rules in (("deny", deny), ("ask", ask)) if form in rules]
        rows.append((form, "+".join(where) or "MISSING"))
    return rows


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    repo, rule = Path(argv[0]), argv[1]
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    if "--add" in argv:
        kind = argv[argv.index("--add") + 1]
        if kind not in ("deny", "ask"):
            print("REFUSED: --add takes deny or ask")
            return 2
        settings_merge.merge(repo, **{kind: [rule]})
        print(f"ADDED to {kind}: {rule} (every form, append only)")
    deny, ask = read_lists(repo)
    rows = table(rule, deny, ask)
    for form, where in rows:
        print(f"{where:<9} {form}")
    missing = sum(1 for _, where in rows if where == "MISSING")
    print(f"{len(rows) - missing} of {len(rows)} forms present; {missing} missing")
    return 1 if missing else 0


def selftest() -> int:
    bad = []
    rule = "Bash(git push --force*)"
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / FILE).write_text(json.dumps({"permissions": {"deny": ["Bash(git push --force*)"]}}), encoding="utf-8")
        rows = table(rule, *read_lists(repo))
        if len(rows) != 4:
            bad.append(f"a git Bash rule should have 4 forms, got {len(rows)}")
        if sum(1 for _, where in rows if where == "deny") != 1:
            bad.append("the one form in the file was not found")
        settings_merge.merge(repo, deny=[rule])
        if any(where == "MISSING" for _, where in table(rule, *read_lists(repo))):
            bad.append("--add left a form missing")
        if table("Read(./secret)", [], []) != [("Read(./secret)", "MISSING")]:
            bad.append("a non-Bash rule should be one form")
    print("\n".join(bad) or "selftest: ok (4 forms for a git Bash rule, missing ones found, add fills them)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
