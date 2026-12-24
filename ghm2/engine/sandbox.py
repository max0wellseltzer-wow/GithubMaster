"""`ghm play`: one ghm2 command run in a throwaway folder (home/, data/, ws/), then what it wrote there and whether
anything outside moved: the real data folder, the real ~/.claude/ghm-* files, the clone's git state."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from engine import place

TIMEOUT = 300
CLEAN = "NOTHING LEAKED: the real ~/.githubmaster, ~/.claude/ghm-* and the clone are as they were"


def fingerprint(folder: Path) -> dict:
    if folder.is_file():
        return {".": hashlib.sha1(folder.read_bytes()).hexdigest()}
    seen = {}
    for here, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = Path(here) / name
            key = path.relative_to(folder).as_posix()
            try:
                seen[key] = hashlib.sha1(path.read_bytes()).hexdigest()
            except OSError:
                seen[key] = "unreadable"
    return seen


def compare(before: dict, after: dict) -> dict:
    """created, changed and removed paths between two {path: fingerprint} maps."""
    out: dict = {"created": [], "changed": [], "removed": []}
    for key in sorted(set(before) | set(after)):
        if key not in before:
            out["created"].append(key)
        elif key not in after:
            out["removed"].append(key)
        elif before[key] != after[key]:
            out["changed"].append(key)
    return out


def outside(real_home: Path, data: Path, clone: Path) -> dict:
    claude = real_home / ".claude"
    state = {"data": fingerprint(data),
             "claude": {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in sorted(claude.glob("ghm-*")) if p.is_file()}
             if claude.is_dir() else {}, "git": {}}
    if (clone / ".git").exists():
        status = subprocess.run(["git", "-C", str(clone), "status", "--porcelain"], capture_output=True, text=True, errors="replace")
        patch = subprocess.run(["git", "-C", str(clone), "diff", "HEAD"], capture_output=True, text=True, errors="replace")
        state["git"] = {"status": status.stdout, "diff": hashlib.sha1(patch.stdout.encode()).hexdigest()}
    return state


def leaked(before: dict, after: dict, real_home: Path, data: Path, clone: Path) -> list:
    out = []
    for key, root in (("data", data), ("claude", real_home / ".claude")):
        moved = compare(before[key], after[key])
        out += [f"LEAKED: {root / rel}" for rel in moved["created"] + moved["changed"] + moved["removed"]]
    if before["git"] != after["git"]:
        old = set(before["git"].get("status", "").splitlines())
        new = set(after["git"].get("status", "").splitlines())
        lines = sorted(old ^ new)
        out += [f"LEAKED: {clone / line[3:].strip()}" for line in lines] or [f"LEAKED: {clone}: (a file already modified changed again)"]
    return out


def environment(root: Path) -> dict:
    home = root / "home"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GHM_DATA", "XDG_"))}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "AppData" / "Roaming"),
               LOCALAPPDATA=str(home / "AppData" / "Local"), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_DATA_HOME=str(home / ".local" / "share"), XDG_CACHE_HOME=str(home / ".cache"),
               GHM_DATA=str(root / "data"), GHM_HOME=str(place.CLONE), PYTHONIOENCODING="utf-8")
    return env


def build(root: Path) -> None:
    """home/, data/ and ws/ (a git repo) under root, whichever are missing."""
    folders = [root / sub for sub in ("home", "data", "ws")]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    ws = folders[-1]
    if (ws / ".git").exists():
        return
    subprocess.run(["git", "init", "-q", str(ws)], check=False, capture_output=True)


def play(command: list, keep: Path | None = None, program: list | None = None, real_home: Path | None = None,
         data: Path | None = None, clone: Path | None = None) -> int:
    real_home, clone = real_home or Path.home(), clone or place.CLONE
    data = data or (Path(os.environ["GHM_DATA"]) if os.environ.get("GHM_DATA") else real_home / ".githubmaster")
    root = (keep or Path(tempfile.mkdtemp(prefix="ghm-play-"))).resolve()
    build(root)
    if not command:
        env = environment(root)
        print(f"play folder: {'<play>' if keep is None else root.as_posix()}")
        print("inside it: home/ (HOME), data/ (GHM_DATA), ws/ (a git workspace)")
        print("\n".join(f"export {k}={env[k]}" for k in ("HOME", "XDG_CONFIG_HOME", "GHM_DATA")))
        print(f"then run ghm commands in a shell with those set (cd {root / 'ws'}); `ghm play` with a command reports the diff.")
        print(f"delete it when done: rm -rf {root}")
        return 0
    words = [word.replace("{ws}", str(root / "ws")) for word in command]
    argv = program if program is not None else [sys.executable, "-B", str(place.GHM2 / "ghm.py"), *words]
    inside_before, outside_before = fingerprint(root), outside(real_home, data, clone)
    sys.stdout.flush()
    try:
        code = subprocess.run(argv, cwd=root / "ws", env=environment(root), stdin=subprocess.DEVNULL, timeout=TIMEOUT).returncode
    except subprocess.TimeoutExpired:
        code = 124
    moved = compare(inside_before, fingerprint(root))
    print(f"\n== PLAY ghm {' '.join(command)}: exit {code}")
    for kind in ("created", "changed", "removed"):
        for rel in moved[kind]:
            print(f"{kind}: {rel}")
    if not any(moved.values()):
        print("the sandbox: no file created, changed or removed")
    bad = [f"IGNORED GHM_DATA: {rel}" for rel in moved["created"] + moved["changed"] if rel.startswith("home/.githubmaster/")]
    bad += leaked(outside_before, outside(real_home, data, clone), real_home, data, clone)
    print("\n".join(bad) if bad else CLEAN)
    if keep is None:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if bad else code
