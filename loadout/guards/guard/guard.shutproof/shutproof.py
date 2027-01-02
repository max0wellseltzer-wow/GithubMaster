"""guard.shutproof: after guard.compose shut a project, `docker compose up` is refused while a password printed in the
compose file would still be used.

    PreToolUse hook (Bash, PowerShell), on `docker compose up|run|create`
    python shutproof.py --selftest

guard.compose writes ghm-shut.yaml and ghm-shut.env; whether the app then starts shut is decided by the command. Here the
value Docker would put in is worked out for each printed default: assignments in the command line, then this process's
environment, then ghm-shut.env when the command names it. Refused: the printed value would be used (the settings file is not
named, is older than the compose file, or repeats the printed value; an address keeps the printed password). Asked once a
session: another env file could set it (.env is never opened), a value is written in the file itself, or a port is open
that the override does not cover. Silent on a project never shut (guard.compose speaks there), on any other command,
and when every default is replaced. No value is ever shown, only names.
Lines marked `# CHANGEME` count as printed defaults whatever the name: the convention of Langfuse's compose file.
Not seen: COMPOSE_FILE or COMPOSE_ENV_FILES, --project-directory, and what `env_file:` hands a container.
Reads compose files with guard.compose's own reader (guard_compose.py beside this file).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "guard_compose.py").is_file():
    sys.path += [str(HERE.parent / "guard.compose")]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p / "kits") for p in HERE.parents if (p / "kits").is_dir()][:1]
import guard_compose as gc  # noqa: E402
import hookkit as kit  # noqa: E402

TAKES = ("-f", "--file", "-p", "--project-name", "--env-file", "--profile", "--project-directory", "--ansi", "--progress", "--parallel")


def started(command: str, base: Path) -> tuple:
    """(folder, compose files named, env files named) of the first `compose up|run|create` in the line, else None."""
    for argv in kit.commands(command):
        words = [str(w) for w in argv]
        if words[:1] == ["cd"] and len(words) > 1:
            base = base / words[1]
            continue
        name = Path(words[0]).name.removesuffix(".exe") if words else ""
        if name == "docker-compose":
            at = 1
        elif name == "docker" and "compose" in words:
            at = words.index("compose") + 1
        else:
            continue
        files, envs = [], []
        while at < len(words) and words[at].startswith("-"):
            flag, eq, value = words[at].partition("=")
            if flag in TAKES and not eq:
                at += 1
                value = words[at] if at < len(words) else ""
            if flag == "--project-directory":
                return None
            if flag in ("-f", "--file"):
                files.append(value)
            elif flag == "--env-file":
                envs.append(value)
            at += 1
        if at < len(words) and words[at] in ("up", "run", "create"):
            return base, files, envs
    return None


def entries(path: Path) -> dict:
    """NAME -> value of ghm-shut.env, the one env file that is opened."""
    out = {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        name, eq, value = line.strip().partition("=")
        if eq and not name.startswith("#"):
            out[name.removeprefix("export ").strip()] = value.strip().strip("\"'")
    return out


def marked(text: str) -> list:
    """[(line, name, default, False)] of the defaults on a line that says CHANGEME, or under a comment that does."""
    out, above = [], False
    for n, line in enumerate(text.splitlines(), 1):
        comment = line.lstrip().startswith("#")
        if not comment and (above or "CHANGEME" in line):
            out += [(n, name, value, False) for name, value in gc.variables(line) if value and not value.startswith(("/", "$"))]
        above = comment and (above or "CHANGEME" in line)
    return out


def gathered(files: list) -> list:
    """[(file shown, what guard.compose reads in it, its CHANGEME defaults added)], included files too where it can."""
    if hasattr(gc, "gather"):
        parts = gc.gather(files)[0]
    else:
        texts = [(f.name, f.read_text(encoding="utf-8", errors="replace")) for f in files if f.stat().st_size <= 2_000_000]
        parts = [(name, gc.read(text) | {"text": text}) for name, text in texts]
    for _, found in parts:
        text = found.get("text", "")
        have = {name for _, name, _, _ in found["default"]}
        for item in marked(text):
            if item[1] not in have:
                have.add(item[1])
                found["default"].append(item)
    return parts


def verdict(command: str, typed: str, cwd: Path, environ) -> tuple:
    """(refusals, questions, compose file) for one command line (`typed`: as the shell was given it, where PowerShell's
    `$env:NAME=` still stands); ([], [], None) when there is nothing to judge."""
    hit = started(command, cwd)
    if not hit:
        return [], [], None
    base, named, envs = hit
    shut = [f for f in named if Path(f).name == "ghm-shut.yaml"]
    plain = [base / f for f in named if f not in shut]
    if not named:
        plain = next(([base / n] for n in gc.NAMES if (base / n).is_file()), [])
        if plain and hasattr(gc, "started"):
            plain = gc.started(plain[0])
    plain = [f for f in plain if f.is_file()]
    if not plain:
        return [], [], None
    home = plain[0].parent
    if not (shut or any(Path(e).name == "ghm-shut.env" for e in envs) or (home / "ghm-shut.yaml").is_file() or (home / "ghm-shut.env").is_file()):
        return [], [], None
    parts = gathered(plain)

    said, unread = {}, False
    for env in envs:
        if Path(env).name == "ghm-shut.env" and (base / env).is_file():
            said.update(entries(base / env))
        else:
            unread = True
    unread = unread or (not envs and (home / ".env").is_file())
    for name, value in environ.items():
        said[name] = value
    assigned = re.findall(r"(?:^|[\s;&|(])(?:\$(?i:env):)?(\w+)\s?=\s?(\"[^\"]*\"|'[^']*'|[^\s;&|)]*)", typed)
    said.update({name: value.strip("\"'") for name, value in assigned})

    refused, asked = [], []
    for file, found in parts:
        for n, name, value, hand in found["default"]:
            where = f"{file}:{n}: {name}"
            if hand:
                asked.append(f"{where} is written in the file itself")
                continue
            printed = gc.URL.search(gc.resolved(value))
            got = said.get(name)
            same = got is not None and (got in ("", value, gc.resolved(value))
                                        or bool(printed and (other := gc.URL.search(got)) and other[3] == printed[3]))
            if same:
                refused.append(f"{where} is still the printed value")
            elif got is None:
                (asked if unread else refused).append(f"{where} gets the printed value" + (" unless your other env file sets it" if unread else ""))

    covered, extra = set(), []
    for f in shut:
        if (base / f).is_file():
            text = (base / f).read_text(encoding="utf-8", errors="replace")
            covered |= set(re.findall(r"(?m)^  ([\w.-]+):\s*\n\s+ports: !override", text))
            extra += gc.read(text)["open"]
    for file, found in parts:
        asked += [f"{file}:{n}: {service} publishes {port} to every network" for n, service, port in found["open"] if service not in covered]
    asked += [f"ghm-shut.yaml: {service} publishes {port} to every network" for _, service, port in extra]
    return refused, asked, plain[0]


def listed(items: list) -> str:
    return "\n".join(items[:8]) + (f"\n... and {len(items) - 8} more" if len(items) > 8 else "")


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    if "compose" not in str((ev.get("tool_input") or {}).get("command") or ""):
        return None
    typed = str(ev["tool_input"].get("command") or "")
    ev = kit.as_bash(ev)
    refused, asked, path = verdict(str(ev["tool_input"].get("command") or ""), typed, Path(ev.get("cwd") or "."), os.environ)
    if refused:
        return kit.deny("guard.shutproof: this project was shut, but this command would start it with passwords printed in "
                        "the compose file:\n" + listed(refused) + "\nName the new settings and the override: "
                        f"docker compose --env-file ghm-shut.env -f {path.name} -f ghm-shut.yaml up -d (keep --env-file .env "
                        f"before it if you use one). New names are added by: python .claude/hooks/guard_compose.py \"{path}\" --shut")
    if not asked:
        return None
    note = kit.home(kit.root(ev)) / "guard-shutproof-asked"
    mark = f"{ev.get('session_id')} {path.resolve()} {len(asked)}"
    try:
        before = note.read_text(encoding="utf-8").splitlines() if note.is_file() else []
        if mark in before:
            return None
        note.write_text("\n".join(before[-50:] + [mark]) + "\n", encoding="utf-8")
    except OSError:
        pass
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
            "guard.shutproof: this project was shut, but these may still be open or printed:\n" + listed(asked)}}


EXAMPLE = """# CHANGEME marks what to set
services:
  web:
    image: x
    ports:
      - 3000:3000
    environment:
      SALT: ${SALT:-mysalt} # CHANGEME
      DATABASE_URL: ${DATABASE_URL:-postgresql://postgres:postgres@db:5432/postgres}
      # CHANGEME: the sign-in word
      LOGIN_WORD: ${LOGIN_WORD:-letmein}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}
