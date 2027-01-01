"""wire_stub: what the Claude Code CLI really sends for a folder, a stack or a preset, read off the wire by a local
stub server at no plan usage; two runs say whether the cacheable prefix holds still.

    python -B workshop/bench/wire_stub.py                         an empty folder (git init only), two runs
    python -B workshop/bench/wire_stub.py lean-long               a preset applied to an empty folder
    python -B workshop/bench/wire_stub.py stack:lean              a stack file (loadout/stacks/lean.txt) applied
    python -B workshop/bench/wire_stub.py --in <folder>           a folder as it is (nothing is installed in it)
    python -B workshop/bench/wire_stub.py lean-long --clock       plus a SessionStart hook that prints the time
    python -B workshop/bench/wire_stub.py lean-long --runs 3 --model haiku --env CLAUDE_CODE_PROMPT_CACHE_TTL=5m
    python -B workshop/bench/wire_stub.py lean-long --diff        when the prefix differs, the lines that changed
    python -B workshop/bench/wire_stub.py ... --json              one JSON object per run instead of the lines
    python -B workshop/bench/wire_stub.py --selftest

How. The stub listens on 127.0.0.1 (a free port); the CLI is started with ANTHROPIC_BASE_URL pointed at it and
`-p "say ok" --setting-sources project,local`. The stub reads each POST, keeps a summary, and answers 400
(invalid_request_error): nothing reaches the API, no plan usage, a few seconds a run. The CLI sends a failed
request again (2.1.332: three tries, then three more with every tool loaded and tool search off), so the one
reported is the first request that carries tools; the others are counted by path, model and tool count.

What is kept, per request: path, model, anthropic-beta (as a list), context_management, thinking, output_config,
each cache_control breakpoint (where, ttl), tool count and deferred (defer_loading) count, the bytes of system,
tools and messages, and a hash of the cacheable prefix. Never the authorization or x-api-key header, nor a body.

The prefix. The API caches tools, then system, then messages, up to a breakpoint. The blocks in that order (each
tool, each system block, each message content block with its role, cache_control left out) are hashed up to and
including each breakpoint; `prefix` is the hash at the last one, and `at` gives one hash per breakpoint, so a
change shows where it starts (tools, system[i] or messages[i]). Equal prefixes on two runs mean a second session
in that folder would read the first one's cache; a start hook that prints a clock or a counter makes them differ.
Two runs of one folder are made in the same folder, one after the other, so the folder is the only thing held.
A folder laid out here first gets two settling runs that are not compared (--settle): a new folder's first
sessions do first-time work that tells a different start text. Seen 2026-11-27 on lean-long: run 1 says the first
card build started, run 2 shows the cards of an empty repo and "(cards are being rebuilt)", run 3 the cards of the
folder with its pieces; runs 3 and 4 are equal, with or without --gap 20.
The session id (metadata.user_id) is hashed as <session> wherever a block holds it: on a cloud host the CLI names
it in the environment message (the scratchpad path), so no two sessions share the cache past that block whatever
the pieces do; the line says where it starts, and the hash then compares what the pieces put there.
"""

import argparse
import gzip
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                       # the GithubMaster checkout this file sits in
LOADOUT = ROOT / "loadout"
NEVER = {"authorization", "x-api-key", "cookie", "proxy-authorization"}   # headers no record ever holds
STOP = json.dumps({"type": "error", "error": {"type": "invalid_request_error",
                                              "message": "wire_stub: request captured, stopping"}}).encode()


def prefix_blocks(body: dict) -> list[tuple[str, object, object]]:
    """(where, block without cache_control, its cache_control or None), in the order the API caches them."""
    def bare(block):
        return {k: v for k, v in block.items() if k != "cache_control"} if isinstance(block, dict) else block

    out = []
    for i, tool in enumerate(body.get("tools") or []):
        out.append((f"tools[{i}]", bare(tool), tool.get("cache_control") if isinstance(tool, dict) else None))
    system = body.get("system")
    if isinstance(system, str):
        system = [{"type": "text", "text": system}]
    for i, block in enumerate(system or []):
        out.append((f"system[{i}]", bare(block), block.get("cache_control") if isinstance(block, dict) else None))
    for i, message in enumerate(body.get("messages") or []):
        content = message.get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for j, block in enumerate(content or []):
            out.append((f"messages[{i}].content[{j}]", {"role": message.get("role"), "block": bare(block)},
                        block.get("cache_control") if isinstance(block, dict) else None))
    return out


