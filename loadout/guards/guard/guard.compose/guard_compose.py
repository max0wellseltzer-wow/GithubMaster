"""guard.compose: before `docker compose up`, the doors the compose file leaves open to everybody are named, and a file that shuts them can be written.

    PreToolUse hook (Bash, PowerShell): `docker compose up` on a file with a fault is put to the person, once per session and file
    python guard_compose.py <compose file>            what is open, one line each; exit 1 if anything is
    python guard_compose.py <compose file> --shut     writes ghm-shut.yaml and ghm-shut.env beside it, and the command that uses them
    python guard_compose.py --selftest

Two faults, each common in self-hosted AI apps, whose compose files are made to start at the first try:
    open      a port published to every network this computer is on (`3000:3000`), not to this computer (`127.0.0.1:3000:3000`).
              Docker writes its own firewall rules, so a firewall such as ufw does not close it
    default   a password or key with a value printed in the file (`${SALT:-mysalt}`), which everybody who read the repo knows,
              used unless your own settings name another

ghm-shut.yaml binds each open port to 127.0.0.1 (`!override`, Docker Compose 2.24 or newer). ghm-shut.env gives each default a
random value; an address that holds such a password (`postgresql://postgres:postgres@...`) gets the same new one when it is
clear which it is, and is named for you to do by hand when not. Use them for a first start: a database that already
exists keeps its old password. Your .env is never read: a default it replaces is listed all the same.
A profile's services count too. Not seen: a port a program opens by itself under `network_mode: host` (that is named), `-p` of `docker run`.
"""
from __future__ import annotations

import os
import re
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p) for p in HERE.parents if p.name == "kits" or (p / "kits").is_dir()][:1] + [str(p / "kits") for p in HERE.parents if (p / "kits").is_dir()][:1]
import hookkit as kit  # noqa: E402

NAMES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")          # the order Docker looks in
SECRET = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|SALT|_PASS\b|_AUTH\b|ENCRYPTION_KEY|API_KEY|ACCESS_KEY$|PRIVATE_KEY|MASTER_KEY|SIGNING_KEY")
NOT_SECRET = re.compile(r"(_FILE|_PATH|_EXPIR\w*|_TTL|_LENGTH|_ENABLED|_HEADER|_NAME|_URL|_ID|_MINUTES|_DAYS|_MAX\w*)$")
URL = re.compile(r"(\w+)://([^:@/\s${}]*):([^@/\s${}]+)@")
FAMILY = {"postgresql": "POSTGRES", "postgres": "POSTGRES", "redis": "REDIS", "mysql": "MYSQL", "mongodb": "MONGO", "amqp": "RABBITMQ", "clickhouse": "CLICKHOUSE"}


def variables(text: str) -> list:
    """[(name, default)] of every ${NAME:-default} in text, one inside another's default too."""
    out = []
    for found in re.finditer(r"\$\{(\w+):?-", text):
        depth, at = 1, found.end()
        while at < len(text) and depth:
            depth += (text[at] == "{") - (text[at] == "}")
            at += 1
        out.append((found[1], text[found.end():at - 1]))
    return out


def resolved(text: str) -> str:
    """text with each variable written as its default, innermost first."""
    for _ in range(5):
        text, n = re.subn(r"\$\{\w+:?-([^${}]*)\}", r"\1", text)
        if not n:
            break
    return text


