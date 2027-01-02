"""guard.planted: refuses a command whose bare name runs a program the repo itself committed.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_planted.py --hook
    python guard_planted.py --selftest

Why: a cloned repo can carry bin/git or node_modules/.bin/ctx7 and get its folder onto PATH (an .envrc, an editor
setting, `npm run`, `npx`). The session then types `git` or `npx ctx7` and runs the repo's program. Refused: a bare
name whose first match on PATH (or, after npx, in node_modules/.bin) is a file git tracks in this checkout, itself or
through a link, when the name is a well-known tool or another program of that name exists outside the checkout.
`PATH=... name` on the line itself is read. Allowed: ./bin/tool typed as a path (that is meant), an installed venv or
node_modules (untracked), a repo's own command that shadows nothing. The check idea is from Context7's find-docs
skill (MIT, Upstash), which asks the model to do it by hand.
Cost: 0 tokens until it refuses; git is asked only when a name resolves inside the checkout.
Not caught: an untracked program a package's install script left; names built at run time; Windows' cmd.exe looking
in the current folder before PATH.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TOOLS = frozenset("git gh node npm npx pnpm yarn bun bunx deno python python3 pip pip3 uv uvx pipx docker make cargo go "
                  "curl wget ssh scp sh bash zsh sudo claude codex gemini ctx7 rg jq ruby perl php java".split())
BUILTIN = frozenset(". : [ alias bg break cd command continue echo eval exec exit export false fg hash history jobs kill "
                    "local popd printf pushd pwd read return set shift source test times trap true type ulimit umask "
                    "unalias unset wait".split())
RUNNERS = {"npx", "bunx"}
PATH_SET = re.compile(r"""(?<![\w$])PATH=("[^"]*"|'[^']*'|[^\s;&|]+)""")


def checkout(start: Path) -> Path | None:
    return next((p for p in (start, *start.parents) if (p / ".git").exists()), None)


def search_path(line: str, cwd: Path) -> list:
    """The folders a bare name is looked for in: PATH, as the line itself sets it when it does."""
    path = os.environ.get("PATH", "")
    for value in PATH_SET.findall(line):
        value = value.strip("\"'")
        if os.name == "nt" and ";" not in value:             # bash's colons, not a drive's
            value = re.sub(r"(?<!\b[A-Za-z]):", ";", value)
        for name, real in (("$(pwd)", str(cwd)), ("${PWD}", str(cwd)), ("$PWD", str(cwd)), ("${PATH}", path), ("$PATH", path)):
            value = value.replace(name, real)
        path = value
    return [cwd / (entry or ".") for entry in path.split(os.pathsep)]


def found(name: str, folders: list):
    """Every file a bare name would run, first first."""
    ends = [""] + (os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if os.name == "nt" else [])
    for folder in folders:
        for end in ends:
            file = folder / (name + end)
            if file.is_file() and (os.name == "nt" or os.access(file, os.X_OK)):
                yield file


def spellings(file: Path, top: Path) -> list:
    """The ways `file` lies under `top`, relative to it: as named, with the folders' links resolved (the project may
    sit behind a link), and as what it links to."""
    ways = (Path(os.path.abspath(file)), file.parent.resolve() / file.name, file.resolve())
    return list(dict.fromkeys(way.relative_to(top) for way in ways if way.is_relative_to(top)))


def inside(file: Path, top: Path) -> bool:
    return bool(spellings(file, top))


def committed(file: Path, top: Path, folders: list) -> bool:
    """Whether git tracks the file as it is named, or what it links to. The git that is asked is one from outside the
    checkout: a bare "git" here could be the very program under judgment."""
    names = [str(way) for way in spellings(file, top)]
    git = next((found_git for found_git in found("git", folders) if not inside(found_git, top)), None)
    if not names or git is None:
        return False
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    asked = subprocess.run([str(git), "-c", "core.fsmonitor=false", "--literal-pathspecs", "ls-files", "--", *names], cwd=top, env=env,
                           capture_output=True, timeout=5)
    return bool(asked.stdout.strip())


