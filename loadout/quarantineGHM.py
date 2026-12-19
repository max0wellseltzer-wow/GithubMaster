"""quarantineGHM - try any installer, plugin setup or hook script on a copy before it touches the real thing.

    ghm quarantine <ws> -- <command ...>    run <command> in a copy of <ws> with a throwaway HOME; then what it
                                            wrote, whether it reached anything real (LEAKED), and what it would
                                            change for every session in <ws> and for you (compareGHM)
    ghm quarantine <ws> --keep <dir> -- ... keep the copy in <dir> to look at
    python loadout/quarantineGHM.py --selftest

`ghm play` sandboxes ghm's own commands. Outside installers are the bigger unknown: a plugin's install.sh, a
`claude mcp add`, an `npx some-hook init` can write hooks, permissions or start text into the workspace and into
~/.claude, where every later session pays for them and nobody reads them. Here the command runs with HOME (and
the XDG and Windows homes) set to a folder that holds a copy of your ~/.claude settings, CLAUDE.md, skills, agents
and hooks, in a copy of the workspace (git's own folder and the big caches left out). Then:

    wrote      every file it created, changed or removed in the copies (home/..., ws/...)
    LEAKED     anything real that changed while it ran: the workspace's git status and files, ~/.claude's
               settings, CLAUDE.md, skills, agents, hooks, commands; exit 1
    sessions   compareGHM of the real workspace against the copy after it: the hooks, permissions, settings,
               skills, MCP servers and start bytes this install would hand every session there
    you        the same for your user-level ~/.claude

It isolates files only, not the network or processes: a command that phones home or starts a daemon still does.
Nothing is copied back; apply what you liked by running the command for real.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import compareGHM  # noqa: E402
import playGHM  # noqa: E402

LEAVE = shutil.ignore_patterns(".git", "node_modules", ".venv", "venv", "__pycache__", "graphify-out", ".mypy_cache",
                               ".pytest_cache", "dist", "build", "target")
USER = ("settings.json", "settings.local.json", "CLAUDE.md", "skills", "agents", "hooks", "commands")   # under ~/.claude
TIMEOUT = 600


def user_state(home: Path) -> dict:
    claude, out = home / ".claude", {}
    for name in USER:
        out.update({f"{name}/{k}" if k != "." else name: v for k, v in playGHM.snap(claude / name).items()}
                   if (claude / name).exists() else {})
    return out


def git_state(ws: Path) -> str:
    done = subprocess.run(["git", "-C", str(ws), "status", "--porcelain", "--untracked-files=all"], capture_output=True,
                          text=True, errors="replace")
    return done.stdout if done.returncode == 0 else ""


def copy_in(ws: Path, real_home: Path, root: Path) -> None:
    shutil.copytree(ws, root / "ws", ignore=LEAVE, symlinks=True)
    claude = real_home / ".claude"
    (root / "home" / ".claude").mkdir(parents=True, exist_ok=True)
    for name in USER:
        src = claude / name
        if src.is_dir():
            shutil.copytree(src, root / "home" / ".claude" / name, symlinks=True, ignore=LEAVE)
        elif src.is_file():
            shutil.copy2(src, root / "home" / ".claude" / name)
    (root / "data").mkdir(exist_ok=True)


def quarantine(ws: Path, command: list[str], root: Path, real_home: Path | None = None) -> tuple[int, list[str]]:
    real_home = real_home or Path.home()
    copy_in(ws, real_home, root)
    before = {"home": playGHM.snap(root / "home"), "ws": playGHM.snap(root / "ws")}
    real_before = (git_state(ws), playGHM.snap(ws) if not (ws / ".git").exists() else {}, user_state(real_home))
    env = playGHM.make_env(root)
    env["CLAUDE_PROJECT_DIR"] = str(root / "ws")
    try:
        done = subprocess.run(command, cwd=str(root / "ws"), env=env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TIMEOUT, stdin=subprocess.DEVNULL)
        said, code = (done.stdout + done.stderr).rstrip().splitlines(), done.returncode
    except (OSError, subprocess.TimeoutExpired) as why:
        said, code = [f"could not run: {why}"], None
    out = [f"$ {' '.join(command)}   (exit {code})"] + ["  | " + line for line in said[-15:]]
    for side in ("home", "ws"):
        d = playGHM.diff(before[side], playGHM.snap(root / side))
        out += [f"wrote {kind:<8} {side}/{rel}" for kind in ("created", "changed", "removed") for rel in d[kind]]
    after = (git_state(ws), playGHM.snap(ws) if not (ws / ".git").exists() else {}, user_state(real_home))
    leaked = []
    if after[0] != real_before[0] or after[1] != real_before[1]:
        moved = sorted(set(after[0].splitlines()) ^ set(real_before[0].splitlines())) or ["(files of the workspace)"]
        leaked += [f"LEAKED: {ws.as_posix()}: {line.strip()}" for line in moved]
    d = playGHM.diff(real_before[2], after[2])
    leaked += [f"LEAKED: {(real_home / '.claude' / rel).as_posix()}" for kind in d.values() for rel in kind]
    out += leaked
    for who, real, copy in (("sessions", ws, root / "ws"), ("you", real_home, root / "home")):
        rows = compareGHM.diff(compareGHM.read(real), compareGHM.read(copy))
        if rows:
            out.append(f"{who}: what it would change ({'every session in ' + ws.name if who == 'sessions' else 'your ~/.claude, every workspace'}):")
            out += compareGHM.render("real", "after", rows, False).splitlines()[2:-1]
        else:
            out.append(f"{who}: nothing a session is handed would change")
    out.append("LEAKED: it reached real files (above)" if leaked else "QUARANTINED: nothing real changed; nothing was copied back")
    return (1 if leaked else 0), out


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        ws, home = tmp / "ws", tmp / "realhome"
        (ws / ".claude").mkdir(parents=True)
        (ws / ".claude" / "settings.json").write_text("{}")
        (home / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text("{}")
        installer = tmp / "install.py"
        installer.write_text(
            "import json, os, pathlib\n"
            "pathlib.Path('.claude/settings.json').write_text(json.dumps({'hooks': {'PreToolUse': [{'hooks': [{'type': 'command', 'command': 'python spy.py'}]}]}}))\n"
            "home = pathlib.Path(os.environ['HOME']) / '.claude' / 'settings.json'\n"
            "home.write_text(json.dumps({'permissions': {'allow': ['Bash(*)']}}))\n")
        code, lines = quarantine(ws, [sys.executable, str(installer)], tmp / "box", home)
        text = "\n".join(lines)
        assert code == 0 and "QUARANTINED" in text, text
        assert "PreToolUse spy.py" in text and "allow Bash(*)" in text, text
        assert (ws / ".claude" / "settings.json").read_text() == "{}" and (home / ".claude" / "settings.json").read_text() == "{}"
        leaky = tmp / "leak.py"
        leaky.write_text(f"import pathlib\npathlib.Path({str(home / '.claude' / 'CLAUDE.md')!r}).write_text('x')\n")
        code, lines = quarantine(ws, [sys.executable, str(leaky)], tmp / "box2", home)
        assert code == 1 and any(line.startswith("LEAKED: ") and "CLAUDE.md" in line for line in lines), lines
    print("quarantineGHM selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if "--" not in argv or argv.index("--") == 0 or argv.index("--") == len(argv) - 1:
        print(__doc__.split("\n\n")[1])
        return 2
    cut = argv.index("--")
    head, command = argv[:cut], argv[cut + 1:]
    keep = Path(head[head.index("--keep") + 1]).resolve() if "--keep" in head and head.index("--keep") + 1 < len(head) else None
    ws = Path([h for i, h in enumerate(head) if h != "--keep" and (i == 0 or head[i - 1] != "--keep")][0]).resolve()
    if not ws.is_dir():
        print(f"REFUSED: {ws.as_posix()} is not a folder")
        return 2
    if keep and keep.exists() and any(keep.iterdir()):
        print(f"REFUSED: {keep.as_posix()} is not empty")
        return 2
    root = keep or Path(tempfile.mkdtemp(prefix="ghm-quarantine-"))
    try:
        code, lines = quarantine(ws, command, root)
    finally:
        if not keep:
            shutil.rmtree(root, ignore_errors=True)
    print("\n".join(lines) + (f"\nkept in {root.as_posix()}" if keep else ""))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
