"""Give a repo RTK: shell commands are rewritten to their `rtk` form, so their output reaches the session
filtered and shorter (`rtk gain` shows what was saved).

    python <GithubMaster>/loadout/kits/shrink/rtk/rtk.base/install.py <repo>
    python install.py --selftest     (a stand-in rtk on PATH: rtk itself need not be installed)

Needs rtk on PATH. Adds two PreToolUse Bash hooks:
  `rtk hook claude`   rtk's own processor. It leaves a command alone when a deny rule covers it and never
                      auto-approves one an ask rule covers (probed 2026-11-16, rtk 1.2.0).
  rtk_guard.py        closes the hole rtk opens: `rtk git reset --hard` is matched by no rule written for
                      `git reset --hard`. It applies the deny and ask rules to the command with `rtk` taken
                      off, at run time, so install order does not matter. See its docstring.
`rtk run` and `rtk bypass` execute any command string, so they are denied outright.
And one SessionStart hook, `rtk_guard.py --start`: silent while RTK is on; every session is told loudly
when it is off and why, and a hook that went missing is put back. Nobody has to keep RTK on by hand.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

def main_checkout(root: Path) -> Path:
    """The main checkout of the git repo `root` is in. A linked worktree (.claude/worktrees/<name>) is never
    GHM_HOME: writing its path there was committed and blocked merges (2026-12-18). Not a git repo: `root`.
    A checkout's own .git is read as files first: git asked under load (a gate's many jobs) passed its 10 s now and
    then, and the answer fell back to `root`, the worktree, where lensproofGHM had been told the main checkout."""
    common = common_dir(root)
    if common is not None:
        return common.parent if common.name == ".git" and (common.parent / "loadout").is_dir() else root
    import subprocess
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             capture_output=True, text=True, timeout=10,
                             env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
    except (OSError, subprocess.SubprocessError):
        return root
    common = Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None
    if common is None or common.name != ".git" or not (common.parent / "loadout").is_dir():
        return root
    return common.parent


def common_dir(root: Path):
    """The common git folder of the checkout whose top is `root`, read off its .git (a folder, or a linked worktree's
    `gitdir:` file and that folder's `commondir`); None when `root` has no .git of its own or it cannot be read."""
    dot = Path(root) / ".git"
    try:
        if dot.is_dir():
            return dot.resolve()
        if not dot.is_file():
            return None
        text = dot.read_text(encoding="utf-8").strip()
        if not text.startswith("gitdir:"):
            return None
        gitdir = (Path(root) / text[len("gitdir:"):].strip()).resolve()
        pointer = gitdir / "commondir"
        return (gitdir / pointer.read_text(encoding="utf-8").strip()).resolve() if pointer.is_file() else gitdir
    except (OSError, ValueError):
        return None


GUARD = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not shutil.which("rtk"):
        raise SystemExit("REFUSED: rtk.base needs rtk installed first. Install it: ghm ready <repo> --install-tools (or loadout/readyGHM.py; every system's command is in loadout/README.md).")
    dest = repo / ".claude" / "hooks" / "rtk_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "rtk_guard.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # the guard asks it which hooks are in force
    settings_merge.merge(repo, {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": GUARD}]},
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]},
    ], "SessionStart": [{"hooks": [{"type": "command", "command": GUARD + " --start"}]}],
    }, ["Bash(rtk run*)", "Bash(rtk bypass*)"])
    # rtk looks for its hook in the user's settings only, finds none, and says so on the commands it shortens.
    settings_merge.env(repo, {"RTK_SUPPRESS_HOOK_WARNING": "1"})
    # where this GithubMaster is, for the hook that puts a missing hook back; written again on every install, but in
    # GithubMaster itself: its settings are in git, the guard finds its loadout/ beside them, and in each clone at
    # another path a session's start left settings.json changed (git checkout before every commit, 2026-12-24 to 12-31)
    settings_merge.env(repo, {"GHM_HOME": main_checkout(G.parent).as_posix()}, replace=not (repo / "loadout" / "applyGHM.py").is_file())


