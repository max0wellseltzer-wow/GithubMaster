"""idle_sweep - what is eating this PC's RAM, which of it is idle, and what closing each would free.

Takes two tasklist samples a few seconds apart, groups processes (MT5 terminal, MetaEditor, Claude sessions, node /
MCP helpers, python, browsers, other apps), marks a process IDLE when it used no CPU between the samples, and maps
each claude.exe PID to its session through ~/.claude/sessions/<pid>.json (a claude.exe with no file is an ORPHAN:
its session ended or crashed). Prints free RAM, then per group: MB, idle count, and how to close it by hand.

It never closes anything. MT5 and MetaEditor are listed but closed only on Max's word (his rule: never switch off
MT5, MetaEditor or MCP features unless he says so). A Claude session closes only after session-undertaker says CLOSE.

    python idle_sweep.py [--gap 4]
    python idle_sweep.py --selftest
Stdlib only (ctypes for free RAM). Windows.
"""
from __future__ import annotations

import csv
import ctypes
import io
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

SESSIONS = Path.home() / ".claude" / "sessions"
GROUPS = [  # (group, image names, how to close, protected)
    ("MT5 terminal", {"terminal64.exe", "terminal.exe"}, "MT5: File > Exit (only if Max says so)", True),
    ("MetaEditor", {"metaeditor64.exe", "metaeditor.exe"}, "MetaEditor: File > Exit (only if Max says so)", True),
    ("Claude sessions", {"claude.exe"}, "type /exit in that session's window, after session-undertaker says CLOSE", False),
    ("node / MCP helpers", {"node.exe"}, "they close with the Claude session that started them", False),
    ("python", {"python.exe", "pythonw.exe"}, "check what it runs first (a backtest or harvest may be mid-job)", False),
    ("browsers", {"brave.exe", "chrome.exe", "msedge.exe", "firefox.exe"}, "close unused tabs; each tab is a process", False),
    ("ChatGPT", {"chatgpt.exe"}, "right-click its tray icon > Quit", False),
]
SYSTEM = {"msmpeng.exe", "memory compression", "system", "svchost.exe", "explorer.exe", "csrss.exe", "dwm.exe",
          "lsass.exe", "services.exe", "wininit.exe", "winlogon.exe", "smss.exe", "registry", "secure system"}


def parse_tasklist(text: str) -> dict:
    """pid -> (image, MB, cpu_seconds, title)."""
    out = {}
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 9 or r[0] == "Image Name" or not r[1].isdigit():
            continue
        mb = int("".join(ch for ch in r[4] if ch.isdigit()) or 0) // 1024
        h, m, s = (int(x) for x in r[7].split(":")) if r[7].count(":") == 2 else (0, 0, 0)
        out[int(r[1])] = (r[0], mb, h * 3600 + m * 60 + s, r[8])
    return out


def sample() -> dict:
    r = subprocess.run(["tasklist", "/v", "/fo", "csv"], capture_output=True, text=True, errors="replace")
    return parse_tasklist(r.stdout)


def free_mb() -> tuple:
    class MS(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                    ("avail", ctypes.c_ulonglong), ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong),
                    ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("ave", ctypes.c_ulonglong)]
    m = MS()
    m.len = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail // 2**20, m.total // 2**20


def session_map(folder: Path) -> dict:
    out = {}
    for f in folder.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out[int(d["pid"])] = (d.get("sessionId", "")[:8], d.get("cwd", ""), d.get("name", ""))
        except (OSError, ValueError, KeyError):
            continue
    return out


def group_of(image: str):
    low = image.lower()
    for g, names, how, prot in GROUPS:
        if low in names:
            return g, how, prot
    return (None, None, False) if low in SYSTEM else ("other apps", "close it from its window if unused", False)


def report(a: dict, b: dict, sess: dict) -> list:
    groups = defaultdict(list)
    for pid, (img, mb, cpu, title) in b.items():
        g, how, prot = group_of(img)
        if not g:
            continue
        idle = pid in a and a[pid][2] == cpu
        note = ""
        if img.lower() == "claude.exe":
            note = ("session %s %s" % sess[pid][:2]) if pid in sess else \
                "ORPHAN (no session file)" if mb >= 30 else "no session file (likely a helper child)"
        groups[g].append((mb, pid, img, idle, note))
    lines = []
    for g, rows in sorted(groups.items(), key=lambda kv: -sum(r[0] for r in kv[1])):
        _, how, prot = group_of(rows[0][2])
        tot, idle_mb = sum(r[0] for r in rows), sum(r[0] for r in rows if r[3])
        lines.append(f"{g:<20} {tot:>6} MB  {sum(r[3] for r in rows)}/{len(rows)} idle ({idle_mb} MB)"
                     f"{'  PROTECTED' if prot else ''}\n    how: {how}")
        for mb, pid, img, idle, note in sorted(rows, reverse=True)[:6]:
            if mb >= 20 or note:
                lines.append(f"    {mb:>6} MB  pid {pid:<6} {'IDLE' if idle else 'busy'}  {img} {note}")
    return lines


def _selftest() -> bool:
    import tempfile
    ok = {}
    hdr = '"Image Name","PID","Session Name","Session#","Mem Usage","Status","User Name","CPU Time","Window Title"\n'
    t1 = hdr + ('"claude.exe","10","Console","1","204,800 K","Running","u","0:00:10","N/A"\n'
                '"claude.exe","11","Console","1","102,400 K","Running","u","0:01:00","N/A"\n'
                '"claude.exe","12","Console","1","5,000 K","Running","u","0:00:00","N/A"\n'
                '"terminal64.exe","20","Console","1","307,200 K","Running","u","0:05:00","MT5"\n'
                '"svchost.exe","30","Services","0","50,000 K","Running","u","0:00:01","N/A"\n')
    t2 = t1.replace('"0:00:10"', '"0:00:12"')
    a, b = parse_tasklist(t1), parse_tasklist(t2)
    ok["MB and CPU parsed"] = b[10][1] == 200 and b[10][2] == 12
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "10.json").write_text(json.dumps({"pid": 10, "sessionId": "22b0013f-x", "cwd": "C:\\Users\\Max"}),
                                          encoding="utf-8")
        out = "\n".join(report(a, b, session_map(Path(td))))
    ok["busy session mapped to its id"] = "busy  claude.exe session 22b0013f" in out
    ok["claude with no session file is ORPHAN, idle"] = "IDLE  claude.exe ORPHAN" in out
    ok["tiny claude.exe is a helper, not ORPHAN"] = "pid 12     IDLE  claude.exe no session file (likely" in out
    ok["MT5 is PROTECTED"] = "MT5 terminal" in out and "PROTECTED" in out
    ok["system processes left out"] = "svchost" not in out
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    gap = float(argv[argv.index("--gap") + 1]) if "--gap" in argv else 4
    a = sample()
    time.sleep(gap)
    b = sample()
    free, total = free_mb()
    print(f"free RAM {free} MB of {total} MB")
    print("\n".join(report(a, b, session_map(SESSIONS))))
    print("Nothing was closed. MT5/MetaEditor: only on Max's word. Claude sessions: run session-undertaker first.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
