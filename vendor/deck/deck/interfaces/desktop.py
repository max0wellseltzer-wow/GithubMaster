"""The desktop icon: double-click opens the Deck program (deck app).

    deck shortcut      puts a "Deck" icon on the desktop (Windows .lnk, Linux .desktop, Mac .command) that opens the app
    deck open          the browser dashboard instead: start it if it is not running, then open the browser
"""
import os
import socket
import subprocess
import sys
import time
import webbrowser

from deck import own
from deck.base import errlog, store
from deck.run import runner
from deck.interfaces import web

PORT = 8765


def running(port: int = PORT) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _quiet_python() -> str:
    """pythonw.exe on Windows (no black console window), else the normal interpreter."""
    if os.name == "nt":
        w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.isfile(w):
            return w
    return sys.executable


def open_ui(port: int = PORT, worker_every: float = 20) -> str:
    if runner.is_agent():
        raise SystemExit("deck open is the user's: double-click the Deck icon (a Claude session may not start it).")
    url = f"http://127.0.0.1:{port}/?k={web.token()}"
    if not running(port):
        kw = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
        with open(store.path("serve.log"), "a") as log:  # the child keeps its own copy of the handle
            subprocess.Popen(own("deck", "serve", "--port", str(port), "--worker", str(worker_every), exe=_quiet_python()),
                             cwd=runner.ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **kw)
        for _ in range(50):
            if running(port):
                break
            time.sleep(0.1)
        else:
            return f"the dashboard did not start; see {store.path('serve.log')}"
    webbrowser.open(url)
    return url


def desktop_dir() -> str:
    if os.name == "nt":
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout.strip()  # follows OneDrive's moved Desktop
    return os.path.join(os.path.expanduser("~"), "Desktop")


def make_shortcut() -> str:
    desk = desktop_dir()
    os.makedirs(desk, exist_ok=True)
    py, root = _quiet_python(), runner.ROOT
    if os.name == "nt":
        lnk = os.path.join(desk, "Deck.lnk")
        ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
              f"$s.TargetPath='{py}';$s.Arguments='-m deck app';$s.WorkingDirectory='{root}';"
              f"$s.IconLocation='%SystemRoot%\\System32\\imageres.dll,109';$s.Description='Deck dashboard';$s.Save()")
        p = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return lnk if p.returncode == 0 else f"failed: {p.stderr.strip()[:200]}"
    if sys.platform == "darwin":
        f = os.path.join(desk, "Deck.command")
        with open(f, "w") as fh:
            fh.write(f'#!/bin/sh\ncd "{root}" && "{py}" -m deck app\n')
        os.chmod(f, 0o755)
        return f
    body = (f"[Desktop Entry]\nType=Application\nName=Deck\nComment=Deck dashboard\n"
            f"Exec=sh -c 'cd \"{root}\" && \"{py}\" -m deck app'\nIcon=utilities-terminal\nTerminal=false\n")
    out = []
    for d in (desk, os.path.join(os.path.expanduser("~"), ".local", "share", "applications")):
        os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "deck.interfaces.desktop")
        with open(f, "w") as fh:
            fh.write(body)
        os.chmod(f, 0o755)
        out.append(f)
    return " and ".join(out)


def remove_shortcut() -> str:
    gone = []
    for f in (os.path.join(desktop_dir(), n) for n in ("Deck.lnk", "Deck.command", "deck.interfaces.desktop")):
        if os.path.isfile(f):
            os.remove(f)
            gone.append(f)
    app = os.path.join(os.path.expanduser("~"), ".local", "share", "applications", "deck.interfaces.desktop")
    if os.path.isfile(app):
        os.remove(app)
        gone.append(app)
    return ", ".join(gone) or "no shortcut found"


def stop(port: int = PORT) -> str:
    """Stop a background dashboard (the icon starts one that has no window to close)."""
    if not running(port):
        return "dashboard not running"
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/act",
                               data=f"k={web.token()}&a=quit".encode(), method="POST"), timeout=3)
    except Exception as e:  # noqa: BLE001 expected: it may already be gone; running() below decides
        errlog.note("dashboard stop", e, quiet=True)
    time.sleep(0.5)
    return "dashboard stopped" if not running(port) else "still running"

