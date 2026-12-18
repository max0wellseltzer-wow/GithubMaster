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
    python .claude/bin/leanp.py --edit --job steps.txt  a long job: the file's messages (split by lines of ---) go to
                                                        ONE session, one after another, as a chat would send them
    python .claude/bin/leanp.py --edit --chat           the same, typed: one line is one message; :q or Ctrl-D ends
    python .claude/bin/leanp.py --edit --more "task"    one more message to the last leanp session in this repo
    python .claude/bin/leanp.py --edit --job bursts.txt a burst job: a message whose first line is "@ key=value ..."
                                                        sets that burst alone (see BURST below); each burst resumes
                                                        the last one's session, and stderr gets one line per burst
    python .claude/bin/leanp.py --selftest
    LEANP_LOG=<file> appends one JSON line per run (its $ and turns): the lead's own bill does not include it.

What makes it small (each measured as an arm, wave 7, 2026-11-25; see the piece's install.py): no setting sources
(no hooks, plugins or MCP servers), no skill or slash listing, a 3-sentence system prompt instead of the default
one, one tool. The repo's own deny rules still apply (read from its settings files, passed with --settings; a canary
test showed a --settings deny holds with no setting sources), plus FLOOR below; only the named tools are allowed,
no bypass mode. A 5-minute prompt cache unless CLAUDE_CODE_PROMPT_CACHE_TTL is set: one run nobody pauses writes the
cache once, at 1.25x input instead of the 1-hour cache's 2x (ticket 25). Run from the repo whose files the task names.
--job and --chat are the long-job mode (ticket 22 wave 8, 2026-11-28: one real 8-message job, one process, haiku, 3 v 3,
all 12/12 on hidden tests): $0.0118 against $0.0181 for a GithubMaster chat as it is (-35%) and $0.0231 for bare
Claude Code (-49%); with four big-output messages added, $0.0138 v $0.0214 v $0.0326 (-36%, -57%). --check runs
after the last message; if it fails, the session is resumed once at effort high, as for one task.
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
# budget.lean's stack (lean_p.py, now a shim over this file): its own two lines, the lean rule, four tools, effort low.
P4_SYSTEM = "You are a coding agent in a shell. Use the tools to check facts; never guess. Reply only with what was asked."
LEAN = ("Work lean: batch independent commands into one Bash call; answer with grep/wc/find pipelines, never read a "
        "whole file when a grep answers; no explanations, only the answer lines asked for.")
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
    "p4":       dict(why="-57% 16/16: budget.lean's lean_p stack (settings and hooks kept, lean rule, effort low, no thinking)",
                     system=P4_SYSTEM, append=LEAN, tools="read", sources="user,project,local", more=("--effort", "low"),
                     env={"CLAUDE_CODE_DISABLE_THINKING": "1"}),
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


LONG_PROMPT = 100000   # haiku-5-5 costs 5 times as much for a request over this many tokens (Claude Code's price table)


def settings(repo: Path, model: str) -> dict:
    """The repo's deny rules; on haiku also the smallest compaction window Claude Code allows (100,000: it fires about
    32,000 under), so a long job never sends a request past haiku's long-prompt price. Without it (no setting sources)
    compaction waits for the 1M window. Ticket 22 wave 9, the compact job (16 messages, haiku): no compaction $0.29
    a run, window 100,000 $0.06, both 12/12; every request of the dear run past 100,000 was priced 5 times."""
    s = {"permissions": {"deny": denies(repo)}}
    return {**s, "autoCompactWindow": LONG_PROMPT} if "haiku" in model else s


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
            "--settings", json.dumps(settings(repo, model)), *st.get("more", ()), *more]


def retry(tail: str, session: str) -> tuple:
    """The one dear retry: the task, and the flags put last (same session, effort high), told what failed."""
    task = ("A check failed after your change:\n" + tail[-2500:] + "\nFix every failure, then re-check. Reply DONE.")
    return task, ("--effort", "high", "--resume", session)


