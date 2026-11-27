"""SessionStart hook, installed by graphify.base as .claude/hooks/graph_fresh.py. Standard library only.

Keeps the code graph true so that nobody has to run graphify. At every session start it asks whether a
commit or a changed code file is newer than the graph. If so it rebuilds in the background
(`graphify update . --force`, no model call) and waits WAIT seconds for it. --force lets the graph shrink,
so a deleted or archived file leaves it; a rebuild that loses more than half the nodes is thrown away, the
old graph is kept and every session is told until a rebuild holds. It also puts graphify's own git hooks
back when git was pointed at another hooks folder after they were installed (gate.base --commits does that).
What it cannot see until the next commit: a file deleted or moved into an archive folder and not committed.
graphify's own rebuild after a commit has no such guard; this one only guards the rebuilds it starts.
A git worktree has its own graph (aim): its first one is built in the background without making the session
wait, and until it is there the map (graph_map.py) is drawn from the main checkout's.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
OUT = ROOT / "graphify-out"
GRAPH, LOCK, KEPT, REFUSED = OUT / "graph.json", OUT / ".fresh.lock", OUT / ".fresh.kept.json", OUT / ".fresh.refused"
HOME = GRAPH      # the graph of the checkout this file is in: what a new worktree is mapped from until its own is built
# Seconds: a session start waits WAIT for a rebuild; graphify is stopped after LONGEST; a lock older than STUCK
# is a dead one. STUCK is longer than LONGEST, so a lock is never taken from a rebuild that is still running.
WAIT, LONGEST, STUCK = 20, 1500, 1800
SOURCE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".c", ".h", ".cpp", ".cs", ".rb",
          ".php", ".swift", ".sh", ".ps1", ".sql"}


def aim(event: dict) -> Path:
    """Turn to the checkout the session works in, and return it. In a git worktree Claude Code runs the main
    checkout's hooks and names the worktree only in the event, so the graph kept is the one of the checkout
    that holds the session's folder: never this file's own. graph_map.py turns with it."""
    global ROOT, OUT, GRAPH, LOCK, KEPT, REFUSED
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
    held = next((repo for repo in repos_held() if repo == at or repo in at.parents), None)
    return point(held or ROOT)


def point(root: Path) -> Path:
    """Keep the graph of this checkout from here on."""
    global ROOT, OUT, GRAPH, LOCK, KEPT, REFUSED
    ROOT, OUT = root, root / "graphify-out"
    GRAPH, LOCK, KEPT, REFUSED = OUT / "graph.json", OUT / ".fresh.lock", OUT / ".fresh.kept.json", OUT / ".fresh.refused"
    return ROOT


def repos_held() -> list[Path]:
    """The repos a folder holds when it is not one itself (a cloud session with several repos starts in the folder
    that holds them, and loads hooks only from there): their graphs are kept, never one of the folder itself, which
    has no code of its own (graphify: "No code files found", exit 1). The folder may be an empty git repo itself
    (the cloud's /home/user is: no commit, no file), so it counts as holding them while git has no file of its
    own there. [] inside a repo, a repo's submodules included."""
    try:
        held = sorted(child for child in ROOT.iterdir() if child.is_dir() and (child / ".git").exists())
    except OSError:
        return []
    return held if held and not ((ROOT / ".git").exists() and git("ls-files")) else []


def keep_held(wait: int = WAIT) -> str:
    """keep() for every repo the folder holds, sharing one WAIT; each line names its repo."""
    said, end, top = [], time.time() + wait, ROOT
    for repo in repos_held():
        line = keep(max(0, int(end - time.time())), point(repo))
        said += [f"{repo.name}: {line}"] * bool(line)
        point(top)
    return "\n".join(said)


def git(*args: str) -> str:
    """What git prints for this repo, or '' if git refuses or is not there."""
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True, encoding="utf-8",
                                       errors="replace", stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def stale() -> str:
    """Why the graph is behind the repo, or '' when it is not."""
    mark = GRAPH if GRAPH.is_file() else REFUSED if REFUSED.is_file() else None    # a failed first build was tried
    if not mark:
        return "there was no graph"
    built = mark.stat().st_mtime
    if int(git("log", "-1", "--format=%ct") or 0) > built:
        return "a commit was newer than the graph"
    ignore = ROOT / ".graphifyignore"
    if ignore.is_file() and ignore.stat().st_mtime > built:
        return "what the graph leaves out was changed"
    for name in git("ls-files", "-m", "-o", "--exclude-standard").splitlines():
        path = ROOT / name
        if path.suffix in SOURCE and path.is_file() and path.stat().st_mtime > built:
            return f"{name} changed after the graph was built"
    return ""


def nodes() -> int:
    try:
        return len(json.loads(GRAPH.read_text(encoding="utf-8")).get("nodes", []))
    except (OSError, ValueError):
        return 0


def rebuild() -> None:
    """Run detached, holding LOCK. A rebuild that fails (graphify stops, runs past LONGEST, or loses more than
    half the graph) leaves REFUSED saying why: every session is told, doctorGHM counts it, and it is not tried
    again at every session start, because the graph (or REFUSED) is dated now. The next change to the code
    tries again. Dated the last commit's date if that is later: a clock set wrong must not rebuild forever."""
    try:
        if not stale():
            return                     # another rebuild finished between the check and this one starting
        before, failed = nodes(), ""
        if before:
            shutil.copyfile(GRAPH, KEPT)
        try:
            done = subprocess.run(["graphify", "update", ".", "--force"], cwd=ROOT, capture_output=True, timeout=LONGEST)
            failed = "" if done.returncode == 0 else f"graphify stopped with exit code {done.returncode}"
        except subprocess.TimeoutExpired:
            failed = f"graphify did not finish in {LONGEST} seconds"
        after = nodes()
        if before and after * 2 < before:
            shutil.copyfile(KEPT, GRAPH)
            failed = f"the rebuild lost more than half of it ({before} nodes before, {after} after), so the old graph is kept"
        if failed:
            REFUSED.write_text(failed, encoding="utf-8")
        else:
            REFUSED.unlink(missing_ok=True)
        if GRAPH.is_file():
            stamp = max(time.time(), float(git("log", "-1", "--format=%ct") or 0))
            os.utime(GRAPH, (stamp, stamp))
    finally:
        KEPT.unlink(missing_ok=True)
        LOCK.unlink(missing_ok=True)


def git_hooks() -> None:
    folder = git("rev-parse", "--git-path", "hooks")
    hook = ROOT / folder / "post-commit" if folder else None
    if hook and "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
        subprocess.run(["graphify", "hook", "install"], cwd=ROOT, capture_output=True)


def keep(wait: int = WAIT, home: Path | None = None) -> str:
    """Rebuild the graph if it is behind and say what happened in one line ('' when there is nothing to say).
    home: the graph a new worktree is mapped from (this file's checkout unless keep_held names a held repo)."""
    if not shutil.which("graphify"):
        return "THE CODE GRAPH IS OFF: graphify is not installed (uv tool install graphifyy[mcp]). Tell " + OWNER + "."
    git_hooks()
    why = stale()
    home = (home / "graphify-out" / "graph.json") if home else HOME
    first = GRAPH != home and home.is_file() and not GRAPH.is_file() and not REFUSED.is_file()   # a worktree with no graph yet
    if LOCK.is_file() and time.time() - LOCK.stat().st_mtime > STUCK:
        LOCK.unlink(missing_ok=True)
    if why:
        OUT.mkdir(exist_ok=True)
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            pass                       # another hook of this same session start is already rebuilding it
        else:                          # the rebuild is told its checkout: started alone it would take this file's
            quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            subprocess.Popen([sys.executable, "-S", "-B", str(HERE), "--rebuild", str(ROOT)], cwd=ROOT, creationflags=flags, **quiet)
    end = time.time() + (0 if first else wait)
    while LOCK.is_file() and time.time() < end:
        time.sleep(0.5)
    if LOCK.is_file() and first:
        return "This worktree's code graph is being built in the background; until it is there, the map is the main checkout's."
    if LOCK.is_file():
        return f"The code graph is rebuilding in the background ({why or 'started by another hook'}); it may miss the newest files."
    if REFUSED.is_file():
        return "THE CODE GRAPH WAS NOT REBUILT: " + REFUSED.read_text(encoding="utf-8") + ". Tell " + OWNER + "."
    return f"The code graph was rebuilt ({why})." if why else ""


if __name__ == "__main__":
    try:
        event = {"cwd": sys.argv[-1]} if "--rebuild" in sys.argv else {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    try:
        aim(event)
        said = rebuild() if "--rebuild" in sys.argv else keep_held() if repos_held() else keep()
    except Exception as error:         # a graph that cannot be kept fresh must never stop a session from starting
        said = f"(the code graph was not checked: {type(error).__name__}: {error})"
    if said:
        print(said)
