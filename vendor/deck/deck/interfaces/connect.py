"""Connect: Deck in every LLM app on this machine, not only Claude Code.

Each app keeps its MCP servers in its own file. Deck adds itself there as the server "deck" (the same tools and rules
as `deck mcp`), keeps a .deck-backup of the file the first time, and takes only its own entry out again.

deck connect                     the apps, and whether Deck is in each (found / connected / not installed)
deck connect all | APP...        add Deck to every app found, or to the named ones (creates the file if needed)
deck disconnect all | APP...     take Deck out again
`deck install --everywhere` connects every app it finds (setting connect_clients, on by default).

For a tool that reads no MCP config but reads AGENTS.md (many coding agents do): deck seed FOLDER writes a short
Deck section there.
"""
import json
import os
import re
import shutil

from deck.base import store


def _appdata() -> str:
    return os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming")


def _app_dir(name: str) -> str:
    """The per-user application folder of an app named NAME on this OS."""
    if os.name == "nt":
        return os.path.join(_appdata(), name)
    if os.uname().sysname == "Darwin":
        return os.path.expanduser(f"~/Library/Application Support/{name}")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), name)


# app: (label, folder that shows it is installed, config file, kind: json key or "toml")
def clients() -> dict:
    vs = os.path.join(_app_dir("Code"), "User")
    return {
        "claude-desktop": ("Claude Desktop", _app_dir("Claude"), os.path.join(_app_dir("Claude"), "claude_desktop_config.json"), "mcpServers"),
        "cursor": ("Cursor", os.path.expanduser("~/.cursor"), os.path.expanduser("~/.cursor/mcp.json"), "mcpServers"),
        "windsurf": ("Windsurf", os.path.expanduser("~/.codeium/windsurf"),
                     os.path.expanduser("~/.codeium/windsurf/mcp_config.json"), "mcpServers"),
        "vscode": ("VS Code", vs, os.path.join(vs, "mcp.json"), "servers"),
        "gemini": ("Gemini CLI", os.path.expanduser("~/.gemini"), os.path.expanduser("~/.gemini/settings.json"), "mcpServers"),
        "codex": ("Codex CLI", os.path.expanduser("~/.codex"), os.path.expanduser("~/.codex/config.toml"), "toml"),
    }


def entry(kind: str) -> dict:
    from deck.handoff import hooks
    e = hooks.mcp_entry()
    return {"type": "stdio", **e} if kind == "servers" else e


TOML_START, TOML_END = "# >>> deck (deck connect) >>>", "# <<< deck <<<"


def _toml_block() -> str:
    e = entry("toml")
    args = ", ".join(json.dumps(a) for a in e["args"])
    return f"{TOML_START}\n[mcp_servers.deck]\ncommand = {json.dumps(e['command'])}\nargs = [{args}]\n{TOML_END}\n"


def _text(path: str) -> str:
    """The whole file, closed again at once (an open file is a locked file on Windows, and CI fails on a leak)."""
    with open(path, encoding="utf-8") as f:
        return f.read()


def _has(path: str, kind: str) -> bool:
    if not os.path.isfile(path):
        return False
    if kind == "toml":
        try:
            return TOML_START in _text(path)
        except OSError:
            return False
    cfg = store._read_json(path, None)
    return isinstance(cfg, dict) and "deck" in (cfg.get(kind) or {})


def status() -> list:
    out = []
    for name, (label, home, path, kind) in clients().items():
        st = "connected" if _has(path, kind) else ("found" if os.path.isdir(home) else "not installed")
        out.append({"app": name, "label": label, "status": st, "file": path})
    return out


def _backup(path: str) -> None:
    if os.path.isfile(path) and not os.path.isfile(path + ".deck-backup"):
        shutil.copyfile(path, path + ".deck-backup")


def add(name: str) -> str:
    label, home, path, kind = clients()[name]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _backup(path)
    if kind == "toml":
        old = _text(path) if os.path.isfile(path) else ""
        if re.search(r"^\[mcp_servers\.deck\]", old, re.M) and TOML_START not in old:
            return f"{label}: kept ({path} already has a deck server Deck did not write)"
        old = _strip_toml(old)
        with open(path, "w", encoding="utf-8") as f:
            f.write(old + ("\n" if old and not old.endswith("\n") else "") + _toml_block())
        return f"{label}: connected ({path})"
    cfg = store._read_json(path, None)
    if cfg is None and os.path.isfile(path):
        return f"{label}: refused, {path} is not valid JSON; fix it first"
    cfg = cfg or {}
    cfg.setdefault(kind, {})["deck"] = entry(kind)
    store._write_json(path, cfg)
    return f"{label}: connected ({path})"


def _strip_toml(text: str) -> str:
    return re.sub(re.escape(TOML_START) + r".*?" + re.escape(TOML_END) + r"\n?", "", text, flags=re.S)


def remove(name: str) -> str:
    label, home, path, kind = clients()[name]
    if not _has(path, kind):
        return f"{label}: Deck was not there"
    if kind == "toml":
        text = _text(path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(_strip_toml(text))
    else:
        cfg = store._read_json(path, {})
        cfg.get(kind, {}).pop("deck", None)
        if not cfg.get(kind):
            cfg.pop(kind, None)
        store._write_json(path, cfg)
    return f"{label}: Deck taken out of {path}"


def names(args: list) -> list:
    known = clients()
    if not args or args == ["all"]:
        return [x["app"] for x in status() if x["status"] != "not installed"]
    bad = [a for a in args if a not in known]
    if bad:
        raise KeyError(f"no app {bad[0]}. Apps: {', '.join(known)}")
    return args


def connect_found() -> list:
    """deck install --everywhere: every app found on this machine gets Deck (connect_clients off: none)."""
    if store.config().get("connect_clients", True) is False or os.environ.get("DECK_NO_CONNECT") == "1":
        return []
    return [add(n) for n in names([])]


def text() -> str:
    rows = status()
    out = ["LLM APPS on this machine (Claude Code gets Deck from deck install)"]
    for r in rows:
        out.append(f"  {r['app']:<15} {r['status']:<14} {r['label']}")
    out.append("deck connect all | deck connect APP | deck disconnect APP")
    return "\n".join(out)
