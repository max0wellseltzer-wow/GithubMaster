"""leanp: run one task as a headless Claude session that starts small, and print its answer.

    python .claude/bin/leanp.py "task"                  Bash only, haiku
    python .claude/bin/leanp.py --read "task"           Bash, Read, Grep, Glob
    python .claude/bin/leanp.py --model sonnet "task"
    python .claude/bin/leanp.py --cost "task"           also prints "[leanp $0.0005 2 turns]" to stderr
    python .claude/bin/leanp.py --read --fan tasks.txt  one task a line, all at once (--jobs 8); prints `n<TAB>answer`
    python .claude/bin/leanp.py --effort low --no-think "task"   the cheap arms of workshop/bench/hard
    python .claude/bin/leanp.py --selftest
    LEANP_LOG=<file> appends one JSON line per run (its $ and turns): the lead's own bill does not include it.

What makes it small (each measured as an arm, wave 7, 2026-11-25; see the piece's install.py): no setting sources
(no hooks, plugins or MCP servers), no skill or slash listing, a 3-sentence system prompt instead of the default
one, one tool. The repo's own deny rules still apply (read from its settings files, passed with --settings; a canary
test showed a --settings deny holds with no setting sources), plus FLOOR below; only the named tools are allowed,
no bypass mode. Run from the repo whose files the task names.
Code imports ask() (one task, a dict back: answer, ok, cost_usd, tokens, seconds, turns) and fan() (many at once);
workshop/bench/hard/run.py is a thin wrapper around them.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SYSTEM = ("You are a coding agent working in a git repository (the current directory). Use the tools to find the "
          "answer, never guess. Be brief. Reply in as few words as possible. No preamble, no explanation, no "
          "closing summary. Answer with one Bash command whenever one command can settle it (grep -c, wc, sed -n, "
          "python -c).")
TOOLS = {"bash": "Bash", "read": "Bash,Read,Grep,Glob"}
# A lean run allows its tools without asking, so it carries its own floor on top of the repo's rules: it never
# pushes, deletes trees or fetches (a test on 2026-11-25 pushed a branch: the repo's rules deny only force pushes).
FLOOR = ["Bash(git push*)", "Bash(git -C * push*)", "Bash(* git push*)", "Bash(rm -rf*)", "Bash(* rm -rf*)",
         "Bash(curl*)", "Bash(wget*)", "Bash(gh *)"]


def denies(repo: Path) -> list:
    """The repo's deny rules (settings.json and settings.local.json), so a lean run is held to them too."""
    rules = []
    for name in ("settings.json", "settings.local.json"):
        f = repo / ".claude" / name
        try:
            rules += json.loads(f.read_text(encoding="utf-8-sig")).get("permissions", {}).get("deny", [])
        except (OSError, ValueError):
            pass
    return sorted(set(rules) | set(FLOOR))


def command(task: str, repo: Path, model: str = "haiku", tools: str = "bash", effort: str = "", turns: int = 0,
            system: str = SYSTEM) -> list:
    allowed = TOOLS.get(tools, tools)             # "bash", "read", or a list such as "Read,Grep,Glob"
    return ["claude", "-p", task, "--model", model, "--output-format", "json",
            "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
            "--system-prompt", system, "--tools", allowed, "--allowedTools", *allowed.split(","),
            "--settings", json.dumps({"permissions": {"deny": denies(repo)}})] + \
        (["--effort", effort] if effort else []) + (["--max-turns", str(turns)] if turns else [])


def ask(task: str, repo: Path = Path("."), model: str = "haiku", tools: str = "bash", effort: str = "",
        think: bool = True, turns: int = 0, timeout: int = 900, system: str = SYSTEM, extra_env: dict | None = None,
        run=subprocess.run) -> dict:
    """One task, one lean session. think=False sets MAX_THINKING_TOKENS=0. Every run goes to LEANP_LOG if set."""
    env = {**os.environ, **(extra_env or {})}
    env.pop("CLAUDECODE", None)                   # started from inside a session, it is still its own session
    env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"     # headless: the idle-handoff timer must not wait on it
    if not think:
        env["MAX_THINKING_TOKENS"] = "0"
    began = time.time()
    try:
        p = run(command(task, Path(repo), model, tools, effort, turns, system), cwd=repo, capture_output=True,
                text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env, timeout=timeout)
        out, err = p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        out, err = "", f"timed out after {timeout} s"
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    d = d if isinstance(d, dict) else {}
    use = d.get("usage") or {}
    raw = str(d.get("result") or "")
    ok = bool(raw.strip()) and not d.get("is_error")
    result = {"task": task, "answer": " ".join(raw.split()) if ok else ((out + err).strip()[-300:] or "no answer"),
              "raw": raw, "ok": ok, "cost_usd": float(d.get("total_cost_usd") or 0),
              "tokens": sum(int(use.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                            "cache_read_input_tokens", "output_tokens")),
              "seconds": round(time.time() - began, 1), "turns": int(d.get("num_turns") or 0)}
    log = os.environ.get("LEANP_LOG")             # a ledger of lean runs' own costs (a bench reads it)
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"usd": d.get("total_cost_usd"), "turns": d.get("num_turns"), "task": task[:80]}) + "\n")
    return result


