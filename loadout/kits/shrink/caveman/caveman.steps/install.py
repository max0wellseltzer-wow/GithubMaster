"""Step-by-step beats terse when a person asks how, and what only they can do is marked: a prompt that asks how gets numbered literal steps, and each session is told to put the person's own steps under YOUR TURN, whatever reply style is on.

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.steps/install.py <repo>
    python install.py --selftest

Copies steps_line.py (and kits/hookkit.py, which says what a person typed) to .claude/hooks/ and adds a UserPromptSubmit and a SessionStart hook; steps_line.py's docstring says which
prompts count. Why (2026-11-29): caveman, the Concise style and a lean preset all said "short", and a person
asking "how do I save it" four times got file paths, never the clicks. nearest: caveman.gate (a terse line on a
question); delta: the opposite line, on instructions only, so a terse workspace still answers "how" in full.
Cost every session: about 60 tokens at start (cached after); one hook process per prompt; about 55 tokens only on a prompt that asks how.
Not measured on the bench. Stacks on anything, with or without the caveman plugin. Safe to run again.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/steps_line.py"'


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "steps_line.py", hooks / "steps_line.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # says what a person typed
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
                                "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}]})
    return hooks / "steps_line.py"


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    hook = install(repo)
    install(repo)
    groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    bad += ["installed twice, the hook is there twice"] * (len(groups) != 1)
    said = subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps({"prompt": "how do I save it?"}),
                          capture_output=True, text=True, encoding="utf-8").stdout
    bad += ["the installed hook says nothing to a how"] * ("numbered steps" not in said)
    bad += ["hookkit.py (which says what a person typed) is not beside the installed hook"] * (not (hook.parent / "hookkit.py").is_file())
    said = subprocess.run([sys.executable, "-S", "-B", str(hook)], capture_output=True, text=True, encoding="utf-8",
                          input=json.dumps({"prompt": "<agent-message from=\"a\">the steps it took</agent-message>"})).stdout
    bad += ["the installed hook speaks on a helper's report"] * bool(said.strip())
    starts = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"].get("SessionStart", [])
    bad += ["no single SessionStart hook"] * (len(starts) != 1)
    told = subprocess.run([sys.executable, "-S", "-B", str(hook), "--start"], input="{}", capture_output=True,
                          text=True, encoding="utf-8").stdout
    bad += ["the start hook does not mark YOUR TURN"] * ("YOUR TURN" not in told)
    bad += ["the hook script's own test fails"] * subprocess.run([sys.executable, "-S", "-B", str(hook), "--selftest"],
                                                                 capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("CAVEMAN.STEPS FAILED" if bad else "CAVEMAN.STEPS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("caveman.steps: UserPromptSubmit and SessionStart hooks installed")
