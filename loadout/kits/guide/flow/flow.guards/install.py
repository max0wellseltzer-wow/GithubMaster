"""flow.guards: a flow's step brings its own guards, on duty while the run stands on it and gone when it ends (flow_guards.py).

    python <GithubMaster>/loadout/kits/guide/flow/flow.guards/install.py <repo>

Why: Max's handoff of 2026-12-26, item 3: "a step brings its own guards and drops them when it ends". A guard put in a project for
good watches every session; most dangers belong to one kind of work: a thinking step should edit nothing, a shipping step
should not push to main.
Cost every session: the flow-blocks skill's line in the skill list, about 330 bytes; nothing more unless a guard speaks; one python run at each tool call, prompt
and stop. While a step has guards, one more run for each of their hooks.
Measured: not measured as a stack yet.
Copies the script, kits/hookkit.py, flow.mod's flow_mod.py and GHM modular's hybrid.py to .claude/hooks/, and installs the
flow-blocks skill; the runner and the flows stay in GithubMaster.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path[:0] = [str(LOADOUT), str(HERE)]
import flow_guards  # noqa: E402
import settings_merge  # noqa: E402
import skillsGHM  # noqa: E402


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.place(LOADOUT.parent / "apps" / "modular", repo, "hybrid.py")
    settings_merge.place(HERE.parent / "flow.mod", repo, "flow_mod.py")
    settings_merge.kit(HERE, repo, "flow_guards.py", dict.fromkeys(flow_guards.EVENTS, ""), "--hook")
    skillsGHM.install(repo, skillsGHM.choose(["flow-blocks"], False))


def selftest() -> int:
    import subprocess
    top, bad = flow_guards.kit.sandbox(), []
    install(top)
    install(top)
    hooks = json.loads((top / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    for event in flow_guards.EVENTS:
        lines = [h["command"] for g in hooks.get(event, []) for h in g["hooks"] if "flow_guards.py" in h["command"]]
        bad += [f"{event} runs flow_guards.py {len(lines)} times after two installs, not once"] * (len(lines) != 1)
    own = top / ".claude" / "flow" / "flows"
    own.mkdir(parents=True)
    (own / "t.flow").write_text("goal: x\nwork guards=secrets.write\nhandoff\n", encoding="utf-8")
    env = {k: v for k, v in flow_guards.kit.os.environ.items() if k != "CLAUDECODE"}
    flow = lambda *w: subprocess.run([sys.executable, "-B", str(LOADOUT / "skills/flow/flow-blocks/flow.py"), *w], cwd=top, env=env, capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    ev = {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "1", "tool_name": "Write",
          "tool_input": {"file_path": str(top / "k.py"), "content": 'AWS_KEY = "AKIA' + 'Q3EGRZ7TPLM4XWVB"\n'}}      # made up
    line = hooks["PreToolUse"][0]["hooks"][0]["command"].replace("$CLAUDE_PROJECT_DIR", top.as_posix()).replace("python ", f'"{Path(sys.executable).as_posix()}" ', 1)
    ask = lambda: subprocess.run(line, shell=True, cwd=top, env=env, input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    flow("run", "t")
    ran = ask()
    bad += [f"the installed hook lets a key by in the guarded step: {ran.stdout} {ran.stderr[-300:]}"] * ('"deny"' not in ran.stdout)
    flow("done", "--note", "x")
    ran = ask()
    bad += [f"the installed hook still speaks in the next step: {ran.stdout}"] * bool(ran.stdout or ran.stderr)
    flow_guards.kit.shutil.rmtree(top, ignore_errors=True)
    bad += settings_merge.unmade_repo(Path(__file__))
    return flow_guards.kit.report("FLOW GUARDS INSTALL", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("flow.guards installed")