def selftest() -> int:
    """Installed into a throwaway git repo with a stand-in rtk on PATH: refused with nothing written when no rtk is
    on PATH; then rtk_guard.py copied, the guard's Bash hook before rtk's, the --start hook, `rtk run` and `rtk
    bypass` denied, GHM_HOME naming this GithubMaster, a second install changes nothing."""
    import json
    import os
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        bare, fake = Path(tmp) / "bare", Path(tmp) / "fake"
        bare.mkdir()
        fake.mkdir()
        for name in ("rtk", "rtk.bat"):                                # found by shutil.which on Linux, macOS and Windows
            (fake / name).write_text("#!/bin/sh\nexit 0\n" if name == "rtk" else "@exit /b 0\r\n", encoding="utf-8")
            (fake / name).chmod(0o755)
        held = os.environ.get("PATH", "")
        try:
            os.environ["PATH"] = str(bare)
            try:
                install(repo)
                bad.append("installed with no rtk on PATH")
            except SystemExit as refusal:
                bad += ["the refusal does not say REFUSED"] * ("REFUSED" not in str(refusal))
            bad += ["a refused install wrote files"] * bool(tree(repo))
            os.environ["PATH"] = str(fake)
            install(repo)
            settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
            copied = repo / ".claude" / "hooks" / "rtk_guard.py"
            bad += ["rtk_guard.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "rtk_guard.py").read_bytes())
            bad += ["hookkit.py, which the guard reads the wiring with, was not put beside it"] * (not copied.with_name("hookkit.py").is_file())
            bash = [h["command"] for g in settings["hooks"].get("PreToolUse", []) if g.get("matcher") == "Bash" for h in g["hooks"]]
            bad += [f"the Bash hooks are {bash}"] * (bash != [GUARD, "rtk hook claude"])
            bad += ["the --start hook is missing"] * (GUARD + " --start" not in [h["command"] for g in settings["hooks"].get("SessionStart", []) for h in g["hooks"]])
            bad += ["`rtk run` or `rtk bypass` is not denied"] * (not {"Bash(rtk run*)", "Bash(rtk bypass*)"} <= set(settings.get("permissions", {}).get("deny", [])))
            bad += ["GHM_HOME does not name this GithubMaster"] * (settings.get("env", {}).get("GHM_HOME") != main_checkout(G.parent).as_posix())
            before = tree(repo)
            install(repo)
            bad += ["a second install changed the workspace"] * (tree(repo) != before)
            for itself in (False, True):               # a path from another PC: made true, except in a GithubMaster
                home = Path(tmp) / f"home-{itself}"
                (home / "loadout").mkdir(parents=True)
                (home / "loadout" / ("applyGHM.py" if itself else "x.py")).write_text("", encoding="utf-8")
                settings_merge.env(home, {"GHM_HOME": "/another/pc"})
                install(home)
                now = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))["env"]["GHM_HOME"]
                bad += [f"GHM_HOME after an install in {'GithubMaster itself' if itself else 'a workspace'}: {now}"] * ((now == "/another/pc") != itself)
            settings_merge.merge(repo, deny=["Bash(git reset --hard*)"])        # as deny.base writes it
            home = {**os.environ, "HOME": tmp, "USERPROFILE": tmp, "PATH": held}  # the user's own settings are not read

            def guard(command: str) -> subprocess.CompletedProcess:
                event = {"tool_name": "Bash", "tool_input": {"command": command}}
                return subprocess.run([sys.executable, "-S", "-B", str(copied)], input=json.dumps(event), env=home,
                                      capture_output=True, text=True, encoding="utf-8")
            hole = guard("rtk git reset --hard HEAD~1")
            bad += ["the installed guard let `rtk git reset --hard` past a deny rule"] * (hole.returncode != 2 or "REFUSED" not in hole.stderr)
            calm = guard("rtk git status")
            bad += ["the installed guard spoke on `rtk git status`"] * (calm.returncode != 0 or bool((calm.stdout + calm.stderr).strip()))
        finally:
            os.environ["PATH"] = held
    bad += home_in_worktree_selftest()
    for item in bad:
        print("  " + item)
    print("RTK.BASE FAILED" if bad else "RTK.BASE OK")
    return 1 if bad else 0


def home_in_worktree_selftest() -> list:
    """A GithubMaster in /tmp with a linked worktree: main_checkout() from the worktree names the main checkout."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        main = Path(tmp).resolve() / "GithubMaster"
        (main / "loadout").mkdir(parents=True)
        (main / "loadout" / "x").write_text("x")
        git = lambda *a, cwd=main: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd,
                                                  capture_output=True, text=True, env=clean)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # a hook's GIT_DIR is not this repo's
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x")
        wt = main / ".claude" / "worktrees" / "w"
        git("worktree", "add", "-q", str(wt))
        if not (wt / "loadout").is_dir():
            return ["the worktree selftest could not make a linked worktree: " + git("worktree", "list").stderr.strip()]
        got = [main_checkout(wt), main_checkout(main)]
        held = os.environ.get("PATH", "")
        try:                    # with no git to ask (as when git is too slow to answer): the same, off the files
            os.environ["PATH"] = str(Path(tmp) / "no-git")
            got += [main_checkout(wt), main_checkout(main)]
            alone = main_checkout(Path(tmp))
        finally:
            os.environ["PATH"] = held
        return [f"GHM_HOME from a linked worktree named {g}, not the main checkout" for g in got if g != main] + \
            [f"a folder with no git named {alone}, not itself"] * (alone != Path(tmp))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   (an existing folder), or install.py --selftest")
    # `install.py --selftest` once made a folder named --selftest and installed into it (2026-11-25): refused here
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rtk.base installed")
