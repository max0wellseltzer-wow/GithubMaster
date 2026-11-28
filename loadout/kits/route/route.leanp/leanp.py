"""leanp: ask Claude Code one question the cheap way, or many at once, and get one line back each.

    python leanp.py "where is the gate's LIMIT set?"                one question, one line
    python leanp.py --fan questions.txt [--jobs 8]                  one question a line, all at once
    python leanp.py --model sonnet --effort high --think "..."      the normal setup, for comparison
    python leanp.py --json "..."                                    the whole result as JSON
    python leanp.py --selftest

Each question is one headless `claude -p` session: haiku, --effort low, thinking off (MAX_THINKING_TOKENS=0),
no settings files (so no hooks), no MCP servers, only Bash/Read/Grep/Glob, a turn cap, and an appended rule
to answer in one line. Run it from the folder the question is about, or pass --cwd.

Why: a coordinating session that reads files itself pays its whole context again every turn. A coordinator
that only plans, sends many leanp questions out at once and reads their one-line answers pays for the answers.
Other code imports ask() and fan(); workshop/bench/hard/run.py is a thin wrapper around them.

Prints the answer per question (with --fan: `n<TAB>answer`), and on stderr one line: count, $, tokens, seconds.
Exit 1 when a question got no answer. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ONE_LINE = ("Answer in ONE line: the answer only, no preamble, no markdown. Use the tools to find facts; never guess. "
            "If you cannot find it, reply exactly: UNKNOWN")
TOOLS = "Bash,Read,Grep,Glob"


def command(prompt: str, model: str = "haiku", effort: str = "low", tools: str = TOOLS, turns: int = 30,
            system: str = ONE_LINE) -> list[str]:
    exe = shutil.which("claude") or "claude"
    cmd = [exe, "-p", prompt, "--model", model, "--output-format", "json", "--setting-sources", "",
           "--strict-mcp-config", "--max-turns", str(turns), "--tools", tools, "--allowedTools", tools,
           "--append-system-prompt", system]
    return cmd + (["--effort", effort] if effort else [])


def ask(prompt: str, cwd: str | Path = ".", model: str = "haiku", effort: str = "low", think: bool = False,
        tools: str = TOOLS, turns: int = 30, timeout: int = 900, system: str = ONE_LINE, run=subprocess.run,
        extra_env: dict | None = None) -> dict:
    """One question, one session. Returns answer, ok, cost_usd, tokens (every input token read + output), seconds.
    With LEANP_LOG set, the result is also appended there as one JSON line (how a caller counts what leanp spent)."""
    env = {**os.environ, **(extra_env or {})}
    env.pop("CLAUDECODE", None)                    # a leanp started from inside a session is its own session
    env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"      # headless: the idle-handoff timer must not wait on it
    if think:
        env.pop("MAX_THINKING_TOKENS", None)
    else:
        env["MAX_THINKING_TOKENS"] = "0"
    began = time.time()
    try:
        done = run(command(prompt, model, effort, tools, turns, system), cwd=str(cwd), env=env, capture_output=True,
                   text=True, encoding="utf-8", errors="replace", timeout=timeout)
        out, err = done.stdout, done.stderr
    except subprocess.TimeoutExpired:
        out, err = "", f"timed out after {timeout} s"
    seconds = round(time.time() - began, 1)
    try:
        data = json.loads(out)
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    use = data.get("usage") or {}
    tokens = sum(int(use.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                  "cache_read_input_tokens", "output_tokens"))
    answer = " ".join(str(data.get("result") or "").split())
    ok = bool(answer) and not data.get("is_error")
    why = answer or ((err or "").strip().splitlines() or ["no answer"])[-1]
    result = {"prompt": prompt, "answer": answer if ok else why, "ok": ok, "raw": str(data.get("result") or ""),
              "cost_usd": float(data.get("total_cost_usd") or 0), "tokens": tokens, "seconds": seconds,
              "turns": int(data.get("num_turns") or 0), "model": model, "effort": effort, "think": think}
    if os.environ.get("LEANP_LOG"):
        try:
            with open(os.environ["LEANP_LOG"], "a", encoding="utf-8") as log:
                log.write(json.dumps(result) + "\n")
        except OSError:
            pass
    return result


def fan(prompts: list[str], jobs: int = 8, **kw) -> list[dict]:
    """Many questions at once, answers in the order asked. Same settings for each (see ask)."""
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(lambda p: ask(p, **kw), prompts))


def tally(results: list[dict]) -> str:
    cost = sum(r["cost_usd"] for r in results)
    tokens = sum(r["tokens"] for r in results)
    slow = max((r["seconds"] for r in results), default=0)
    return (f"leanp: {len(results)} asked, {sum(not r['ok'] for r in results)} unanswered, ${cost:.4f}, "
            f"{tokens:,} tokens, slowest {slow} s")


def selftest() -> int:
    calls = []

    def fake(cmd, **kw):
        calls.append((cmd, kw))
        body = {"result": "  line one\n two ", "total_cost_usd": 0.002, "num_turns": 2,
                "usage": {"input_tokens": 5, "cache_read_input_tokens": 100, "output_tokens": 3}}
        return subprocess.CompletedProcess(cmd, 0, json.dumps(body), "")

    r = ask("q?", run=fake)
    cmd, kw = calls[0]
    thinking = ask("q", think=True, run=fake) and calls[-1][1]["env"]
    checks = (
        ("answer joined to one line", r["answer"] == "line one two"),
        ("ok", r["ok"]), ("tokens summed", r["tokens"] == 108), ("cost read", r["cost_usd"] == 0.002),
        ("haiku by default", cmd[cmd.index("--model") + 1] == "haiku"),
        ("effort low by default", cmd[cmd.index("--effort") + 1] == "low"),
        ("thinking off by default", kw["env"].get("MAX_THINKING_TOKENS") == "0"),
        ("no settings files", cmd[cmd.index("--setting-sources") + 1] == ""),
        ("headless entrypoint", kw["env"].get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli"),
        ("thinking on when asked", "MAX_THINKING_TOKENS" not in thinking),
        ("fan keeps order", [x["prompt"] for x in fan(["a", "b", "c"], jobs=3, run=fake)] == ["a", "b", "c"]),
    )
    bad = [why for why, good in checks if not good]
    empty = ask("q", run=lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, "", "boom"))
    if empty["ok"] or empty["answer"] != "boom":
        bad.append("a failed run is not ok and says why")
    print("LEANP FAILED: " + "; ".join(bad) if bad else f"LEANP OK ({len(checks) + 1} checks)")
    return 1 if bad else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="ask Claude Code cheaply; one line back per question")
    p.add_argument("prompt", nargs="*")
    p.add_argument("--fan", help="file with one question a line ('-' for stdin; '#' lines skipped)")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--cwd", default=".")
    p.add_argument("--model", default="haiku")
    p.add_argument("--effort", default="low")
    p.add_argument("--think", action="store_true", help="leave thinking on")
    p.add_argument("--turns", type=int, default=30)
    p.add_argument("--json", action="store_true")
    p.add_argument("--system", default=ONE_LINE, help="the rule appended to each session's system prompt")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    kw = dict(cwd=a.cwd, model=a.model, effort=a.effort, think=a.think, turns=a.turns, system=a.system)
    if a.fan:
        text = sys.stdin.read() if a.fan == "-" else Path(a.fan).read_text(encoding="utf-8")
        prompts = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
        results = fan(prompts, jobs=a.jobs, **kw)
    elif a.prompt:
        results = [ask(" ".join(a.prompt), **kw)]
    else:
        p.error("give a question, or --fan FILE")
    for n, r in enumerate(results, 1):
        print(json.dumps(r) if a.json else (f"{n}\t{r['answer']}" if a.fan else r["answer"]))
    print(tally(results), file=sys.stderr)
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
