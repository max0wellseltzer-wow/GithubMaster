"""Boot: a repo that starts every session with Deck by itself, desktop or cloud, even on a machine without Deck.

deck boot FOLDER [--no-agents-md]     writes, inside FOLDER (commit them, and every clone carries Deck):
  .claude/deck_boot.py      finds Deck (DECK_SRC, a cached path, this repo, next to it, ~/deck, C:/deck) or clones
                            it once (DECK_REPO_URL, else where this Deck came from), puts a `deck` command on PATH
                            (not with DECK_NO_SHIM=1, and never one that points into a temp folder: each session
                            start then says so on stderr, with the command to type in its place),
                            sets the shared state remote from DECK_REMOTE, then hands each hook to Deck
  .claude/settings.json     Deck's hooks through deck_boot.py (they stand aside when the user settings already have
                            Deck, so no hook runs twice)
  .mcp.json                 the deck MCP server through deck_boot.py
  AGENTS.md                 a short Deck section, for coding agents that read AGENTS.md and no hooks
deck unboot FOLDER                    takes out only what boot wrote; a file left holding nothing goes with it.

A cloud session needs nothing else: its first SessionStart boots Deck. To share one state with the desktop, set
DECK_REMOTE=OWNER/REPO in the environment's variables (not a secret) and give the session push rights to that repo.
"""
import json
import os
import re
import shutil
import subprocess

from deck.handoff import hooks
from deck.run import runner
from deck.base import store

BOOT = "deck_boot.py"
MARK = "deck_boot.py"
AGENTS_START, AGENTS_END = "<!-- deck:start (written by deck boot; deck unboot takes it out) -->", "<!-- deck:end -->"
AGENTS_TEXT = """## Deck: the control panel for this repo

Deck keeps the plan, the one active task, shared memory and the handoffs for every session, person or model.
- First: `deck brief` (MCP tool `deck_brief`). It names the active task and its next step. Work only on that.
- Work the steps: `deck next` (`--go` runs the step's string), `deck step-done N`.
- Say what happened: `deck log TEXT`. Remember for later sessions: `deck note KEY TEXT`, `deck recall WORDS`.
- Before you stop: `deck handoff TEXT` (what changed, what is left).
- The whole playbook: `deck guide`. Where things stand: `deck board`, `deck momentum`.
"""

