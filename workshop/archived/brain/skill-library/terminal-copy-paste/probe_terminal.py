"""probe_terminal - which window is this Claude session in, and how does copy/paste work there RIGHT NOW.

Reads facts instead of guessing (Max, 10-19: "figure out how to actually do it before you just make something up"):
  1. the process chain above this script (cmd.exe / claude.exe / WindowsTerminal.exe / explorer.exe ...)
  2. the console defaults in HKCU\\Console (QuickEdit, CtrlKeyShortcutsDisabled, ForceV2, InterceptCopyPaste)
  3. the LIVE input mode of the window (an app such as Claude Code resets it - the registry alone is not the truth)
  4. whether Windows Terminal is installed
and prints a plain verdict: how to copy and how to paste in THIS window, plus whether a fix is worth it.

The live probe attaches to the target console in a child process with piped output: FreeConsole() in the
process that prints would make its own output vanish (seen 10-19: a PowerShell probe printed nothing at all).

    python probe_terminal.py            # verdict for the window this runs in
    python probe_terminal.py --json     # raw facts
    python probe_terminal.py --selftest
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
from ctypes import wintypes

QUICK_EDIT, EXTENDED, MOUSE, VT_INPUT = 0x40, 0x80, 0x10, 0x200
TERMINAL_HOSTS = {"windowsterminal.exe", "openconsole.exe", "wezterm-gui.exe", "alacritty.exe", "mintty.exe",
                  "code.exe", "conemu64.exe", "tabby.exe"}
SHELLS = {"cmd.exe", "powershell.exe", "pwsh.exe", "bash.exe", "claude.exe", "node.exe", "python.exe", "py.exe"}


class PE32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_char * 260)]


def process_table() -> dict:
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    e, table = PE32(), {}
    e.dwSize = ctypes.sizeof(PE32)
    ok = k32.Process32First(snap, ctypes.byref(e))
    while ok:
        table[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile.decode(errors="replace"))
        ok = k32.Process32Next(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return table


def chain(table: dict, pid: int, depth: int = 12) -> list:
    out, seen = [], set()
    while pid in table and pid not in seen and len(out) < depth:
        seen.add(pid)
        parent, name = table[pid]
        out.append((pid, name))
        pid = parent
    return out


def registry() -> dict:
    import winreg
    vals = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Console") as k:
            for n in ("QuickEdit", "CtrlKeyShortcutsDisabled", "ForceV2", "InterceptCopyPaste", "LineSelection"):
                try:
                    vals[n] = winreg.QueryValueEx(k, n)[0]
                except OSError:
                    vals[n] = None
    except OSError:
        pass
    return vals


def _probe_child(pid: int) -> None:
    """Runs in a child with piped stdout: detach, attach to pid's console, read CONIN$ mode."""
    k32 = ctypes.windll.kernel32
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.FreeConsole()
    if not k32.AttachConsole(pid):
        print(json.dumps({"error": f"AttachConsole failed {ctypes.GetLastError()}"}))
        return
    h = k32.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)
    mode = wintypes.DWORD()
    ok = k32.GetConsoleMode(wintypes.HANDLE(h), ctypes.byref(mode))
    k32.FreeConsole()
    print(json.dumps({"mode": mode.value} if ok else {"error": f"GetConsoleMode failed {ctypes.GetLastError()}"}))


def live_mode(pid: int) -> dict:
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--child", str(pid)],
                       capture_output=True, text=True, timeout=30)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (r.stderr or r.stdout or "no output").strip()[:200]}