def read(text: str) -> dict:
    """{"open": [(line, service, port as written)], "host": [(line, service)], "default": [(line, variable or key, value, by hand?)]}.
    Compose files are plain enough to be read by their indents: services, their ports, and any NAME: value."""
    found = {"open": [], "host": [], "default": []}
    top = service = ""
    ports = None                                # the indent of the `ports:` being read
    long: list | None = None                    # a port told as a mapping: [line, published, host_ip]
    seen = set()

    def close():
        nonlocal long
        if long and long[1] and not re.match(r"127\.|localhost|::1", long[2] or ""):
            found["open"].append((long[0], service, long[1] + (":" + long[3] if long[3] else "")))
        long = None
    for n, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"\s+#.*$", "", raw.rstrip())
        bare = line.strip()
        if not bare or bare.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if ports is not None and (indent < ports or (indent == ports and not bare.startswith("-"))):
            close()
            ports = None
        key = re.match(r"^([\w.-]+):(?:\s+(.*))?$", bare)
        if indent == 0 and key:
            top, service = key[1], ""
        elif top == "services" and key and indent == 2:
            service = key[1]
        if top == "services" and key and key[1] == "ports" and ports is None and indent > 2:
            ports = indent
            for item in re.findall(r"[\"']?([^\s\"',\[\]]+)[\"']?", key[2] or ""):            # ports: ["3000:3000"]
                if public(item):
                    found["open"].append((n, service, item))
            continue
        if top == "services" and key and key[1] == "network_mode" and (key[2] or "").strip("\"'") == "host":
            found["host"].append((n, service))
        if ports is not None:
            item = bare[1:].strip() if bare.startswith("-") else bare
            if bare.startswith("-"):
                close()
            pair = re.match(r"^(target|published|host_ip|protocol|mode|name|app_protocol):\s*[\"']?([^\"']*)", item)
            if pair:
                long = long or [n, "", "", ""]
                long[{"published": 1, "host_ip": 2, "target": 3}.get(pair[1], 0)] = pair[2] if pair[1] in ("published", "host_ip", "target") else long[0]
            elif bare.startswith("-") and public(item.strip("\"'")):
                found["open"].append((n, service, item.strip("\"'")))
            continue
        for name, value in variables(line):
            hit = URL.search(resolved(value)) if value else None
            if value and name not in seen and (hit or (SECRET.search(name) and not NOT_SECRET.search(name))) and not value.startswith(("/", "$")):
                seen.add(name)
                found["default"].append((n, name, value, False))
        said = re.match(r"^-?\s*[\"']?([A-Z][A-Z0-9_]+)[\"']?\s*[:=]\s*[\"']?([^\"'$]+)[\"']?$", bare)      # a value with no variable in it
        if said and said[1] not in seen and SECRET.search(said[1]) and not NOT_SECRET.search(said[1]) and said[2].strip().lower() not in ("true", "false", "yes", "no", "none", "null"):
            seen.add(said[1])
            found["default"].append((n, said[1], said[2].strip(), True))
    close()
    return found


def public(port: str) -> bool:
    """Is this short port spec published on every network? `3000` alone gets a random port on all of them, and counts."""
    plain = resolved(port).split("/")[0]
    plain = re.sub(r"\$\{?\w+[^}]*\}?", "1", plain)
    return bool(re.match(r"^[\d:.\-]+$", plain)) and not re.match(r"^127\.", plain) if "[" not in plain else "::1" not in plain


def lines(path: Path, found: dict) -> list:
    out = [f"{path.name}:{n}: open: {service} publishes {port} to every network this computer is on" for n, service, port in found["open"]]
    out += [f"{path.name}:{n}: open: {service} uses network_mode: host, so every port it opens is open to the network" for n, service in found["host"]]
    return out + [f"{path.name}:{n}: default: {name} is a value printed in the file" + (" itself: change it there" if hand else " unless you set it")
                  for n, name, value, hand in found["default"]]