"""


def selftest() -> int:
    bad, top = [], kit.sandbox()
    (top / "compose.yaml").write_text(EXAMPLE, encoding="utf-8")
    good = {"SALT": "n1", "LOGIN_WORD": "n2", "POSTGRES_PASSWORD": "n3", "DATABASE_URL": "postgresql://postgres:n3@db:5432/postgres"}
    up = "docker compose --env-file ghm-shut.env -f compose.yaml -f ghm-shut.yaml up -d"
    bare = "docker compose up -d"

    def write(values):
        (top / "ghm-shut.env").write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")

    def told(command, sid="a", environ=None, tool="Bash"):
        keep = dict(os.environ)
        os.environ.update(environ or {})
        try:
            out = reply({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(top), "session_id": sid,
                         "tool_input": {"command": command}})
        finally:
            os.environ.clear()
            os.environ.update(keep)
        return ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision"), str(out)

    def want(label, command, decision, has="", **more):
        got, text = told(command, **more)
        if got != decision or has not in text:
            bad.append(f"{label}: wanted {decision} {has!r}, got {got} {text[:300]}")

    want("a project never shut", bare, None)
    write(good)
    (top / "ghm-shut.yaml").write_text('services:\n  web:\n    ports: !override\n      - "127.0.0.1:3000:3000"\n', encoding="utf-8")
    want("shut and started as told", up, None)
    want("neither file named", bare, "deny", "LOGIN_WORD")
    want("override without its settings", "docker compose -f compose.yaml -f ghm-shut.yaml up", "deny", "SALT")
    want("set in the command", "SALT=a LOGIN_WORD=b POSTGRES_PASSWORD=c DATABASE_URL=d docker compose -f compose.yaml -f ghm-shut.yaml up", None)
    want("set in the session", "docker compose -f compose.yaml -f ghm-shut.yaml up", None, environ=good)
    want("set in PowerShell", "".join(f'$env:{k}="{v}"; ' for k, v in good.items()) + "docker compose -f compose.yaml -f ghm-shut.yaml up",
         None, tool="PowerShell")
    want("the command puts the printed one back", "SALT=mysalt " + up, "deny", "SALT is still")
    want("another folder", f'cd "{top.as_posix()}" && docker compose -p x up', "deny", "SALT")
    write({k: v for k, v in good.items() if k != "LOGIN_WORD"})
    want("settings older than the file", up, "deny", "LOGIN_WORD gets")
    write(good | {"DATABASE_URL": "postgresql://postgres:postgres@other:5432/x"})
    want("an address with the printed password", up, "deny", "DATABASE_URL is still")
    write(good | {"SALT": "mysalt"})
    want("settings that repeat the printed value", up, "deny", "SALT is still")
    write(good)
    want("down", "docker compose down", None)
    want("exec of a program called run", "docker compose exec web npm run up", None)
    want("only named", "echo docker compose up", None)
    (top / ".env").write_text("never opened\n", encoding="utf-8")
    want("another env file could set it", bare, "ask", "unless your other env file")
    want("asked once", bare, None)
    (top / ".env").unlink()
    (top / "compose.yaml").write_text(EXAMPLE.replace("  web:\n", "  extra:\n    ports:\n      - 6000:6000\n  web:\n"), encoding="utf-8")
    want("a port added after the shut", up, "ask", "6000:6000")
    _, text = told(bare, "z")
    bad += [f"a value was shown: {text}"] * any(v in text for v in ("mysalt", "letmein", ":postgres@"))
    return kit.report("guard.shutproof", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