BOOT_SRC = r'''"""Deck boot, written by `deck boot`: every session in this repo starts with Deck, even where Deck is not
installed. It finds Deck (or clones it once), then hands the hook or the MCP server to it. Fails open: if Deck
cannot be found, the session goes on without it. `deck unboot .` takes it out."""
import os
import sys

try:  # PYTHONPATH=":/x" names this project: its own types.py goes behind Python's, as in Deck's hookrun.py
    _cwd = os.getcwd()
    sys.path[:] = sorted(sys.path, key=lambda d: d == _cwd)
except OSError:
    pass
import subprocess  # noqa: E402

REPO_URL = os.environ.get("DECK_REPO_URL") or __REPO__
HOME = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
PROJECT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def is_deck(d):
    return bool(d) and os.path.isfile(os.path.join(d, "deck", "hookrun.py"))


def user_has_deck():
    """The user settings already run Deck's hooks in every folder: these stand aside, so none runs twice."""
    cdir = os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")
    try:
        with open(os.path.join(cdir, "settings.json"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    return "hookrun.py" in text or "deckfast" in text


def cached():
    try:
        with open(os.path.join(HOME, "deck_src"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def find(clone):
    up = os.path.dirname(PROJECT)
    for d in (os.environ.get("DECK_SRC"), cached(), PROJECT, os.path.join(up, "deck"), os.path.expanduser("~/deck"),
              "/home/user/deck", "C:/deck" if os.name == "nt" else "", os.path.join(HOME, "src")):
        if is_deck(d):
            d = os.path.abspath(d)  # a relative DECK_SRC names another folder from the next working folder
            remember(d)
            return d
    if not clone or not REPO_URL:
        return ""
    dst = os.path.join(HOME, "src")
    os.makedirs(HOME, exist_ok=True)
    try:
        subprocess.run(["git", "clone", "--depth", "1", "-q", REPO_URL, dst], timeout=120,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    if is_deck(dst):
        remember(dst)
        return dst
    return ""


def remember(d):
    try:
        os.makedirs(HOME, exist_ok=True)
        if cached() != d:
            with open(os.path.join(HOME, "deck_src"), "w", encoding="utf-8") as f:
                f.write(d)
    except OSError:
        pass


BINS = ("/usr/local/bin", os.path.expanduser("~/.local/bin"))
# Folders that do not last, whatever TMPDIR says (the last three are macOS).
TEMPS = ("/tmp", "/var/tmp", "/usr/tmp", "/dev/shm", "/private/tmp", "/private/var/tmp", "/private/var/folders")
IN_TEMP = "this Deck is under the temp folder"


def temp_of(src):
    """The temp folder the Deck in folder src is in, or is reached through ("" when the folder lasts). The system
    temp folder and the well-known ones count, each as named and as resolved. So does src: the launcher names it
    as given, so a link that lives in a temp folder does not last either. `/` is never a temp folder."""
    import tempfile
    try:
        roots = [tempfile.gettempdir()]
    except OSError:  # this machine has no usable temp folder
        roots = []
    try:
        ways = (os.path.abspath(src), os.path.realpath(src))
        for d in roots + list(TEMPS):
            for t in (os.path.abspath(d), os.path.realpath(d)):
                if not t.strip(os.sep):  # TMPDIR=/ : everything is under it, so it says nothing
                    continue
                if any(w == t or w.startswith(t.rstrip(os.sep) + os.sep) for w in ways):
                    return t
    except OSError:
        pass
    return ""


def no_shim(src):
    """Why no `deck` launcher is written for the Deck in folder src ("" when one may be written)."""
    if os.environ.get("DECK_NO_SHIM"):
        return "DECK_NO_SHIM is set"
    if os.name == "nt":
        return "Windows"
    from shutil import which
    if which("deck"):
        return "a deck command is on PATH"
    t = temp_of(src)
    if t:
        return "%s %s: a launcher that points there dies with the folder" % (IN_TEMP, t)
    return ""


def hint(src):
    """Each session start: when the temp rule is why this session has no `deck` command, say so, with the command
    to type in its place. On stderr, never stdout: a hook's stdout is JSON. Else `deck: not found` has no reason."""
    why = no_shim(src)
    if not why.startswith(IN_TEMP):
        return
    try:
        sys.stderr.write('deck: no `deck` command written: %s. In its place: PYTHONPATH="%s" "%s" -P -m deck. '
                         'For the command, set DECK_SRC (or DECK_HOME, where Deck is cloned) to a folder that '
                         'lasts.\n' % (why, os.path.realpath(src), sys.executable))
    except (OSError, AttributeError, ValueError):
        pass


def shim(src):
    """A `deck` command on PATH, so a session can type `deck brief`."""
    if no_shim(src):
        return
    body = ('#!/bin/sh\nPYTHONPATH="%s${PYTHONPATH:+:$PYTHONPATH}" exec "%s" -P -m deck "$@"\n'
            % (os.path.abspath(src), sys.executable))  # a whole path: the launcher is typed from any folder
    for d in BINS:
        try:
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, "deck")
            with open(p, "w") as f:
                f.write(body)
            os.chmod(p, 0o755)
            return
        except OSError:
            continue


def first_time(src):
    """Once per machine and Deck folder: the deck command, and the shared state remote from DECK_REMOTE."""
    mark = os.path.join(HOME, "booted")
    if cached() == src and os.path.isfile(mark) and os.path.isfile(os.path.join(HOME, "config.json")):
        return
    shim(src)
    remote = os.environ.get("DECK_REMOTE", "")
    env = dict(os.environ, PYTHONPATH=src, DECK_HUMAN="1")
    if remote:
        try:
            subprocess.run([sys.executable, "-P", "-m", "deck", "remote", "set", remote], env=env, timeout=60,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        open(mark, "w").close()
    except OSError:
        pass


def run(argv):
    if os.name == "nt":  # no exec on Windows: run it and pass its answer on
        p = subprocess.run(argv, stdin=sys.stdin)
        sys.exit(p.returncode)
    os.execv(argv[0], argv)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "mcp":
        src = find(clone=True)
        if not src:
            sys.exit(1)
        run([sys.executable, "-B", os.path.join(src, "deck", "mcprun.py")])
    if not what or user_has_deck():
        sys.exit(0)
    src = find(clone=what == "session-start")
    if not src:
        sys.exit(0)
    if what == "session-start":
        first_time(src)
        hint(src)
    run([sys.executable, "-S", os.path.join(src, "deck", "hookrun.py"), what])


if __name__ == "__main__":
    main()
'''


