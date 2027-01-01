#!/usr/bin/env python3
"""ghm play: a sandbox for exploring GHM without writing anything real.

    ghm play <command> [args]     run one ghm command in a throwaway play folder, then report
    ghm play                      make the folder and print the lines to `export` to work inside it
    ghm play --keep <dir> ...     use <dir> (kept) instead of a temp folder (deleted after a command)
    python playGHM.py --selftest

The play folder holds home/ (HOME and friends), data/ (GHM_DATA), tmp/ (TMPDIR, TMP, TEMP), ws/ (a git workspace; the command runs there;
`{ws}` in an argument is that folder). After the command it prints what the command created, changed or removed
inside the folder, then checks that nothing moved outside it: the real ~/.githubmaster, the real
~/.claude/ghm-* files, the GHM clone's `git status` + diff, and the system temp folder (a file or folder that
appeared there during the run, two levels deep; names shaped like Python tempfile's random ones are left out, as a
tool in the sandbox makes those in tmp/; other programs running at the same time can still add some). A tool that wrote into the sandbox's home/.githubmaster
ignored GHM_DATA: `IGNORED GHM_DATA: <path>`. Anything real that changed: `LEAKED: <path>`; either exits 1.
Reports use paths relative to the play folder, so the output is the same every run.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CLONE = Path(__file__).resolve().parents[1]
DOOR = Path(__file__).resolve().parent / "ghmGHM.py"
TIMEOUT = 300


def snap(folder: Path) -> dict:
    """{relative path: sha1} of every file under folder (git's own .git left out); a missing folder is empty."""
    out = {}
    if folder.is_file():
        return {".": hashlib.sha1(folder.read_bytes()).hexdigest()}
    for here, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = Path(here) / name
            try:
                out[path.relative_to(folder).as_posix()] = hashlib.sha1(path.read_bytes()).hexdigest()
            except OSError:
                out[path.relative_to(folder).as_posix()] = "unreadable"
    return out


def diff(before: dict, after: dict) -> dict:
    return {"created": sorted(set(after) - set(before)), "changed": sorted(k for k in before.keys() & after.keys() if before[k] != after[k]),
            "removed": sorted(set(before) - set(after))}


def real_state(real_home: Path, data: Path | None, clone: Path) -> dict:
    """What a leak would touch: the real data folder, the real ~/.claude/ghm-* files, the clone's git state."""
    state = {"data": snap(data or real_home / ".githubmaster")}
    claude = real_home / ".claude"
    state["claude"] = {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in sorted(claude.glob("ghm-*")) if p.is_file()} if claude.is_dir() else {}
    git = {}
    if (clone / ".git").exists():
        for key, args in (("status", ["status", "--porcelain"]), ("diff", ["diff", "HEAD"])):
            run = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True, errors="replace")
            git[key] = hashlib.sha1(run.stdout.encode()).hexdigest() if key == "diff" else run.stdout
    state["git"] = git
    return state


def leaks(before: dict, after: dict, real_home: Path, data: Path | None, clone: Path) -> list:
    out = []
    for name, root in (("data", data or real_home / ".githubmaster"), ("claude", real_home / ".claude")):
        d = diff(before[name], after[name])
        out += [f"LEAKED: {root / rel}" for rel in d["created"] + d["changed"] + d["removed"]]
    if before["git"] != after["git"]:
        old = set(before["git"].get("status", "").splitlines())
        new = set(after["git"].get("status", "").splitlines())
        moved = sorted(old ^ new) or ["(a file already modified changed again)"]
        out += [f"LEAKED: {clone / line[3:].strip()}" if line[:1] != "(" else f"LEAKED: {clone}: {line}" for line in moved]
    return out


def system_temps() -> list:
    """The temp folders a leak would land in: the caller's own temp folder, and /tmp, which scripts name outright."""
    out = [Path(tempfile.gettempdir()).resolve()]
    if os.name != "nt" and Path("/tmp").is_dir() and Path("/tmp").resolve() not in out:
        out.append(Path("/tmp").resolve())
    return out


RANDOM_TEMP = re.compile(r"^(tmp|.*[-_.])[a-z0-9_]{8}(\.[A-Za-z0-9]+)?$")   # Python tempfile's names: prefix + 8 random


APPLY_LOCK = re.compile(r"^ghm-apply-[0-9a-f]{40}$")        # applyGHM's lock, made in tempfile's own folder


