"""Toasts for the moments Max wants to know: a session put on hold, Claude waiting for approval, a session reborn, a task
finished. Fire and forget: a detached process, so no hook ever waits for it, and a failure is silent.

Windows: a toast through PowerShell and Windows.UI.Notifications (nothing to install). Linux: notify-send when it is on
PATH. Other systems: nothing. Off: config notify false (`deck notify off`); `deck notify test` sends one.

Reaching the phone is not done here. With Remote Control on (config remote_control, see README), Claude itself pushes
to the phone when a task finishes or a decision is needed. Max sets that in /config ("Push when Claude decides",
"Push when actions required"). Deck has no API for it.
"""
import base64
import os
import shutil
import subprocess

from deck.base import store

APP = "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe"  # Windows PowerShell's own AppId


def enabled() -> bool:
    return store.config().get("notify", True) is not False


def _quote(text: str) -> str:
    """A PowerShell single-quoted string: nothing inside is expanded."""
    return "'" + str(text).replace("'", "''").replace("‘", "‘‘").replace("’", "’’") + "'"


def toast_script(title: str, body: str) -> str:
    return (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
        "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
        "[Windows.UI.Notifications.ToastTemplateType]::ToastText02)\n"
        "$x = $t.GetElementsByTagName('text')\n"
        f"$x.Item(0).AppendChild($t.CreateTextNode({_quote(title)})) | Out-Null\n"
        f"$x.Item(1).AppendChild($t.CreateTextNode({_quote(body)})) | Out-Null\n"
        "$n = [Windows.UI.Notifications.ToastNotification]::new($t)\n"
        f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{APP}').Show($n)\n")


def nt_command(title: str, body: str) -> list:
    """Windows: powershell with the script encoded (no quoting left for the shell to get wrong)."""
    enc = base64.b64encode(toast_script(title, body).encode("utf-16-le")).decode("ascii")
    return ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand", enc]


def command(title: str, body: str) -> list:
    if os.name == "nt":
        return nt_command(title, body)
    if shutil.which("notify-send"):
        return ["notify-send", title, body]
    return []


def send(title: str, body: str) -> bool:
    """Start the toast and return at once. False when off, or when this machine has no way to show one."""
    if not enabled() or os.environ.get("DECK_NO_NOTIFY"):
        return False
    cmd = command(title, body)
    if not cmd:
        return False
    kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x08000000 | 0x00000008}
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    except OSError:
        return False
    return True
