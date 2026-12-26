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
    python .claude/bin/leanp.py --oneshot --check "python test_x.py" "task" spec.md x.py
                                                        one call, no tools: the named files are packed into the
                                                        prompt, Claude answers with whole files, leanp writes them
                                                        and runs the check; on a failure at most two repair calls
    python .claude/bin/leanp.py --oneshot --check "python -m pytest -q" "task"
                                                        no file named: the repo's tracked text files are packed (to
                                                        60 KB, shallowest first); a check that already fails is shown
    python .claude/bin/leanp.py --edit --check "python -m pytest -q" "task"
                                                        a check that fails now, in a repo under 60 KB: that one call
                                                        is tried first, the tool session only if the check stays red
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
import re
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
# Thinking: a stack that sets CLAUDE_CODE_DISABLE_THINKING (lowthink, p4) keeps its measured saving, but the saving
# is not from thinking: on haiku no setting stops it (probe 2026-12-18, 3 v 3, memory/facts): read it as effort and size.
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


def resumed_total(before: float, d: dict | None) -> float:
    """The session's cost after a --resume call: that call's total_cost_usd already holds what came before it, so the
    two are never added (Claude Code 2.1.358 against a local stand-in API, 2026-12-26: three equal calls reported
    $0.0105, $0.0210, $0.0315). The larger one, so a call that died or reported nothing keeps the earlier figure."""
    return max(before, (d or {}).get("total_cost_usd") or 0)


def once(task: str, repo: Path, model: str, tools: str, more: tuple = (), env: dict | None = None,
         stack: str = "e", before: float = 0.0) -> dict | None:
    """env None = this process's environment plus the stack's; the retry passes thinking_on() (it thinks).
    before: what a resumed session had cost, already in the ledger; this call's row holds only what it added."""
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
            f.write(json.dumps({"usd": resumed_total(before, d) - before, "turns": d.get("num_turns"), "task": task[:80]}) + "\n")
    return d


ONESHOT = ("You write code with no tools. Reply ONLY with whole files, each as a fenced block whose opening line is "
           "```<language> <path relative to the repo>. No prose. No comments, no docstrings, no prints. Tests: plain "
           "asserts, one line per rule, under 25 lines, runnable with python. Every file as short as the task allows.")
FENCE = re.compile(r"```[\w+.-]*[ \t]+([^\s`]+)[ \t]*\n(.*?)```", re.S)


def oneshot_command(prompt: str, model: str = "haiku") -> tuple:
    """One call with no tools and no prompt cache (a call nobody resumes never reads it back; the default 1-hour
    write bills input 2x). Bench 2026-12-18, workshop/research/2026-12-18_burst-control: a dur.py parser from a
    spec, haiku, 17 hidden checks: one live --job session $0.0029 (6 runs), --oneshot $0.0022 (-24%, 6 runs), 17/17
    every run. For a task whose inputs can be named; a task that must search the repo first is a --job.
    Thinking is most of the output and no setting turns it off on haiku (memory/facts, 2026-12-18)."""
    c = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--setting-sources", "",
         "--strict-mcp-config", "--disable-slash-commands", "--system-prompt", ONESHOT, "--tools", "", "--max-turns", "1"]
    return c, {**os.environ, "DISABLE_PROMPT_CACHING": "1"}


def fenced_files(text: str, repo: Path) -> list:
    """(path, body) of each fenced block headed by a path inside repo; a path that leaves it is dropped."""
    top = repo.resolve()
    return [(p, b) for p, b in FENCE.findall(text) if top in (top / p).resolve().parents]


def packed(repo: Path, files) -> str:
    return "\n\n".join(f"=== {f} ===\n{(repo / f).read_text(encoding='utf-8')}" for f in files if (repo / f).is_file())


WIDE = 60000        # --oneshot with no file named sends the repo's tracked text files, up to this many bytes


def tracked(repo: Path, cap: int = WIDE) -> list:
    """The repo's tracked text files, shallowest first, that fit in cap bytes together: a small project whole.
    Bench 2026-12-04 (workshop/research/2026-12-04_lace-4-driver-limits): a one-call fix that is sent only the
    files the tests import was right 1 of 12; sent everything, 11 of 12. This form on those 4 bug-fix fixtures
    (2026-12-18, haiku, 3 runs each, bench/rows-oneshot-wide.jsonl in 2026-12-18_burst-control): 12 of 12 right, each
    fix in the reference's files, mean $0.0012 and 6 s against `--edit --check` at $0.0018 and 10 s (-31%); dearer
    only where a repair call was needed (two bugs, one hidden behind the other: $0.0021 v $0.0018)."""
    done = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out, size = [], 0
    for f in sorted(filter(None, done.stdout.split("\0")), key=lambda f: (f.count("/"), f)):
        try:
            n = len((repo / f).read_text(encoding="utf-8").encode("utf-8"))
        except (UnicodeDecodeError, OSError):
            continue
        if size + n <= cap:
            out, size = out + [f], size + n
    return out