def wire_session_of(body: dict) -> str:
    """The session id the CLI names in metadata.user_id (a JSON string), or ''."""
    try:
        return str(json.loads((body.get("metadata") or {}).get("user_id") or "{}").get("session_id") or "")
    except (ValueError, AttributeError):
        return ""


def prefix_hashes(body: dict, session: str = "") -> list[tuple[str, str, str]]:
    """(where, ttl, hash of every block up to and including it) for each cache breakpoint, in order. The session
    id, where a block holds it, is hashed as <session>."""
    digest, out = hashlib.sha256(), []
    for where, block, control in prefix_blocks(body):
        text = json.dumps(block, sort_keys=True, ensure_ascii=False)
        digest.update((text.replace(session, "<session>") if session else text).encode("utf-8") + b"\n")
        if control:
            out.append((where, str((control or {}).get("ttl") or "5m"), digest.copy().hexdigest()[:16]))
    return out


def wire_block_text(block, session: str = "") -> str:
    """A block as readable text: its text field when it is a text block, else its JSON."""
    inner = block.get("block", block) if isinstance(block, dict) else block
    text = inner.get("text") if isinstance(inner, dict) and isinstance(inner.get("text"), str) else \
        json.dumps(inner, sort_keys=True, ensure_ascii=False, indent=1)
    return text.replace(session, "<session>") if session else text


def block_diff(first: dict, other: dict, limit: int = 40) -> list[str]:
    """The changed lines of the first block that differs between two main requests, at most `limit` of them."""
    import difflib

    mine, theirs = first.get("_blocks", {}), other.get("_blocks", {})
    for where in list(mine) + [w for w in theirs if w not in mine]:   # a block only the other run has counts too
        text, then = mine.get(where), theirs.get(where)
        if then != text:
            changed = [l for l in difflib.unified_diff((text or "").splitlines(), (then or "").splitlines(), lineterm="", n=0)
                       if not l.startswith(("---", "+++"))]
            return [f"  first changed block: {where}"] + ["    " + l[:200] for l in changed[:limit]] + \
                ([f"    ... {len(changed) - limit} more lines"] if len(changed) > limit else [])
    return ["  no block differs (the order or count of blocks did)"]


def request_summary(path: str, headers: dict, raw: bytes) -> dict:
    """What one captured request says, without its secrets or its text."""
    headers = {k.lower(): v for k, v in headers.items() if k.lower() not in NEVER}
    if headers.get("content-encoding", "") == "gzip":
        raw = gzip.decompress(raw)
    rec = {"path": path, "bytes": len(raw),
           "beta": [b for b in (headers.get("anthropic-beta") or "").split(",") if b]}
    try:
        body = json.loads(raw or b"{}")
    except ValueError as why:
        return {**rec, "error": f"not json: {str(why)[:80]}"}
    tools = body.get("tools") or []
    session = wire_session_of(body)
    points = prefix_hashes(body, session)
    holds = [w for w, block, _ in prefix_blocks(body) if session and session in json.dumps(block, ensure_ascii=False)]
    rec.update({
        "model": body.get("model"), "keys": sorted(body),
        "context_management": body.get("context_management"), "thinking": body.get("thinking"),
        "output_config": body.get("output_config"),
        "tools": len(tools), "deferred": sum(1 for t in tools if isinstance(t, dict) and t.get("defer_loading")),
        "system_bytes": len(json.dumps(body.get("system"), ensure_ascii=False).encode()) if "system" in body else 0,
        "tools_bytes": len(json.dumps(tools, ensure_ascii=False).encode()),
        "messages_bytes": len(json.dumps(body.get("messages") or [], ensure_ascii=False).encode()),
        "messages": len(body.get("messages") or []),
        "breakpoints": [[where, ttl] for where, ttl, _ in points],
        "at": {where: digest for where, _, digest in points},
        "prefix": points[-1][2] if points else None,
        "session_in": holds[0] if holds else None,
        # in memory only, for --diff: each block's text, the session id as <session>; never printed whole or saved
        "_blocks": {w: wire_block_text(block, session) for w, block, _ in prefix_blocks(body)},
    })
    return rec


