"""paidfuse.fuse: a shell command that starts a paid Claude call is refused in a loop, and past a fuse count if you set one.

    PreToolUse (Bash and PowerShell) hook:  python -S -B .claude/hooks/paidfuse_fuse.py
    python paidfuse_fuse.py --selftest

A paid call is `claude -p` / `claude --print` (any flags between, through npx and the like, or started from python or
node code), or a fetch of api.anthropic.com (curl, wget, ssh and the like, or python or node code that calls it; the
address in gh, grep, mkdir or a string a script writes is text),
read through subshells, wrappers and bash -c by kit.commands. A runaway loop
once made 14 of them before anyone saw it. Two refusals:

    in a loop       the command also has a loop: for/while/until/select ... do, a PowerShell loop, a function that calls
                    itself, or a tool that starts its command again and again (xargs, parallel, watch, entr, find -exec);
                    in brackets, in $( ), inside bash -c too. Nobody can see how many calls it makes, so it is refused on sight
    past the fuse   only when GHM_PAIDFUSE_LIMIT is set in the environment (no count by default): this would be that paid call since the
                    person last spoke, counted from the transcript, each call in one line counted. The person's next message resets the count

Not paid, let through: a loop with no claude call, `claude mcp list` and other non -p commands, a word that only
contains claude (`grep -r 'claude-p' .`). Not seen: a paid call made from a script file, a loop inside python or node
code (its calls count as one), a tool other than Bash and PowerShell, or a transcript the hook cannot read (then only the loop rule holds). Cost: no model, no network, no state.
A malformed event leaves the guard silent, never the session stuck.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SHELLS = ("Bash", "PowerShell")
TEXT_TOOLS = {"echo", "printf", "grep", "rg", "ag", "cat", "less", "more", "head", "tail", "sed", "awk", "git", "find", "ls",
              "wc", "diff", "jq", "tee"}            # they show or search the address; they do not call it
RUNNERS = {"npx", "bunx", "pnpx"}                     # npx claude -p: the runner starts claude
RUN2 = {("pnpm", "dlx"), ("pnpm", "exec"), ("yarn", "dlx"), ("yarn", "exec"), ("npm", "exec"), ("npm", "x"), ("bun", "x")}
CODE_PKG = re.compile(r"@anthropic-ai/claude-code(?:@[\w.\-]+)?")
SCRIPTS = {"node", "deno", "bun", "ruby", "perl", "php"}   # their code is read as text; python's with ast
SPAWN = re.compile(r"""\b(?:system|popen|run|call|check_call|check_output|Popen|spawn\w*|exec\w*)\s*\(\s*(?:"""
                   r"""['"`]claude(?:\.exe|\.cmd)?\s[^'"`]*?(?:-p|--print)\b"""                 # execSync('claude -p x')
                   r"""|\[\s*['"`]claude(?:\.exe|\.cmd)?['"`](?:\s*,\s*['"`][^'"`]*['"`])*?\s*,\s*['"`](?:-p|--print)\b"""
                   r"""|['"`]claude(?:\.exe|\.cmd)?['"`]\s*,\s*\[[^\]]*?['"`](?:-p|--print)['"`])""")  # spawn('claude', ['-p'])
PY_SPAWNERS = {"system", "popen", "run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput",
               "create_subprocess_exec", "create_subprocess_shell", "spawnl", "spawnlp", "spawnv", "spawnvp", "execl",
               "execlp", "execv", "execvp"}
NET = {"urllib", "http", "requests", "httpx", "aiohttp", "urllib3", "socket", "anthropic"}
NET_TOOLS = {"curl", "wget", "http", "https", "xh", "httpie", "aria2c", "nc", "ncat", "socat", "ssh", "invoke-webrequest",
             "iwr", "invoke-restmethod", "irm"}      # a URL in their arguments is fetched; in gh, pytest, mkdir it is text
NET_CALL = re.compile(r"\bfetch\s*\(|\bhttps?\.(?:request|get)\b|\baxios\b|\bgot\s*\(|Net::HTTP|\bLWP\b|HTTP::Tiny"
                      r"|\bcurl_\w+\s*\(|file_get_contents\s*\(|URI\.open|open-uri|Faraday|HTTParty|new\s+Anthropic\b")
TEXT_CALLS = {"write", "writelines", "write_text", "replace", "print", "find", "rfind", "index", "count", "startswith",
              "endswith", "split", "sub", "subn", "search", "match", "format", "join", "append", "add"}
AT = r"(?:^|[\s;&|(){}`!])"                            # where a word may start: brackets and $( count, or `(while ...` hid a loop
FIRST = (r"(?:^|[;&|(){}`!\n]|\b(?:do|then|else|sudo|nohup|time|command|env|setsid|timeout|nice|ionice|stdbuf|exec|busybox)"
         r"\s(?:[^;&|\n]*?\s)?)\s*(?:[\w./-]*/)?")      # where a command starts, behind a wrapper too
LOOP = re.compile("|".join((
    AT + r"(?:for|while|until|select)\s[\s\S]*?(?<![\w-])do(?=[\s;&|({`]|$)",      # the shells', over any number of lines
    AT + r"(?:for|foreach|while|until)\s*\(", AT + r"(?:do|foreach)\s*\{", r"\bForEach-Object\b", r"\.ForEach\s*[({]",
    r"\|\s*%\s*\{", r"\bxargs\b", FIRST + r"(?:parallel|watch|entr|repeat\s+\S+)\s", r"\s-(?:exec|ok)(?:dir)?\s[^;]*\bclaude\b")), re.I)
PIECE = re.compile(r"""\\(.)|'([^']*)'|"((?:\\.|[^"\\])*)\"""", re.S)
QUOTED = re.compile(r"""(?:\\.|'[^']*'|"(?:\\.|[^"\\])*")+""", re.S)       # one word's quoted pieces: 'a'\''b' is a'b
FUNCTION = re.compile(AT + r"(?:function\s+([\w.:-]+)\s*(?:\([^)]*\)\s*)?|([\w.:-]+)\s*\(\s*\)\s*)([{(])")


def base(name: str) -> str:
    """/usr/bin/claude, claude.exe, claude.cmd (a Windows npm shim) are all claude."""
    return re.sub(r"\.(?:exe|cmd)$", "", name.replace("\\", "/").rsplit("/", 1)[-1])


def unrun(argv: list) -> list:
    """`npx [-y] [-p PKG] claude -p x` (also bunx, pnpx, pnpm dlx/exec, yarn dlx/exec, npm exec --, bun x) is `claude -p x`."""
    if not argv:
        return argv
    if base(argv[0]) in RUNNERS:
        rest = argv[1:]
    elif (base(argv[0]), argv[1] if len(argv) > 1 else "") in RUN2:
        rest = argv[2:]
    else:
        return argv
    i = 0
    while i < len(rest) and rest[i].startswith("-"):
        if rest[i] in ("-c", "--call") and i + 1 < len(rest):
            return ["sh", "-c", rest[i + 1]]                # npx -c 'claude -p x': the string is a shell line
        i += 2 if rest[i] in ("-p", "--package") else 1
    out = rest[i:] or argv
    if CODE_PKG.fullmatch(out[0]):
        out = ["claude", *out[1:]]                       # npx @anthropic-ai/claude-code[@1.2] -p x
    return out


def claude_words(words: list) -> bool:
    return bool(words) and base(words[0]) == "claude" and any(
        w in ("-p", "--print") or w.startswith("--print=") for w in words[1:])


def python_paid(code: str) -> bool:
    """Python code that starts `claude -p` (os.system, subprocess.run, asyncio.create_subprocess_exec, as a string,
    f-string, list or arguments) or calls api.anthropic.com (the address in a string, and a network module imported).
    Read with Python's own parser, so a script that only holds the text (one editing this guard) makes no call."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")   # '\$' in a quoted line: no noise on stderr
            tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return bool(SPAWN.search(code))                  # not Python after all: read it as text

    def text(node) -> str | None:                         # a string, or an f-string with its holes as X
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else "X" for v in node.values)
        return None

    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}

    def as_text(node) -> bool:                           # 'api.anthropic.com' written, replaced or printed: text
        while node in parent:
            node = parent[node]
            if isinstance(node, ast.Call):
                f = node.func
                return (f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")) in TEXT_CALLS
        return False

    if imported & NET and any("api.anthropic.com" in (text(n) or "").lower() and not as_text(n) for n in ast.walk(tree)):
        return True
    if "anthropic" in imported and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                                       and any(isinstance(a, ast.Attribute) and a.attr in ("messages", "completions")
                                               for a in ast.walk(n.func)) for n in ast.walk(tree)):
        return True                                      # anthropic.Anthropic().messages.create / .stream / batches
    for node in ast.walk(tree):
        func = node.func if isinstance(node, ast.Call) else None
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if name not in PY_SPAWNERS:
            continue
        args = node.args or [k.value for k in node.keywords if k.arg == "args"]
        if not args:
            continue
        first = args[0]
        if isinstance(first, (ast.List, ast.Tuple)):
            words = [text(e) or "" for e in first.elts]
        elif text(first) is not None and len(args) == 1:
            words = text(first).split()
        else:
            words = [text(a) or "" for a in args]        # create_subprocess_exec('claude', '-p', q)
            if name in ("execl", "execlp", "spawnl", "spawnlp") and len(words) > 1:
                words = words[1:] if name.startswith("exec") else words[2:]
        if words and words[0] and claude_words(unrun(words)):
            return True                                  # also subprocess.run(['npx', 'claude', '-p', x])
    return False


def program_paid(argv: list, code: str) -> bool:
    name = re.sub(r"[\d.]+$", "", base(argv[0]).lower())
    if name in ("python", "py", "pypy"):
        return python_paid(code)
    return name in SCRIPTS and ("api.anthropic.com" in code.lower() and bool(NET_CALL.search(code)) or bool(SPAWN.search(code)))


def started(argv: list) -> list:
    """The command another one starts: `parallel claude -p {}`, `entr claude -p x`, zsh's `repeat 5 claude -p x`,
    PowerShell's `% { claude -p x }` and `& claude -p x`, `rtk proxy claude -p x`, and a word with its bracket still on it."""
    if argv and base(argv[0]).lower() in ("parallel", "entr", "repeat", "%", "foreach-object", "rtk", "{", "&", "."):
        return next((argv[i:] for i in range(1, len(argv)) if base(argv[i].lstrip("{")) in ("claude", *RUNNERS)), argv)
    return argv


def powershell(code: str) -> str:
    """PowerShell code with its script blocks apart, so each command in them is one to kit.commands."""
    return re.sub(r"[{}]", " ; ", code)


def paid(command: str) -> int:
    """How many paid calls the line holds, each written one counted once. The line runs `claude -p` / `claude --print` (any flags between), or fetches api.anthropic.com. Read with
    kit.commands, so a script that only holds the text "claude -p" (one editing this guard, a gh --body) makes no
    call, and `bash -c 'claude -p x'`, `(claude -p x)`, `nice claude -p x` or python's os.system('claude -p x') do."""
    count, fed = 0, kit.fed(command)      # asked first: the kit keeps its last few readings, and the calls below read more lines
    for argv in kit.commands(command):
        argv = [argv[0].lstrip("{") or argv[0], *argv[1:]] if argv else [""]
        run = unrun(started(argv))
        if run[:2] == ["sh", "-c"] and len(run) > 2:
            count += paid(run[2])
        elif base(argv[0]).lower() in ("pwsh", "powershell"):
            at = next((i for i, a in enumerate(argv) if re.fullmatch(r"-c(?:o(?:m(?:mand)?)?)?", a.lower())), 0)
            count += paid(powershell(" ".join(argv[at + 1:])))
        elif " " in argv[0] and argv[0] != command.strip():
            count += paid(argv[0])                       # watch 'claude -p x': its one word is a shell line
        else:
            count += (any(program_paid(argv, a) for a in argv[1:])       # python -c "os.system('claude -p x')"
                      or claude_words(run)               # curl, wget, ssh host curl https://api.anthropic.com
                      or base(run[0]).lower() in NET_TOOLS and any("api.anthropic.com" in a.lower() for a in run[1:]))
    return count + sum(program_paid(argv, text) for argv, text in fed)   # a program fed to python or node


def looped(command: str) -> bool:
    """A loop is written in the line, or in code the line hands on in quotes (bash -c '...', eval "...", x="$(...)").
    Quoted words that make no paid call are text: a prompt may hold `while you do it`."""
    inside = []

    def blank(found) -> str:
        code = "".join(one or single or re.sub(r'\\(["$`\\])', r"\1", double) for one, single, double in PIECE.findall(found.group()))
        if paid(code) or paid(powershell(code)):
            inside.append(code)
            return " claude "
        return code if re.fullmatch(r"[\w./-]+", code) else " _ "       # 'claude' or "x.md": the word it is

    bare = QUOTED.sub(blank, command)
    if LOOP.search(bare):
        return True
    calls, ends = {}, {"{": "}", "(": ")"}
    for found in FUNCTION.finditer(bare):                 # what each function's body names
        depth, at, opens = 1, found.end(), found.group(3)
        while depth and at < len(bare):
            depth += (bare[at] == opens) - (bare[at] == ends[opens])
            at += 1
        body = re.sub(r"\b(?:command|builtin)\s+\S+", " ", bare[found.end():at])       # command claude: the program, not this function
        calls[found.group(1) or found.group(2)] = set(re.findall(r"[\w.:-]+", body))
    for name in calls:                                    # a function that reaches itself never ends by what can be seen
        seen, todo = set(), {name}
        while todo:
            todo = {called for one in todo for called in calls.get(one, ()) if called in calls} - seen
            seen |= todo
        if name in seen:
            return True
    return any(looped(code) for code in inside)


def limit() -> float:
    """The owner's fuse; none unless set (Max, 2026-12-31)."""
    try:
        return max(1, int(os.environ["GHM_PAIDFUSE_LIMIT"]))
    except (KeyError, ValueError):
        return float("inf")


def asked(command: str) -> int:
    """The paid calls of one shell command. Script blocks are read apart only where the line names a paid program."""
    blocks = "{" in command and re.search(r"claude|anthropic", command, re.I)
    return paid(command) or (paid(powershell(command)) if blocks else 0)


def earlier(ev: dict) -> int:
    """Paid shell calls made since the person last spoke."""
    count = 0
    for row in kit.transcript(ev):
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if kit.person_row(row):
            count = 0
        body = msg.get("content")
        for part in body if isinstance(body, list) else []:
            ask = part.get("input") if isinstance(part, dict) else None
            if isinstance(ask, dict) and part.get("type") == "tool_use" and part.get("name") in SHELLS:
                count += asked(str(ask.get("command", "")))
    return count


def reply(ev: dict) -> dict | None:
    cmd = kit.code_of(kit.command(ev))          # a heredoc written to a file is data, not a call
    count = asked(kit.command(ev)) if ev.get("tool_name") in SHELLS else 0
    if not count:
        return None
    if looped(cmd):
        return kit.deny("This command starts paid Claude calls inside a loop, so nobody can see how many it will make. "
                        "Run one call, check its answer, then ask the person before a batch.")
    nth, fuse = earlier(ev) + count, limit()
    if nth >= fuse:
        return kit.deny(f"This would be paid Claude call number {nth} since the person last spoke (fuse at {fuse}). "
                        "Stop and tell them what the calls are for; their next message resets it.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    use = lambda i, cmd: {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": i, "name": "Bash", "input": {"command": cmd}}]}}
    say = lambda text: {"type": "user", "message": {"content": text}}
    two = [say("summarize these"), use("1", 'claude -p "sum a.md"'), use("2", "ls"),
           use("3", 'claude --model haiku -p "sum b.md"')]

    def ask(cmd, rows=(), fuse=None):
        ev = {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Bash", "tool_input": {"command": cmd}}
        if rows:
            (top / "t.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            ev["transcript_path"] = str(top / "t.jsonl")
        os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
        if fuse:
            os.environ["GHM_PAIDFUSE_LIMIT"] = str(fuse)
        got = reply(ev)
        os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
        return got

    bad = []
    bad += ["a call refused by count with no fuse set"] * (ask('claude -p "sum c.md"', two) is not None)
    got = ask('claude -p "sum c.md"', two, 3)
    bad += ["third call at fuse 3 let through"] * (got is None)
    bad += ["the count is not said"] * ("number 3" not in str(got))
    bad += ["a loop of paid calls let through"] * (ask('for f in *.md; do claude -p "sum $f"; done') is None)
    bad += ["xargs of paid calls let through"] * (ask("ls *.md | xargs -I{} claude -p 'sum {}'") is None)
    bad += ["a loop shape of paid calls let through"] * any(ask(c) is None for c in (
        "for f in *.md\ndo claude -p x; done", "for ((i=0;i<9;i++)); do claude -p x; done"))
    # shapes of a loop: each is a call that starts itself again and again (2026-12-24)
    loops = ["while true; do claude -p hi; done", "until false; do claude -p hi & done", "while :\ndate\ndo claude -p hi; done",
             "for((;;)) { claude -p hi; }", "f() { claude -p hi; f; }; f", "function f { claude -p hi; f; }; f", "f(){ claude -p hi; g; }; g(){ f; }; f",
             "f() { claude -p x; }; while true; do f; done", "yes | xargs -n1 claude -p", "xargs -P4 -I{} claude -p {} < list.txt",
             "seq 9 | parallel claude -p {}", "parallel claude -p ::: a b", "watch -n1 claude -p hi", "watch 'claude -p hi'",
             "timeout 60 watch claude -p x", "ls | entr claude -p x", "repeat 5 claude -p hi", "coproc while true; do claude -p x; done",
             "find . -name '*.md' -exec claude -p {} \\;", "find . -exec sh -c 'claude -p {}' \\;"]
    power = ["while ($true) { claude -p hi }", "1..5 | % { claude -p hi }", "1..5 | ForEach-Object { claude -p hi }",
             "foreach ($f in 1..3) { claude -p hi }", "do { claude -p hi } while ($true)", "for ($i=0; $i -lt 9; $i++) { claude -p hi }",
             "(1..9).ForEach({ claude -p hi })", "function f { claude -p hi; f }; f", "While($true){claude -p hi}"]
    loops += [f"pwsh -Command '{line}'" for line in power] + [f"powershell.exe -NoProfile -c '{line}'" for line in power]
    quote = lambda line: line.replace("'", "'\\''")
    around = ("{}", "({})", "( {} )", "{{ {}; }}", "x=$({})", 'x="$({})"', "echo $({}) | cat", "sleep 1 & {}", "({}) &", "nohup bash -c '{q}' &",
              "bash -c '{q}'", "sh -c '({q})'", "eval '{q}'", "bash -c \"bash -c '({q})'\"", "if true; then {}; fi", "g() {{ {}; }}; g", "true && ({})")
    for line in loops:
        for shape in around:
            told = shape.format(line, q=quote(line)) if '"bash' not in shape and "\"bash" not in shape else shape.format(q=line) if "'" not in line and '"' not in line and "$" not in line else line
            bad += [f"a loop of paid calls let through: {told}"] * ("inside a loop" not in str(ask(told)))
    shell = lambda line: reply({"cwd": str(top), "tool_name": "PowerShell", "tool_input": {"command": line}})
    bad += [f"a PowerShell loop of paid calls let through: {line}"[:120] for line in power if "inside a loop" not in str(shell(line))]
    bad += [f"one paid call was taken for a loop: {line}" for line in (
        'claude -p "wait while you do it"', "claude -p 'for each file (all of them) do a check'", "claude() { command claude --model haiku \"$@\"; }; claude -p x",
        "(claude -p x)", "bash -c 'claude -p \"until it is done, do it\"'", "cat notes.md | claude -p 'watch this'", "gh run watch 12 && claude -p x",
        "pwsh -Command 'claude -p hi'", "f() { claude -p x; }; f", "claude -p x < find.txt") if ask(line) is not None]
    many = lambda n: " & ".join(["claude -p x"] * n)
    bad += ["500 calls in one line passed a fuse of 500"] * (ask(many(500), fuse=500) is None or ask(many(499), fuse=500) is not None)
    bad += ["calls were counted with no fuse set"] * (ask(many(600)) is not None)
    bad += ["five calls in one line passed a fuse of 5"] * (ask(" & ".join(["claude -p x"] * 5), fuse=5) is None or ask(" & ".join(["claude -p x"] * 4), fuse=5) is not None)
    bad += [f"no paid call, refused: {line}" for line in ("watch -n1 git status", "seq 3 | parallel echo", "find . -exec grep claude {} \\;",
                                                           "pwsh -Command 'while ($true) { git status }'",
                                                           "python3 -c \"import anthropic; print(anthropic.Anthropic().models.list())\"")
            if ask(line, fuse=1) is not None]
    bad += ["a loop of paid calls with a braced variable in quoted code let through"] * (
        "inside a loop" not in str(ask("bash -c 'for f in a b; do claude --model ${M} -p x; done'")))
    bad += ["npm x or an upper-case API host let through"] * any(ask(c, two, 3) is None for c in (
        "npm x -- claude -p x", "curl -s https://API.Anthropic.com/v1/messages"))
    bad += ["api call at the fuse let through"] * (ask("curl -s https://api.anthropic.com/v1/messages -d @q.json", two, 3) is None)
    bad += ["fuse not reset when the person spoke"] * (ask('claude -p "x"', two + [say("go on")], 3) is not None)
    results = [{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "ok"}]}}]
    bad += ["a tool result reset the fuse"] * (ask('claude -p "x"', two + results, 3) is None)
    bad += ["a loop with no claude refused"] * (ask("for f in *.py; do python -m py_compile $f; done") is not None)
    bad += ["claude mcp list refused"] * (ask("claude mcp list", fuse=1) is not None)
    bad += ["a word containing claude refused"] * (ask("grep -r 'claude-p' .", fuse=1) is not None)
    bad += ["Read judged"] * (reply({"tool_name": "Read", "tool_input": {"command": "claude -p x"}}) is not None)
    bad += ["a heredoc written to a file was read as a call"] * (ask("cat > run.sh <<'E'\nclaude -p hi\nE") is not None
                                                                 and ask("cat > run.sh <<'E'\nfor f in *; do claude -p x; done\nE") is not None)
    bad += ["a heredoc fed to bash was not read"] * (ask("bash <<'E'\nfor f in *; do claude -p x; done\nE") is None)
    bad += ["a python script holding the text was read as a call"] * (
        ask("python3 - <<'E'\ns = 'for f in *; do claude -p x; done'\nprint(s)\nE", fuse=1) is not None)
    bad += ["a paid call in a subshell or wrapper let through"] * any(
        ask(c, two, 3) is None for c in ("(claude -p x)", "nice claude -p x", "bash -c 'claude -p x'"))
    bad += ["a paid call through a runner or a program let through"] * any(ask(c, two, 3) is None for c in (
        "npx @anthropic-ai/claude-code -p x", "npx -c 'claude -p x'", "python3 -c \"import os; os.system('claude -p x')\"",
        "python3 - <<'E'\nimport subprocess\nsubprocess.run(['claude', '--model', 'm', '-p', 'x'])\nE"))
    bad += ["a program holding claude -p as text refused"] * any(ask(c, fuse=1) is not None for c in (
        "python3 - <<'E'\nt = t.replace('claude -p x', 'y')\nE", "npx @anthropic-ai/claude-code mcp list",
        "python3 - <<'E'\nopen('g.py', 'w').write(\"os.system('claude -p x')\")\nE",
        "python3 - <<'E'\nt = open('g.py').read().replace('api.anthropic.com', 'h')\nE",
        "gh pr create --body 'guards subprocess.run([\"claude\", \"-p\"])'", "pytest -k api.anthropic.com",
        "mkdir -p notes/api.anthropic.com", "gh issue create --body 'calls https://api.anthropic.com/v1/messages'",
        "python3 - <<'E'\nimport requests\nopen('x.md', 'w').write('https://api.anthropic.com')\nE"))
    bad += ["an SDK or nested-runner call let through"] * any(ask(c, two, 3) is None for c in (
        "python3 -c \"import anthropic; anthropic.Anthropic().messages.stream(model='m')\"",
        "python3 -c \"import subprocess; subprocess.run(['npx', 'claude', '-p', 'x'])\"", "wget -q https://api.anthropic.com"))
    bad += ["a spawned or shimmed paid call let through"] * any(ask(c, two, 3) is None for c in (
        "node -e \"require('child_process').spawn('claude', ['-p', 'x'])\"", "pnpm exec claude -p x", "claude.cmd -p x",
        "python3 -c 'import os; q = 1; os.system(f\"claude -p {q}\")'",
        "python3 -c \"import asyncio; asyncio.create_subprocess_exec('claude', '-p', 'x')\""))
    return kit.report("paidfuse.fuse", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
