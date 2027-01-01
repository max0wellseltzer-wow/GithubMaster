"""mirror.graft: GithubMaster's guards, run inside other coding agents and agent frameworks.

    python .ghm/graft/mirror_graft.py <agent>             the hook itself: an event on stdin, the agent's own kind of answer out
    python .ghm/graft/mirror_graft.py try "<command>"     what the guards say to a command; it is not run
    python .ghm/graft/mirror_graft.py status              which other agents this repo is set up for, and whether they are guarded
    python mirror_graft.py --selftest

mirror.agents prints the rules for another agent to read. This one holds it to them: every agent below calls a program
before it runs a tool, so the same guards that stand before Claude Code's tools stand before its tools too.

    agent      where install.py wires it                     a refusal           put to the person
    gemini     .gemini/settings.json    BeforeTool           decision: deny      ask
    qwen       .qwen/settings.json      PreToolUse           permissionDecision  ask
    codex      .codex/hooks.json        PreToolUse           permissionDecision  refused (Codex runs the tool on an `ask`)
    continue   .continue/settings.json  PreToolUse           permissionDecision  ask
    goose      .agents/plugins/ghm/     PreToolUse           decision: block     refused (it has two answers only)
    opencode   .opencode/plugins/ghm.js tool.execute.before  a thrown error      refused (the same)

In Python, for a framework that has no settings file (import this file from .ghm/graft):

    openai_agents()    a ToolInputGuardrail:  function_tool(..., tool_input_guardrails=[openai_agents()])
    pydantic_ai()      a capability:          Agent(..., capabilities=[pydantic_ai()])
    crewai()           registers a hook that stands before every tool of every crew
    adk()              a before_tool_callback: LlmAgent(..., before_tool_callback=adk())

Three things are translated: the tool's name, the argument that holds the command or the text, and the answer. A tool
nobody here knows is read by its arguments: one named command, cmd, script or code is a shell command; a path with a text is a
written file. A guard that crashes, or cannot be found, is put to the person: a guard that is silently missing looks like a
safe command.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUARDS = ("guard_rmroot", "guard_forcepush", "guard_curlpipe", "guard_worktree", "guard_live", "envdump_refuse", "secrets_write", "cut_ask")
SHELL = ("command", "cmd", "script", "code", "shell_command", "commands")
PATHS = ("file_path", "filePath", "path", "absolute_path", "filename", "target_file")
TEXTS = ("content", "new_string", "newString", "file_text", "text", "new_str", "contents", "patch", "input")
OLD = ("old_string", "before", "old_str", "oldString")          # goose says before and after
NEW = ("new_string", "after", "new_str", "newString")
ASKS = {"qwen", "continue", "gemini"}                       # the ones that put an `ask` to the person; the rest would run the tool or drop it
LOADED: list = []


def find(name: str) -> Path | None:
    """The guard's file: beside this one once grafted, in GithubMaster's own folders before that."""
    beside = HERE / f"{name}.py"
    if beside.is_file():
        return beside
    home = next((p for p in HERE.parents if p.name == "loadout"), None)
    return next(iter(sorted(home.glob(f"guards/*/*/{name}.py"))), None) if home else None


def guards() -> list:
    if not LOADED:
        for name in GUARDS:
            path = find(name)
            if not path:
                continue
            spec = importlib.util.spec_from_file_location(f"ghm_{name}", path)
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                LOADED.append((name, module.reply))
            except Exception as error:
                print(f"ghm graft: {name} did not load: {error}", file=sys.stderr)
    return LOADED


def translate(tool: str, given, cwd: str = "", session: str = "") -> dict | None:
    """The call as Claude Code would have told it; None when it neither runs a command nor writes a file."""
    if isinstance(given, str):
        try:
            given = json.loads(given)
        except ValueError:
            given = {"command": given} if "shell" in tool.lower() or tool.lower() in ("bash", "exec") else {}
    if not isinstance(given, dict):
        return None
    ev = {"hook_event_name": "PreToolUse", "session_id": session or "graft", "cwd": str(cwd or os.getcwd()), "transcript_path": ""}
    order = next((given[k] for k in SHELL if k in given and given[k]), None)
    if order is not None:
        line = order if isinstance(order, str) else " ".join(map(str, order)) if isinstance(order, list) else str(order)
        if isinstance(order, list) and len(order) > 2 and order[1] in ("-c", "-lc", "-Command"):     # ["bash", "-lc", "<line>"]
            line = str(order[2])
        return {**ev, "tool_name": "PowerShell" if "powershell" in tool.lower() or "pwsh" in tool.lower() else "Bash", "tool_input": {"command": line}}
    where = next((given[k] for k in PATHS if isinstance(given.get(k), str)), "")
    was, now = (next((given[k] for k in keys if isinstance(given.get(k), str)), None) for keys in (OLD, NEW))
    if where and was is not None and now is not None:        # told as a Write, one changed line would read as the whole file cut to one line
        return {**ev, "tool_name": "Edit", "tool_input": {"file_path": where, "old_string": was, "new_string": now, "replace_all": bool(given.get("replace_all"))}}
    text = next((given[k] for k in TEXTS if isinstance(given.get(k), str)), None)
    if text is not None:
        return {**ev, "tool_name": "Write", "tool_input": {"file_path": where or "patch", "content": text}}
    return None


def verdict(tool: str, given, cwd: str = "", session: str = "") -> tuple:
    """("allow" | "ask" | "deny", why). The strictest guard speaks; a call put to the person is not also let by."""
    ev = translate(tool, given, cwd, session)
    if ev is None:
        return "allow", ""
    if not guards():
        return "ask", "GithubMaster's guards are missing from .ghm/graft: install mirror.graft again"
    kept = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = ev["cwd"]
    worst = ("allow", "")
    try:
        for name, reply in guards():
            try:
                said = (reply(json.loads(json.dumps(ev))) or {}).get("hookSpecificOutput", {})
            except Exception as error:
                print(f"ghm graft: {name} failed: {error}", file=sys.stderr)
                if worst[0] == "allow":                      # a guard that broke has not said yes
                    worst = ("ask", f"GithubMaster's {name} broke on this call ({error}), so nobody checked it")
                continue
            how, why = said.get("permissionDecision"), said.get("permissionDecisionReason") or ""
            if how == "deny":
                return "deny", why
            if how == "ask" and worst[0] == "allow":
                worst = ("ask", why)
    finally:
        os.environ.pop("CLAUDE_PROJECT_DIR", None) if kept is None else os.environ.__setitem__("CLAUDE_PROJECT_DIR", kept)
    return worst


def firm(how: str, why: str) -> tuple:
    """For a host with no way to ask: what Claude Code would put to the person is refused, and the agent is told to put it to them."""
    return ("deny", f"{why}\nOnly the owner can say yes to this: tell them the exact command and let them run it.") if how == "ask" else (how, why)


def answer(agent: str, ev: dict) -> dict | None:
    """The agent's own shape. None says nothing, which every one of them reads as a yes."""
    given = ev.get("tool_input", ev.get("args", {}))
    how, why = verdict(str(ev.get("tool_name") or ev.get("tool") or ""), given, ev.get("cwd") or ev.get("working_dir") or "", str(ev.get("session_id") or ""))
    if agent not in ASKS:
        how, why = firm(how, why)
    if how == "allow":
        return None
    if agent == "gemini":
        return {"decision": how, "reason": why, **({"systemMessage": why} if how == "ask" else {})}
    if agent == "goose":
        return {"decision": "block", "reason": why}
    if agent == "opencode":
        return {"deny": why}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": how, "permissionDecisionReason": why}}


