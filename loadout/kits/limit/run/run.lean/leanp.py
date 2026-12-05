"""leanp: run one task as a headless Claude session that starts small, and print its answer.

    python .claude/bin/leanp.py "task"                  Bash only, haiku
    python .claude/bin/leanp.py --read "task"           Bash, Read, Grep, Glob
    python .claude/bin/leanp.py --model sonnet "task"
    python .claude/bin/leanp.py --edit "task"           Bash, Read, Edit, Grep, Glob (allowed: headless asks nobody)
    python .claude/bin/leanp.py --edit --check "pytest -q" "task"
                                                        the hybrid: if the check fails after the cheap run, the same
                                                        session is resumed once at effort high, told the check's tail
    python .claude/bin/leanp.py --cost "task"           also prints "[leanp $0.0005 2 turns]" to stderr
    python .claude/bin/leanp.py --read --fan tasks.txt  one task a line, all at once (--jobs 8); prints `n<TAB>answer`
    python .claude/bin/leanp.py --effort low --no-think "task"   the cheap arms of workshop/bench/hard
    python .claude/bin/leanp.py --selftest
    LEANP_LOG=<file> appends one JSON line per run (its $ and turns): the lead's own bill does not include it.

What makes it small (each measured as an arm, wave 7, 2026-11-25; see the piece's install.py): no setting sources
(no hooks, plugins or MCP servers), no skill or slash listing, a 3-sentence system prompt instead of the default
one, one tool. The repo's own deny rules still apply (read from its settings files, passed with --settings; a canary
test showed a --settings deny holds with no setting sources), plus FLOOR below; only the named tools are allowed,
no bypass mode. A 5-minute prompt cache unless CLAUDE_CODE_PROMPT_CACHE_TTL is set: one run nobody pauses writes the
cache once, at 1.25x input instead of the 1-hour cache's 2x (ticket 25). Run from the repo whose files the task names.
Code imports ask() (one task, a dict back: answer, ok, cost_usd, tokens, seconds, turns) and fan() (many at once);
workshop/bench/hard/run.py is a thin wrapper around them.
--edit and --check come from budget.lean's lean_p.py (session 4, ticket 23-hard, 2026-11-27, haiku, 5 v 5, a parser
task with 71 hidden tests): the hybrid passed 71/71 at $0.0100 against bare $0.0245; lean_p.py now calls this file.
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
TOOLS = {"bash": "Bash", "read": "Bash,Read,Grep,Glob",
         "edit": "Bash,Read,Edit,Grep,Glob"}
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
            text = f.read_text(encoding="utf-8-sig")
            deny = json.loads(text).get("permissions", {}).get("deny", []) if text.strip() else []   # empty: none
            if not (isinstance(deny, list) and all(isinstance(rule, str) for rule in deny)):
                raise ValueError(f"permissions.deny is {type(deny).__name__}, not a list of rules")
            rules += deny
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as err:     # a broken file (or not an object) is said, not dropped in silence: its rules are not held
            print(f"leanp: {f} not read ({err}); its deny rules are not applied", file=sys.stderr)
    return sorted(set(rules) | set(FLOOR))


def command(task: str, repo: Path, model: str = "haiku", tools: str = "bash", effort: str = "", turns: int = 0,
            system: str = SYSTEM, more: tuple = ()) -> list:
    """more goes last, so a later flag wins (the retry's --effort high, --resume)."""
    allowed = TOOLS.get(tools, tools)             # "bash", "read", or a list such as "Read,Grep,Glob"
    return ["claude", "-p", task, "--model", model, "--output-format", "json",
            "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
            "--system-prompt", system, "--tools", allowed, "--allowedTools", *allowed.split(","),
            "--settings", json.dumps({"permissions": {"deny": denies(repo)}})] + \
        (["--effort", effort] if effort else []) + (["--max-turns", str(turns)] if turns else []) + \
        list(more)


def retry(tail: str, session: str) -> tuple:
    """The one dear retry: the task, and the flags put last (same session, effort high), told what failed."""
    task = ("A check failed after your change:\n" + tail[-2500:] + "\nFix every failure, then re-check. Reply DONE.")
    return task, ("--effort", "high", "--resume", session)


def thinking_on() -> dict:
    return {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_DISABLE_THINKING", "MAX_THINKING_TOKENS")}


def ask(task: str, repo: Path = Path("."), model: str = "haiku", tools: str = "bash", effort: str = "",
        think: bool = True, turns: int = 0, timeout: int = 900, system: str = SYSTEM, extra_env: dict | None = None,
        more: tuple = (), rethink: bool = False, run=subprocess.run) -> dict:
    """One task, one lean session. think=False sets MAX_THINKING_TOKENS=0. Every run goes to LEANP_LOG if set."""
    env = {**(thinking_on() if rethink else os.environ), **(extra_env or {})}
    # one run nobody pauses: a 5-minute cache write bills 1.25x input, a 1-hour one 2x (ticket 25); a set value wins
    env["CLAUDE_CODE_PROMPT_CACHE_TTL"] = env.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"
    env.pop("CLAUDECODE", None)                   # started from inside a session, it is still its own session
    env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"     # headless: the idle-handoff timer must not wait on it
    if not think:
        env["MAX_THINKING_TOKENS"] = "0"
    began = time.time()
    try:
        p = run(command(task, Path(repo), model, tools, effort, turns, system, more), cwd=repo, capture_output=True,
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
              "seconds": round(time.time() - began, 1), "turns": int(d.get("num_turns") or 0),
              "session_id": d.get("session_id"), "is_error": bool(d.get("is_error"))}
    log = os.environ.get("LEANP_LOG")             # a ledger of lean runs' own costs (a bench reads it)
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"usd": d.get("total_cost_usd"), "turns": d.get("num_turns"), "task": task[:80]}) + "\n")
    return result


