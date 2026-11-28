"""Make every interactive session in a repo lean: the levers of ticket 22-cards that have a settings form.

    python <GithubMaster>/loadout/kits/limit/budget/budget.lean/install.py <repo>
    python install.py --selftest

Writes, merged with what is there (settings_merge): deny rules for tools a coding session here does not call
(Skill, whose deny also drops the skills listing from every start, ~7k tokens; Workflow, ListAgents,
ReadNotifications, ShowOnboardingRolePicker); env CLAUDE_CODE_EFFORT_LEVEL=low and CLAUDE_CODE_DISABLE_THINKING=1
(a value the repo already sets is kept); and .claude/rules/lean.md, the lean rule, loaded at every start (one line).
Each was seen reaching the request (2026-11-25, through a logging proxy: effort "low", no thinking block, the tool
gone, no skills listed). Measured as a stack in `claude -p` (lean_p.py has the numbers): -72% on a 7-turn session
with this stack's tool set. Not measured: hard coding work, where low effort and no thinking may cost right answers.
Back out one lever: delete its env line or deny line from .claude/settings.json; the rule: delete .claude/rules/lean.md.
Typed /skill-name commands still run with Skill denied (they expand before the model sees them). Safe to run again.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402
sys.path.insert(0, str(HERE))
from lean_p import LEAN  # noqa: E402

DENY = ["Skill", "Workflow", "ListAgents", "ReadNotifications", "ShowOnboardingRolePicker"]
ENV = {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"not a folder: {repo}")
    settings_merge.merge(repo, deny=DENY)
    settings_merge.env(repo, ENV)
    rule = repo / ".claude" / "rules" / "lean.md"
    rule.parent.mkdir(parents=True, exist_ok=True)
    rule.write_text(LEAN + "\n", encoding="utf-8")


def selftest() -> int:
    import json
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({"env": {"CLAUDE_CODE_EFFORT_LEVEL": "high"},
                                                                     "permissions": {"deny": ["Artifact"]}}))
        install(repo)
        install(repo)
        s = json.loads((repo / ".claude" / "settings.json").read_text())
        deny = s["permissions"]["deny"]
        bad += ["a deny rule already there was lost"] * ("Artifact" not in deny)
        bad += ["Skill is not denied"] * ("Skill" not in deny)
        bad += ["a second run doubled a rule"] * (deny.count("Skill") != 1)
        bad += ["the repo's own effort was overwritten"] * (s["env"]["CLAUDE_CODE_EFFORT_LEVEL"] != "high")
        bad += ["thinking is not off"] * (s["env"].get("CLAUDE_CODE_DISABLE_THINKING") != "1")
        bad += ["the lean rule is not written"] * (not (repo / ".claude/rules/lean.md").read_text().startswith("Work lean"))
    for b in bad:
        print("  " + b)
    print("BUDGET LEAN FAILED" if bad else "BUDGET LEAN OK (merged, kept the repo's own values, idempotent, rule written)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("budget.lean installed")