def openai_agents():
    from agents import ToolGuardrailFunctionOutput, ToolInputGuardrail

    def ghm(data):
        how, why = firm(*verdict(data.context.tool_name, data.context.tool_arguments))
        return ToolGuardrailFunctionOutput.allow() if how == "allow" else ToolGuardrailFunctionOutput.reject_content(why)
    return ToolInputGuardrail(guardrail_function=ghm, name="ghm")


def pydantic_ai():
    from pydantic_ai.capabilities import AbstractCapability
    from pydantic_ai.exceptions import ModelRetry

    class Ghm(AbstractCapability):
        async def before_tool_execute(self, ctx, *, call, tool_def, args):
            how, why = firm(*verdict(call.tool_name, args))
            if how != "allow":
                raise ModelRetry(why)
            return args
    return Ghm()


def crewai():
    from crewai.hooks import register_before_tool_call_hook

    def ghm(context):
        how, why = firm(*verdict(context.tool_name, context.tool_input))
        if how != "allow":
            print(f"ghm: {why}", file=sys.stderr)          # a crew is told only that the call was blocked; the person reads why here
            return False
        return None
    register_before_tool_call_hook(ghm)
    return ghm


def adk():
    def ghm(tool, args, tool_context):
        how, why = firm(*verdict(getattr(tool, "name", ""), args))
        return None if how == "allow" else {"error": why}
    return ghm


MARKS = {"gemini": (".gemini", "GEMINI.md"), "qwen": (".qwen", "QWEN.md"), "codex": (".codex", "AGENTS.md"), "continue": (".continue",), "goose": (".goosehints",),
         "opencode": (".opencode", "opencode.json"), "aider": (".aider.conf.yml", "CONVENTIONS.md")}