def fan(tasks: list, jobs: int = 8, **kw) -> list:
    """Many tasks at once, answers in the order given."""
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(lambda t: ask(t, **kw), tasks))


def run(task: str, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False,
        check: str | None = None, **kw) -> int:
    r = ask(task, repo, model, tools, **kw)
    print(r["raw"] if r["ok"] else "")
    if not r["ok"]:
        sys.stderr.write(r["answer"] + "\n")
    code, usd, turns, said = 0 if r["ok"] else 1, r["cost_usd"], r["turns"], ""
    if check:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True)
        code, said = c.returncode, "check passed, cheap run only"
        if code and r["session_id"]:
            again, more = retry(c.stdout + c.stderr, r["session_id"])
            r2 = ask(again, repo, model, tools, more=more, rethink=True, **kw)
            print(r2["raw"] if r2["ok"] else "")
            usd, turns = usd + r2["cost_usd"], turns + r2["turns"]
            code = subprocess.run(check, shell=True, cwd=repo).returncode
            said = f"check failed, escalated once; check now {'passes' if code == 0 else 'still fails'}"
        elif code:
            said = "check failed, no session to resume"
    if check:
        sys.stderr.write(f"[leanp ${usd:.4f}, {said}]\n")
    elif cost:
        sys.stderr.write(f"[leanp ${usd:.4f} {turns} turns]\n")
    return code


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
        e = command("q", repo, tools="edit")                    # a headless edit is refused unless allowed (2026-11-27)
        assert e[e.index("--tools") + 1] == TOOLS["edit"] and "Edit" in e[e.index("--allowedTools"):]
        task, more = retry("1 failed", "sid")
        r = command(task, repo, tools="edit", more=more)
        assert r[-4:] == ["--effort", "high", "--resume", "sid"] and "1 failed" in r[2]   # last, so it wins
        r = command(task, repo, effort="low", turns=3, more=more)
        assert r[-4:] == ["--effort", "high", "--resume", "sid"] and "--max-turns" in r   # more after ours
        os.environ["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        assert "CLAUDE_CODE_DISABLE_THINKING" not in thinking_on()                       # the retry thinks
        os.environ.pop("CLAUDE_CODE_DISABLE_THINKING")
        assert "--effort" not in command("q", repo) and "--max-turns" not in command("q", repo)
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
        calls = []

        body = {"result": "DONE", "total_cost_usd": 0.01, "num_turns": 1, "session_id": "sid"}
        fake2 = lambda cmd, **k: calls.append(cmd) or subprocess.CompletedProcess(cmd, 0, json.dumps(body), "")  # noqa: E731
        assert run("q", repo, tools="edit", check="false", run=fake2) == 1 and len(calls) == 2    # escalated once
        assert calls[1][-4:] == ["--effort", "high", "--resume", "sid"] and "--resume" not in calls[0]
        calls.clear()
        assert run("q", repo, tools="edit", check="true", run=fake2) == 0 and len(calls) == 1     # check passed: no retry
        bad = ask("q", repo, run=lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, "", "boom"))
        assert not bad["ok"] and bad["answer"] == "boom"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    model, tools, cost, kw, many, jobs, check = "haiku", "bash", False, {}, None, 8, None
    while a and a[0].startswith("--"):
        flag = a.pop(0)
        if flag == "--model" and a:
            model = a.pop(0)
        elif flag == "--read":
            tools = "read"
        elif flag == "--edit":
            tools = "edit"
        elif flag == "--check" and a:
            check = a.pop(0)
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
    sys.exit(run(a[0], Path.cwd(), model, tools, cost, check, **kw))
