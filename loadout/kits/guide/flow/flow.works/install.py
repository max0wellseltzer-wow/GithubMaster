"""flow.works: the proven workflows come up by themselves when a prompt is about one (flow_works.py); `works: <plain words>`
picks one by hand, and a run that was started is not left half done.

    python <GithubMaster>/loadout/kits/guide/flow/flow.works/install.py <repo>

Why: Max, 2026-12-24: the workflows "should turn up by themselves when your words fit, instead of waiting to be called".
Cost every session: 0 bytes at start unless a run is unfinished (one line); one hook run a prompt (about 25 ms of chooser), about
270 bytes on a prompt that is about a flow and nothing on the rest; one line at a stop that leaves a run half done, once a step.
Measured: on 245 real prompts of the owner's it speaks on 6, each about the flow it names (works/choose.py, offer()); what a
workflow saves over plain work is in loadout/skills/flow/flow-blocks/WORKS.md. Copies the script and kits/hookkit.py to
.claude/hooks/ and installs three skills (flow-blocks; works and works-rare, 500 bytes of listing, so Claude finds them by itself); the flows stay in GithubMaster. Stacks on flow.split (`flow:` is its word).
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402
import skillsGHM  # noqa: E402

EVENTS = {"UserPromptSubmit": "", "SessionStart": "", "Stop": ""}


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.kit(HERE, repo, "flow_works.py", EVENTS, f'--hook "{(LOADOUT / "skills" / "flow" / "flow-blocks").as_posix()}"')
    skillsGHM.install(repo, skillsGHM.choose(["flow-blocks", "works", "works-rare"], False))


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += [f"the skill {n} did not come along" for n in ("flow-blocks", "works", "works-rare") if not (repo / ".claude" / "skills" / n / "SKILL.md").is_file()]
    for event in EVENTS:
        lines = [h["command"] for g in hooks.get(event, []) for h in g["hooks"] if "flow_works.py" in h["command"]]
        bad += [f"{event} runs flow_works.py {len(lines)} times after two installs, not once"] * (len(lines) != 1)
    ran = subprocess.run(lines[0].replace("$CLAUDE_PROJECT_DIR", repo.as_posix()).replace("python ", f'"{Path(sys.executable).as_posix()}" ', 1), shell=True, cwd=repo, text=True, encoding="utf-8",
                         input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "session_id": "1", "prompt": "works: red-lock"}), capture_output=True)
    bad += [f"the installed hook does not find the flows: {ran.stdout} {ran.stderr[-200:]}"] * ("run red-lock" not in ran.stdout)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("FLOW WORKS INSTALL FAILED" if bad else "FLOW WORKS INSTALL OK (3 hooks once, the skill, the flows found from another repo)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("flow.works installed")
