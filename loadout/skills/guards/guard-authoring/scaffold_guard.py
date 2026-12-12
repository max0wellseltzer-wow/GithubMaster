"""Scaffold a guard or a check in GithubMaster's layout: one folder with the script and its installer.

    python -S -B scaffold_guard.py <idea> <variant> --kind guard   loadout/guards/<idea>/<idea>.<variant>/
    python -S -B scaffold_guard.py <idea> <variant> --kind check   loadout/checks/<idea>/<idea>.<variant>/
    python -S -B scaffold_guard.py --selftest

A guard is a PreToolUse hook: it reads the call on stdin and refuses with exit 2. A check is run by the gate and
exits 1 naming each fault. Both have --selftest and an installer, and do nothing until edited. Refuses an existing folder.
"""

import contextlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
GUARD = r'''"""@NAME@: REPLACE with what it refuses. Installed by @IDEA@.@VARIANT@ as .claude/hooks/@MOD@.py."""
import json
import sys

PATTERN = ""      # REPLACE: text a call must contain to be refused; empty refuses nothing
def decide(event: dict) -> str:
    """The reason the call is refused, or '' to let it through."""
    command = str((event.get("tool_input") or {}).get("command") or "")
    return f"contains {PATTERN!r}" if PATTERN and PATTERN in command else ""


def selftest() -> int:
    ok = decide({"tool_input": {"command": "echo hi"}}) == ""
    print("@UPPER@ OK" if ok else "@UPPER@ FAILED")
    return 0 if ok else 1
def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    reason = decide(event if isinstance(event, dict) else {})
    if reason:
        print(f"REFUSED (@IDEA@): {reason}", file=sys.stderr)
        return 2
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''
CHECK = r'''"""@NAME@: REPLACE with what it verifies. Run by the gate. Installed by @IDEA@.@VARIANT@."""
import sys
from pathlib import Path


def faults(root: Path) -> list[str]:
    """Each fault found under root. An empty list passes."""
    return []
def selftest() -> int:
    ok = faults(Path(".")) == []
    print("@UPPER@ OK" if ok else "@UPPER@ FAILED")
    return 0 if ok else 1
def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    found = faults(Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd())
    print("\n".join(found))
    return 1 if found else 0
if __name__ == "__main__":
    sys.exit(main())
'''
INSTALL = r'''"""Install @MOD@: @NAME@. Copies @MOD@.py to .claude/hooks/ and wires it. Safe to run again.

    python <GithubMaster>/loadout/@KIND@s/@IDEA@/@IDEA@.@VARIANT@/install.py <repo>
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))           # loadout/, for settings_merge
import settings_merge  # noqa: E402

COMMAND = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/@MOD@.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "@MOD@.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "@MOD@.py", dest)
@WIRE@


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("@IDEA@.@VARIANT@ installed")
'''
WIRE = {"guard": '    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": COMMAND}]}]})',
        "check": "    settings_merge.check(repo, [COMMAND])"}


def build(root: Path, idea: str, variant: str, kind: str) -> Path:
    if not NAME.match(idea) or not NAME.match(variant):
        raise SystemExit(f"REFUSED: {idea}.{variant} is not kebab-case (a-z, 0-9, hyphens)")
    folder = root / (kind + "s") / idea / f"{idea}.{variant}"
    if folder.exists():
        raise SystemExit(f"REFUSED: {folder} exists; pick another name")
    folder.mkdir(parents=True)
    mod = idea.replace("-", "_") + ("_guard" if kind == "guard" else "_check")
    fill = {"@NAME@": idea.replace("-", " "), "@UPPER@": idea.upper().replace("-", " "), "@IDEA@": idea,
            "@VARIANT@": variant, "@MOD@": mod, "@KIND@": kind, "@WIRE@": WIRE[kind]}
    for body, name in ((GUARD if kind == "guard" else CHECK, f"{mod}.py"), (INSTALL, "install.py")):
        for key, value in fill.items():
            body = body.replace(key, value)
        (folder / name).write_text(body, encoding="utf-8", newline="\n")
    return folder


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root, bad = Path(tmp), []
        for kind in ("guard", "check"):
            folder = build(root, "demo-thing", "base", kind)
            ran = subprocess.run([sys.executable, "-B", str(folder / f"demo_thing_{kind}.py"), "--selftest"], capture_output=True, text=True)
            if ran.returncode != 0 or "DEMO THING OK" not in ran.stdout:
                bad.append(f"{kind} selftest")
            if subprocess.run([sys.executable, "-B", "-m", "py_compile", str(folder / "install.py")]).returncode:
                bad.append(f"{kind} installer compiles")
        with contextlib.suppress(SystemExit):
            build(root, "demo-thing", "base", "guard")
            bad.append("an existing folder was not refused")
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    args = sys.argv[1:]
    if len(args) != 4 or args[2] != "--kind" or args[3] not in ("guard", "check"):
        print(__doc__)
        return 2
    print(f"scaffolded {build(LOADOUT, args[0], args[1], args[3])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
