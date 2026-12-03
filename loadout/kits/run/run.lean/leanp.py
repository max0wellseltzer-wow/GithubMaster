"""leanp: run one task as a headless Claude session that starts small, and print its answer.

    python .claude/bin/leanp.py "task"                  Bash only, haiku
    python .claude/bin/leanp.py --read "task"           Bash, Read, Grep, Glob
    python .claude/bin/leanp.py --model sonnet "task"
    python .claude/bin/leanp.py --edit "task"           Bash, Read, Edit, Grep, Glob (allowed: headless asks nobody)
    python .claude/bin/leanp.py --edit --check "pytest -q" "task"
                                                        the hybrid: if the check fails after the cheap run, the same
                                                        session is resumed once at effort high, told the check's tail
    python .claude/bin/leanp.py --cost "task"           also prints "[leanp $0.0005 2 turns]" to stderr
    python .claude/bin/leanp.py --stack defsys "task"   a named stack (--stacks lists them with their numbers)
    python .claude/bin/leanp.py --selftest
    LEANP_LOG=<file> appends one JSON line per run (its $ and turns): the lead's own bill does not include it.

What makes it small (each measured as an arm, wave 7, 2026-11-25; see the piece's install.py): no setting sources
(no hooks, plugins or MCP servers), no skill or slash listing, a 3-sentence system prompt instead of the default
one, one tool. The repo's own deny rules still apply (read from its settings files, passed with --settings; a canary
test showed a --settings deny holds with no setting sources), plus FLOOR below; only the named tools are allowed,
no bypass mode. Run from the repo whose files the task names.
--edit and --check come from budget.lean's lean_p.py (session 4, ticket 23-hard, 2026-11-27, haiku, 5 v 5, a parser
task with 71 hidden tests): the hybrid passed 71/71 at $0.0100 against bare $0.0245; lean_p.py now calls this file.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

SYSTEM = ("You are a coding agent working in a git repository (the current directory). Use the tools to find the "
          "answer, never guess. Be brief. Reply in as few words as possible. No preamble, no explanation, no "
          "closing summary. Answer with one Bash command whenever one command can settle it (grep -c, wc, sed -n, "
          "python -c).")
TOOLS = {"bash": "Bash", "read": "Bash,Read,Grep,Glob", "edit": "Bash,Read,Edit,Grep,Glob"}
TERSE = "Reply in as few words as possible. No preamble, no explanation, no closing summary."
ONECMD = "Answer with one Bash command whenever one command can settle it (grep -c, wc, sed -n, python -c)."
# The wave 7 stacks (ticket 22; haiku, 5 tasks x 5 runs, median cost v the bare `claude -p`; right/answered).
# Each changes only what differs from "e", the default. tools None = keep the --read/--edit choice.
STACKS = {
    "e":        dict(why="-81% 25/25: own short system prompt, Bash only (the default)"),
    "lowthink": dict(why="-82% 21/21: e, effort low, thinking off", more=("--effort", "low"),
                     env={"CLAUDE_CODE_DISABLE_THINKING": "1"}),
    "defsys":   dict(why="-77% 25/25: Claude Code's own system prompt plus two short rules", system=None,
                     append=TERSE + " " + ONECMD),
    "f":        dict(why="-68% 25/25: own system prompt off, Bash/Read/Grep/Glob, dynamic sections cut", system=None,
                     tools="read", more=("--exclude-dynamic-system-prompt-sections",)),
    "d":        dict(why="-64% 25/25: the repo's local settings kept (its hooks run), Bash/Read/Grep/Glob, terse rule",
                     system=None, tools="read", sources="local", append=TERSE),
}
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


def command(task: str, repo: Path, model: str = "haiku", tools: str = "bash", more: tuple = (),
            stack: str = "e") -> list:
    """more goes last, so a later flag wins (the retry's --effort high, --resume)."""
    st = STACKS[stack]
    allowed = TOOLS[tools if tools != "bash" else st.get("tools", "bash")]
    system = st.get("system", SYSTEM)
    return ["claude", "-p", task, "--model", model, "--output-format", "json",
            "--setting-sources", st.get("sources", ""), "--strict-mcp-config", "--disable-slash-commands",
            *(["--system-prompt", system] if system else []),
            *(["--append-system-prompt", st["append"]] if st.get("append") else []),
            "--tools", allowed, "--allowedTools", *allowed.split(","),
            "--settings", json.dumps({"permissions": {"deny": denies(repo)}}), *st.get("more", ()), *more]


def retry(tail: str, session: str) -> tuple:
    """The one dear retry: the task, and the flags put last (same session, effort high), told what failed."""
    task = ("A check failed after your change:\n" + tail[-2500:] + "\nFix every failure, then re-check. Reply DONE.")
    return task, ("--effort", "high", "--resume", session)


def thinking_on() -> dict:
    return {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_DISABLE_THINKING", "MAX_THINKING_TOKENS")}


def once(task: str, repo: Path, model: str, tools: str, more: tuple = (), env: dict | None = None,
         stack: str = "e") -> dict | None:
    """env None = this process's environment plus the stack's; the retry passes thinking_on() (it thinks)."""
    env = env if env is not None else {**os.environ, **STACKS[stack].get("env", {})}
    p = subprocess.run(command(task, repo, model, tools, more, stack), cwd=repo, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, env=env)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        sys.stderr.write((p.stdout + p.stderr)[-2000:])
        return None
    print(d.get("result", ""))
    log = os.environ.get("LEANP_LOG")             # a ledger of lean runs' own costs (a bench reads it)
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"usd": d.get("total_cost_usd"), "turns": d.get("num_turns"), "task": task[:80]}) + "\n")
    return d