# After a failing check's output. `pytest -x` (and any check that stops early) shows one failure of several: without
# this line the two-bug fixture took a repair call 6 runs of 6 ($0.0024); with it, 1 run of 6 ($0.0018), 2026-12-18.
# On the other three fixtures it costs about $0.0001 a run (bench/rows-auto-final.jsonl in 2026-12-18_burst-control).
HINT = "That output may stop at the first failure: fix every cause you can find in the files, not only that one."


def small(repo: Path, cap: int = WIDE) -> bool:
    """A git repo the one call is shown whole: every tracked file is text and all fit in cap bytes together. One
    file it cannot read (a .gz, an image, a database) and the cause may be in there: bench/missfix.py, 2026-12-18,
    a rate inside fees.json.gz: the blind try cost $0.0049 against the session's $0.0021 and twice 'passed' by
    writing the schedule into the code."""
    if not repo.is_dir():
        return False
    done = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    names = [f for f in done.stdout.split("\0") if f and (repo / f).is_file()]
    return done.returncode == 0 and bool(names) and tracked(repo, cap) == sorted(names, key=lambda f: (f.count("/"), f))


def oneshot(task: str, repo: Path, files: list, model: str = "haiku", check: str | None = None, tries: int = 3) -> int:
    usd, wrote, calls = 0.0, [], 0
    if not files:
        files, task = tracked(repo), task + " Reply with only the files you change, each whole and otherwise as it is."
    prompt = f"{task}\n\n{packed(repo, files)}"
    if check:                                  # a check that fails before the first call is what the task is about
        r = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            prompt = f"{task}\n\nNow `{check}` fails:\n{(r.stdout + r.stderr)[-2000:]}\n{HINT}\n{packed(repo, files)}"
    for attempt in range(tries):
        c, env = oneshot_command(prompt, model)
        p = subprocess.run(c, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, env=env)
        try:
            d = json.loads(p.stdout)
        except ValueError:
            sys.stderr.write((p.stdout + p.stderr)[-2000:])
            return 1
        calls, usd = calls + 1, usd + (d.get("total_cost_usd") or 0)
        for path, body in fenced_files(d.get("result", ""), repo):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(body, encoding="utf-8")
            wrote = sorted(set(wrote) | {path})
        if not check:
            break
        r = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 or attempt == tries - 1:
            break
        prompt = (f"The check `{check}` failed:\n{(r.stdout + r.stderr)[-2000:]}\n\nFix it. The task was: {task}\n\n"
                  f"{packed(repo, sorted(set(files) | set(wrote)))}")
    code = subprocess.run(check, shell=True, cwd=repo).returncode if check else (0 if wrote else 1)
    log = os.environ.get("LEANP_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"usd": usd, "calls": calls, "task": "oneshot " + task[:70]}) + "\n")
    sys.stderr.write(f"[leanp oneshot ${usd:.4f}, {calls} calls, wrote {', '.join(wrote) or 'nothing'}"
                     f"{'' if not check else '; check passes' if code == 0 else '; check fails'}]\n")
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
            d2 = once(again, repo, model, tools, more, thinking_on(), stack, usd)
            usd = resumed_total(usd, d2)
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
    """more: the caller's own claude flags, last (lean_p.py passes them through).
    FIRST: an --edit task whose check fails now, in a repo small enough to send whole, is tried as one tool-less
    call first (oneshot); the session below starts only if the check still fails, and finds that try's files.
    LEANP_ONESHOT=0 switches it off. Measured 2026-12-18 on the 4 lace-4 fixtures (haiku, 3 runs each, arm `auto`
    of drive.py): 12 of 12 right, $0.0013 and 6.3 s against $0.0018 and 9.9 s with it off (-28%); the session was
    never needed there; with HINT and small()'s seen-whole rule, $0.0012 (rows-auto-final.jsonl). A try that
    misses is dear: see small()."""
    if tools == "edit" and check and not more and os.environ.get("LEANP_ONESHOT") != "0" and small(repo):
        if subprocess.run(check, shell=True, cwd=repo, capture_output=True).returncode and oneshot(task, repo, [], model, check) == 0:
            return 0
    d = once(task, repo, model, tools, tuple(more), stack=stack)
    if d is None:
        return 1
    usd, said = resumed_total(0, d), "cheap run only"
    code = 1 if d.get("is_error") else 0
    if check:
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        code = c.returncode
        if code and d.get("session_id"):
            again, extra = retry(c.stdout + c.stderr, d["session_id"])
            d2 = once(again, repo, model, tools, (*more, *extra), thinking_on(), stack, usd)
            usd = resumed_total(usd, d2)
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
        text = "x\n```python dur.py\nA = 1\n```\n```python ../out.py\nB\n```\n```python sub/t.py\nC\n```"
        assert fenced_files(text, repo) == [("dur.py", "A = 1\n"), ("sub/t.py", "C\n")]     # ../ is dropped
        oc, env = oneshot_command("q")
        assert oc[oc.index("--tools") + 1] == "" and env["DISABLE_PROMPT_CACHING"] == "1" and "--max-turns" in oc
        (repo / "s.md").write_text("spec")
        assert packed(repo, ["s.md", "none.md"]) == "=== s.md ===\nspec"
        (repo / "sub").mkdir()
        (repo / "sub" / "big.txt").write_text("x" * 50)
        (repo / "bin.dat").write_bytes(b"\xff\xfe\x00")
        (repo / "loose.md").write_text("untracked")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "add", "s.md", "sub", "bin.dat"], cwd=repo, check=True)
        assert tracked(repo) == ["s.md", "sub/big.txt"] and tracked(repo, 10) == ["s.md"]   # text, tracked, inside the cap
        assert not small(repo)                     # bin.dat is tracked and the call cannot be shown it
        subprocess.run(["git", "rm", "-q", "--cached", "bin.dat"], cwd=repo, check=True)
        assert small(repo) and not small(repo, 20) and not small(repo / "sub" / "none")
        seen, real = [], (globals()["oneshot"], globals()["once"])
        try:                                       # FIRST: oneshot before a session, and only when the check fails now
            globals()["once"] = lambda *a, **k: seen.append("session") or {"total_cost_usd": 0}
            for fixed, flag, want in ((0, None, ["oneshot"]), (1, None, ["oneshot", "session"]), (0, "0", ["session"])):
                globals()["oneshot"] = lambda *a, fixed=fixed: seen.append("oneshot") or fixed
                os.environ.pop("LEANP_ONESHOT", None) if flag is None else os.environ.update(LEANP_ONESHOT=flag)
                seen.clear()
                run("t", repo, tools="edit", check=f'"{sys.executable}" -c "raise SystemExit(1)"')
                assert seen == want, (seen, want)
            os.environ.pop("LEANP_ONESHOT", None)
            seen.clear()
            run("t", repo, tools="edit", check=f'"{sys.executable}" -c "pass"')
            assert seen == ["session"]             # a check that passes now is not a fix: the session does the task
        finally:
            globals()["oneshot"], globals()["once"] = real
        from contextlib import redirect_stderr, redirect_stdout          # a resumed call's cost is counted once
        from io import StringIO
        from types import SimpleNamespace
        bills, log, real_sub, real_chat = [], repo / "ledger.jsonl", subprocess.run, globals()["Chat"]

        def fake(args, **k):                       # `claude` answers from bills; a check always fails
            if args[0] != "claude":
                return SimpleNamespace(returncode=1, stdout="1 failed", stderr="")
            return SimpleNamespace(stdout=json.dumps({"session_id": "sid", "total_cost_usd": bills.pop(0)}), stderr="")

        class Talk:                                # a session of one message that cost $0.01
            def __init__(self, *a):
                self.usd, self.session = 0.01, "sid"

            def say(self, text):
                return {}

            def close(self):
                pass

        old_log = os.environ.get("LEANP_LOG")
        os.environ["LEANP_LOG"] = str(log)
        subprocess.run, globals()["Chat"], globals()["last_file"], real_last = fake, Talk, lambda r: repo / "last", last_file
        try:
            for go, costs in ((lambda: run("t", repo, check="x"), [0.01, 0.03]), (lambda: job(["t"], repo, check="x"), [0.03])):
                bills[:], err = costs, StringIO()
                log.unlink(missing_ok=True)
                with redirect_stderr(err), redirect_stdout(StringIO()):
                    go()
                assert "[leanp $0.0300," in err.getvalue(), err.getvalue()       # the session's $0.03, not 0.01 + 0.03
                rows = [json.loads(line)["usd"] for line in log.read_text(encoding="utf-8").splitlines()]
                assert round(sum(rows), 6) == 0.03, rows                         # a bench adds the ledger's rows up
        finally:
            subprocess.run, globals()["Chat"], globals()["last_file"] = real_sub, real_chat, real_last
            os.environ.pop("LEANP_LOG") if old_log is None else os.environ.update(LEANP_LOG=old_log)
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
        elif flag == "--oneshot":
            mode = "oneshot"
        else:
            sys.exit(__doc__)
    if mode == "job":
        sys.exit(job(split_job(Path(path).read_text(encoding="utf-8")), Path.cwd(), model, tools, cost, check, stack))
    if mode == "oneshot" and a:
        sys.exit(oneshot(a[0], Path.cwd(), a[1:], model, check))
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
