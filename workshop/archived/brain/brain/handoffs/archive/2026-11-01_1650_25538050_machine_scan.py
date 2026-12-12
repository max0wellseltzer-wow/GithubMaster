"""Whole-computer search for documents that work as harnesses, judged by content. Only reads; writes one results file here.
C:/Users/Max/Private is never walked or opened."""
import ctypes
import hashlib
import json
import os
import re
import string
import sys
import time
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
OUT = HERE / "machine_scan.jsonl"
PRIVATE = os.path.normcase(os.path.realpath(r"C:\Users\Max\Private"))
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "site-packages", "windows", "program files", "program files (x86)",
        "programdata", "$recycle.bin", "system volume information", "appdata", "recovery", "perflogs", "msocache", "paste-cache",
        "file-history", "session-env", "shell-snapshots", "cache", "dist", "build", ".cache", "lib", "include", "dev-mods",
        "plugin-cache-backup-2026-10-27", "harnesses", "mb_base", "mb_new", "mb_live", "pty"}
EXTS = {".md", ".txt", ".mdc", ".rules", ".prompt", ".cursorrules", ".toml"}
NAMES = re.compile(r"^(claude|agents|gemini|\.?cursorrules|\.?windsurfrules|copilot-instructions|conventions)(\.[a-z]+)?$", re.I)
STRONG = re.compile(
    r"standing orders?|until (it is |they are )?(revoked|released)|until the user (explicitly )?(revokes|releases)|for (the rest|the remainder) of (this|the) (session|conversation|chat)"
    r"|for this entire (session|conversation)|you are now (operating|loading|in)\b|permanent operating|operating (system|protocol) for|apply to every (response|reply)"
    r"|(every|each) (response|reply|turn) (must|should|begins?|starts?|ends?)|\bat the start of every (response|reply)|(begin|start|end) every (response|reply)"
    r"|paste (this|the) whole file|feed (this|it)? ?whole|activation (prompt|packet|protocol|confirmation)|custom instructions|system prompt\b", re.I)
RULES = re.compile(r"\b(always|never|must not|do not|don't|you must|no exceptions?)\b", re.I)
SECOND = re.compile(r"\b(you|your)\b", re.I)


def drives():
    bits = ctypes.windll.kernel32.GetLogicalDrives()
    return [f"{c}:\\" for i, c in enumerate(string.ascii_uppercase) if bits >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(f"{c}:\\") == 3]


def blocked(path):
    n = os.path.normcase(os.path.realpath(path))
    return n == PRIVATE or n.startswith(PRIVATE + os.sep)


class Mem(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("x", ctypes.c_ulonglong)]


def free_mb():
    m = Mem()
    m.len = ctypes.sizeof(Mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail // (1024 * 1024)


k32 = ctypes.windll.kernel32
k32.GetCurrentProcess.restype = ctypes.c_void_p
k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
assert k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00100000)  # background mode: low CPU, disk and memory priority
seen = {}
walked = opened = waits = 0
with open(OUT, "w", encoding="utf-8") as o:
    for root in drives():
        for here, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP and not blocked(os.path.join(here, d))]
            walked += 1
            while free_mb() < 350:
                waits += 1
                time.sleep(30)
            for f in files:
                p = os.path.join(here, f)
                ext = os.path.splitext(f)[1].lower()
                if ext not in EXTS and not NAMES.match(f):
                    continue
                try:
                    if blocked(p):
                        continue
                    size = os.path.getsize(p)
                    if size < 200 or size > 400_000:
                        continue
                    with open(p, encoding="utf-8", errors="replace") as h:
                        text = h.read()
                    mtime = os.path.getmtime(p)
                except OSError:
                    continue
                opened += 1
                head = text[:8000]
                strong = len(STRONG.findall(head))
                rules = len(RULES.findall(head))
                you = len(SECOND.findall(head))
                named = bool(NAMES.match(f))
                skill = f.upper() == "SKILL.MD"
                if not (named or strong >= 1 or (rules >= 6 and you >= 10)):
                    continue
                digest = hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8", "replace")).hexdigest()[:16]
                dupe = digest in seen
                seen.setdefault(digest, p)
                snip = re.sub(r"\s+", " ", re.sub(r"[=\-#*_`]{2,}", " ", re.sub(r"^---\n.*?\n---\n", "", text.replace("\r\n", "\n"), flags=re.S))).strip()[:260]
                o.write(json.dumps({"p": p.replace("\\", "/"), "n": size, "m": int(mtime), "h": digest, "dupe": dupe, "strong": strong, "rules": rules, "you": you, "named": named, "skill": skill, "s": snip}, ensure_ascii=False) + "\n")
print("waits for memory", waits, "drives", drives(), "folders", walked, "text files opened", opened, "distinct candidates", len(seen))
rows = [json.loads(x) for x in open(OUT, encoding="utf-8")]
top = Counter("/".join(r["p"].split("/")[:3]) for r in rows if not r["dupe"])
print(top.most_common(30))