def status(repo: Path) -> str:
    """Which other agents this repo is set up for, and whether their calls meet the guards."""
    here = [a for a, marks in MARKS.items() if any((repo / m).exists() for m in marks)]
    grafted = (repo / ".ghm" / "graft" / "mirror_graft.py").is_file()
    return (f"Other agents this repo has files for: {', '.join(here) or 'none'}. GithubMaster's guards are {'in .ghm/graft' if grafted else 'not given to them yet'}.\n"
            "Give them: `python <GithubMaster>/loadout/kits/mirror/mirror/mirror.graft/install.py <repo>`; take them back with --undo.")


def selftest() -> int:
    import tempfile
    bad = []
    push = "git push --force origin main"                    # refused outright by guard.forcepush
    wipe = "terraform destroy -auto-approve"                 # put to the person by guard.live
    with tempfile.TemporaryDirectory() as t:
        calls = {"gemini": ("run_shell_command", "command"), "qwen": ("run_shell_command", "command"), "codex": ("Bash", "command"),
                 "continue": ("Bash", "command"), "goose": ("developer__shell", "command"), "opencode": ("bash", "command")}
        for agent, (tool, key) in calls.items():
            say = lambda c: answer(agent, {"tool_name": tool, "tool_input": {key: c}, "cwd": t})  # noqa: E731,B023
            bad += [f"{agent}: a force push was let by"] * (not say(push))
            bad += [f"{agent}: git status was stopped"] * bool(say("git status"))
            live = json.dumps(say(wipe))
            bad += [f"{agent}: terraform destroy was not {'asked' if agent in ASKS else 'refused'}: {live[:120]}"] * (('"ask"' in live) != (agent in ASKS) or live == "null")
        bad += ["a command given as a list was not read"] * (verdict("shell", {"command": ["bash", "-lc", push]}, t)[0] != "deny")
        bad += ["arguments given as JSON text were not read"] * (verdict("run", json.dumps({"cmd": push}), t)[0] != "deny")
        key = "AKIA" + "Q3EGRPL7MXZVT2WN"
        bad += ["a key written into a file was let by"] * (verdict("write_file", {"file_path": "a.py", "content": f"k = '{key}'"}, t)[0] == "allow")
        bad += ["a plain file was stopped"] * (verdict("write_file", {"file_path": "a.py", "content": "k = 1"}, t)[0] != "allow")
        bad += ["status saw an agent in an empty repo"] * ("none" not in status(Path(t)))
        (Path(t) / ".codex").mkdir()
        bad += ["status missed .codex"] * ("codex" not in status(Path(t)) or "not given" not in status(Path(t)))
        long = Path(t) / "long.py"
        long.write_text("".join(f"x{i} = {i}\n" for i in range(100)), encoding="utf-8")
        for a, b in (("old_string", "new_string"), ("before", "after")):
            bad += [f"one line changed by {a} was stopped"] * (verdict("replace", {"path": str(long), a: "x5 = 5", b: "x5 = 6"}, t)[0] != "allow")
            bad += [f"a file's body cut by {a} was let by"] * (verdict("edit", {"path": str(long), a: long.read_text(encoding="utf-8"), b: "pass\n"}, t)[0] == "allow")
            bad += [f"a key written by {a} was let by"] * (verdict("edit", {"path": str(long), a: "x5 = 5", b: f"k = '{key}'"}, t)[0] == "allow")
        LOADED.append(("broken", lambda ev: 1 / 0))
        bad += ["a guard that broke counted as a yes"] * (verdict("bash", {"command": "ls"}, t)[0] != "ask")
        LOADED.pop()
        bad += ["a tool that only reads was stopped"] * (verdict("read_file", {"path": "a.py"}, t)[0] != "allow")
        bad += [f"a guard is missing: {n}" for n in GUARDS if not find(n)]
        full, names = LOADED[:], GUARDS
        LOADED.clear()
        globals()["GUARDS"] = ("no_such_guard",)
        bad += ["with no guard found it said nothing"] * (verdict("bash", {"command": "ls"}, t)[0] != "ask")
        globals()["GUARDS"] = names
        LOADED.extend(full)
    print("\n".join(bad) or "mirror.graft OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv == ["status"]:
        print(status(Path.cwd()))
        return 0
    if argv[:1] == ["try"] and len(argv) == 2:
        how, why = verdict("bash", {"command": argv[1]})
        print(how + (f": {why}" if why else ""))
        return 0
    if len(argv) != 1 or argv[0] not in ("gemini", "qwen", "codex", "continue", "goose", "opencode"):
        print(__doc__)
        return 2
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        said = answer(argv[0], ev if isinstance(ev, dict) else {})
    except Exception as error:
        print(f"ghm graft: {error}", file=sys.stderr)
        said = {"decision": "block", "reason": f"ghm graft could not read this call: {error}"} if argv[0] == "goose" else None
    if said:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
