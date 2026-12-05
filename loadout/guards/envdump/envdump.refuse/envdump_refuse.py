"""Refuses shell commands that print secrets into the transcript: the whole environment, a .env file, a secret variable.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/envdump_refuse.py
    python envdump_refuse.py --selftest

Refused: bare `env`, `printenv` with no name or a secret-looking one, `set` alone, `export -p`, cat/less/more/head/tail
of `.env` or `.env.*` (not .env.example, .env.sample, .env.template), echo/printf of a variable whose name holds
TOKEN, KEY, SECRET, PASSWORD or PASS. Allowed: `env FOO=1 cmd` (env runs a program), `printenv PATH`.
Commands are split on ; && || | and newlines. Not seen: a secret printed by a script or by python -c.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SECRET = re.compile(r"TOKEN|KEY|SECRET|PASS", re.I)          # PASSWORD holds PASS
DOTENV = re.compile(r"(^|/)\.env(\.(?!example$|sample$|template$)[\w.-]+)?$")
VARIABLE = re.compile(r"\$\{?(\w+)")


def leak(part: str) -> str:
    """What the command would print, or "" when it is harmless."""
    try:
        words = shlex.split(part)
    except ValueError:
        return ""
    if not words:
        return ""
    head, rest = words[0], words[1:]
    flags = [w for w in rest if w.startswith("-")]
    names = [w for w in rest if not w.startswith("-")]
    if head == "env" and not names:
        return "the whole environment"
    if head == "printenv" and (not names or any(SECRET.search(n) for n in names)):
        return "the environment"
    if head == "set" and not rest or head == "export" and "-p" in flags:
        return "the shell's variables"
    if head in ("cat", "less", "more", "head", "tail") and any(DOTENV.search(n) for n in names):
        return "a .env file"
    if head in ("echo", "printf") and any(SECRET.search(v) for v in VARIABLE.findall(part)):
        return "a secret variable"
    return ""


def reply(ev: dict) -> dict | None:
    for part in re.split(r"&&|\|\||[;|\n]", kit.command(ev)):
        found = leak(part.strip())
        if found:
            return kit.deny(f"[envdump.refuse] That would print {found} into the transcript. Test whether a variable "
                            "is set without showing it (`[ -n \"$NAME\" ] && echo set`), or name one harmless variable.")
    return None


def selftest() -> int:
    bad = []
    for cmd in ("env", "env | sort", "printenv", "printenv GITHUB_TOKEN", "set", "export -p", "cat .env", "tail -n 5 app/.env.local",
                "echo $API_KEY", 'printf "%s" "${DB_PASSWORD}"', "ls && env", "echo $MY_PASS"):
        bad += [f"passed: {cmd}"] * (reply({"tool_input": {"command": cmd}}) is None)
    for cmd in ("env FOO=1 python x.py", "printenv PATH", "set -e", "cat .env.example", "cat environment.md", "echo $HOME",
                "echo hello", "export FOO=1", "head README.md", "ls -la"):
        bad += [f"refused: {cmd}"] * (reply({"tool_input": {"command": cmd}}) is not None)
    bad += ["spoke on no input"] * (reply({}) is not None)
    return kit.report("ENVDUMP.REFUSE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