def wt_installed() -> bool:
    return bool(shutil.which("wt.exe")) or os.path.exists(
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe"))


def pick_owner(ch: list):
    """The process whose console is the window the person sees. Claude's tool shells run in their own hidden
    console (10-19: the nearest cmd.exe read 0x1f7 while Claude's real window read 0x208), so prefer claude.exe,
    else the outermost shell before explorer.exe."""
    named = [(p, n.lower()) for p, n in ch[1:]]
    claude = [p for p, n in named if n == "claude.exe"]
    if claude:
        return claude[-1]
    shells = [p for p, n in named if n in SHELLS]
    return shells[-1] if shells else None


def facts() -> dict:
    t = process_table()
    ch = chain(t, os.getpid())
    names = [n.lower() for _, n in ch]
    host = next((n for n in names if n in TERMINAL_HOSTS), None)
    owner = pick_owner(ch)
    live = live_mode(owner) if owner and not host else {}
    return {"chain": [f"{n} ({p})" for p, n in ch], "terminal_host": host or "classic console (conhost)",
            "registry": registry(), "live": live, "windows_terminal_installed": wt_installed()}


def verdict(f: dict) -> list:
    """Plain steps for the window described by facts f. Pure function, so the selftest can feed it planted facts."""
    host, reg, live = f["terminal_host"], f["registry"], f.get("live", {})
    if host == "windowsterminal.exe" or host == "openconsole.exe":
        return ["You are in Windows Terminal.",
                "Copy: drag the mouse over the text, then press Ctrl+C (with nothing highlighted, Ctrl+C stops Claude).",
                "Paste: press Ctrl+V."]
    if host != "classic console (conhost)":
        return [f"You are in {host}. Use that program's own copy/paste (usually drag, then Ctrl+C or Ctrl+Shift+C; "
                "paste with Ctrl+V or Ctrl+Shift+V)."]
    lines = ["You are in the classic Command Prompt window."]
    ctrl_ok = reg.get("CtrlKeyShortcutsDisabled") in (0, None) and reg.get("ForceV2") in (1, None)
    lines.append("Paste: press Ctrl+V." if ctrl_ok else
                 "Paste: right-click the top bar of the window -> Edit -> Paste (Ctrl+V is switched off here).")
    mode = live.get("mode")
    drag_ok = mode is not None and bool(mode & QUICK_EDIT) and not (mode & MOUSE)
    if drag_ok:
        lines.append("Copy: drag the mouse over the text, then press Enter (or Ctrl+C).")
    else:
        lines += ["Copy (dragging does not select while Claude runs here):",
                  "  1. Right-click the top bar of the window.", "  2. Point at Edit, click Mark.",
                  "  3. Drag over the text.", "  4. Press Enter - it is copied."]
        lines.append("Fix for plain Ctrl+C / Ctrl+V: run setup_terminal.py --apply "
                     + ("(Windows Terminal is already installed - it only makes the shortcut)."
                        if f.get("windows_terminal_installed") else "(installs Windows Terminal + a Desktop shortcut)."))
    return lines


def _selftest() -> bool:
    ok = {}
    base = {"registry": {"CtrlKeyShortcutsDisabled": 0, "ForceV2": 1}, "windows_terminal_installed": True}
    v = verdict({**base, "terminal_host": "classic console (conhost)", "live": {"mode": 0x208}})
    ok["conhost with Claude's live mode 0x208: Mark steps + fix offered, Ctrl+V paste"] = (
        any("Mark" in x for x in v) and any("setup_terminal" in x for x in v) and any(x == "Paste: press Ctrl+V." for x in v))
    v = verdict({**base, "terminal_host": "classic console (conhost)", "live": {"mode": QUICK_EDIT | EXTENDED}})
    ok["conhost with QuickEdit live: drag + Enter, no fix pushed"] = (
        any("drag" in x and "Enter" in x for x in v) and not any("setup_terminal" in x for x in v))
    v = verdict({**base, "registry": {"CtrlKeyShortcutsDisabled": 1}, "terminal_host": "classic console (conhost)",
                 "live": {}})
    ok["Ctrl shortcuts disabled: paste via the Edit menu, unknown live mode treated as no-drag"] = (
        any("Edit -> Paste" in x for x in v) and any("Mark" in x for x in v))
    v = verdict({**base, "terminal_host": "windowsterminal.exe"})
    ok["Windows Terminal: Ctrl+C with selection, Ctrl+V"] = any("Ctrl+C" in x for x in v) and v[-1] == "Paste: press Ctrl+V."
    t = {10: (5, "claude.exe"), 5: (3, "cmd.exe"), 3: (1, "explorer.exe"), 1: (10, "loop.exe")}
    ch = [(9, "python.exe"), (8, "powershell.exe"), (7, "cmd.exe"), (6, "claude.exe"), (5, "cmd.exe"), (4, "explorer.exe")]
    ok["owner is claude.exe, not the nearest (hidden) tool shell"] = pick_owner(ch) == 6
    ok["without claude.exe the outermost shell owns the window"] = pick_owner(
        [(9, "python.exe"), (7, "cmd.exe"), (5, "powershell.exe"), (4, "explorer.exe")]) == 5
    ok["process chain stops on a cycle"] = [n for _, n in chain(t, 10)] == ["claude.exe", "cmd.exe", "explorer.exe", "loop.exe"]
    if sys.platform == "win32":
        f = facts()
        ok["real probe returns a chain and a host"] = bool(f["chain"]) and bool(f["terminal_host"])
        print("  real:", f["terminal_host"], f.get("live"), "| chain:", " <- ".join(f["chain"][:5]))
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if argv[:1] == ["--child"]:
        _probe_child(int(argv[1]))
        return 0
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    f = facts()
    if "--json" in argv:
        print(json.dumps(f, indent=2))
        return 0
    print("Window chain:", " <- ".join(f["chain"]))
    print("Live input mode:", hex(f["live"]["mode"]) if "mode" in f.get("live", {}) else f.get("live") or "n/a")
    print()
    print("\n".join(verdict(f)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
