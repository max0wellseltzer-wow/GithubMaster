"""Fresh starts: a retired session's brief, saved and opened as a new Claude session in the same folder.

`deck retire SID --restart` writes DECK_HOME/fresh/<sid>.md and a launcher next to it, then opens a terminal that
runs `claude` with that text as the first prompt. A session that ran in the Claude desktop app gets its successor
there instead (launch_app: claude://code/new, the opener prefilled; the app asks Max to confirm the folder and
press Enter). Desktop only: a cloud session's fresh start is pasted by hand.
"""
import os
import shlex
import shutil
import subprocess
import sys
import urllib.parse

from deck.base import store


def save(sid: str, text: str, cwd: str, model: str = "", effort: str = "", inline: bool = False) -> tuple:
    d = os.path.join(store.home(), "fresh")
    os.makedirs(d, exist_ok=True)
    md = os.path.join(d, f"{sid[:8]}.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(text)
    cwd = cwd if cwd and os.path.isdir(cwd) else os.path.expanduser("~")
    # The first prompt only points at the file: no brief text ever passes through shell quoting.
    first = f"Read {md} and continue the work from it."
    if inline and len(text) <= 2000:  # the opener dial: the card itself, saving the Read turn
        first = text + "\n\nContinue the work from this card."
    if os.name == "nt":
        def q(x: str) -> str:  # PowerShell single-quoted literal; it also ends on the curly single quotes
            for c in ("'", "\u2018", "\u2019", "\u201a", "\u201b"):
                x = x.replace(c, c + c)
            return "'" + x + "'"
        run = os.path.join(d, f"{sid[:8]}.ps1")
        flags = "".join(f" {k} {q(v)}" for k, v in (("--model", model), ("--effort", effort)) if v)
        body = f"Set-Location -LiteralPath {q(cwd)}\r\n& claude{flags} {q(first)}\r\n"
    else:
        run = os.path.join(d, f"{sid[:8]}.sh")
        flags = "".join(f" {k} {shlex.quote(v)}" for k, v in (("--model", model), ("--effort", effort)) if v)
        body = f"#!/bin/sh\ncd {shlex.quote(cwd)} || exit 1\nexec claude{flags} {shlex.quote(first)}\n"
    with open(run, "w", encoding="utf-8") as f:
        f.write(body)
    if os.name != "nt":
        os.chmod(run, 0o700)
    return md, run


def opener(run: str) -> list:
    """The command that opens a new terminal running the launcher, or [] when this machine has none."""
    if os.name == "nt":
        return ["cmd", "/c", "start", "", "powershell", "-NoExit", "-ExecutionPolicy", "Bypass", "-File", run]
    if sys.platform == "darwin":
        return ["open", "-a", "Terminal", run]
    for term, flag in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"), ("konsole", "-e"), ("xterm", "-e")):
        if shutil.which(term):
            return [term, flag, run]
    return []


def launch(run: str) -> str:
    if os.environ.get("DECK_NO_LAUNCH"):
        return f"not opened (DECK_NO_LAUNCH); run it yourself: {run}"
    cmd = opener(run)
    if not cmd:
        return f"no terminal found to open; run it yourself: {run}"
    if not shutil.which("claude"):
        return f"claude is not on PATH; install Claude Code, then run: {run}"
    kw = {"start_new_session": True} if os.name != "nt" else {}
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    return "a fresh session is opening in a new window"


def app_link(md: str, cwd: str) -> str:
    """A new Code session in the Claude desktop app, in cwd, its first prompt prefilled. The card itself arrives by
    the SessionStart hook; the prompt names the file too, so it works without the hook."""
    q = urllib.parse.urlencode({"q": f"Continue from the Deck handoff ({md}).",
                                **({"folder": cwd} if cwd and os.path.isdir(cwd) else {})}, quote_via=urllib.parse.quote)
    return "claude://code/new?" + q


def launch_app(md: str, cwd: str) -> str:
    if os.environ.get("DECK_NO_LAUNCH"):
        return f"not opened (DECK_NO_LAUNCH); open it yourself: {app_link(md, cwd)}"
    url = app_link(md, cwd)
    try:
        if os.name == "nt":
            os.startfile(url)  # noqa: S606 no shell: the & in the link is not a command separator
        else:
            opener = "open" if sys.platform == "darwin" else shutil.which("xdg-open")
            if not opener:
                return f"no link opener here; open it yourself: {url}"
            subprocess.Popen([opener, url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as e:
        return f"the Claude app did not open ({e}); open it yourself: {url}"
    return "a fresh session is opening in the Claude app (press Enter there)"