def other_programs(path: str, temps: list = ()) -> bool:
    """A name tempfile.mkdtemp/mkstemp made: the sandbox's tool would have made it in tmp/ (TMPDIR), so another program
    running alongside made this one (2026-12-19: rule_dry_run_pc8gap2y, brain-checkers-z8cuyl1e during one run). So is a file put in such a folder, and applyGHM's lock: the gate's own selftests
    beside `ghm play` failed the surface proof three times in a row (2026-12-31). So is what macOS itself keeps there, all of
    it named com.apple.: a service that woke during the run failed the same proof on a Mac (2026-12-31)."""
    path = Path(path)
    return bool(RANDOM_TEMP.match(path.name) or path.name.startswith("com.apple.") or APPLY_LOCK.match(path.name) or (path.parent not in temps and RANDOM_TEMP.match(path.parent.name)))


def temp_entries(temps: list, skip: Path) -> set:
    """Every file and folder in the temp folders, two levels deep, the play folder itself left out."""
    out = set()
    for top in temps:
        try:
            first = list(Path(top).iterdir())
        except OSError:
            continue
        for path in first:
            if path == skip or skip in path.parents:
                continue
            out.add(str(path))
            if path.is_dir() and not path.is_symlink():
                try:
                    out.update(str(inner) for inner in path.iterdir())
                except OSError:
                    pass
    return out


def make_env(root: Path) -> dict:
    home = root / "home"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GHM_DATA", "XDG_"))}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "AppData" / "Roaming"),
               LOCALAPPDATA=str(home / "AppData" / "Local"), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_DATA_HOME=str(home / ".local" / "share"), XDG_CACHE_HOME=str(home / ".cache"),
               GHM_DATA=str(root / "data"), GHM_HOME=str(CLONE), PYTHONIOENCODING="utf-8",
               TMPDIR=str(root / "tmp"), TMP=str(root / "tmp"), TEMP=str(root / "tmp"))   # temp state stays in the sandbox (2026-12-19: 4 sibling scripts wrote /tmp)
    return env


def exports(root: Path) -> list:
    env = make_env(root)   # fixed order: os.environ's order differs by machine (TMPDIR set or not before the update)
    return [f"export {k}={env[k]}" for k in ("HOME", "XDG_CONFIG_HOME", "GHM_DATA", "TMPDIR")]


