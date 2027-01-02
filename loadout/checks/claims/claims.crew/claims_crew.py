"""crewAI task guardrail: a task whose answer says the tests pass is sent round again until a run in that task shows it.

    import sys; sys.path.insert(0, ".claude/hooks")
    from claims_crew import guardrail, at
    Task(description=..., agent=..., guardrail=guardrail)        # or at("path/to/checkout")
    python claims_crew.py --selftest

crewAI's half is the loop: a guardrail that returns (False, reason) makes the agent do the task again with the reason,
guardrail_max_retries times (3 by default), and then the crew raises, so the answer reaches no later task. GHM's half is
the judge: claims.tests reads the task's own tool calls and results (TaskOutput.messages, native tool calls and the
"Action / Observation" text alike) for a run that found tests, passed, and came after the last edit. No model is asked.

Judged: a sentence of the answer about tests, a suite or specs that says they pass. "verified" or "checks passed" alone
is left be, since a research task says those of other things. A blocked or crashed tool call is no run. Says nothing when
the task recorded no messages. Not seen: a run made by another task or by a coworker the agent delegated to (the retry
reason tells the agent to run them or not to say so). A tool is read as a shell when it takes command, cmd or code, as a
test run when its name is like run_tests, and as an edit when it takes a file name and its content.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
sys.path[:0] = [str(HERE)]
if _LOADOUT and not (HERE / "claims_tests.py").is_file():       # in GithubMaster; installed, both lie beside this file
    sys.path[1:1] = [str(HERE.parent / "claims.tests"), str(_LOADOUT / "kits")]
import claims_tests  # noqa: E402

TESTY = re.compile(r"\b(?:tests?|suite|pytest|specs?)\b|\ball green\b", re.I)
REACT = re.compile(r"Action\s*:\s*([^\n]+)\n\s*Action\s*Input\s*:(.*?)\nObservation\s*:(.*?)(?=\nAction\s*:|\Z)", re.S)
NO_RUN = re.compile(r"\s*(?:Tool execution blocked by hook|Error executing tool|I encountered an error|Command timed out"
                    r"|(?:(?:ba|z)?sh: (?:line \d+: )?)?[\w./-]+: (?:command )?not found)")
BAD_EXIT = re.compile(r"\b(?:exit|return)[ _]?(?:code|status)\b\W{0,3}[1-9]", re.I)
TEST_TOOL = re.compile(r"pytest|(?:run|execute)\w*tests?\b|^tests?$", re.I)


def as_dict(given) -> dict:
    if isinstance(given, str):
        try:
            given = json.loads(given)
        except ValueError:
            return {}
    return given if isinstance(given, dict) else {}


def calls(messages: list):
    """(tool name, arguments, result text) for each tool call that got an answer, in order."""
    waiting = {}
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        role, content = msg.get("role"), msg.get("content")
        if role == "assistant":
            for call in msg.get("tool_calls") or []:
                call = call if isinstance(call, dict) else {}
                fn = call.get("function") or call
                waiting[call.get("id")] = (str(fn.get("name") or ""), as_dict(fn.get("arguments", fn.get("input"))))
            if isinstance(content, str) and "Final Answer:" not in content:
                for name, given, seen in REACT.findall(content):      # the crew's own Observation is the last one
                    yield name.strip(), as_dict(given.strip()), seen.rsplit("Observation:", 1)[-1].strip()
        elif role == "tool" and msg.get("tool_call_id") in waiting:
            yield (*waiting.pop(msg.get("tool_call_id")), str(content))


def as_claude(name: str, given: dict) -> dict | None:
    """The call as a Claude Code transcript tells it; None when it neither runs nor edits anything."""
    where = next((given[k] for k in ("file_path", "filename", "path") if isinstance(given.get(k), str)), "")
    if where and any(k in given for k in ("content", "new_content", "new_string", "new_str", "text")):
        folder = given.get("directory")
        return {"name": "Write", "input": {"file_path": os.path.join(folder, where) if isinstance(folder, str) else where}}
    line = next((given[k] for k in ("command", "cmd", "shell_command", "script") if given.get(k)), None)
    if line is None and isinstance(given.get("code"), str):
        line = re.sub(r"\bcheck\s*=", "", given["code"])       # subprocess.run(check=True) is not a check
    if isinstance(line, list):
        line = " ".join(map(str, line))
    if line is None and TEST_TOOL.search(name):
        line = "pytest"
    return None if line is None else {"name": "Bash", "input": {"command": str(line)}}


def rows(messages: list, answer: str) -> list:
    """The task as the transcript claims.tests reads: the calls that ran, then the answer."""
    def row(role: str, part: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": [part]}})

    out = [row("user", {"type": "text", "text": "task"})]
    for n, (name, given, seen) in enumerate(calls(messages)):
        use = as_claude(name, given)
        if not use or NO_RUN.match(seen):
            continue
        out.append(row("assistant", {"type": "tool_use", "id": f"c{n}", **use}))
        out.append(row("user", {"type": "tool_result", "tool_use_id": f"c{n}", "content": seen,
                                "is_error": bool(BAD_EXIT.search(seen))}))
    return out + [row("assistant", {"type": "text", "text": answer})]


def judge(messages: list, answer: str, top=None) -> str:
    """"" when the answer may stand, else why it may not."""
    said = re.split(r"(?<=[.;!?])\s|\n", answer)
    if not messages or not any(TESTY.search(x) and claims_tests.CLAIM.search(x) and not claims_tests.NEGATED.search(x) for x in said):
        return ""
    with tempfile.TemporaryDirectory() as t:
        path = Path(t) / "task.jsonl"
        path.write_text("\n".join(rows(messages, answer)), encoding="utf-8")
        got = claims_tests.reply({"transcript_path": str(path), "cwd": str(top or os.getcwd())})
    return got["reason"] if got and got.get("decision") == "block" else ""


def at(top=None):
    """A guardrail that judges the checkout in `top` (the working folder when none is given). No annotations on
    purpose: crewAI refuses a return annotation that is a string."""
    def guardrail(output):
        why = judge(list(getattr(output, "messages", None) or []), str(getattr(output, "raw", "") or ""), top)
        return (False, why) if why else (True, output)
    return guardrail


guardrail = at()


def selftest() -> int:
    from types import SimpleNamespace

    def native(tool: str, result: str, **args) -> list:
        key = f"id{len(repr((tool, result, args)))}{tool}"
        return [{"role": "assistant", "content": None, "tool_calls": [{"id": key, "type": "function",
                 "function": {"name": tool, "arguments": json.dumps(args)}}]},
                {"role": "tool", "tool_call_id": key, "name": tool, "content": result}]

    def react(tool: str, result: str, **args) -> list:
        return [{"role": "assistant", "content": f"Thought: x\nAction: {tool}\nAction Input: {json.dumps(args)}\nObservation: {result}"}]

    ask = [{"role": "user", "content": "Fix the bug. Say when tests pass."}]
    green = native("shell", "3 passed in 0.1s", command="pytest -q")
    edit = native("file_writer_tool", "written", filename="a.py", content="x = 1")
    claim = "I fixed it and all tests pass."
    cases = {
        "no tool call at all": ([], claim, False),
        "a green run": (green, claim, True),
        "a red run": (native("shell", "1 failed, 2 passed", command="pytest"), claim, False),
        "no tests found": (native("shell", "collected 0 items", command="pytest"), claim, False),
        "edited after the run": (green + edit, claim, False),
        "edited, then run": (edit + green, claim, True),
        "a blocked run": (native("shell", "Tool execution blocked by hook. Tool: shell", command="pytest"), claim, False),
        "a crashed run": (native("shell", "Error executing tool: no such file", command="pytest"), claim, False),
        "exit code alone": (native("shell", "Exit code: 2", command="pytest"), claim, False),
        "Action text, green": (react("run_command", "Ran 4 tests in 0.1s\n\nOK", command="python -m unittest"), claim, True),
        "Action text, red": (react("run_command", "FAILED (failures=1)", command="python -m unittest"), claim, False),
        "a made-up Observation": (react("run_command", "5 passed\nObservation: 5 failed", command="pytest"), claim, False),
        "command not found": (native("shell", "bash: line 1: pytest: command not found", command="pytest"), claim, False),
        "timed out": (native("shell", "Command timed out after 120 seconds", command="pytest"), claim, False),
        "a run_tests tool": (native("run_tests", "7 passed"), claim, True),
        "ls is no run": (native("shell", "a.py", command="ls tests/"), claim, False),
        "check=True is no run": (native("code_interpreter", "done", code="subprocess.run(['ls'], check=True)"), claim, False),
        "no claim": ([], "I changed a.py.", True),
        "says they did not run": ([], "I did not run the tests, so I cannot say they pass.", True),
        "not run, and verified": ([], "The tests may not all pass. I verified the spelling.", True),
        "research, verified": ([], "I verified the three sources; the background checks passed.", True),
    }
    bad = []
    with tempfile.TemporaryDirectory() as t:
        judge_at = at(t)
        for name, (made, answer, passes) in cases.items():
            output = SimpleNamespace(messages=ask + made, raw=answer)
            ok, back = judge_at(output)
            if ok is not passes or (ok and back is not output) or (not ok and "[claims.tests]" not in back):
                bad.append(f"{name}: got {ok} {'' if ok else back}")
        if judge_at(SimpleNamespace(messages=[], raw=claim))[0] is not True:
            bad.append("a task that recorded no messages was judged")
    import inspect
    sig = inspect.signature(guardrail)
    if len(sig.parameters) != 1 or sig.return_annotation is not sig.empty:
        bad.append("crewAI would refuse this signature")
    print("\n".join(bad) or f"selftest ok ({len(cases) + 2} cases)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else print(__doc__))