def shut(path: Path, found: dict) -> list:
    """Writes the two files; returns what is left to do by hand."""
    left, by = [f"{name} (line {n}) has its value in the file itself" for n, name, value, hand in found["default"] if hand], {}
    for _, service, port in found["open"]:
        by.setdefault(service, []).append(port)
    text = path.read_text(encoding="utf-8", errors="replace")
    whole = {}                                                    # `!override` replaces the whole list, so a port that was shut is written again too
    for service in by:
        block = re.search(rf"(?m)^  {re.escape(service)}:\n((?:    .*\n|\s*\n|  #.*\n)*)", text + "\n")
        listed = re.search(r"(?m)^    ports:\n((?:\s*#.*\n|      .*\n|    - .*\n)+)", block[1]) if block else None
        whole[service] = [p for p in (re.sub(r"\s+#.*$", "", x.strip()[1:].strip()).strip("\"'") for x in listed[1].splitlines() if x.strip().startswith("-")) if re.match(r"^[\d$\[]", p)] if listed else by[service]
    body = "".join(f"  {s}:\n    ports: !override\n" + "".join(f"      - \"{'127.0.0.1:' + (p if ':' in resolved(p) or '}:' in p else ':' + p) if public(p) else p}\"\n" for p in whole[s] or by[s]) for s in by)
    (path.parent / "ghm-shut.yaml").write_text(f"# Written by guard.compose from {path.name}: each open port for this computer only.\nservices:\n{body}" if body else "services: {}\n", encoding="utf-8", newline="\n")
    new = {name: secrets.token_hex(32) for _, name, value, hand in found["default"] if not hand and not URL.search(resolved(value))}
    olds = {name: value for _, name, value, hand in found["default"] if name in new}
    for n, name, value, hand in found["default"]:
        hit = URL.search(resolved(value))
        if hand or not hit:
            continue
        kin = [k for k in new if olds[k] == hit[3] and FAMILY.get(hit[1].split("+")[0], "?") in k and "PASS" in k]
        if len(kin) == 1:
            new[name] = resolved(value).replace(f":{hit[3]}@", f":{new[kin[0]]}@")
        else:
            left.append(f"{name} (line {n}) holds a password inside an address; set it yourself, the same as its database's")
    safe = path.parent / "ghm-shut.env"
    handle = os.open(safe, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
        file.write("".join(f"{k}={v}\n" for k, v in new.items()))
    return left


def target(ev: dict) -> tuple:
    """The compose file a `docker compose up` would start, and its folder; (None, None) when the command starts none."""
    ev = kit.as_bash(ev)
    base = Path(ev.get("cwd") or ".")
    for argv in kit.commands(str((ev.get("tool_input") or {}).get("command") or "")):
        if argv[:1] == ["cd"] and len(argv) > 1:
            base = base / argv[1]
            continue
        words = [str(w) for w in argv]
        name = Path(words[0]).name.removesuffix(".exe") if words else ""
        if not ((name == "docker" and "compose" in words) or name == "docker-compose") or not {"up", "start", "run"} & set(words):
            continue
        if any("ghm-shut.yaml" in w for w in words):
            continue
        given = [words[i + 1] for i, w in enumerate(words[:-1]) if w in ("-f", "--file")] + [w.split("=", 1)[1] for w in words if w.startswith("--file=")]
        for file in given or NAMES:
            if (base / file).is_file():
                return base / file, base
    return None, None


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    if "compose" not in str((ev.get("tool_input") or {}).get("command") or ""):
        return None
    path, _ = target(ev)
    if not path or path.stat().st_size > 2_000_000:
        return None
    said = lines(path, read(path.read_text(encoding="utf-8", errors="replace")))
    if not said:
        return None
    note = kit.home(kit.root(ev)) / "guard-compose-asked"
    mark = f"{ev.get('session_id')} {path.resolve()}"
    try:
        if mark in (note.read_text(encoding="utf-8").splitlines() if note.is_file() else []):
            return None
        note.write_text("\n".join((note.read_text(encoding="utf-8").splitlines() if note.is_file() else [])[-50:] + [mark]) + "\n", encoding="utf-8")
    except OSError:
        pass
    more = f"\n... and {len(said) - 8} more" if len(said) > 8 else ""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
            "guard.compose: this starts an app that other computers on your network can reach, or with passwords everybody knows:\n" + "\n".join(said[:8]) + more +
            f"\nTo shut them first: python .claude/hooks/guard_compose.py \"{path}\" --shut"}}