def stub_server():
    """A started stub on a free 127.0.0.1 port: (server, its URL, the list it appends each summary to)."""
    seen: list[dict] = []

    class Stub(http.server.BaseHTTPRequestHandler):
        log_message = staticmethod(lambda *_: None)     # quiet: nothing on stderr

        def wire_get(self):
            seen.append({"path": self.path, "get": True})
            self.send_response(404)
            self.send_header("content-length", "0")
            self.end_headers()

        def wire_post(self):
            raw = self.rfile.read(int(self.headers.get("content-length") or 0))
            try:
                seen.append(request_summary(self.path, dict(self.headers.items()), raw))
            except Exception as why:            # a summary that fails still stops the CLI
                seen.append({"path": self.path, "error": str(why)[:120]})
            self.send_response(400)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(STOP)))
            self.end_headers()
            self.wfile.write(STOP)

        do_GET, do_POST = wire_get, wire_post     # the names http.server calls

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}", seen


def main_request(seen: list[dict]) -> dict | None:
    """The conversation's own request: the first one that carries tools. The CLI answers a failed request by
    sending it again, and from the fourth try with every tool loaded (tool search off), so a later one is a retry."""
    return next((r for r in seen if r.get("tools")), None)


def plant_clock(folder: Path) -> None:
    """Add a SessionStart hook to the folder's .claude/settings.local.json that prints the time to the session."""
    hook = folder / ".claude" / "wire_clock.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("import time\nprint('The time is ' + time.strftime('%H:%M:%S') + ' and %.6f' % time.time())\n",
                    encoding="utf-8")
    local = folder / ".claude" / "settings.local.json"
    data = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    group = {"hooks": [{"type": "command", "command": f'python -S -B "{hook.as_posix()}"', "timeout": 1800}]}
    data.setdefault("hooks", {}).setdefault("SessionStart", []).append(group)
    local.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def prepare_folder(target: str, folder: Path) -> str:
    """Lay out an empty git folder and install the target in it: '' or 'empty' nothing, 'stack:<name>' a stack file
    through applyGHM.py, anything else a preset through presetGHM.py. Returns what was done, in a few words."""
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    if target in ("", "empty"):
        return "empty folder"
    if target.startswith("stack:"):
        command = [sys.executable, "-B", str(LOADOUT / "applyGHM.py"), str(folder), target[6:]]
    else:
        command = [sys.executable, "-B", str(LOADOUT / "presets" / "presetGHM.py"), "apply", target, str(folder)]
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
    if done.returncode:
        raise SystemExit(f"wire_stub: {target} did not install:\n{(done.stdout + done.stderr).strip()[-800:]}")
    return ("stack " + target[6:]) if target.startswith("stack:") else ("preset " + target)


def wire_capture(folder: Path, model: str | None = None, env: dict | None = None, prompt: str = "say ok",
                 timeout: int = 90, claude: str = "claude",
                 sources: str = "project,local") -> dict:
    """One CLI run in the folder against the stub. Returns {'main': summary or None, 'others': [...], 'exit': code}."""
    server, url, seen = stub_server()
    try:
        near = ",".join(x for x in ["127.0.0.1", "localhost", os.environ.get("NO_PROXY", "")] if x)
        run_env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CLAUDECODE")}
        run_env.update({"ANTHROPIC_BASE_URL": url, "NO_PROXY": near, "no_proxy": near, **(env or {})})
        command = [claude, "-p", prompt, "--setting-sources", sources, "--output-format", "json"]
        if model:
            command += ["--model", model]
        try:
            done = subprocess.run(command, cwd=folder, env=run_env, stdin=subprocess.DEVNULL, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=timeout)
            code = done.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        except FileNotFoundError:
            code = f"no program {claude}"
    finally:
        server.shutdown()
        server.server_close()
    main = main_request(seen)
    others = [{"path": r.get("path"), "model": r.get("model"), "tools": r.get("tools")} for r in seen if r is not main]
    return {"main": main, "others": others, "exit": code}


def compare_runs(runs: list[dict]) -> str:
    """One line: whether every run's prefix equals the first's, and if not, the first breakpoint that moved."""
    mains = [r["main"] for r in runs if r.get("main")]
    if len(mains) < 2:
        return "prefix: fewer than two runs captured, no comparison"
    first = mains[0]
    for n, other in enumerate(mains[1:], 2):
        if other.get("prefix") != first.get("prefix"):
            moved = next((w for w in first["at"] if other["at"].get(w) != first["at"][w]), "a breakpoint")
            return f"prefix: DIFFERS on run {n} (first change at or before {moved}): a second session re-writes the cache"
    return f"prefix: equal on {len(mains)} runs ({first.get('prefix')}): a second session reads the first one's cache"