def _text(path: str) -> str:
    """A file's text, the handle closed at once (CI fails on a leaked file)."""
    with open(path, encoding="utf-8") as f:
        return f.read()


def old_launcher() -> str:
    """The `deck` command an older Deck wrote (no -P: typed in a project that holds a deck/ folder, it runs that one)."""
    p = shutil.which("deck") if os.name != "nt" and not os.environ.get("DECK_NO_SHIM") else ""
    try:
        return p if p and re.fullmatch(r'#!/bin/sh\nPYTHONPATH="[^\n]*" exec "[^"\n]*" -m deck "\$@"\n', _text(p)) else ""
    except (OSError, ValueError):  # ValueError: a compiled program
        return ""


def renew_launcher() -> None:
    """Write that one as the script above does now; not this user's to write: `deck doctor` goes on saying so."""
    if p := old_launcher():
        new = _text(p).replace('" -m deck "', '" -P -m deck "')
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
        except OSError:
            pass


def repo_url() -> str:
    """Where this Deck came from, as a clone URL any machine can use (no credentials, no local proxy)."""
    try:
        u = subprocess.run(["git", "-C", runner.ROOT, "remote", "get-url", "origin"], capture_output=True, text=True,
                           timeout=10, encoding="utf-8").stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    m = re.search(r"github\.com[:/]+([\w.-]+/[\w.-]+?)(?:\.git)?/?$", u) or re.search(r"/git/([\w.-]+/[\w.-]+?)(?:\.git)?/?$", u)
    return f"https://github.com/{m.group(1)}" if m else re.sub(r"//[^@/]+@", "//", u)


def hook_cmd(event: str) -> str:
    return f'"$(command -v python3 || command -v python)" "$CLAUDE_PROJECT_DIR/.claude/{BOOT}" {event}'


def ours(h) -> bool:
    return MARK in json.dumps(h)


def server() -> dict:
    """The MCP server that boot puts into a repo."""
    return {"command": "python" if os.name == "nt" else "python3", "args": ["${CLAUDE_PROJECT_DIR:-.}/.claude/" + BOOT, "mcp"]}


def put(folder: str, agents_md: bool = True, url: str | None = None) -> str:
    folder = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(folder):
        raise ValueError(f"no folder {folder}")
    cdir = os.path.join(folder, ".claude")
    os.makedirs(cdir, exist_ok=True)
    url = repo_url() if url is None else url
    with open(os.path.join(cdir, BOOT), "w", encoding="utf-8", newline="\n") as f:
        f.write(BOOT_SRC.replace("__REPO__", json.dumps(url)))
    done = [f".claude/{BOOT}"]
    p = os.path.join(cdir, "settings.json")
    cfg = store._read_json(p, None)
    if cfg is None and os.path.isfile(p):
        raise ValueError(f"{p} is not valid JSON; fix it first")
    cfg = cfg or {}
    hk = cfg.setdefault("hooks", {})
    for ev, arg in hooks.EVENTS.items():
        lst = hooks.not_ours(hooks.not_ours(hk.get(ev, []), lambda x: MARK in x))
        lst.append({"hooks": [{"type": "command", "command": hook_cmd(arg),
                               "timeout": 150 if ev == "SessionStart" else 30}]})
        hk[ev] = lst
    en = cfg.setdefault("enabledMcpjsonServers", [])
    if "deck" not in en:
        en.append("deck")
    hooks.write_own(p, cfg)
    done.append(".claude/settings.json")
    m = os.path.join(folder, ".mcp.json")
    mc = store._read_json(m, None)
    if mc is None and os.path.isfile(m):
        raise ValueError(f"{m} is not valid JSON; fix it first")
    mc = mc or {}
    mc.setdefault("mcpServers", {})["deck"] = server()
    hooks.write_own(m, mc)
    done.append(".mcp.json")
    if agents_md:
        _agents(folder, True)
        done.append("AGENTS.md")
    return (f"Deck boots in {folder}: " + ", ".join(done) + ". Commit them: every session in a clone of this repo starts "
            f"with Deck (Deck is cloned from {url or 'DECK_REPO_URL'} where it is missing).")