def base_env() -> dict:
    """One run nobody pauses: a 5-minute cache write bills 1.25x input, a 1-hour one 2x (ticket 25); a set value wins."""
    return {**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}


def thinking_on() -> dict:
    return {k: v for k, v in base_env().items() if k not in ("CLAUDE_CODE_DISABLE_THINKING", "MAX_THINKING_TOKENS")}


def once(task: str, repo: Path, model: str, tools: str, more: tuple = (), env: dict | None = None,
         stack: str = "e") -> dict | None:
    """env None = this process's environment plus the stack's; the retry passes thinking_on() (it thinks)."""
    env = env if env is not None else {**base_env(), **STACKS[stack].get("env", {})}
    p = subprocess.run(command(task, repo, model, tools, more, stack), cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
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
            f.write(json.dumps({"usd": d.get("total_cost_usd"), "turns": d.get("num_turns"), "task": task[:80],
                                "usage": {k: v for k, v in (d.get("usage") or {}).items() if k.endswith("tokens")}}) + "\n")
    return d


BURST = {"effort": "low, medium, high or max: the burst's --effort",
         "think": "off, on, or a number: the burst's thinking budget in tokens (MAX_THINKING_TOKENS)",
         "tools": "bash, read or edit: the burst's tools (TOOLS)",
         "model": "the burst's model; another model than the last burst's reads no cache (each model has its own)",
         "cap": "the burst's output cap in tokens (CLAUDE_CODE_MAX_OUTPUT_TOKENS)",
         "fresh": "yes: the burst starts a new session, no history; state passes only through files it is told to read"}


def burst_head(block: str) -> tuple:
    """A burst's own settings and its message. Settings are the first line, "@ effort=low think=off tools=read",
    only keys in BURST; a block with no "@ " line is ({}, block): the job's own settings."""
    first, _, rest = block.partition("\n")
    if not first.startswith("@ "):
        return {}, block
    knobs = dict(kv.split("=", 1) for kv in first[2:].split() if "=" in kv)
    bad = sorted(set(knobs) - set(BURST)) + [k for k in first[2:].split() if "=" not in k]
    if bad:
        raise ValueError(f"leanp: unknown burst setting {bad}; known: {sorted(BURST)}")
    if knobs.get("fresh", "yes") != "yes":
        raise ValueError("leanp: fresh=yes or leave it out")
    if knobs.get("tools", "bash") not in TOOLS:
        raise ValueError(f"leanp: tools={knobs['tools']}; known: {sorted(TOOLS)}")
    return knobs, rest.strip()


def burst_env(knobs: dict, stack: str = "e") -> dict:
    """The environment of one burst: base_env, the stack's, then the burst's think and cap (the burst wins)."""
    env = {**base_env(), **STACKS[stack].get("env", {})}
    think, cap = str(knobs.get("think", "")), knobs.get("cap")
    if think:
        env = {k: v for k, v in env.items() if k not in ("CLAUDE_CODE_DISABLE_THINKING", "MAX_THINKING_TOKENS")}
        if think == "off":
            env["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        elif think.isdigit():
            env["MAX_THINKING_TOKENS"] = think
        elif think != "on":
            raise ValueError(f"leanp: think={think}; off, on or a number")
    if cap:
        env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(int(cap))
    return env


def burst_more(knobs: dict, session: str | None) -> tuple:
    return (*(("--effort", knobs["effort"]) if knobs.get("effort") else ()), *(("--resume", session) if session else ()))


def usage_line(n: int, knobs: dict, d: dict) -> str:
    u = d.get("usage") or {}
    k = lambda key: f"{(u.get(key) or 0) / 1000:.1f}k"
    said = " ".join(f"{a}={b}" for a, b in knobs.items()) or "job settings"
    return (f"[burst {n} {said}: ${d.get('total_cost_usd') or 0:.4f}, {d.get('num_turns')} turns, in {k('input_tokens')}"
            f" cache-write {k('cache_creation_input_tokens')} cache-read {k('cache_read_input_tokens')}"
            f" out {k('output_tokens')}]")


def bursts(messages, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False,
           check: str | None = None, stack: str = "e") -> int:
    """A job whose messages set their own burst: each is one headless call, resumed from the last one's session,
    with its own effort, thinking, tools, model and output cap. Settings are read before any call, so a typo costs
    nothing. One stderr line per burst with its cache reads and writes: what a rhythm costs, burst by burst."""
    plan = [burst_head(m) for m in messages]
    session, usd, n, code = None, 0.0, 0, 0
    for knobs, text in plan:
        d = once(text, repo, knobs.get("model", model), knobs.get("tools", tools),
                 burst_more(knobs, None if knobs.get("fresh") else session),
                 burst_env(knobs, stack), stack)
        if d is None or not d.get("session_id"):
            sys.stderr.write(f"[leanp: burst {n + 1} gave no session; stopped]\n")
            code = 1
            break
        n, session, usd = n + 1, d["session_id"], usd + (d.get("total_cost_usd") or 0)
        sys.stderr.write(usage_line(n, knobs, d) + "\n")
    if session:
        try:
            last_file(repo).write_text(session, encoding="utf-8")
        except OSError:
            pass
    said = f"{n} bursts"
    if check and session and not code:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        code = c.returncode
        if code:
            again, more = retry(c.stdout + c.stderr, session)
            d2 = once(again, repo, model, tools, more, thinking_on(), stack)
            usd += (d2 or {}).get("total_cost_usd", 0)
            code = subprocess.run(check, shell=True, cwd=repo).returncode
            said += f"; check failed, escalated once; check now {'passes' if code == 0 else 'still fails'}"
        else:
            said += "; check passed"
    sys.stderr.write(f"[leanp ${usd:.4f}, {said}]\n")
    return code


def stream_command(repo: Path, model: str, tools: str, stack: str) -> list:
    """command() for many messages: no task on the line, messages and answers as JSON lines."""
    c = command("", repo, model, tools, stack=stack)
    c = c[:2] + c[3:]
    c[c.index("--output-format") + 1] = "stream-json"
    return c[:2] + ["--input-format", "stream-json", "--verbose"] + c[2:]


class Chat:
    """One leanp session kept open: say() sends a message and returns its result event (None if the session died)."""

    def __init__(self, repo: Path, model: str = "haiku", tools: str = "bash", stack: str = "e"):
        self.p = subprocess.Popen(stream_command(repo, model, tools, stack), cwd=repo, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                  env={**base_env(), **STACKS[stack].get("env", {})})
        self.usd, self.session = 0.0, None

    def say(self, text: str) -> dict | None:
        self.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        self.p.stdin.flush()
        for line in self.p.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "result":
                self.usd = e.get("total_cost_usd") or self.usd        # the session so far, not this message
                self.session = e.get("session_id") or self.session
                return e
        return None

    def close(self) -> None:
        self.p.stdin.close()
        try:
            self.p.wait(timeout=120)
        except subprocess.TimeoutExpired:
            self.p.kill()


def last_file(repo: Path) -> Path:
    done = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=repo, capture_output=True, text=True)
    return Path(done.stdout.strip() or repo / ".claude") / "leanp-last.txt"     # never a file in the tree


def job(messages, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False,
        check: str | None = None, stack: str = "e", ask=None) -> int:
    """Send each message to one session in turn (messages may be a list, or ask() returning None to end)."""
    chat, n = Chat(repo, model, tools, stack), 0
    for text in (messages if ask is None else iter(ask, None)):
        r = chat.say(text)
        if r is None:
            sys.stderr.write("[leanp: the session ended early]\n")
            break
        n += 1
        print(r.get("result", ""), flush=True)
        if ask is not None and cost:
            sys.stderr.write(f"[leanp ${chat.usd:.4f} so far]\n")
    chat.close()
    log = os.environ.get("LEANP_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"usd": chat.usd, "messages": n, "task": "job"}) + "\n")
    if chat.session:
        try:
            last_file(repo).write_text(chat.session, encoding="utf-8")
        except OSError:
            pass
    usd, code, said = chat.usd, 0 if n else 1, f"{n} messages, one session"
    if check and chat.session:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        code = c.returncode
        if code:
            again, more = retry(c.stdout + c.stderr, chat.session)
            d2 = once(again, repo, model, tools, more, thinking_on(), stack)
            usd += (d2 or {}).get("total_cost_usd", 0)
            code = subprocess.run(check, shell=True, cwd=repo).returncode
            said += f"; check failed, escalated once; check now {'passes' if code == 0 else 'still fails'}"
        else:
            said += "; check passed"
    if cost or check:
        sys.stderr.write(f"[leanp ${usd:.4f}, {said}]\n")
    return code


def split_job(text: str) -> list:
    """A job file's messages: blocks between lines that are only ---. Empty blocks are dropped."""
    out, block = [], []
    for line in text.splitlines():
        if line.strip() == "---":
            out.append("\n".join(block).strip()); block = []
        else:
            block.append(line)
    return [m for m in out + ["\n".join(block).strip()] if m]


def typed() -> str | None:
    try:
        line = input("leanp> ")
    except EOFError:
        return None
    return None if line.strip() in (":q", "exit", "quit") else (line if line.strip() else typed())


def run(task: str, repo: Path, model: str = "haiku", tools: str = "bash", cost: bool = False,
        check: str | None = None, stack: str = "e", more: tuple = ()) -> int:
    """more: the caller's own claude flags, last (lean_p.py passes them through)."""
    d = once(task, repo, model, tools, tuple(more), stack=stack)
    if d is None:
        return 1
    usd, said = d.get("total_cost_usd", 0), "cheap run only"
    code = 1 if d.get("is_error") else 0
    if check:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        code = c.returncode
        if code and d.get("session_id"):
            again, extra = retry(c.stdout + c.stderr, d["session_id"])
            d2 = once(again, repo, model, tools, (*more, *extra), thinking_on(), stack)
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
        assert s.get("autoCompactWindow") == LONG_PROMPT or "haiku" not in c[c.index("--model") + 1], "haiku runs past 100k"
        assert set(s) <= {"permissions", "autoCompactWindow"} and set(FLOOR) <= set(s["permissions"]["deny"]), s   # rules carried, hooks not
        e = command("q", repo, tools="edit")                    # a headless edit is refused unless allowed (2026-11-27)
        assert e[e.index("--tools") + 1] == TOOLS["edit"] and "Edit" in e[e.index("--allowedTools"):]
        task, more = retry("1 failed", "sid")
        r = command(task, repo, tools="edit", more=more)
        assert r[-4:] == ["--effort", "high", "--resume", "sid"] and "1 failed" in r[2]   # last, so it wins
        os.environ["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        assert "CLAUDE_CODE_DISABLE_THINKING" not in thinking_on()                       # the retry thinks
        os.environ.pop("CLAUDE_CODE_DISABLE_THINKING")
        assert base_env()["CLAUDE_CODE_PROMPT_CACHE_TTL"] == (os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m")   # ticket 25
        for name, st in STACKS.items():                          # every named stack builds; e is the default
            c = command("q", repo, stack=name)
            assert ("--system-prompt" in c) == (st.get("system", SYSTEM) is not None) and c[c.index("--setting-sources") + 1] == st.get("sources", "")
            assert c[c.index("--tools") + 1] == TOOLS[st.get("tools", "bash")]
        assert command("q", repo) == command("q", repo, stack="e")
        p4 = command("q", repo, stack="p4", more=("--model", "sonnet"))
        assert p4[p4.index("--system-prompt") + 1] == P4_SYSTEM and LEAN in p4 and p4[-2:] == ["--model", "sonnet"]
        assert command("q", repo, tools="edit", stack="f")[command("q", repo, tools="edit", stack="f").index("--tools") + 1] == TOOLS["edit"]
        assert split_job("a\n---\n\n---\nb\nc\n") == ["a", "b\nc"]
        sc = stream_command(repo, "haiku", "edit", "e")
        assert sc[:5] == ["claude", "-p", "--input-format", "stream-json", "--verbose"] and "q" not in sc
        assert sc[sc.index("--output-format") + 1] == "stream-json" and "--setting-sources" in sc
        assert burst_head("plain\nmsg") == ({}, "plain\nmsg")
        k, t = burst_head("@ effort=low think=off tools=read cap=300\nDo it.\nNow.")
        assert k == {"effort": "low", "think": "off", "tools": "read", "cap": "300"} and t == "Do it.\nNow."
        for bad in ("@ speed=9\nx", "@ tools=web\nx", "@ effort\nx"):
            try:
                burst_head(bad)
                raise AssertionError(bad)
            except ValueError:
                pass
        os.environ["MAX_THINKING_TOKENS"] = "99"
        assert burst_env({"think": "off"})["CLAUDE_CODE_DISABLE_THINKING"] == "1" and "MAX_THINKING_TOKENS" not in burst_env({"think": "off"})
        assert burst_env({"think": "8000"})["MAX_THINKING_TOKENS"] == "8000"
        assert "CLAUDE_CODE_DISABLE_THINKING" not in burst_env({"think": "on"}, "p4")       # the burst beats the stack
        assert burst_env({})["MAX_THINKING_TOKENS"] == "99" and burst_env({"cap": "300"})["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "300"
        os.environ.pop("MAX_THINKING_TOKENS")
        assert burst_head("@ fresh=yes\nx")[0] == {"fresh": "yes"}
        assert burst_more({"effort": "low"}, "sid") == ("--effort", "low", "--resume", "sid") and burst_more({}, None) == ()
        line = usage_line(2, {"effort": "low"}, {"total_cost_usd": 0.001, "num_turns": 1,
                                                 "usage": {"cache_read_input_tokens": 8100, "output_tokens": 120}})
        assert "burst 2 effort=low" in line and "cache-read 8.1k" in line and "out 0.1k" in line, line
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if a == ["--stacks"]:
        sys.exit(print("\n".join(f"{k:9} {v['why']}" for k, v in STACKS.items())))
    model, tools, cost, check, stack, mode, path = "haiku", "bash", False, None, "e", "one", None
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
        elif flag == "--job" and a:
            mode, path = "job", a.pop(0)
        elif flag == "--chat":
            mode = "chat"
        elif flag == "--more":
            mode = "more"
        else:
            sys.exit(__doc__)
    if mode == "job":
        msgs = split_job(Path(path).read_text(encoding="utf-8"))
        runner = bursts if any(m.startswith("@ ") for m in msgs) else job
        sys.exit(runner(msgs, Path.cwd(), model, tools, cost, check, stack))
    if mode == "chat":
        sys.exit(job([], Path.cwd(), model, tools, cost, check, stack, ask=typed))
    if len(a) != 1:
        sys.exit(__doc__)
    if mode == "more":
        sid = last_file(Path.cwd()).read_text(encoding="utf-8").strip() if last_file(Path.cwd()).is_file() else ""
        if not sid:
            sys.exit("leanp: no earlier leanp session in this repo")
        d = once(a[0], Path.cwd(), model, tools, ("--resume", sid), stack=stack)
        sys.exit(0 if d and not d.get("is_error") else 1)
    sys.exit(run(a[0], Path.cwd(), model, tools, cost, check, stack))