def lines(label: str, run: dict) -> list[str]:
    main = run.get("main")
    if not main:
        return [f"{label}: no request captured (CLI exit {run.get('exit')}); is `claude` on PATH and logged in?"]
    cm = main.get("context_management")
    edits = ", ".join(e.get("type", "?") + (f" keep {e['keep']}" if "keep" in e else "") for e in (cm or {}).get("edits", []))
    ttls = ", ".join(f"{w} {t}" for w, t in main["breakpoints"]) or "none"
    out = [f"{label}: {main.get('model')}  {main['bytes']:,} bytes (system {main['system_bytes']:,}, tools "
           f"{main['tools_bytes']:,}, messages {main['messages_bytes']:,}), {main['tools']} tools, {main['deferred']} deferred",
           f"  betas ({len(main['beta'])}): {', '.join(main['beta'])}",
           f"  context_management: {edits or 'absent'};  thinking: {json.dumps(main.get('thinking'))};  "
           f"output_config: {json.dumps(main.get('output_config'))}",
           f"  cache breakpoints: {ttls}",
           f"  prefix {main.get('prefix')}"]
    if main.get("session_in"):
        out.append(f"  the session id is in the prefix from {main['session_in']} on (hashed as <session>): no two "
                   "sessions share the cache past it, whatever the pieces")
    if run.get("others"):
        counts: dict[str, int] = {}
        for o in run["others"]:
            key = f"{o['path']} {o.get('model') or ''} {'' if o.get('tools') is None else str(o['tools']) + ' tools'}".strip()
            counts[key] = counts.get(key, 0) + 1
        out.append("  also sent (retries after the 400 included): " + "; ".join(f"{n} x {k}" for k, n in counts.items()))
    return out


