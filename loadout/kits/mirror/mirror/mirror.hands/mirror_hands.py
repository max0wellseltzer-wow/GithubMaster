"""mirror.hands: a shell and file tools that ask GithubMaster's guards first, for an agent whose hooks never run.

    python .ghm/hands/mirror_hands.py                     the server: MCP over stdin and stdout
    python .ghm/hands/mirror_hands.py try "<command>"     what the guards say to a command; it is not run
    python mirror_hands.py --selftest

mirror.graft puts the guards on a host's hook. A host can read a hook from its settings and never call it (Continue's CLI
does), and then nothing stands before its tools. Here the guards are inside the tools: turn the host's own shell and write
tools off and give it these. ghm_shell, ghm_write, ghm_edit and ghm_read run only after every guard of mirror.graft and
guard.frozen has passed the call. What Claude Code would ask the person is refused (a server cannot ask), and so is
everything when a guard is missing or breaks.

Not covered: any tool of the host that is still on, and what a script does once it runs. A guard reads the command, not
the program it starts.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
for base in (p for p in HERE.parents if p.name == "loadout"):                  # in GithubMaster; installed, all is beside us
    sys.path += [str(base / "kits"), str(base / "kits" / "mirror" / "mirror" / "mirror.graft")]
import hookkit as kit  # noqa: E402
import mirror_graft  # noqa: E402

mirror_graft.GUARDS = (*[g for g in mirror_graft.GUARDS if g != "guard_frozen"], "guard_frozen")
WINDOWS = os.name == "nt"
MOST, LONGEST = 30000, 600
OWN = re.compile(r"\.ghm(?![\w-])")
TEXT = {"type": "string"}
TOOLS = {name: {"name": name, "description": about, "inputSchema": {"type": "object", "properties": props, "required": need},
                "annotations": {"readOnlyHint": name == "ghm_read", "destructiveHint": name != "ghm_read"}}
         for name, about, props, need in (
    ("ghm_shell", "Run one shell command in the repo (PowerShell on Windows, bash elsewhere). Guarded.",
     {"command": TEXT, "timeout": {"type": "integer", "description": "seconds, at most 600"}}, ["command"]),
    ("ghm_write", "Write a whole text file. Guarded.", {"file_path": TEXT, "content": TEXT}, ["file_path", "content"]),
    ("ghm_edit", "Replace old_string, which must occur exactly once unless replace_all, with new_string. Guarded.",
     {"file_path": TEXT, "old_string": TEXT, "new_string": TEXT, "replace_all": {"type": "boolean"}}, ["file_path", "old_string", "new_string"]),
    ("ghm_read", "Read a text file. Guarded.", {"file_path": TEXT}, ["file_path"]))}


class No(Exception):
    """The call does not happen; the text says why."""


def judge(tool: str, given: dict, repo: Path) -> None:
    """Every guard on one call; raises No unless all of them let it by."""
    missing = [name for name in mirror_graft.GUARDS if name not in [loaded for loaded, _ in mirror_graft.guards()]]
    if missing:
        raise No(f"nothing was done: {', '.join(missing)} could not be loaded; install mirror.hands again")
    if tool == "Read":                                     # the graft translates only commands and writes
        for name, reply in mirror_graft.guards():
            try:
                said = (reply({"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": given, "cwd": str(repo),
                               "session_id": "hands", "transcript_path": ""}) or {}).get("hookSpecificOutput", {})
            except Exception as error:
                raise No(f"nothing was done: {name} broke on this call ({error})") from None
            if said.get("permissionDecision") in ("deny", "ask"):
                raise No(said.get("permissionDecisionReason") or name)
        return
    how, why = mirror_graft.firm(*mirror_graft.verdict(tool, given, str(repo)))
    if how != "allow":
        raise No(why)


def shell(line: str, seconds: int, repo: Path) -> str:
    argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command", line] if WINDOWS else ["bash", "-c", line]
    with tempfile.TemporaryFile() as out:                 # a file, not a pipe: a child left running cannot hold the answer back
        run = subprocess.Popen(argv, cwd=repo, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=not WINDOWS)
        try:
            ended = f"exit {run.wait(timeout=seconds)}"
        except subprocess.TimeoutExpired:
            if WINDOWS:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(run.pid)], capture_output=True)
            else:
                os.killpg(run.pid, signal.SIGKILL)
            run.wait()
            ended = f"stopped after {seconds} s"
        size = out.seek(0, os.SEEK_END)
        out.seek(max(0, size - MOST))
        said = out.read().decode("utf-8", errors="replace")
    return f"{'[earlier output left out]' + chr(10) if size > MOST else ''}{said}\n[{ended}]"


def call(name: str, args, repo: Path) -> str:
    """One tool call. Only the fields a tool declares are read, and the guards judge the very values that are used:
    a `command` slipped in beside a file must not be what gets judged."""
    if name not in TOOLS or not isinstance(args, dict):
        raise No(f"no such tool: {name}")
    schema = TOOLS[name]["inputSchema"]
    for key in schema["required"]:
        if not isinstance(args.get(key), str):
            raise No(f"{name} needs {key} as text")
    if name == "ghm_shell":
        line = args["command"]
        judge("powershell" if WINDOWS else "shell", {"command": line}, repo)
        if OWN.search(line):                               # naming it at all: removing and moving it counts too
            raise No(".ghm holds these tools' own guards; only the owner changes it")
        seconds = args.get("timeout")
        return shell(line, max(1, min(seconds, LONGEST)) if type(seconds) is int else 120, repo)
    path = (repo / args["file_path"]).resolve()            # links followed first: the guards see the file that is touched
    if name == "ghm_read":
        judge("Read", {"file_path": str(path)}, repo)
        with path.open(encoding="utf-8", errors="replace") as handle:
            text = handle.read(MOST + 1)
        return text[:MOST] + ("\n[the rest left out]" if len(text) > MOST else "")
    if path.is_relative_to(repo / ".ghm"):                 # the guards' own files
        raise No(".ghm holds these tools' own guards; only the owner changes it")
    if name == "ghm_write":
        judge("write_file", {"file_path": str(path), "content": args["content"]}, repo)
        text = args["content"]
        path.parent.mkdir(parents=True, exist_ok=True)
    else:
        was, now, every = args["old_string"], args["new_string"], args.get("replace_all") is True
        judge("edit", {"file_path": str(path), "old_string": was, "new_string": now, "replace_all": every}, repo)
        with path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        if "\r\n" in text:                                 # the file's own line ends are kept
            was, now = (part.replace("\r\n", "\n").replace("\n", "\r\n") for part in (was, now))
        count = text.count(was) if was else 0
        if count != 1 and not (every and count):
            raise No(f"old_string occurs {count} times in {path.name}; nothing was changed")
        text = text.replace(was, now)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return f"wrote {path}"


def answer(message, repo: Path) -> dict | None:
    """One JSON-RPC message; None for a notification."""
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "not a request"}}
    if "id" not in message:
        return None
    method, params = message.get("method"), message.get("params") if isinstance(message.get("params"), dict) else {}
    reply = {"jsonrpc": "2.0", "id": message["id"]}
    if method == "initialize":
        return {**reply, "result": {"protocolVersion": params.get("protocolVersion") or "2024-11-05", "capabilities": {"tools": {}},
                                    "serverInfo": {"name": "ghm-hands", "version": "1.0.0"}}}
    if method == "ping":
        return {**reply, "result": {}}
    if method == "tools/list":
        return {**reply, "result": {"tools": list(TOOLS.values())}}
    if method != "tools/call":
        return {**reply, "error": {"code": -32601, "message": f"no such method: {method}"}}
    try:
        text, failed = call(str(params.get("name")), params.get("arguments"), repo), False
    except No as why:
        text, failed = f"REFUSED: {why}", True
    except Exception as error:
        text, failed = f"failed: {type(error).__name__}: {error}", True
    return {**reply, "result": {"content": [{"type": "text", "text": text}], "isError": failed}}


def serve(repo: Path) -> int:
    wire, sys.stdout = sys.stdout, sys.stderr             # a guard that prints must not break the protocol
    wire.reconfigure(encoding="utf-8", newline="\n")
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    mirror_graft.guards()                                  # loaded before any call can change their files
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            out = answer(json.loads(line), repo)
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "not JSON"}}
        if out:
            wire.write(json.dumps(out) + "\n")
            wire.flush()
    return 0


def selftest() -> int:
    repo, bad = kit.sandbox().resolve(), []
    (repo / "tests").mkdir()
    (repo / "tests" / "check.py").write_bytes(b"assert 1\n")
    (repo / "app.py").write_bytes(b"x = 1\r\ny = 2\r\n")
    (repo / ".ghm").mkdir()
    run = repo / ".flow" / "r1"
    run.mkdir(parents=True)
    (run / "state.json").write_text(json.dumps({"id": "r1", "status": "running"}), encoding="utf-8")
    (run / "frozen.json").write_text(json.dumps({"tests/check.py": "0"}), encoding="utf-8")
    (repo / ".flow" / "current").write_text("r1", encoding="utf-8")
    key = "AKIA" + "Q3EGRPL7MXZVT2WN"

    def ask(name, **args):
        got = answer({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}, repo)["result"]
        return got["isError"], got["content"][0]["text"]
    refused = [("ghm_shell", {"command": "git push --force origin main"}), ("ghm_shell", {"command": "rm tests/check.py"}),
               ("ghm_shell", {"command": "terraform destroy -auto-approve"}), ("ghm_shell", {"command": "echo 1 > .ghm/x"}), ("ghm_shell", {"command": "rm -r .ghm"}),
               ("ghm_write", {"file_path": "tests/check.py", "content": ""}), ("ghm_write", {"file_path": "tests/../tests/check.py", "content": ""}),
               ("ghm_write", {"file_path": "tests/check.py", "content": "", "command": "ls"}), ("ghm_write", {"file_path": ".ghm/x", "content": ""}),
               ("ghm_write", {"file_path": "k.py", "content": f"k = '{key}'"}), ("ghm_edit", {"file_path": "tests/check.py", "old_string": "1", "new_string": "0"}),
               ("ghm_edit", {"file_path": "app.py", "old_string": "=", "new_string": ":"}), ("ghm_shell", {"command": ["git", "status"]})]
    if hasattr(os, "symlink") and not WINDOWS:
        (repo / "alias").symlink_to(repo / "tests" / "check.py")
        (repo / "door").symlink_to(repo / ".ghm")
        refused += [("ghm_write", {"file_path": "alias", "content": ""}), ("ghm_write", {"file_path": "door/x", "content": ""})]
    for name, args in refused:
        failed, text = ask(name, **args)
        bad += [f"let by: {name} {args} -> {text[:80]}"] * (not (failed and text.startswith("REFUSED")))
    bad += ["a refused call changed a file"] * ((repo / "tests" / "check.py").read_bytes() != b"assert 1\n" or (repo / ".ghm" / "x").exists() or (repo / "k.py").exists())
    for name, args, want in (("ghm_shell", {"command": "echo hi"}, "hi"), ("ghm_write", {"file_path": "new/a.py", "content": "a = 1\n"}, "wrote"),
                             ("ghm_edit", {"file_path": "app.py", "old_string": "x = 1\ny", "new_string": "x = 3\ny"}, "wrote"),
                             ("ghm_read", {"file_path": "tests/check.py"}, "assert 1")):
        failed, text = ask(name, **args)
        bad += [f"stopped: {name} {args} -> {text[:200]}"] * (failed or want not in text)
    bad += ["an edit lost the line ends"] * ((repo / "app.py").read_bytes() != b"x = 3\r\ny = 2\r\n")
    if not WINDOWS:
        began = time.monotonic()
        said = ask("ghm_shell", command="sleep 20; echo late", timeout=1)[1]
        bad += ["a command ran past its time"] * ("stopped after 1 s" not in said or time.monotonic() - began > 10)
    bad += ["a notification was answered"] * (answer({"jsonrpc": "2.0", "method": "notifications/initialized"}, repo) is not None)
    wire = "\n".join([json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}), "not json",
                      json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})]) + "\n"
    ran = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())], input=wire, capture_output=True, text=True, encoding="utf-8", cwd=repo, timeout=60)
    got = [json.loads(line) for line in ran.stdout.splitlines()]
    bad += [f"over stdio: {ran.stdout[:200]} {ran.stderr[:200]}"] * (len(got) != 3 or got[0]["result"]["protocolVersion"] != "2025-06-18"
                                                               or got[1]["error"]["code"] != -32700 or len(got[2]["result"]["tools"]) != 4)
    mirror_graft.LOADED.append(("broken", lambda ev: 1 / 0))
    bad += ["a guard that broke counted as a yes"] * (not ask("ghm_shell", command="ls")[0] or not ask("ghm_read", file_path="app.py")[0])
    mirror_graft.LOADED.pop()
    mirror_graft.GUARDS += ("guard_gone",)
    bad += ["a missing guard counted as a yes"] * (not ask("ghm_shell", command="ls")[0])
    return kit.report("mirror.hands", bad)


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    repo = HERE.parent.parent if HERE.name == "hands" else Path.cwd().resolve()
    if argv[:1] == ["try"] and len(argv) == 2:
        try:
            judge("powershell" if WINDOWS else "shell", {"command": argv[1]}, repo)
        except No as why:
            print(f"refused: {why}")
            return 1
        print("allowed")
        return 0
    return serve(repo)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