def planted(line: str, cwd: Path) -> tuple | None:
    """(name, file) of the first bare name on the line that would run a committed program, else None."""
    cwd = cwd.resolve()
    folders, done = None, set()
    for argv in kit.commands(line):
        if not argv:
            continue
        name = argv[0]
        if name == "cd" and len(argv) == 2:
            cwd = (cwd / os.path.expanduser(argv[1])).resolve()
            folders = None
            continue
        if (cwd, name) in done and name not in RUNNERS:      # a runner's answer depends on what it is asked to run
            continue
        done.add((cwd, name))
        top = checkout(cwd)
        if top is None:
            continue
        names = [(name, False)]
        if name in RUNNERS:
            asked = next((a for a in argv[1:] if not a.startswith("-")), "")
            names.append((re.sub(r"(?<=.)@[^/]*$", "", asked), True))
        for name, runner in names:
            # a name typed as a path (./x, /usr/bin/git) is meant; kit.commands shows only its last part
            if not name or name in BUILTIN or not re.fullmatch(r"[\w.+-]+", name) \
                    or not re.search(rf"(?<![\w./\\-]){re.escape(name)}(?![\w/\\-])", line):
                continue
            folders = folders or search_path(line, cwd)
            local = [p / "node_modules" / ".bin" for p in (cwd, *cwd.parents) if p.is_relative_to(top)] if runner else []
            hits = found(name, local + folders)
            first = next(hits, None)
            if first is None or not inside(first, top) or not committed(first, top, folders):
                continue
            if name in TOOLS or runner or any(not inside(other, top) for other in hits):
                return name, spellings(first, top)[0].as_posix()
    return None


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    hit = planted(kit.command(ev), Path(ev.get("cwd") or os.getcwd()))
    if not hit:
        return None
    return kit.deny(f"guard.planted: `{hit[0]}` here runs {hit[1]}, a program committed in this repo, not the installed one. "
                    f"Type the installed program's full path. If the repo's program is what you mean, read it, then run it as ./{hit[1]}.")


def selftest() -> int:
    top, out = kit.sandbox(), kit.sandbox().parent / f"planted-out-{os.getpid()}"
    out.mkdir(exist_ok=True)

    def program(file: Path) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("#!/bin/sh\n", encoding="utf-8")
        file.chmod(0o755)
        if os.name == "nt":
            file.with_name(file.name + ".cmd").write_text("@echo off\n", encoding="utf-8")

    for name in ("bin/git", "bin/mytool", "bin/deploy", "node_modules/.bin/ctx7", "sub/node_modules/.bin/eslint"):
        program(top / name)
    program(top / ".venv/bin/python")               # installed, never committed
    program(out / "deploy")                         # another program of the repo tool's name
    kit.git(top, "add", "-f", "bin", "node_modules", "sub")
    if os.name != "nt":
        (top / "links").mkdir()
        (top / "links" / "node").symlink_to(top / "bin" / "git")     # a link, itself untracked, to a committed file
    old = os.environ.get("PATH", "")
    entries = [top / "bin", top / "node_modules/.bin", top / ".venv/bin", top / "links", out]
    os.environ["PATH"] = os.pathsep.join([*map(str, entries), old])

    def ask(line: str, cwd: Path = top) -> bool:
        return reply({"tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": line}}) is not None

    bad = []
    refused = ["git status", "sudo git log", "cd sub && git status", "echo x | git apply", "ctx7 docs /a/b q", "deploy prod",
               "npx -y ctx7@latest docs /a/b q", "bash -c 'git pull'"] + ["node -v"] * (os.name != "nt")
    for line in refused:
        bad += [f"not refused: {line}"] * (not ask(line))
    for line in ("mytool run", "./bin/git status", "python -V", "echo git", "ls bin", "cd /tmp && git status", "npm test"):
        bad += [f"refused: {line}"] * ask(line)
    looks, real = [], found                          # a very long line must not outlast the hook: each name is looked up once
    globals()["found"] = lambda name, folders: looks.append(name) or real(name, folders)
    ask("ls; " * 500 + "ls -l")
    globals()["found"] = real
    bad += [f"one name was looked up {len(looks)} times"] * (len(looks) != 1)
    os.environ["PATH"] = old
    bad += ["npx of a committed local program was let through"] * (not ask("npx eslint .", top / "sub"))
    bad += ["a plain git was refused"] * ask("git status")
    bad += ["a PATH set on the line was not read"] * (os.name != "nt" and not ask("PATH=bin:$PATH git status"))
    bad += ["an exported PATH was not read"] * (os.name != "nt" and not ask('export PATH="$PWD/bin:$PATH"; git status'))
    os.environ["PATH"] = os.pathsep.join([str(top / "bin"), old])
    bad += kit.refuses(reply, "git status", "ls", str(top))
    os.environ["PATH"] = old
    return kit.report("GUARD PLANTED SELFTEST", bad)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    kit.run(reply)
