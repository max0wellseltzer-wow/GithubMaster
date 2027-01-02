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
clear which it is, and is named for you to do by hand when not. A value is made once: a later --shut keeps every line already
in ghm-shut.env and only adds what is missing, because a database keeps the password of its first start. Your .env is never
read: a default it replaces is listed all the same. Naming ghm-shut.yaml without `--env-file ghm-shut.env` is asked about.
Files named by `include:` and the compose.override file beside the one Docker picks are read too; one that cannot be read
(a remote address, a missing file) is named by the command line. A profile's services count too. Not seen: `extends:` from
another file, COMPOSE_FILE, a port a program opens by itself under `network_mode: host` (that is named), `-p` of `docker run`.
The included-file and generate-once ideas are from RAGFlow's compose layout and first-password code (Apache 2.0).
"""
from __future__ import annotations

import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p) for p in HERE.parents if p.name == "kits" or (p / "kits").is_dir()][:1] + [str(p / "kits") for p in HERE.parents if (p / "kits").is_dir()][:1]
import hookkit as kit  # noqa: E402

NAMES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")          # the order Docker looks in
OVERRIDES = ("compose.override.yaml", "compose.override.yml", "docker-compose.override.yaml", "docker-compose.override.yml")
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
    """{"open": [(line, service, port as written)], "host": [(line, service)], "default": [(line, variable or key, value, by hand?)],
    "include": [file or address, as written]}. Compose files are plain enough to be read by their indents: services, their ports, and any NAME: value."""
    found = {"open": [], "host": [], "default": [], "include": []}
    listing = None                              # the indent of an include's `path:` whose files are on the lines under it
    item_at = None                              # the indent of include's own `- ` lines

    def included(said):
        found["include"] += re.findall(r"[^\s\"',\[\]]+", said)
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
            if top == "include":
                included(key[2] or "")
        elif top == "services" and key and indent == 2:
            service = key[1]
        if top == "include":
            path = re.match(r"^(?:-\s+)?path:\s*(.*)$", bare)
            entry = re.match(r"^-\s+(?![\w.-]+:(?:\s|$))(.+)$", bare)
            if path:
                listing = None if path[1] else line.index("path:")
                included(path[1])
            elif entry and (item_at in (None, indent) or listing is not None and indent >= listing):
                included(entry[1])
            else:
                listing = None                  # env_file:, project_directory: and what is under them name no compose file
            if bare.startswith("-") and item_at is None:
                item_at = indent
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


def started(path: Path) -> list:
    """The files Docker reads when it picks `path` by itself: it, and the override file beside it."""
    return [path] + [path.parent / n for n in OVERRIDES if path.name in NAMES and (path.parent / n).is_file()][:1]


def gather(files: list) -> tuple:
    """([(name shown, what read() found, with its "text")], [included files not read]) for compose files and all they include."""
    top, queue, done, parts, missed = files[0].parent, list(files), set(), [], []
    while queue and len(done) < 30:
        file = queue.pop(0)
        real = file.resolve()
        if real in done:
            continue
        done.add(real)
        if not file.is_file() or file.stat().st_size > 2_000_000:
            missed.append(Path(os.path.relpath(file, top)).as_posix())
            continue
        text = file.read_text(encoding="utf-8", errors="replace")
        found = read(text) | {"text": text}
        parts.append((Path(os.path.relpath(file, top)).as_posix(), found))
        for said in found["include"]:
            name = resolved(said)
            if "$" in name or "://" in name or name.startswith(("git@", "oci:")):
                missed.append(said)
            else:
                queue.append(file.parent / name)
    return parts, missed


def lines(parts: list) -> list:
    out = []
    for file, found in parts:
        out += [f"{file}:{n}: open: {service} publishes {port} to every network this computer is on" for n, service, port in found["open"]]
        out += [f"{file}:{n}: open: {service} uses network_mode: host, so every port it opens is open to the network" for n, service in found["host"]]
        out += [f"{file}:{n}: default: {name} is a value printed in the file" + (" itself: change it there" if hand else " unless you set it")
                for n, name, value, hand in found["default"]]
    return out


def short_ports(text: str, service: str) -> list:
    """The one-line port specs a file lists for a service, shut or not."""
    block = re.search(rf"(?m)^  {re.escape(service)}:\n((?:    .*\n|\s*\n|  #.*\n)*)", text + "\n")
    listed = re.search(r"(?m)^    ports:\n((?:\s*#.*\n|      .*\n|    - .*\n)+)", block[1]) if block else None
    items = [re.sub(r"\s+#.*$", "", x.strip()[1:].strip()).strip("\"'") for x in listed[1].splitlines() if x.strip().startswith("-")] if listed else []
    return [p for p in items if re.match(r"^[\d$\[]", p)]


def keep_once(safe: Path, defaults: list) -> list:
    """Adds to ghm-shut.env a value for each default it has none for; no line in it is changed. Returns what is left by hand."""
    try:
        before = safe.read_text(encoding="utf-8") if safe.is_file() else ""
    except (OSError, UnicodeDecodeError) as error:
        raise SystemExit(f"{safe} cannot be read, so it is left as it is and nothing was written: {type(error).__name__}")
    kept = {k.strip(): v.strip().strip("\"'") for k, _, v in (x.partition("=") for x in before.splitlines()) if v and not k.startswith("#")}
    olds = {name: value for _, name, value, hand in defaults if not hand and not URL.search(resolved(value))}
    new = {name: secrets.token_hex(32) for name in olds if name not in kept}
    left = []
    for n, name, value, hand in defaults:
        hit = URL.search(resolved(value))
        if hand or not hit:
            continue
        kin = [k for k in olds if olds[k] == hit[3] and FAMILY.get(hit[1].split("+")[0], "?") in k and "PASS" in k]
        if len(kin) == 1 and name not in kept:
            new[name] = resolved(value).replace(f":{hit[3]}@", f":{kept.get(kin[0]) or new[kin[0]]}@")
        elif name not in kept or len(kin) == 1 and kin[0] in new:      # no one database to take it from, or its was only now made
            left.append(f"{name} (line {n}) holds a password inside an address; set it yourself, the same as its database's")
    if new or not safe.is_file():
        handle, draft = tempfile.mkstemp(dir=safe.parent, prefix=safe.name + ".")        # made 0600; put in place whole
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
            file.write(before + ("\n" if before and not before.endswith("\n") else "") + "".join(f"{k}={v}\n" for k, v in new.items()))
        os.replace(draft, safe)
    return left


def shut(path: Path, parts: list) -> list:
    """Writes the two files beside `path`; returns what is left to do by hand."""
    defaults = [item for _, found in parts for item in found["default"]]
    left = [f"{name} (line {n}) has its value in the file itself" for n, name, value, hand in defaults if hand]
    left += keep_once(path.parent / "ghm-shut.env", defaults)                   # first: if it cannot be written, neither is the other
    body = ""
    for service in dict.fromkeys(s for _, found in parts for _, s, _ in found["open"]):
        # `!override` replaces the whole list, so a port that was shut is written again too, from every file that lists one
        ports = dict.fromkeys(p for _, found in parts for p in (short_ports(found["text"], service) or [p for _, s, p in found["open"] if s == service]))
        body += f"  {service}:\n    ports: !override\n" + "".join(
            f"      - \"{'127.0.0.1:' + (p if ':' in resolved(p) or '}:' in p else ':' + p) if public(p) else p}\"\n" for p in ports)
    (path.parent / "ghm-shut.yaml").write_text(f"# Written by guard.compose from {path.name}: each open port for this computer only.\nservices:\n{body}" if body else "services: {}\n", encoding="utf-8", newline="\n")
    return left


def target(ev: dict) -> tuple:
    """(compose files a `docker compose up` would start, is ghm-shut.yaml named without its settings); ([], False) when it starts none."""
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
        shut_named = any("ghm-shut.yaml" in w for w in words)
        if shut_named and any("ghm-shut.env" in w for w in words):
            continue
        given = [words[i + 1] for i, w in enumerate(words[:-1]) if w in ("-f", "--file")] + [w.split("=", 1)[1] for w in words if w.startswith("--file=")]
        files = [base / f for f in given if not f.endswith("ghm-shut.yaml") and (base / f).is_file()]
        if not given:
            files = next((started(base / n) for n in NAMES if (base / n).is_file()), [])
        if files:
            return files, shut_named
    return [], False


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    if "compose" not in str((ev.get("tool_input") or {}).get("command") or ""):
        return None
    files, shut_named = target(ev)
    if not files:
        return None
    said = lines(gather(files)[0])
    if shut_named:                              # the ports are shut by the override; the passwords only by its settings file
        said = [x for x in said if ": default: " in x]
    if not said:
        return None
    note = kit.home(kit.root(ev)) / "guard-compose-asked"
    mark = f"{ev.get('session_id')} {files[0].resolve()}" + (" unset" if shut_named else "")
    try:
        if mark in (note.read_text(encoding="utf-8").splitlines() if note.is_file() else []):
            return None
        note.write_text("\n".join((note.read_text(encoding="utf-8").splitlines() if note.is_file() else [])[-50:] + [mark]) + "\n", encoding="utf-8")
    except OSError:
        pass
    more = f"\n... and {len(said) - 8} more" if len(said) > 8 else ""
    why, way = ("ghm-shut.yaml is named without its settings, so these printed passwords still apply", "Add: --env-file ghm-shut.env") if shut_named else (
        "this starts an app that other computers on your network can reach, or with passwords everybody knows",
        f"To shut them first: python .claude/hooks/guard_compose.py \"{files[0]}\" --shut")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
            f"guard.compose: {why}:\n" + "\n".join(said[:8]) + more + f"\n{way}"}}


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
    left = shut(file, gather([file])[0])
    yaml, env = (top / "ghm-shut.yaml").read_text(), dict(x.split("=", 1) for x in (top / "ghm-shut.env").read_text().splitlines())
    again = read(yaml)
    bad += [f"the override leaves a port open: {again['open']}\n{yaml}"] * bool(again["open"])
    bad += [f"a port that was shut already is gone from the override:\n{yaml}"] * ("9000:9000" not in yaml)
    bad += ["the address did not get its database's new password"] * (env.get("POSTGRES_PASSWORD", "?") not in env.get("DATABASE_URL", ""))
    bad += ["an old password is still in the new settings"] * any(v in ("mysalt", "postgres") for v in env.values())
    bad += [f"left by hand: {left}"] * (len(left) != 1)
    bad += ["others can read ghm-shut.env"] * (os.name != "nt" and (top / "ghm-shut.env").stat().st_mode & 0o77 != 0)
    bad += ["with the override and its settings named it still asked"] * bool(told("docker compose --env-file ghm-shut.env -f docker-compose.yml -f ghm-shut.yaml up", "e"))
    unset = told("docker compose -f docker-compose.yml -f ghm-shut.yaml up", "f")
    bad += ["the override without ghm-shut.env was let through: the printed passwords still apply"] * ("default:" not in str(unset) or "open:" in str(unset))

    (top / "ghm-shut.env").write_text((top / "ghm-shut.env").read_text() + "BY_HAND=mine\n", encoding="utf-8")
    first = (top / "ghm-shut.env").read_text()
    shut(file, gather([file])[0])
    bad += ["a second --shut changed a password or dropped a line added by hand"] * (sorted((top / "ghm-shut.env").read_text().splitlines()) != sorted(first.splitlines()))
    (top / "ghm-shut.env").write_bytes(b"\xff\xfe")
    try:
        shut(file, gather([file])[0])
        bad += ["an unreadable ghm-shut.env was written over"]
    except SystemExit:
        pass

    split = top / "split"
    (split / "sub").mkdir(parents=True)
    (split / "compose.yaml").write_text("include:\n  - ./sub/base.yml\n  - path:\n      - sub/more.yml\n    env_file:\n      - not-a-compose-file\n"
                                        "  - https://example.com/far.yml\n  - gone.yml\nservices:\n  web:\n    ports:\n      - 3000:3000\n", encoding="utf-8")
    (split / "sub/base.yml").write_text("include: [../compose.yaml]\nservices:\n  db:\n    ports:\n      - 5432:5432\n    environment:\n      POSTGRES_PASSWORD: ${PG:-postgres}\n", encoding="utf-8")
    (split / "sub/more.yml").write_text("services:\n  cache:\n    ports: ['6379:6379']\n", encoding="utf-8")
    (split / "compose.override.yaml").write_text("services:\n  web:\n    ports:\n      - 3001:3001\n", encoding="utf-8")
    parts, missed = gather(started(split / "compose.yaml"))
    ports = sorted(p for _, found in parts for _, _, p in found["open"])
    bad += [f"included and override files: {ports}"] * (ports != ["3000:3000", "3001:3001", "5432:5432", "6379:6379"])
    bad += [f"not read: {missed}"] * (missed != ["https://example.com/far.yml", "gone.yml"])
    said = lines(parts)
    bad += [f"a finding is not labelled with its file: {said}"] * (not any(x.startswith("sub/base.yml:5: open") for x in said))
    done = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(split / "compose.yaml"), "--shut"], capture_output=True, text=True)
    over = (split / "ghm-shut.yaml").read_text() if (split / "ghm-shut.yaml").is_file() else ""
    bad += [f"the override does not shut every included port:\n{over}{done.stderr}"] * (any(f"127.0.0.1:{n}:{n}" not in over for n in (3000, 3001, 5432, 6379)))
    bad += [f"the command drops compose.override.yaml:\n{done.stdout}"] * ("-f compose.yaml -f compose.override.yaml -f ghm-shut.yaml" not in done.stdout)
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
    files = started(path)
    parts, missed = gather(files)
    said = lines(parts)
    print("\n".join(said) or f"{path.name}: nothing open, no default password")
    print("".join(f"not read: {x}\n" for x in missed), end="")
    if said and "--shut" in argv:
        left = shut(path, parts)
        named = " ".join(f"-f {f.name}" for f in files)
        mine = " --env-file .env" if (path.parent / ".env").is_file() else ""
        print(f"\nwrote ghm-shut.yaml and ghm-shut.env (keep the second out of git)\nstart it with:\n    docker compose{mine} --env-file ghm-shut.env {named} -f ghm-shut.yaml up -d")
        print("\n".join(f"by hand: {x}" for x in left))
        return 0
    return 1 if said else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
