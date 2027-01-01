"""ghm-lean's parity cases: the events each port in lean.cpp is run on, beside its Python script. Written by hand.

parity.py imports CASES from here (same format as its own). Transcripts are written by a step just before the
events that read them, with times counted back from that moment, so no answer hangs on the second the test runs.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from parity import plain

SILENCE = "kits/watch/watch/watch.silence/watch_silence.py"


def iso(ago: float, form: str = "local") -> str:
    """A transcript timestamp `ago` seconds back, in one of the forms a transcript or a person might write."""
    t = time.time() - ago
    if form == "z":
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    if form == "naive":
        return datetime.fromtimestamp(t).isoformat()
    if form == "space":
        return datetime.fromtimestamp(t).astimezone().isoformat(sep=" ", timespec="seconds")
    if form == "minutes":
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M+00:00")
    return datetime.fromtimestamp(t).astimezone().isoformat()


def said(ago: float, form: str = "local", text="hi") -> dict:
    return {"timestamp": iso(ago, form), "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def tool(ago: float) -> dict:
    return {"timestamp": iso(ago), "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash"}]}}


def owner(ago: float, meta: bool = False) -> dict:
    return {"timestamp": iso(ago), "message": {"role": "user", "content": "go on"}, **({"isMeta": True} if meta else {})}


def queued(ago: float) -> dict:
    return {"timestamp": iso(ago), "type": "attachment", "attachment": {"type": "queued_command", "prompt": "x"}}


def post(path: Path, sid="s1") -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": "Bash", "transcript_path": str(path), "session_id": sid,
            "tool_input": {"command": "ls"}}


def silence_steps(t: Path) -> list:
    """Each transcript is written by a step, then read by one or two PostToolUse events (the second: no nudge twice)."""
    out, n = [], [0]

    def case(lines, sid=None, twice=False, raw=None):
        n[0] += 1
        path = t / f"t{n[0]}.jsonl"
        sid = sid or f"s{n[0]}"
        def write():
            path.write_bytes((raw() if callable(raw) else raw) if raw is not None else "\n".join(
                x if isinstance(x, str) else json.dumps(x) for x in lines()).encode("utf-8"))
        out.append(write)
        out.extend([post(path, sid)] * (2 if twice else 1))

    case(lambda: [said(60), tool(30)])                                   # spoke a minute ago: quiet
    case(lambda: [said(600), tool(300), tool(10)], twice=True)           # 10 minutes: nudged once, not twice
    case(lambda: [owner(900), tool(10)])                                 # the owner's words count
    case(lambda: [owner(120, meta=True), said(900), tool(5)])            # isMeta does not
    case(lambda: [said(900), {**owner(120), "isCompactSummary": True}, tool(5)])   # nor a compaction's summary
    case(lambda: [queued(30), said(900)])                                # a queued command counts
    case(lambda: [said(700, "z"), tool(1)])                              # ...Z form
    case(lambda: [said(700, "naive"), tool(1)])                          # no offset: local time
    case(lambda: [said(100, "naive")])
    case(lambda: [said(700, "space")])                                   # space for T
    case(lambda: [said(700, "minutes")])                                 # HH:MM only
    case(lambda: [said(800), {**said(0), "timestamp": "yesterday"}])                                            # a bad stamp is passed over
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "assistant",
                                                               "content": [{"type": "text", "text": "  \n "}]}}])
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "assistant", "content": "plain str"}}])
    case(lambda: [said(800), {"timestamp": iso(1), "message": {"role": "user", "content": [{"type": "tool_result"}]}}])
    case(lambda: [said(800), "not json {", ""])                          # broken lines are skipped
    case(lambda: [said(800), [1, 2]])                                    # a list entry: Python raises, silent
    case(lambda: [said(800), {"message": "str"}])                        # message not a dict: raises
    case(lambda: [said(800), {"message": None, "attachment": 5}])        # attachment not a dict: raises
    case(lambda: [said(800), {"message": {"role": "assistant", "content": [5, None, {"type": "text", "text": 7}]},
                              "timestamp": iso(2)}])                     # text 7 is said
    case(lambda: [said(800), {"message": {"role": "user", "content": "x"}, "timestamp": 1234}])
    case(lambda: [tool(800)])                                            # never spoke: quiet
    case(lambda: [])                                                     # empty transcript
    case(None, raw=lambda: (json.dumps(said(800)) + "\r\n" + json.dumps(tool(1)) + " x").encode("utf-8"))
    case(None, raw=b"\xff\xfe" + json.dumps(said(800)).encode())        # bad bytes before the line: not JSON
    case(lambda: [said(800)], sid="shared")
    case(lambda: [said(800)], sid="shared")                              # nudged a moment ago under this id
    out.append(post(t / "missing.jsonl"))
    out.append(post(t))                                                  # a folder: silent
    out.append({"hook_event_name": "PostToolUse", "session_id": "x"})    # no transcript_path at all
    for k in range(22):                                                  # state keeps the newest 20
        case(lambda: [said(800)], sid=f"many{k}")
    return out


def env_steps(t: Path) -> list:
    out = []
    path = t / "e.jsonl"
    out.append(lambda: path.write_text("\n".join(json.dumps(x) for x in [said(130), tool(1)]), encoding="utf-8"))
    out.append(post(path))
    return out


def edge_steps(t: Path) -> list:
    """GHM_SILENCE_MINUTES=1: the limit is 60 s. Under (59), at (60.3: the hooks run a moment later) and over (62)."""
    out = []
    for k, ago in enumerate((59.0, 60.3, 62.0)):
        path = t / f"edge{k}.jsonl"
        out.append(lambda path=path, ago=ago: path.write_text(json.dumps(said(ago)), encoding="utf-8"))
        out.append(post(path, f"edge{k}"))
    return out


PREDICT = "kits/shrink/trim/trim.predict/trim_predict.py"
DOTS = "".join(f"tests/test_{k}.py ....\n" for k in range(20))


def bash_out(command, stdout, stderr="", tool="Bash", **more) -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": {"command": command},
            "tool_response": {"stdout": stdout, "stderr": stderr, "interrupted": False, "isImage": False, **more}}


def predict_events(t: Path) -> list:
    ok = DOTS + "42 passed in 1.2s\n"
    out = [{"hook_event_name": "SessionStart", "source": s} for s in ("startup", "compact", "resume")]
    for command, stdout in [
        ("pytest -q # expect: 42 passed", ok), ("pytest -q # expect: 43 passed", ok),
        ("pytest -q # expect: 42 PASSED", ok), ("pytest -q #expect:42 passed   ", ok),
        ("pytest -q # expect: `42 passed`", ok), ("pytest -q # expect: '42 passed';; \"1.2s\"", ok),
        ("pytest -q # expect: 42 passed;;  ;; in 1.2", ok), ("pytest -q # expect: ;;", ok),
        ("pytest -q # expect:", ok), ("pytest -q # expect:   ", ok), ("pytest -q #  expect : 42", ok),
        ("pytest -q # Expect: 42 passed", ok), ("pytest -q # expect: 42 passed # all", ok),
        ("pytest -q # expect: 42 passed # all  \n", ok), ("echo '#' x # expect: 42 passed", ok),
        ("pytest -q # x # expect: 42 passed", ok), ("pytest -q\n# expect: 42 passed", ok),
        ("pytest -q # expect: 42 passed\nls", ok), ("pytest -q # expect: 42 passed\n\n", ok),
        ("pytest -q", ok), ("", ok), ("   ", ok), ("echo hi # expect: hi", "hi\n"),
        ("pytest -q # expect: 42 passed", ok + "ERROR in teardown\n"),
        ("pytest -q # expect: 1 failed;; 41 passed", DOTS + "1 failed, 41 passed in 1.2s\n"),
        ("pytest -q # expect: 42 passed", ok + "errors-free run\n"), ("pytest -q # expect: 42 passed", ok + "noerror\n"),
        ("pytest -q # expect: 42 passed", ok + "my_error_x\n"), ("pytest -q # expect: 42 passed", ok + "éerror\n"),
        ("pytest -q # expect: 42 passed", ok + "ERRORſ here\n"), ("pytest -q # expect: 42 passed", ok + "FAİL\n"),
        ("pytest -q # expect: 42 passed", ok + "faıl\n"), ("pytest -q # expect: 42 passed", ok + "tracebacK\n"),
        ("pytest -q # expect: 42 passed", ok + "Fatal: x\n"), ("pytest -q # expect: 42 passed", ok + "PANIC!\n"),
        ("pytest -q # expect: 42 passed", ok + "exceptions\n"), ("pytest -q # expect: 42 passed", ok + "Failures: 0\n"),
        ("pytest -q # expect: 42 passed;; failures: 0", ok + "Failures: 0\n"),
        ("pytest -q # expect: 42 passed", ok.replace("\n", "\r\n")), ("pytest -q # expect: 42 passed", ok + "a\u2028b\x0cc"),
        ("pytest -q # expect: straße", ok + "STRASSE straße\n"), ("pytest -q # expect: İstanbul", ok + "İSTANBUL\n"),
        ("pytest -q # expect: café 😀", ok + "CAFÉ 😀\n"), ("pytest -q # expect: " + "long piece " * 30, ok + "long piece " * 30),
        ("pytest # expect: 42 passed", DOTS + "142 passed"), ("make # expect: ok", ok + "RESULT: NOT OK\n"),
        ("make # expect: ok", ok + "part 1 ok\nNOT OK\n"), ("make # expect: ok", ok + "a: Ok\nerror: token expired\n"),
        ("make # expect: passed", DOTS + "3 tests skipped, 0 passed\n"), ("make # expect: passed", DOTS + "0 tests passed\n"),
        ("make # expect: version 3.1", ok + "version 3.11\n"), ("make # expect: 3.1", ok + "version 3.1.4\n"),
        ("make # expect: 42 passed", DOTS + "1,042 passed\n"), ("make # expect: success", ok + "success: false\n"),
        ("make # expect: success", ok + '{"success" : "no",\n'), ("make # expect: success", ok + "success = 1\n"),
        ("make # expect: passed;; 42;; in", ok), ("make # expect: ok", ok + "not one, ok\n"), ("make # expect: ok", ok + "it is not at all ok\n"),
        ("make # expect: ok", ok + "é ok\néok\n"), ("make # expect: '';; passed", ok), ("make # expect: 42 passed;; 9 skipped", DOTS + "42 passed, 9 skipped\n" + "x" * 300),
        ("ls\u3000# expect: 42 passed", ok), ("ls # expect:\u00a042 passed\u3000", ok),
    ]:
        out.append(bash_out(command, stdout))
    c = "pytest -q # expect: 42 passed"
    out += [bash_out(c, ok, tool="PowerShell"), bash_out(c, ok, tool="Read"), bash_out(c, ok, interrupted=True),
            bash_out(c, ok, isImage=True), bash_out(c, DOTS, stderr="42 passed"), bash_out(c, ok, stderr="fatal: x"),
            bash_out(c, ok, stderr=7), bash_out(c, ok, stderr=None), bash_out(c, ok, stderr=True),
            bash_out(c, 5), bash_out(c, ok, extra={"k": 1}),
            {**bash_out(c, ok), "hook_event_name": "PreToolUse"},
            {**bash_out(c, ok), "tool_response": "42 passed"},
            {**bash_out(c, ok), "tool_input": "x"}, {**bash_out(c, ok), "tool_input": None},
            {**bash_out(c, ok), "tool_input": {"command": 5}}, {**bash_out(c, ok), "tool_input": {"command": None}},
            {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_response": {"stdout": ok}},
            {"tool_name": "Bash", "tool_input": {"command": c}, "tool_response": {"stdout": ok}}]
    return out


def edge_predict(t: Path) -> list:
    """Output size (stdout + newline + stderr, in bytes) at 299, 300 and 301; and a 199, 200 and 201 character piece."""
    out = []
    for size in (299, 300, 301):
        out.append(bash_out("pytest -q # expect: 42 passed", "." * (size - 1 - len("42 passed")) + "42 passed"))
        out.append(bash_out("pytest -q # expect: 42 passed", "." * (size - 2 - len("42 passed")) + "42 passed", stderr="e"))
    for width in (199, 200, 201):
        piece = "x" * width
        out.append(bash_out(f"make # expect: {piece}", piece + "\n" + "." * 300))
    return out


SWEEP = "checks/sweep/sweep.pycache/sweep_pycache.py"
TREE = ["a/__pycache__/x.cpython-312.pyc", "a/b/__pycache__/y.pyc", "venv/lib/__pycache__/z.pyc",
        "keep/__pycache__/notes.txt", "keep/__pycache__/x.pyc", ".git/__pycache__/q.pyc", "env2/pyvenv.cfg",
        "env2/__pycache__/w.pyc", "node_modules/m/__pycache__/n.pyc", ".tox/__pycache__/t.pyc", "c/__pycache__/.pyc",
        "d/__pycache__/x.pyc.bak", "e/__pycache__/sub/x.pyc", "f/__pycache__/a.PYC", "g/h/i/j/__pycache__/deep.pyc",
        "café/__pycache__/u.pyc", "sp ace/__pycache__/s.pyc", "site-packages/__pycache__/s.pyc", "k/x.pyc"]


def plant(t: Path) -> None:
    for rel in TREE:
        (t / rel).parent.mkdir(parents=True, exist_ok=True)
        (t / rel).write_text("x", encoding="utf-8")
    (t / "empty/__pycache__").mkdir(parents=True, exist_ok=True)


def tree(t: Path, k: int) -> None:
    """What is left after event k, written where parity compares state (.git/*.json, compared at the end)."""
    left = sorted(p.relative_to(t).as_posix() for p in t.rglob("*") if ".git" not in p.relative_to(t).parts[:1])
    (t / ".git" / f"tree-{k:02}.json").write_text(json.dumps(left), encoding="utf-8")


def sweep_events(t: Path) -> list:
    out = []
    for k, command in enumerate(("ls -la", "echo pyproject", "npm test", "pythonic", "mypy x", "pypy x.py", "./python", "pip-compile",
                    "python3.12x", "echo python;", "py\u00a0x", "grep python README.md", "(python x)", "cat a|pip list",
                    "C:/Python312/python.exe a.py", "python3.exe", "pip3.11 install x", "python3.exe.exe",
                    "PYTHON x", "x=1&&pytest -q", "py -3 x.py", "python\u0663 x", "", None, 5, ["python"])):
        out += [lambda: plant(t), {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                                   "tool_input": {"command": command}}, lambda k=k: tree(t, k)]
    out += [lambda: plant(t), {"hook_event_name": "PostToolUse", "tool_input": "python x"}, lambda: tree(t, 90),
            {"hook_event_name": "PostToolUse", "tool_input": {"command": "python -m pytest"}}, lambda: tree(t, 91)]
    return out


CASES = {
    "watch_silence": (SILENCE, [], plain, silence_steps, {}),
    "watch_silence (2 minutes)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "2"}),
    "watch_silence (3 minutes)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": " 3 "}),
    "watch_silence (0.5)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "0.5"}),
    "watch_silence (word)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": "soon"}),
    "watch_silence (empty)": (SILENCE, [], plain, env_steps, {"GHM_SILENCE_MINUTES": ""}),
    "watch_silence (edge)": (SILENCE, [], plain, edge_steps, {"GHM_SILENCE_MINUTES": "1"}),
    "trim_predict": (PREDICT, [], plain, predict_events, {}),
    "trim_predict (edge)": (PREDICT, [], plain, edge_predict, {}),
    "sweep_pycache": (SWEEP, [], plain, sweep_events, {}),
}
