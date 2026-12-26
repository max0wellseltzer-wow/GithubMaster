"""live_windows - list the windows a running program has open right now, before writing click-steps about it.

Saved settings, profile files and memory say what was open once; this reads the live window list (read-only, user32
calls only, nothing is clicked or sent). One TOP line per visible top-level window of the program, then one line per
child window that has a title:
  TOP min=False max=True [MetaQuotes::MetaTrader::5.00] 0000000 - Broker-Demo: Demo Account
    child vis=True min=False max=False [Afx:ControlBar:...] Navigator
and a count line. min=True on a TOP line means the window is minimized to the taskbar. Exit 2 if the program has no
visible window (or is not running).

    python live_windows.py terminal64      # process name, with or without .exe
    python live_windows.py --selftest
"""
from __future__ import annotations

import ctypes
import ntpath
import os
import sys

if os.name == "nt":
    from ctypes import wintypes

    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _api():
    u = ctypes.WinDLL("user32", use_last_error=True)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    u.EnumWindows.argtypes = [PROC, wintypes.LPARAM]
    u.EnumChildWindows.argtypes = [wintypes.HWND, PROC, wintypes.LPARAM]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    for f in (u.GetWindowTextW, u.GetClassNameW):
        f.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    for f in (u.IsWindowVisible, u.IsIconic, u.IsZoomed):
        f.argtypes = [wintypes.HWND]
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                             ctypes.POINTER(wintypes.DWORD)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    return u, k


def _norm(name: str) -> str:
    # ntpath, not os.path: image names are Windows paths, and posixpath does not split on a backslash
    name = ntpath.basename(name).lower()
    return name if name.endswith(".exe") else name + ".exe"


def _exe(k, pid: int, cache: dict) -> str:
    if pid not in cache:
        name = ""
        hp = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if hp:
            buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
            if k.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n)):
                name = _norm(buf.value)
            k.CloseHandle(hp)
        cache[pid] = name
    return cache[pid]


def windows(name: str) -> list[dict]:
    want, (u, k), cache, rows = _norm(name), _api(), {}, []

    def text(fn, h) -> str:
        buf = ctypes.create_unicode_buffer(512)
        fn(h, buf, 512)
        return buf.value

    def info(h, top: bool) -> dict:
        return {"top": top, "vis": bool(u.IsWindowVisible(h)), "min": bool(u.IsIconic(h)),
                "max": bool(u.IsZoomed(h)), "cls": text(u.GetClassNameW, h), "title": text(u.GetWindowTextW, h)}

    def on_child(h, _):
        r = info(h, False)
        if r["title"]:
            rows.append(r)
        return True

    child_cb = PROC(on_child)

    def on_top(h, _):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u.IsWindowVisible(h) and _exe(k, pid.value, cache) == want:
            rows.append(info(h, True))
            u.EnumChildWindows(h, child_cb, 0)
        return True

    u.EnumWindows(PROC(on_top), 0)
    return rows


def fmt(rows: list[dict]) -> list[str]:
    out = [f"TOP min={r['min']} max={r['max']} [{r['cls']}] {r['title']}" if r["top"] else
           f"  child vis={r['vis']} min={r['min']} max={r['max']} [{r['cls']}] {r['title']}" for r in rows]
    tops = sum(r["top"] for r in rows)
    vis = sum(1 for r in rows if not r["top"] and r["vis"])
    return out + [f"windows={tops} titled_children={len(rows) - tops} visible_children={vis}"]


# The shape MT5 had on 2026-10-26 (session 22b0013f) when the steps said "close the 16 charts": side panels only.
MT5_10_26 = [{"top": True, "vis": True, "min": False, "max": True, "cls": "MetaQuotes::MetaTrader::5.00",
              "title": "0000000 - Broker-Demo"}] + [
    {"top": False, "vis": t != "Data Window", "min": False, "max": False, "cls": "Afx:ControlBar", "title": t}
    for t in ("Data Window", "Navigator", "Market Watch", "Toolbox")]


def _selftest() -> bool:
    ok = {}
    lines = fmt(MT5_10_26)
    ok["the 10-26 MT5 shape prints 1 window, 4 titled children, 3 visible, and no chart"] = (
        lines[-1] == "windows=1 titled_children=4 visible_children=3" and "TOP min=False" in lines[0]
        and "vis=False" in lines[1] and not any("," in ln.split("] ", 1)[-1] for ln in lines[1:-1]))
    ok["terminal64, Terminal64.exe and a full path name the same program"] = (
        _norm("terminal64") == _norm("Terminal64.EXE") == _norm(r"C:\Program Files\MT5\terminal64.exe"))
    if os.name != "nt":
        print("SKIP live checks: not Windows")
    else:
        ok["live: explorer's taskbar (Shell_TrayWnd) is listed"] = any(
            r["top"] and r["cls"] == "Shell_TrayWnd" for r in windows("explorer"))
        ok["live: a program that is not running lists nothing"] = windows("no-such-program-354b") == []
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if os.name != "nt":
        print("live_windows reads Windows' own window list: it runs on Windows only")
        return 2
    rows = windows(argv[0])
    for line in fmt(rows):
        print(line)
    return 0 if rows else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
