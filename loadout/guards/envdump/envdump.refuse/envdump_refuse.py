"""Refuses shell commands that print secrets into the transcript: the whole environment, a .env file, a secret variable.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/envdump_refuse.py
    python envdump_refuse.py --selftest

Refused: bare `env`, `printenv` with no name or a secret-looking one, `set` alone, `export -p`, cat/less/more/head/tail
of `.env` or `.env.*` (not .env.example, .env.sample, .env.template), echo/printf of a variable whose name holds
TOKEN, KEY, SECRET, PASSWORD or PASS. Also seen: `/usr/bin/env`, `command env`, sed/awk/grep and the like on a .env
file, python, node, ruby, perl or php code that prints the whole environment (os.environ, .items(), process.env, ENV, %ENV,
getenv()) inside an output call (print, log, puts, dump...) but
not one named variable or the environment merely used (dict(os.environ, A=1)); a heredoc written to a file is data,
one fed to an interpreter (after sudo, env or VAR=x too, or piped into it) is read, any /proc/<pid>/environ, and `declare -x`/`-p` or `typeset -x` with no name. Allowed: `env FOO=1 cmd` (env runs a program), `printenv PATH`.
Commands are split on ; && || | and newlines. Not seen: a secret printed by a script file.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SECRET = re.compile(r"TOKEN|KEY|SECRET|PASS", re.I)          # PASSWORD holds PASS
DOTENV = re.compile(r"(^|/)\.env(\.(?!example$|sample$|template$)[\w.-]+)?$")
READERS = ("cat", "less", "more", "head", "tail", "bat", "sed", "awk", "grep", "xxd", "od", "strings", "nl", "tac", "sort", "cut")
ALL_ENV = (r"(?:os\.environ(?!\s*\[|\.get\b|\.setdefault\b|\.pop\b)"                 # python: the dict, .items(), .copy()
           r"|process\.env(?!\s*[.\[])"                                                   # node
           r"|(?<=[\s(])ENV(?:\.(?:to_h|to_a|to_s|inspect))?\s*\)?\s*(?=['\";]|$)"              # ruby: ENV alone, printed whole
           r"|%ENV\b|getenv\(\s*\)|\$_ENV\b(?!\s*\[))")                                   # perl, php
WHOLE = re.compile(r"\b(?:print|pprint|pp|p|puts|say|echo|print_r|var_dump|dump|dumps|log|info|debug|write|"
                   r"to_json|stringify|inspect)\b[^\n;]{0,60}?" + ALL_ENV                     # printed, not just used
                   + r"|/proc/(?:self|\d+|\$\$|\$\w+|\*)/environ")                             # any process's environment
VARIABLE = re.compile(r"\$\{?(\w+)")


def leak(part: str) -> str:
    """What the command would print, or "" when it is harmless."""
    try:
        words = shlex.split(part)
    except ValueError:
        return ""
    if not words:
        return ""
    while words[0] in ("command", "builtin", "exec") and len(words) > 1:
        words = words[1:]                  # `command env` is `env`
    head, rest = words[0].rsplit("/", 1)[-1], words[1:]   # /usr/bin/env is `env`
    flags = [w for w in rest if w.startswith("-")]
    names = [w for w in rest if not w.startswith("-")]
    if head == "env" and not names:
        return "the whole environment"
    if head == "printenv" and (not names or any(SECRET.search(n) for n in names)):
        return "the environment"
    if head == "set" and not rest or head == "export" and "-p" in flags \
            or head in ("declare", "typeset") and not names and any(set(f[1:]) & {"x", "p"} for f in flags):
        return "the shell's variables"
    if head in READERS and any(DOTENV.search(n) for n in names):
        return "a .env file"
    if head in ("echo", "printf") and any(SECRET.search(v) for v in VARIABLE.findall(part)):
        return "a secret variable"
    return ""


def reply(ev: dict) -> dict | None:
    text = kit.code_of(kit.command(ev))            # a heredoc written to a file is data; one fed to python runs
    parts = [shlex.join(argv) for argv in kit.commands(kit.command(ev))]   # through ( ), eval, bash -c, | bash...
    for part in [None] + parts:                     # None: the whole text, as python code holds ;
        found = "the whole environment" if part is None and WHOLE.search(text) else leak(part or "")
        if found:
            return kit.deny(f"[envdump.refuse] That would print {found} into the transcript. Test whether a variable "
                            "is set without showing it (`[ -n \"$NAME\" ] && echo set`), or name one harmless variable.")
    return None


def selftest() -> int:
    bad = []
    for cmd in ("env", "env | sort", "printenv", "printenv GITHUB_TOKEN", "set", "export -p", "cat .env", "tail -n 5 app/.env.local",
                "echo $API_KEY", 'printf "%s" "${DB_PASSWORD}"', "ls && env", "echo $MY_PASS",
                "python -c 'import os;print(os.environ)'", "node -e 'console.log(process.env)'",
                "python3 - <<'E'\nimport os\nprint(os.environ)\nE", "FOO=1 python3 - <<'E'\nprint(os.environ)\nE",
                "cat <<'E' | python3\nimport os; print(os.environ)\nE", "ruby -e 'pp ENV.to_h'", "node -e 'console.log(JSON.stringify(process.env))'", "/usr/bin/env", "command env",
                "sed -n p .env", "cat /proc/self/environ", "tr '\\0' '\\n' < /proc/1/environ", "declare -x", "declare -p",
                "typeset -x", "declare -px", "ruby -e 'p ENV'", "ruby -e 'puts ENV.to_h'",
                "perl -e 'print \"$_\\n\" for keys %ENV'", "php -r 'print_r(getenv());'",
                "python -c 'import os;print(os.environ.items())'", "python -c 'import os;print(dict(os.environ))'"):
        bad += [f"passed: {cmd}"] * (reply({"tool_input": {"command": cmd}}) is None)
    for cmd in ("env FOO=1 python x.py", "printenv PATH", "set -e", "cat .env.example", "cat environment.md", "echo $HOME",
                "echo hello", "python -c 'import os;print(os.environ[\"HOME\"])'", "tail -n 5 logs/app.env.log", "export FOO=1", "head README.md", "ls -la",
                "declare -x FOO=1", "declare -a arr", "ruby -e 'p ENV[\"HOME\"]'", "ls /proc/self",
                "python -c 'import os;print(os.environ.get(\"HOME\"))'", "php -r 'echo getenv(\"HOME\");'",
                "cat > x.py <<'E'\nprint(os.environ)\nE", "python -c 'import os; env = dict(os.environ, A=1)'",
                "python3 - <<'E'\ns = s.replace('os.environ', 'ENV')\nE", "ruby -e 'x = ENV[\"A\"]'",
                'echo "ENV is prod"', 'echo "deploy to ENV now"', "printf 'set ENV first'"):
        bad += [f"refused: {cmd}"] * (reply({"tool_input": {"command": cmd}}) is not None)
    bad += ["spoke on no input"] * (reply({}) is not None)
    return kit.report("ENVDUMP.REFUSE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
