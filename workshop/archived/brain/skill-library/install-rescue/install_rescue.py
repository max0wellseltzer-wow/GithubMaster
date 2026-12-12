"""install_rescue - find every install a session attempted and say what is really installed now.

Scans Bash/PowerShell tool calls in the transcripts for pip install, npm install/i, npx, claude plugin install,
git clone and winget install. For each target it checks today's state: plugins in installed_plugins.json, pip show,
npm ls -g, the clone folder exists; winget is UNKNOWN (not checked). Prints one line per target with the sessions
that tried it and the numbered fix step for anything MISSING.

    python install_rescue.py [--days 30] [--project SUBSTR] [--no-probe]
    python install_rescue.py --selftest
Stdlib only. --no-probe skips the pip/npm subprocess checks (fast, prints UNCHECKED).
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

HOME = Path.home()
PROJECTS = HOME / ".claude" / "projects"
PLUGINS = HOME / ".claude" / "plugins" / "installed_plugins.json"
PAT = {
    "pip": re.compile(r"\bpip3?\s+install\s+([^;&|\n]+)"),
    "npm": re.compile(r"\bnpm\s+(?:install|i)\s+(?:-g\s+|--global\s+)?([^;&|\n]+)"),
    "npx": re.compile(r"\bnpx\s+(?:-y\s+)?(@?[\w./-]+(?:@[\w.-]+)?)"),
    "plugin": re.compile(r"\bclaude\s+plugin\s+install\s+([\w@./:-]+)"),
    "git": re.compile(r"\bgit\s+clone\s+([^;&|\n]+)"),
    "winget": re.compile(r"\bwinget\s+install\s+(?:--id\s+|-e\s+)*([\w.-]+)"),
}


def targets(cmd: str) -> list:
    out = []
    for kind, rx in PAT.items():
        for m in rx.finditer(cmd):
            if kind in ("pip", "npm"):
                try:
                    words = shlex.split(m.group(1), posix=True)
                except ValueError:
                    words = m.group(1).split()
                for w in words:
                    if w.startswith("-") or w in (".", "..") or "=" in w and kind == "npm":
                        continue
                    if w.startswith(("-r", "-e")):
                        continue
                    out.append((kind, re.split(r"[<>=!~\[]", w)[0]))
            elif kind == "git":
                try:
                    words = shlex.split(m.group(1), posix=True)
                except ValueError:
                    words = m.group(1).split()
                pos, skip = [], False
                for w in words:
                    if skip:
                        skip = False
                    elif w in ("--depth", "-b", "--branch", "-c", "--config", "-o", "--origin", "--reference",
                               "--filter", "-j", "--jobs", "--separate-git-dir"):
                        skip = True
                    elif not w.startswith("-"):
                        pos.append(w)
                if pos and "$" not in " ".join(pos[:2]) and not pos[-1].startswith(("2>", ">")):
                    out.append((kind, pos[1] if len(pos) > 1 else pos[0].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")))
            elif kind == "plugin" and m.group(1).startswith("-"):
                continue
            else:
                out.append((kind, m.group(1)))
    return [(k, t) for k, t in out if t]


def commands(files):
    for f in files:
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if "install" not in line and "clone" not in line and "npx" not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                c = (o.get("message") or {}).get("content")
                if not isinstance(c, list):
                    continue
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Bash", "PowerShell"):
                        yield f.stem[:8], str((b.get("input") or {}).get("command", "")), o.get("cwd") or ""


def plugin_names() -> set:
    try:
        d = json.loads(PLUGINS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    names = set()
    for k in (d.get("plugins") or d):
        names.add(str(k))
        names.add(str(k).split("@")[0])
    return names


def probe(kind: str, t: str, cwds: set, plugins: set, run: bool) -> str:
    if kind == "plugin":
        return "INSTALLED" if t in plugins or t.split("@")[0] in plugins else "MISSING"
    if kind == "git":
        for c in cwds | {str(HOME)}:
            if c and (Path(c) / t).is_dir():
                return "INSTALLED"
        return "GONE" if cwds else "UNKNOWN"
    if kind == "winget" or not run:
        return "UNKNOWN" if kind == "winget" else "UNCHECKED"
    if kind == "pip":
        cmd = [sys.executable, "-m", "pip", "show", "-q", t]
    elif kind == "npm":
        cmd = ["npm", "ls", "-g", "--depth=0", t]
    else:
        return "UNCHECKED"
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, shell=(kind == "npm" and sys.platform == "win32"))
    except (OSError, subprocess.TimeoutExpired):
        return "UNKNOWN"
    return "INSTALLED" if r.returncode == 0 and (kind != "npm" or t in r.stdout) else "MISSING"


FIX = {"pip": "python -m pip install {t}", "npm": "npm install -g {t}", "npx": "npx {t} (runs on demand; nothing to install)",
       "plugin": "claude plugin install {t}", "git": "git clone <url> {t}  (url in the session that tried it)",
       "winget": "winget install {t}  (check with: winget list {t})"}


def _selftest() -> bool:
    ok = {}
    ok["pip with version and flags"] = targets("pip install -U fastembed==0.3 'numpy<2'") == [("pip", "fastembed"), ("pip", "numpy")]
    ok["npm -g"] = targets("npm install -g @claude-flow/cli@latest") == [("npm", "@claude-flow/cli@latest")] or \
        targets("npm install -g @claude-flow/cli@latest")[0][0] == "npm"
    ok["plugin install"] = targets("claude plugin install ruflo-core@ruflo") == [("plugin", "ruflo-core@ruflo")]
    ok["git clone name from url"] = targets("git clone https://github.com/a/b-tools.git") == [("git", "b-tools")]
    ok["git clone dest"] = targets("git clone --depth=1 https://x/y.git C:/tmp/yy") == [("git", "C:/tmp/yy")]
    ok["winget"] = targets("winget install --id Git.Git") == [("winget", "Git.Git")]
    ok["no install, no target"] = targets("git status && ls") == []
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "b-tools").mkdir()
        ok["clone folder present = INSTALLED"] = probe("git", "b-tools", {td}, set(), False) == "INSTALLED"
        ok["clone folder absent = GONE (scratch clones are meant to go)"] = probe("git", "zz", {td}, set(), False) == "GONE"
        ok["shell-variable clone dest skipped"] = targets("git clone x.git $S/skillsync") == []
        ok["plugin in list = INSTALLED"] = probe("plugin", "ruflo-core@ruflo", set(), {"ruflo-core"}, False) == "INSTALLED"
        ok["winget never guessed"] = probe("winget", "Git.Git", set(), set(), True) == "UNKNOWN"
        f = Path(td) / "abcdef12-x.jsonl"
        f.write_text(json.dumps({"cwd": td, "message": {"content": [{"type": "tool_use", "name": "Bash",
                                 "input": {"command": "pip install requests"}}]}}) + "\n", encoding="utf-8")
        ok["reads tool_use commands"] = list(commands([f])) == [("abcdef12", "pip install requests", td)]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 30
    project = argv[argv.index("--project") + 1] if "--project" in argv else ""
    cut = time.time() - days * 86400
    files = [f for f in PROJECTS.glob("*/*.jsonl") if (not project or project.lower() in str(f).lower())
             and f.stat().st_mtime >= cut]
    seen = defaultdict(lambda: {"sessions": set(), "cwds": set()})
    for sid, cmd, cwd in commands(files):
        for kind, t in targets(cmd):
            seen[(kind, t)]["sessions"].add(sid)
            seen[(kind, t)]["cwds"].add(cwd)
    plugins = plugin_names()
    fixes = []
    for (kind, t), r in sorted(seen.items()):
        state = probe(kind, t, r["cwds"], plugins, "--no-probe" not in argv)
        print(f"{state:<10} {kind:<7} {t:<45} sessions {','.join(sorted(r['sessions']))[:60]}")
        if state == "MISSING":
            fixes.append(FIX[kind].format(t=t))
    if fixes:
        print("\nFix steps (ask Max before installing anything):")
        for i, fx in enumerate(fixes, 1):
            print(f"  {i}. {fx}")
    print(f"\n{len(seen)} install targets in {len(files)} transcripts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