def run(task: str, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False,
        check: str | None = None, stack: str = "e") -> int:
    d = once(task, repo, model, tools, stack=stack)
    if d is None:
        return 1
    usd, said = d.get("total_cost_usd", 0), "cheap run only"
    code = 1 if d.get("is_error") else 0
    if check:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True)
        code = c.returncode
        if code and d.get("session_id"):
            again, more = retry(c.stdout + c.stderr, d["session_id"])
            d2 = once(again, repo, model, tools, more, thinking_on(), stack)
            usd += (d2 or {}).get("total_cost_usd", 0)
            code = subprocess.run(check, shell=True, cwd=repo).returncode
            said = f"check failed, escalated once; check now {'passes' if code == 0 else 'still fails'}"
        elif not code:
            said = "check passed, cheap run only"
    if cost or check:
        sys.stderr.write(f"[leanp ${usd:.4f}, {said}]\n")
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
        os.environ["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        assert "CLAUDE_CODE_DISABLE_THINKING" not in thinking_on()                       # the retry thinks
        os.environ.pop("CLAUDE_CODE_DISABLE_THINKING")
        for name, st in STACKS.items():                          # every named stack builds; e is the default
            c = command("q", repo, stack=name)
            assert ("--system-prompt" in c) == ("system" not in st) and c[c.index("--setting-sources") + 1] == st.get("sources", "")
            assert c[c.index("--tools") + 1] == TOOLS[st.get("tools", "bash")]
        assert command("q", repo) == command("q", repo, stack="e")
        assert command("q", repo, tools="edit", stack="f")[command("q", repo, tools="edit", stack="f").index("--tools") + 1] == TOOLS["edit"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if a == ["--stacks"]:
        sys.exit(print("\n".join(f"{k:9} {v['why']}" for k, v in STACKS.items())))
    model, tools, cost, check, stack = "haiku", "bash", False, None, "e"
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
        elif flag == "--stack" and a and a[0] in STACKS:
            stack = a.pop(0)
        elif flag == "--cost":
            cost = True
        else:
            sys.exit(__doc__)
    if len(a) != 1:
        sys.exit(__doc__)
    sys.exit(run(a[0], Path.cwd(), model, tools, cost, check, stack))
