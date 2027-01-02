"""Turn a repeated correction into a check: a banned pattern the gate refuses, not another line of rules.

    python -S -B correction_check.py <repo> --scan <regex> [--glob <glob>] [--why "<text>"]
          lists each line that matches; changes nothing; exit 1 when any does
    python -S -B correction_check.py <repo> --write <name> <regex> [--glob <glob>] --why "<text>"
          writes .claude/hooks/<name>_check.py and adds it to the gate's list (settings_merge.check)
    python -S -B correction_check.py --selftest

Standard library only. The written check is standard library too, and finds nothing in itself.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

SKIP = {".git", "node_modules", "__pycache__"}
TEMPLATE = r'''

def banned_hits(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob(GLOB)):
        if path.resolve() == Path(__file__).resolve() or set(path.parts) & SKIP or not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        found += [f"{path.relative_to(root)}:{number}: {line.strip()[:120]}"
                  for number, line in enumerate(lines, 1) if re.search(PATTERN, line)]
    return found


def run_check() -> int:
    if "--selftest" in sys.argv:
        print(NAME.upper() + " OK")
        return 0
    found = banned_hits(Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd())
    if found:
        print(WHY + "\n" + "\n".join(found[:20]))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(run_check())
'''


def scan(repo: Path, regex: str, glob: str) -> list[str]:
    found = []
    for path in sorted(repo.rglob(glob)):
        if set(path.parts) & SKIP or not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        found += [f"{path.relative_to(repo)}:{number}: {line.strip()[:120]}"
                  for number, line in enumerate(lines, 1) if re.search(regex, line)]
    return found


def write(repo: Path, name: str, regex: str, glob: str, why: str) -> Path:
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise SystemExit(f"REFUSED: {name} is not kebab-case")
    re.compile(regex)                              # a broken pattern fails here, not in the gate
    dest = repo / ".claude" / "hooks" / f"{name.replace('-', '_')}_check.py"
    header = f"PATTERN = {regex!r}\nGLOB = {glob!r}\nNAME = {name!r}\nWHY = {why!r}\nSKIP = set({sorted(SKIP)!r})\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(repr(f"Check: {why}. Written by correction_check.py.")     # the docstring; repr: a \\U in it is text
                    + "\nimport re\nimport sys\nfrom pathlib import Path\n\n" + header + TEMPLATE, encoding="utf-8", newline="\n")
    settings_merge.check(repo, [f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{dest.name}"'], by="correction_check")
    return dest


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo, bad = Path(tmp), []
        (repo / "src").mkdir()
        (repo / "src" / "a.py").write_text("x = eval(data)\n", encoding="utf-8")
        if not scan(repo, r"\beval\(", "*.py"):
            bad.append("scan found no match")
        dest = write(repo, "no-eval", r"\beval\(", "*.py", "eval is banned")
        ran = subprocess.run([sys.executable, "-B", str(dest), str(repo)], capture_output=True, text=True)
        if ran.returncode != 1 or "a.py:1" not in ran.stdout:
            bad.append("written check did not fail on the match")
        if "eval is banned" not in ran.stdout.splitlines():
            bad.append("written check did not print its reason and each match on a line of its own")
        (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        if subprocess.run([sys.executable, "-B", str(dest), str(repo)], capture_output=True).returncode != 0:
            bad.append("written check did not pass once fixed")
        hard = 'no C:\\Users paths \\N or """ here'
        dest2 = write(repo, "no-users", r"Users", "*.py", hard)
        ran = subprocess.run([sys.executable, "-B", str(dest2), str(repo)], capture_output=True, text=True)
        if ran.returncode != 0:
            bad.append("a reason with a backslash or quotes breaks the written check: " + ran.stderr.strip()[-80:])
        if "no_eval_check.py" not in (repo / "config" / "checks.txt").read_text(encoding="utf-8"):
            bad.append("gate list not updated")
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    args = sys.argv[1:]
    if len(args) < 3:
        print(__doc__)
        return 2
    repo = Path(args[0])
    why = args[args.index("--why") + 1] if "--why" in args else "a banned pattern"
    glob = args[args.index("--glob") + 1] if "--glob" in args else "*"
    if "--scan" in args:
        found = scan(repo, args[args.index("--scan") + 1], glob)
        print("\n".join(found) if found else "no match")
        return 1 if found else 0
    if "--write" in args:
        i = args.index("--write")
        dest = write(repo, args[i + 1], args[i + 2], glob, why)
        print(f"written {dest}; added to config/checks.txt")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