EXAMPLE = """services:
  web:
    image: x
    ports:
      - 3000:3000   # the page
      - "127.0.0.1:9000:9000"
    environment:
      SALT: ${SALT:-mysalt} # CHANGEME
      DATABASE_URL: ${DATABASE_URL:-postgresql://postgres:postgres@db:5432/postgres}
      SECRET_EXPIRES: ${SECRET_EXPIRES:-60}
      EMPTY_SECRET: ${EMPTY_SECRET:-}
      REDIS_PASSWORD: hunter2
  db:
    ports:
      - target: 5432
        published: "5432"
      - target: 1
        published: "1"
        host_ip: 127.0.0.1
    environment:
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-postgres}
  quiet:
    image: y
    ports: ["${BIND:-127.0.0.1}:81:81"]
  loud:
    network_mode: host
volumes:
  data:
"""


def selftest() -> int:
    bad, top = [], kit.sandbox()
    got = read(EXAMPLE)
    bad += [f"open ports: {got['open']}"] * ([(s, p) for _, s, p in got["open"]] != [("web", "3000:3000"), ("db", "5432:5432")])
    bad += [f"host network: {got['host']}"] * ([s for _, s in got["host"]] != ["loud"])
    bad += [f"defaults: {got['default']}"] * ([(n, h) for _, n, _, h in got["default"]] != [("SALT", False), ("DATABASE_URL", False), ("REDIS_PASSWORD", True), ("POSTGRES_PASSWORD", False)])
    file = top / "docker-compose.yml"
    file.write_text(EXAMPLE, encoding="utf-8")

    def told(command, sid="a"):
        return reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "session_id": sid, "tool_input": {"command": command}})
    bad += ["docker compose up was not asked about"] * (not told("docker compose up -d"))
    bad += ["it asked twice in one session"] * bool(told("docker compose up -d"))
    bad += ["-f with a cd before it was not followed"] * (not told(f'cd "{top.parent.as_posix()}" && docker compose -f "{top.name}/docker-compose.yml" up', "b"))
    bad += ["docker compose down was asked about"] * bool(told("docker compose down", "c"))
    bad += ["a command that only names it was asked about"] * bool(told("echo docker compose up", "d"))
    left = shut(file, got)
    yaml, env = (top / "ghm-shut.yaml").read_text(), dict(x.split("=", 1) for x in (top / "ghm-shut.env").read_text().splitlines())
    again = read(yaml)
    bad += [f"the override leaves a port open: {again['open']}\n{yaml}"] * bool(again["open"])
    bad += [f"a port that was shut already is gone from the override:\n{yaml}"] * ("9000:9000" not in yaml)
    bad += ["the address did not get its database's new password"] * (env.get("POSTGRES_PASSWORD", "?") not in env.get("DATABASE_URL", ""))
    bad += ["an old password is still in the new settings"] * any(v in ("mysalt", "postgres") for v in env.values())
    bad += [f"left by hand: {left}"] * (len(left) != 1)
    bad += ["others can read ghm-shut.env"] * (os.name != "nt" and (top / "ghm-shut.env").stat().st_mode & 0o77 != 0)
    bad += ["with the override named it still asked"] * bool(told("docker compose -f docker-compose.yml -f ghm-shut.yaml up", "e"))
    return kit.report("guard.compose", bad)


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if not argv or argv[0].startswith("-"):
        kit.run(reply)
    path = Path(argv[0])
    if not path.is_file():
        print(f"no such file: {path}")
        return 2
    found = read(path.read_text(encoding="utf-8", errors="replace"))
    said = lines(path, found)
    print("\n".join(said) or f"{path.name}: nothing open, no default password")
    if said and "--shut" in argv:
        left = shut(path, found)
        mine = " --env-file .env" if (path.parent / ".env").is_file() else ""
        print(f"\nwrote ghm-shut.yaml and ghm-shut.env (keep the second out of git)\nstart it with:\n    docker compose{mine} --env-file ghm-shut.env -f {path.name} -f ghm-shut.yaml up -d")
        print("\n".join(f"by hand: {x}" for x in left))
        return 0
    return 1 if said else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
