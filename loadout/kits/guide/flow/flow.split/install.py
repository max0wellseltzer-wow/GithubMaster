"""Big asks are split into 3-7 one-subject blocks in .flow/plan.md before any work, then worked one burst each.

Why: Max, 2026-12-11: "if we have a way to automatically or semi-automatically break down tasks ... Claude will
think and feel about one thing ... in one burst, and then a hook will be in charge of making sure the other burst is
coordinated". One task spread across turns scored 39% lower (Breunig, "How Long Contexts Fail", 2025, cited in
goal.line); a big ask cut into one-subject blocks gives each burst a small whole.
The whole flow protocol in one install: the hook (gate, brief, hand-back and verdict rules) and the flow skills
(flow-blocks with its `bursts` flow: split, then per block dream, burst, judge; save-gate, evolve, handoff).
Cost every session: 0 bytes at start; one hook run per prompt, per tool call and per helper's end; ~900 bytes when a
big ask opens a split, one refusal line per write refused until the plan is whole; the four skills' names and one
sentence each in the skill list.
Measured: not measured.
The hook itself is flow_split.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies flow_split.py and hookkit.py to .claude/hooks/, wires the hooks,
                                         installs the flow skills (flow-blocks, flow-blocks-sop, save-gate, first-hand)
    python -B install.py --selftest
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402
import skillsGHM  # noqa: E402

SKILLS = ["flow-blocks", "flow-blocks-sop", "save-gate", "first-hand"]
EVENTS = {"UserPromptSubmit": "", "PreToolUse": "", "SubagentStop": ""}


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.kit(HERE, repo, "flow_split.py", EVENTS, "--hook")
    skillsGHM.install(repo, skillsGHM.choose(SKILLS, False))
    settings_merge.ignore(repo, [".claude/hooks/__pycache__/"], "flow.split")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    for event in EVENTS:
        lines = [h["command"] for g in hooks.get(event, []) for h in g["hooks"] if "flow_split.py" in h["command"]]
        bad += [f"{event} runs flow_split.py {len(lines)} times after two installs, not once"] * (len(lines) != 1)
    bad += [f"skill {s} not installed" for s in SKILLS if not (repo / ".claude" / "skills" / s / "SKILL.md").is_file()]
    page = (repo / ".claude" / "skills" / "flow-blocks" / "SKILL.md").read_text(encoding="utf-8")
    bad += ["{{GHM}} left in the installed flow-blocks skill"] * ("{{GHM}}" in page)
    bad += ["the bursts flow is not in the installed skill"] * ("`bursts`" not in page)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("FLOW SPLIT INSTALL FAILED" if bad else "FLOW SPLIT INSTALL OK (3 hooks once, 4 skills)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("flow.split installed")