def selftest() -> bool:
    """A stub on a free port gets six fake requests (one gzip, one with a changed message, one with a clock in the
    system prompt, two that name their own session in a message): the summary keeps no authorization, counts tools and breakpoints, the prefix is equal for equal
    bodies and moves where the body moves, a session id does not move it; a CLI that is not there gives no capture and no crash."""
    body = {"model": "m", "context_management": {"edits": [{"type": "clear_thinking_20251015", "keep": "all"}]},
            "tools": [{"name": "Read", "input_schema": {}}, {"name": "Late", "defer_loading": True, "input_schema": {}}],
            "system": [{"type": "text", "text": "billing"}, {"type": "text", "text": "you are", "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
            "messages": [{"role": "user", "content": [{"type": "text", "text": "say ok", "cache_control": {"type": "ephemeral"}}]}]}
    server, url, seen = stub_server()
    try:
        def send(data: dict, zipped: bool = False) -> int:
            raw = json.dumps(data).encode()
            headers = {"content-type": "application/json", "authorization": "Bearer SECRET-TOKEN",
                       "x-api-key": "SECRET-KEY", "anthropic-beta": "a-1,b-2"}
            if zipped:
                raw, headers["content-encoding"] = gzip.compress(raw), "gzip"
            try:
                urllib.request.urlopen(urllib.request.Request(url + "/v1/messages?beta=true", raw, headers), timeout=5)
            except urllib.error.HTTPError as answer:
                return answer.code
            return 200
        moved = json.loads(json.dumps(body))
        moved["messages"][0]["content"][0]["text"] = "say no"
        clock = json.loads(json.dumps(body))
        clock["system"][1]["text"] = "you are, at 12:00:01"
        sessions = []
        for sid in ("s-123", "s-456"):         # the CLI on this host names the session in a message block
            one = json.loads(json.dumps(body))
            one["metadata"] = {"user_id": json.dumps({"session_id": sid})}
            one["messages"][0]["content"][0]["text"] = f"say ok; scratchpad /tmp/{sid}/x"
            sessions.append(one)
        codes = [send(body), send(body, zipped=True), send(moved), send(clock), *map(send, sessions)]
    finally:
        server.shutdown()
        server.server_close()
    a, b, c, d, e, f = seen
    checks = {
        "400 stops each": codes == [400] * 6,
        "no secret kept": "SECRET" not in json.dumps(seen),
        "counts": (a["tools"], a["deferred"], a["messages"], a["beta"]) == (2, 1, 1, ["a-1", "b-2"]),
        "breakpoints": a["breakpoints"] == [["system[1]", "1h"], ["messages[0].content[0]", "5m"]],
        "edits kept": a["context_management"]["edits"][0]["keep"] == "all",
        "gzip same": b["prefix"] == a["prefix"] and b["at"] == a["at"],
        "message moves last only": c["at"]["system[1]"] == a["at"]["system[1]"] and c["prefix"] != a["prefix"],
        "clock moves system": d["at"]["system[1]"] != a["at"]["system[1]"],
        "main is first with tools": main_request([{"path": "q", "tools": 0}, a, {"tools": 9}]) is a,
        "session hashed out": e["prefix"] == f["prefix"] != a["prefix"] and e["session_in"] == "messages[0].content[0]",
        "compare equal": compare_runs([{"main": a}, {"main": b}]).startswith("prefix: equal"),
        "compare differs": "system[1]" in compare_runs([{"main": a}, {"main": d}]),
        "diff names the clock": any("12:00:01" in l for l in block_diff(a, d)) and "system[1]" in block_diff(a, d)[0],
        "diff hides session": "s-123" not in "".join(block_diff(e, a)),
        "diff sees an added block": "system[9]" in block_diff(a, {"_blocks": {**a["_blocks"], "system[9]": "new"}})[0],
        "no cli": wire_capture(Path(tempfile.gettempdir()), claude="no-such-claude-binary", timeout=5)["main"] is None,
    }
    with tempfile.TemporaryDirectory(prefix="wire-") as tmp:
        plant_clock(Path(tmp))
        planted = json.loads((Path(tmp) / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
        checks["clock planted"] = len(planted["hooks"]["SessionStart"]) == 1
    for name, ok in checks.items():
        if not ok:
            print(f"wire_stub selftest FAILED: {name}", file=sys.stderr)
    return all(checks.values())


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wire_stub", description=__doc__.split("\n")[0])
    ap.add_argument("target", nargs="?", default="", help="a preset name, stack:<name>, or nothing for an empty folder")
    ap.add_argument("--in", dest="folder", help="measure this folder as it is; nothing is installed")
    ap.add_argument("--runs", type=int, default=2, help="runs compared (default 2)")
    ap.add_argument("--settle", type=int, help="runs made first and not compared, so a new folder's first-session "
                    "work (a first graph build, a stamp) is done; default 2 for a laid-out folder, 0 with --in")
    ap.add_argument("--gap", type=float, default=0, help="seconds to wait before each run after the first, so work a "
                    "start hook leaves running in the background (a graph build) is done, as between real sessions")
    ap.add_argument("--diff", action="store_true", help="when the prefix differs, print the changed lines")
    ap.add_argument("--model")
    ap.add_argument("--env", action="append", default=[], metavar="K=V", help="set for the CLI only; repeatable")
    ap.add_argument("--clock", action="store_true", help="plant a SessionStart hook that prints the time")
    ap.add_argument("--prompt", default="say ok")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        ok = selftest()
        print("wire_stub selftest: " + ("ok" if ok else "FAILED"))
        return 0 if ok else 1
    bad = [item for item in args.env if "=" not in item or item.startswith("=")]
    if bad:
        ap.error(f"--env takes K=V, not {bad[0]!r}")
    env = dict(item.split("=", 1) for item in args.env)
    tmp = None
    if args.folder:
        folder, what = Path(args.folder).resolve(), f"folder {args.folder} as it is"
        if not folder.is_dir():
            ap.error(f"--in {args.folder}: no such folder")
        if args.clock:
            raise SystemExit("wire_stub: --clock plants a hook, so it is not given with --in (the folder is left as it is)")
    else:
        tmp = tempfile.mkdtemp(prefix="wire-")
        folder = Path(tmp) / "repo"
        what = prepare_folder(args.target, folder)
        if args.clock:
            plant_clock(folder)
            what += " + clock hook"
    try:
        settle = args.settle if args.settle is not None else (0 if args.folder else 2)
        runs = []
        for n in range(max(0, settle) + max(1, args.runs)):
            if n and args.gap:
                time.sleep(args.gap)
            runs.append(wire_capture(folder, args.model, env, args.prompt))
        runs = runs[max(0, settle):]
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    if args.json:
        for run in runs:
            main = {k: v for k, v in (run.get("main") or {}).items() if not k.startswith("_")} or None
            print(json.dumps({"what": what, "env": env, **run, "main": main}))
    else:
        print(f"wire: {what}" + (f", env {' '.join(args.env)}" if env else "") +
              (f", after {settle} settling run{'s' if settle != 1 else ''}" if settle else ""))
        for n, run in enumerate(runs, 1):
            print("\n".join(lines(f"run {n}", run)))
        print(compare_runs(runs))
        mains = [r["main"] for r in runs if r.get("main")]
        moved = next((m for m in mains[1:] if m.get("prefix") != mains[0].get("prefix")), None)
        if args.diff and moved:
            print("\n".join(block_diff(mains[0], moved)))
    return 0 if all(r.get("main") for r in runs) else 1


if __name__ == "__main__":
    sys.exit(main())