def _agents(folder: str, put: bool) -> bool:
    p = os.path.join(folder, "AGENTS.md")
    old = _text(p) if os.path.isfile(p) else ""
    new = re.sub(re.escape(AGENTS_START) + r".*?" + re.escape(AGENTS_END) + r"\n?", "", old, flags=re.S)
    if put:
        new = (new.rstrip("\n") + "\n\n" if new.strip() else "") + f"{AGENTS_START}\n{AGENTS_TEXT}{AGENTS_END}\n"
    elif new.strip():
        new = new.rstrip("\n") + "\n"
    if new == old:
        return False
    if not new.strip():
        os.remove(p)
    else:
        with open(p, "w", encoding="utf-8") as f:
            f.write(new)
    return True


def _keep(p: str, data, nothing: tuple) -> None:
    """Write p back without boot's part, or take the file out when boot's part was all it held."""
    if data in nothing:
        os.remove(p)
    else:
        hooks.write_own(p, data)


def remove(folder: str) -> str:
    folder = os.path.abspath(os.path.expanduser(folder))
    out = []
    cdir = os.path.join(folder, ".claude")
    b = os.path.join(cdir, BOOT)
    if os.path.isfile(b):
        os.remove(b)
        out.append(f".claude/{BOOT}")
    m = os.path.join(folder, ".mcp.json")
    mc = store._read_json(m, None)
    servers = mc.get("mcpServers") if isinstance(mc, dict) else None
    server = isinstance(servers, dict) and ours(servers.get("deck", {}))  # boot's own server, not one named deck
    p = os.path.join(cdir, "settings.json")
    cfg = store._read_json(p, None)
    if isinstance(cfg, dict):
        hk, took = cfg.get("hooks"), False
        for ev in list(hk) if isinstance(hk, dict) else []:
            kept = hooks.not_ours(hk[ev], lambda x: MARK in x) if isinstance(hk[ev], list) else hk[ev]
            if kept != hk[ev]:
                took = True
                if kept:
                    hk[ev] = kept
                else:
                    del hk[ev]
        if took and not hk:
            del cfg["hooks"]
        en = cfg.get("enabledMcpjsonServers")
        on = server and isinstance(en, list) and "deck" in en  # boot switched its server on: off with the server
        if on:
            en[:] = [x for x in en if x != "deck"]
            if not en:
                del cfg["enabledMcpjsonServers"]
        if took or on:
            _keep(p, cfg, ({},))
        if took:
            out.append(".claude/settings.json hooks")
    if server:
        del servers["deck"]
        _keep(m, mc, ({}, {"mcpServers": {}}))
        out.append(".mcp.json deck")
    if _agents(folder, False):
        out.append("AGENTS.md section")
    if out:
        try:
            os.rmdir(cdir)  # goes only when nothing is left in it
        except OSError:
            pass
    return ("took out " + ", ".join(out)) if out else "nothing booted here"


def booted(folder: str) -> bool:
    return os.path.isfile(os.path.join(os.path.abspath(os.path.expanduser(folder)), ".claude", BOOT))
