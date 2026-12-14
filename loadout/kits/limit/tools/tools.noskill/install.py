"""Deny the Skill tool in a repo's sessions: the skills listing leaves every start, typed /skill-name still runs.

    python <GithubMaster>/loadout/kits/limit/tools/tools.noskill/install.py <repo>
    python install.py --selftest

Measured 2026-11-27, a GithubMaster session (haiku, "Reply with only: OK", its own settings and hooks), 3 runs each,
tokens the first request read (medians): as it is 36,868; skillListingBudgetFraction 0: 20,218 (-45%, and Max's account
skills, /sutra, /longrun and the rest, vanish from the slash commands: 113 commands fell to 49); Skill denied:
16,865 (-54%, all 113 commands kept). Typed /anthropic-skills:sutra with Skill denied still loads the skill (that
request read 1,408 tokens more than the same question untyped, 1 run each): the command expands before the model sees it.
What is lost: the model cannot start a skill by itself. lean-long's step 6 tells it where SKILL.md files are.
Merged with the repo's own rules; safe to run again. Back out: delete "Skill" from .claude/settings.json's deny.
No repo, a flag (`--help`) or a path that is no folder is refused: nothing is written and the two lines above are printed.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

DENY = ["Skill"]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=DENY)


def selftest() -> int:
    import tempfile
    repo = Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Bash(rm -rf*)"]}}))
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad = ["the repo's own rule was lost"] * ("Bash(rm -rf*)" not in deny)
    bad += ["Skill is not denied once"] * (deny.count("Skill") != 1)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("TOOLS NOSKILL FAILED" if bad else "TOOLS NOSKILL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.noskill installed")
