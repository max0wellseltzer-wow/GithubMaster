"""gray-goo-guard: find code that copies itself, spawns itself or installs itself, and count byte-identical copies.

python gray_goo_guard.py ROOT [--cap 2] [--json]
python gray_goo_guard.py --selftest

Scans *.py *.ps1 *.bat *.cmd *.sh under ROOT (read-only). A line ending in the marker  gray-goo: allow  is skipped.
Kinds:
  SELF-COPY   a copy/write call on a line that names the file's own path (__file__, sys.argv[0], $PSCommandPath, %~f0, $0)  # gray-goo: allow
  SELF-SPAWN  a process launch that runs the file's own path
  INSTALL     scheduler / hook / autostart / skill-folder installation (schtasks, Register-ScheduledTask, crontab,  # gray-goo: allow
              Startup folder, Run registry key, settings.json hooks, writing into .claude/skills)
  OVER-CAP    more than --cap byte-identical copies of one tool file (CRLF-blind) in different folders
Verdict KILL (exit 2) on any SELF-COPY or OVER-CAP; REVIEW (exit 1) when only INSTALL or SELF-SPAWN lines were seen
(guards that merely name scheduler commands, selftests that re-run their own CLI); CLEAN (exit 0).
"""
import argparse, hashlib, json, re, sys, tempfile
from pathlib import Path

EXTS = {".py", ".ps1", ".bat", ".cmd", ".sh"}
MARK = "gray-goo: allow"
SELF = r"(__file__|sys\.argv\[0\]|\$PSCommandPath|\$MyInvocation|%~f?0|\$0\b|\$\{BASH_SOURCE)"  # gray-goo: allow
RULES = [  # gray-goo: allow
    ("SELF-COPY", re.compile(r"(copy|copyfile|copy2|copytree|write_bytes|write_text|Copy-Item|\bcp\b|\bxcopy\b|\brobocopy\b)\b.*" + SELF + r"|" + SELF + r".*(copy|copyfile|copy2|copytree|Copy-Item|\bcp\b)", re.I)),  # gray-goo: allow
    ("SELF-SPAWN", re.compile(r"(subprocess\.\w+|Popen|os\.system|os\.exec\w*|os\.spawn\w*|Start-Process)\b.*" + SELF, re.I)),  # gray-goo: allow
    ("INSTALL", re.compile(r"schtasks|Register-ScheduledTask|New-ScheduledTask|crontab|\\Start Menu\\Programs\\Startup|CurrentVersion\\Run|"  # gray-goo: allow
                           r"[\"']hooks[\"']\s*[:\]]|PreToolUse|PostToolUse|\.claude[\\/]+skills[\\/]", re.I)),  # gray-goo: allow
]


def files(root):
    for p in sorted(Path(root).rglob("*")):
        if p.is_file() and p.suffix.lower() in EXTS and "__pycache__" not in p.parts:
            yield p


def verdict(finds):
    kinds = {x["kind"] for x in finds}
    return "KILL" if kinds & {"SELF-COPY", "OVER-CAP"} else "REVIEW" if kinds else "CLEAN"


def scan(root, cap=2):
    root = Path(root)
    finds, hashes = [], {}
    for p in files(root):
        b = p.read_bytes()
        hashes.setdefault(hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest(), []).append(p)
        for n, ln in enumerate(b.decode("utf-8", "replace").splitlines(), 1):
            if MARK in ln:
                continue
            for kind, rx in RULES:
                if rx.search(ln):
                    finds.append({"kind": kind, "file": p.relative_to(root).as_posix(), "line": n, "text": ln.strip()[:120]})
                    break
    for h, ps in hashes.items():
        dirs = {q.parent for q in ps}
        if len(dirs) > cap:
            finds.append({"kind": "OVER-CAP", "file": ps[0].name, "line": 0,
                          "text": f"{len(dirs)} identical copies (cap {cap}): " + ", ".join(q.relative_to(root).as_posix() for q in ps[:6])})
    return finds


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for n in ("clean", "copier", "spawner", "installer", "ps", "allowed"):
            (d / n).mkdir()
        (d / "clean" / "t.py").write_text("import shutil\nshutil.copy('a.csv', 'b.csv')\nprint(__file__)\n", encoding="utf-8")  # gray-goo: allow
        (d / "copier" / "t.py").write_text("import shutil\nshutil.copy(__file__, dest)\n", encoding="utf-8")  # gray-goo: allow
        (d / "spawner" / "t.py").write_text("import subprocess, sys\nsubprocess.Popen([sys.executable, __file__])\n", encoding="utf-8")  # gray-goo: allow
        (d / "installer" / "t.py").write_text("os.system('schtasks /Create /TN x')\n", encoding="utf-8")  # gray-goo: allow
        (d / "ps" / "t.ps1").write_text("Copy-Item $PSCommandPath $env:TEMP\\x.ps1\r\n", encoding="utf-8")  # gray-goo: allow
        (d / "allowed" / "t.py").write_text("doc = 'how crontab works'  # " + "gray-goo: allow\n", encoding="utf-8")
        for i in range(4):
            (d / f"dup{i}").mkdir()
            (d / f"dup{i}" / "same.py").write_bytes(b"X = 1\r\n" if i % 2 else b"X = 1\n")
        f = scan(d, cap=2)
        kinds = {(x["kind"], x["file"].split("/")[0]) for x in f}
        check("plain data copy + reading __file__ on another line is clean", not any(k[1] == "clean" for k in kinds))  # gray-goo: allow
        check("shutil.copy(__file__) is SELF-COPY", ("SELF-COPY", "copier") in kinds)  # gray-goo: allow
        check("Popen of own file is SELF-SPAWN", ("SELF-SPAWN", "spawner") in kinds)
        check("schtasks is INSTALL", ("INSTALL", "installer") in kinds)  # gray-goo: allow
        check("Copy-Item $PSCommandPath is SELF-COPY", ("SELF-COPY", "ps") in kinds)  # gray-goo: allow
        check("allow marker suppresses", not any(k[1] == "allowed" for k in kinds))
        check("4 CRLF-blind identical copies exceed cap 2", any(x["kind"] == "OVER-CAP" and "4 identical" in x["text"] for x in f))
        check("cap 4 allows them", not any(x["kind"] == "OVER-CAP" for x in scan(d, cap=4)))
        check("the guard does not flag itself", not scan(Path(__file__).parent, cap=99))
        check("verdict ladder KILL / REVIEW / CLEAN", verdict(f) == "KILL" and verdict([{"kind": "INSTALL"}]) == "REVIEW" and verdict([]) == "CLEAN")
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?")
    ap.add_argument("--cap", type=int, default=2)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.root:
        ap.error("ROOT is required")
    f = scan(a.root, a.cap)
    if a.json:
        print(json.dumps(f, indent=1))
    else:
        for x in f:
            print(f"{x['kind']:<10} {x['file']}:{x['line']}  {x['text']}")
        print(f"{len(f)} finding(s); VERDICT {verdict(f)}")
    return {"KILL": 2, "REVIEW": 1, "CLEAN": 0}[verdict(f)]


if __name__ == "__main__":
    sys.exit(main())