def fan(tasks: list, jobs: int = 8, **kw) -> list:
    """Many tasks at once, answers in the order given."""
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(lambda t: ask(t, **kw), tasks))


def run(task: str, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False, **kw) -> int:
    r = ask(task, repo, model, tools, **kw)
    print(r["raw"] if r["ok"] else "")
    if not r["ok"]:
        sys.stderr.write(r["answer"] + "\n")
    if cost:
        sys.stderr.write(f"[leanp ${r['cost_usd']:.4f} {r['turns']} turns]\n")
    return 0 if r["ok"] else 1


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Bash(git push*)"]},
                                                                   "hooks": {"Stop": []}}))
        (repo / ".claude" / "settings.local.json").write_text("not json")
        c = command("q", repo, tools="read")
        assert c[c.index("--setting-sources") + 1] == "" and "--strict-mcp-config" in c and "--disable-slash-commands" in c
        assert c[c.index("--tools") + 1] == "Bash,Read,Grep,Glob" and "bypassPermissions" not in c
        s = json.loads(c[c.index("--settings") + 1])
        assert set(s) == {"permissions"} and set(FLOOR) <= set(s["permissions"]["deny"]), s   # rules carried, hooks not
        assert "--effort" not in c and "--max-turns" not in c                               # defaults unchanged
        c = command("q", repo, tools="Read,Grep,Glob", effort="low", turns=9)
        assert c[c.index("--tools") + 1] == "Read,Grep,Glob" and c[c.index("--effort") + 1] == "low" and "9" in c
        seen = []

        def fake(cmd, **k):
            seen.append(k["env"])
            body = {"result": " a\n b ", "total_cost_usd": 0.002, "num_turns": 2,
                    "usage": {"input_tokens": 5, "cache_read_input_tokens": 100, "output_tokens": 3}}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(body), "")
        r = ask("q", repo, think=False, run=fake)
        assert r["ok"] and r["answer"] == "a b" and r["tokens"] == 108 and r["cost_usd"] == 0.002, r
        assert seen[0]["MAX_THINKING_TOKENS"] == "0" and seen[0]["CLAUDE_CODE_ENTRYPOINT"] == "sdk-cli"
        ask("q", repo, run=fake)
        assert seen[-1].get("MAX_THINKING_TOKENS") == os.environ.get("MAX_THINKING_TOKENS")   # thinking left as it was
        assert [x["task"] for x in fan(["x", "y", "z"], jobs=3, repo=repo, run=fake)] == ["x", "y", "z"]
        bad = ask("q", repo, run=lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, "", "boom"))
        assert not bad["ok"] and bad["answer"] == "boom"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    model, tools, cost, kw, many, jobs = "haiku", "bash", False, {}, None, 8
    while a and a[0].startswith("--"):
        flag = a.pop(0)
        if flag == "--model" and a:
            model = a.pop(0)
        elif flag == "--read":
            tools = "read"
        elif flag == "--cost":
            cost = True
        elif flag == "--effort" and a:
            kw["effort"] = a.pop(0)
        elif flag == "--no-think":
            kw["think"] = False
        elif flag == "--fan" and a:
            many = a.pop(0)
        elif flag == "--jobs" and a:
            jobs = int(a.pop(0))
        else:
            sys.exit(__doc__)
    if many:
        text = sys.stdin.read() if many == "-" else Path(many).read_text(encoding="utf-8")
        tasks = [t.strip() for t in text.splitlines() if t.strip() and not t.startswith("#")]
        rs = fan(tasks, jobs, repo=Path.cwd(), model=model, tools=tools, **kw)
        for n, r in enumerate(rs, 1):
            print(f"{n}\t{r['answer']}")
        if cost:
            sys.stderr.write(f"[leanp {len(rs)} tasks ${sum(r['cost_usd'] for r in rs):.4f}]\n")
        sys.exit(0 if all(r["ok"] for r in rs) else 1)
    if len(a) != 1:
        sys.exit(__doc__)
    sys.exit(run(a[0], Path.cwd(), model, tools, cost, **kw))