def build(root: Path, git: bool = True) -> None:
    for sub in ("home", "data", "tmp", "ws"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    if git and not (root / "ws" / ".git").exists():
        subprocess.run(["git", "init", "-q", str(root / "ws")], check=False, capture_output=True)


def play(command: list, keep: Path | None = None, program: list | None = None, real_home: Path | None = None,
         data: Path | None = None, clone: Path = CLONE, temps: list | None = None) -> int:
    real_home = real_home or Path.home()
    if data is None and os.environ.get("GHM_DATA"):
        data = Path(os.environ["GHM_DATA"])           # the caller's own data folder is real too
    root = (keep or Path(tempfile.mkdtemp(prefix="ghm-play-"))).resolve()
    build(root, git=command[:1] != ["new"])           # `ghm new` starts only in an empty folder; a .git fills it
    label = "<play>" if keep is None else root.as_posix()
    if not command:
        print(f"play folder: {label}")
        print("inside it: home/ (HOME), data/ (GHM_DATA), tmp/ (TMPDIR), ws/ (a git workspace)")
        print("\n".join(exports(root)))
        print(f"then run ghm commands in a shell with those set (cd {root / 'ws'}); `ghm play` with a command reports the diff.")
        print(f"delete it when done: rm -rf {root}")
        return 0
    cmd = [c.replace("{ws}", str(root / "ws")) for c in command]
    argv = program if program is not None else [sys.executable, "-B", str(DOOR), *cmd]
    temps = system_temps() if temps is None else temps
    before_sb, before_real, before_tmp = snap(root), real_state(real_home, data, clone), temp_entries(temps, root)
    env = make_env(root)
    try:
        code = subprocess.run(argv, cwd=root / "ws", env=env, stdin=subprocess.DEVNULL, timeout=TIMEOUT).returncode
    except subprocess.TimeoutExpired:
        code = 124
    after_sb, after_real, after_tmp = snap(root), real_state(real_home, data, clone), temp_entries(temps, root)
    print(f"\n== PLAY ghm {' '.join(command)}: exit {code}")
    d = diff(before_sb, after_sb)
    for kind in ("created", "changed", "removed"):
        for rel in d[kind]:
            print(f"{kind}: {rel}")
    if not any(d.values()):
        print("the sandbox: no file created, changed or removed")
    bad = [f"IGNORED GHM_DATA: {rel}" for rel in d["created"] + d["changed"] if rel.startswith("home/.githubmaster/")]
    bad += leaks(before_real, after_real, real_home, data, clone)
    new = after_tmp - before_tmp          # a new folder is one finding, not one per file inside it
    bad += [f"LEAKED: {path} (new in the system temp folder during the run; a program running alongside could have made it)"
            for path in sorted(new) if str(Path(path).parent) not in new and not other_programs(path, temps)]
    print("\n".join(bad) if bad else "NOTHING LEAKED: the real ~/.githubmaster, ~/.claude/ghm-*, the clone and the system temp folder (no new file) are as they were")
    if keep is None:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if bad else code


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    keep = None
    if argv[:1] == ["--keep"]:
        if len(argv) < 2:
            print("REFUSED: --keep needs a folder")
            return 1
        keep, argv = Path(argv[1]), argv[2:]
    if argv[:1] == ["play"]:
        print("REFUSED: ghm play inside ghm play proves nothing")
        return 1
    return play(argv, keep)


def selftest() -> int:
    problems = []
    os.environ.pop("GHM_DATA", None)       # a caller's own data folder would stand in for the pretend real one below
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        real = tmp / "real"
        (real / ".githubmaster").mkdir(parents=True)
        (real / ".githubmaster" / "workspaces.txt").write_text("x\n")
        system = tmp / "systemtmp"            # a stand-in for /tmp, so other programs' temp files cannot add noise here
        system.mkdir()
        code = play(["owner", "Zed"], tmp / "k1", real_home=real, clone=tmp / "noclone", temps=[system])
        if code != 0:
            problems.append(f"owner in the sandbox exited {code}")
        if (real / ".claude" / "ghm-owner.txt").exists():
            problems.append("owner wrote the real home")
        if not (tmp / "k1" / "home" / ".claude" / "ghm-owner.txt").is_file():
            problems.append("owner did not write the sandbox home")
        code = play(["track", "{ws}"], tmp / "k2", real_home=real, clone=tmp / "noclone", temps=[system])
        if code != 0 or "ws" not in (tmp / "k2" / "data" / "workspaces.txt").read_text():
            problems.append("track did not land in the sandbox data folder")
        leaker = [sys.executable, "-c", f"open({str(real / '.githubmaster' / 'new.txt')!r}, 'w').write('x')"]
        if play(["fake"], tmp / "k3", program=leaker, real_home=real, clone=tmp / "noclone", temps=[system]) != 1:
            problems.append("a write outside the sandbox was not caught")
        sneaky = [sys.executable, "-c", "import os,pathlib;h=pathlib.Path(os.environ['HOME'])/'.githubmaster';h.mkdir();(h/'a').write_text('x')"]
        if play(["fake"], tmp / "k4", program=sneaky, real_home=real, clone=tmp / "noclone", temps=[system]) != 1:
            problems.append("a tool that ignored GHM_DATA was not caught")
        hardcoded = [sys.executable, "-c", f"open({str(system / 'guard-state.json')!r}, 'w').write('x')"]
        if play(["fake"], tmp / "k6", program=hardcoded, real_home=real, clone=tmp / "noclone", temps=[system]) != 1:
            problems.append("a write to the system temp folder was not caught")
        bad = [n for n in ("tmpze2hj0dr", "rule_dry_run_pc8gap2y", "brain-checkers-z8cuyl1e", "/tmp/hookd-nbri3j34/shadow-py", "com.apple.remotemanagement.LegacyProfilesSubscriber",
                             "/tmp/ghm-apply-091ae5be27d6b9ea4b32035782ec33a359db9100") if not other_programs(n)]
        bad += [n for n in ("loop_guard_dd3c56afa29d.json", "ghm-subagent-9073419234f3.json", "autotrade2-guard", "brain_halflife_6bf664b209f5.json", "/tmp/brain/state.json") if other_programs(n)]
        bad += ["a leak into a temp folder that itself has a random name"] * other_programs("/tmp/run-nbri3j34/state.json", [Path("/tmp/run-nbri3j34")])
        if bad:
            problems.append(f"tempfile-name filter wrong on: {bad}")
        polite = [sys.executable, "-c", "import tempfile,pathlib;(pathlib.Path(tempfile.gettempdir())/'state.json').write_text('x')"]
        if (play(["fake"], tmp / "k7", program=polite, real_home=real, clone=tmp / "noclone", temps=[system]) != 0
                or not (tmp / "k7" / "tmp" / "state.json").is_file()):
            problems.append("a tool's temp file did not land in the sandbox's tmp/")
        if play([], tmp / "k5", real_home=real) != 0 or not (tmp / "k5" / "ws" / ".git").exists():
            problems.append("bare play did not build the folder")
        if play(["new", "prototype", "{ws}", "--purpose", "a test"], tmp / "k8", real_home=real, clone=tmp / "noclone", temps=[system]) != 0:
            problems.append("new prototype in the sandbox was refused: its folder was not empty")
    print("\n".join(problems) if problems else "playGHM selftest OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
