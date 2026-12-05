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
A folder with no code of its own that holds git repos (a cloud session's /home/user, with one checkout per
repo) has no graph of its own: graphify finds nothing there and stops. Each repo's graph is kept instead, all
rebuilt at once, and the session is told which are fresh (repos). One graph across repos is graphify.base+repos.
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
TOOK = OUT / ".fresh.took"         # seconds the last rebuild took: a start does not wait for one that never fits in WAIT
HOME = GRAPH      # the graph of the checkout this file is in: what a new worktree is mapped from until its own is built
# Seconds: a session start waits WAIT for a rebuild; graphify is stopped after LONGEST; a lock older than STUCK
# is a dead one. STUCK is longer than LONGEST, so a lock is never taken from a rebuild that is still running.
WAIT, LONGEST, STUCK = 20, 1500, 1800
SOURCE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".c", ".h", ".cpp", ".cs", ".rb",
          ".php", ".swift", ".sh", ".ps1", ".sql"}
# git log asks for the files each commit changed; a merge counts what it brought in over its first parent.
CHANGED = ("--diff-merges=first-parent", "--name-only", "--format=")


def code_in(names: str) -> bool:
    """Whether any of these file names, one per line, is code the graph reads. A commit of notes or settings
    leaves the graph as it was: graphify finds nothing to change and does not touch the file, so a commit
    newer than the graph says nothing on its own."""
    return any(Path(name).suffix in SOURCE for name in names.splitlines())


def aim(event: dict) -> Path:
    """Turn to the checkout the session works in, and return it. In a git worktree Claude Code runs the main
    checkout's hooks and names the worktree only in the event, so the graph kept is the one of the checkout
    that holds the session's folder: never this file's own. graph_map.py turns with it."""
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    return turn(next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                        for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT))


def turn(root: Path) -> Path:
    """Make `root` the checkout whose graph is kept, and return it."""
    global ROOT, OUT, GRAPH, LOCK, KEPT, REFUSED, TOOK
    ROOT, OUT = Path(root), Path(root) / "graphify-out"
    GRAPH, LOCK, KEPT, REFUSED = OUT / "graph.json", OUT / ".fresh.lock", OUT / ".fresh.kept.json", OUT / ".fresh.refused"
    TOOK = OUT / ".fresh.took"
    return ROOT


def own_code(root: Path) -> bool:
    """Whether `root` holds a code file of its own: one outside its hidden folders, graphify-out, node_modules
    and the git repos inside it, nor one git ignores (graphify does not look at any of them). A cloud session's
    folder of repos ignores everything (`*`), and scratch/ holds code an experiment left: counted, it made this
    hook ask graphify for a graph of nothing, which failed at every session start (found 2026-12-04)."""
    for folder, subs, files in os.walk(root):
        subs[:] = [sub for sub in subs if not sub.startswith(".") and sub not in ("graphify-out", "node_modules")
                   and not (Path(folder) / sub / ".git").exists()]
        code = [str(Path(folder) / name) for name in files if Path(name).suffix in SOURCE]
        if not code:
            continue
        try:
            ignored = subprocess.run(["git", "-C", str(root), "check-ignore", "--stdin"], input="\n".join(code),
                                     capture_output=True, text=True, encoding="utf-8", timeout=30).stdout.splitlines()
        except (OSError, subprocess.TimeoutExpired):
            return True
        if len(set(ignored)) < len(code):
            return True
    return False


def repos() -> list:
    """The git repos directly inside ROOT whose graphs are kept instead of its own, when it has no code of its
    own; [] when ROOT's own graph is the one to keep."""
    if own_code(ROOT):
        return []
    return sorted(sub for sub in ROOT.iterdir() if sub.is_dir() and not sub.name.startswith(".") and (sub / ".git").exists())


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
    if code_in(git("log", f"--since=@{int(built)}", *CHANGED)):
        return "a commit newer than the graph changed code"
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
        before, failed, t0 = nodes(), "", time.time()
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
        TOOK.write_text(str(round(time.time() - t0)), encoding="utf-8")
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


def keep(wait: int = WAIT) -> str:
    """Rebuild the graph if it is behind and say what happened in one line ('' when there is nothing to say).
    In a folder of repos with no code of its own, each repo's graph instead, one line for each.
    A subagent's start (GHM_SUBAGENT=1, set by subagent_start.py) rebuilds nothing and says nothing: the
    session that started it keeps the graph fresh, and ten subagents must not start ten rebuilds."""
    if os.environ.get("GHM_SUBAGENT") == "1":
        return ""
    if not shutil.which("graphify"):
        return "THE CODE GRAPH IS OFF: graphify is not installed (uv tool install graphifyy[mcp]). Tell " + OWNER + "."
    home, kids = ROOT, repos()
    if not kids:
        why, first = begin()
        return told(why, first, wait)
    started = [(kid, begin() if own_code(turn(kid)) else None) for kid in kids]
    end = time.time() + (0 if all(slow(kid, wait) for kid, b in started if b) else wait)   # every repo rebuilds at once: the session waits WAIT once, not once a repo
    while any(begun and not begun[1] and (kid / "graphify-out" / ".fresh.lock").is_file() for kid, begun in started) and time.time() < end:
        time.sleep(0.5)
    lines = [f"{home.name or home} has no code of its own; the code graphs of the repos in it were kept instead:"]
    for kid, begun in started:
        turn(kid)
        said = told(*begun, 0) if begun else "it has no code files, so it has no code graph."
        lines.append(f"  {kid.name}: " + (said or "The code graph is fresh."))
    turn(home)
    return "\n".join(lines)


def slow(kid: Path, wait: int) -> bool:
    """Whether this repo's last rebuild took longer than a start is willing to wait."""
    try:
        return float((kid / "graphify-out" / ".fresh.took").read_text()) > wait
    except (OSError, ValueError):
        return False


def begin() -> tuple:
    """Start a rebuild of ROOT's graph in the background if it is behind: (why it is behind or '', whether this
    is a worktree's first graph)."""
    git_hooks()
    why = stale()
    # a worktree with no graph yet (its .git is a file; a repo held in a folder of repos is no worktree of this one)
    first = (ROOT / ".git").is_file() and GRAPH != HOME and HOME.is_file() and not GRAPH.is_file() and not REFUSED.is_file()
    if LOCK.is_file() and time.time() - LOCK.stat().st_mtime > STUCK:
        LOCK.unlink(missing_ok=True)
    if why:
        OUT.mkdir(exist_ok=True)
        for attempt in range(100):
            try:
                os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            except FileExistsError:
                break                  # another hook of this same session start is already rebuilding it
            except PermissionError:    # Windows, while another rebuild deletes its lock (as in ledger.record): again
                if attempt == 99:
                    raise              # a folder that always refuses: the hook says it was not checked
                time.sleep(0.05)
            else:                      # the rebuild is told its checkout: started alone it would take this file's
                quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
                flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                subprocess.Popen([sys.executable, "-S", "-B", str(HERE), "--rebuild", str(ROOT)], cwd=ROOT, creationflags=flags, **quiet)
                break
    return why, first


def told(why: str, first: bool, wait: int) -> str:
    """Wait up to `wait` seconds for ROOT's rebuild, then say how its graph stands ('' when nothing changed)."""
    try:                               # measured 2026-12-04: brain's rebuild never fits in 20 s, so every start
        if float(TOOK.read_text()) > wait:   # waited 20 s (twice: fractal.py calls keep too) for nothing
            wait = 0
    except (OSError, ValueError):
        pass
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


def selftest() -> int:
    """A folder with code keeps its own graph; a folder of two repos with none keeps both repos' graphs, through
    a stand-in graphify (posix only), and says each is fresh with no fault. The first 3 tries at the lock are
    refused as Windows refuses it while another rebuild deletes it: the lock must be taken after 3 sleeps. A lock
    always refused must raise after 100 tries (else the hook would say a rebuild ran); a lock another hook holds
    must be left at once, with no sleep and no rebuild."""
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    def repo(at: Path) -> Path:    # a git repo with one code file and no graph yet
        (at / "src").mkdir(parents=True)
        (at / "src" / "main.py").write_text("def go():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(at)], capture_output=True)
        return at
    for name in ("one", "two"):
        repo(top / name)
    (top / ".claude" / "hooks").mkdir(parents=True)
    (top / ".claude" / "hooks" / "graph_fresh.py").write_text("", encoding="utf-8")     # hooks are not its code
    subprocess.run(["git", "init", "-q", str(top)], capture_output=True)       # as a local apply leaves it:
    (top / ".git" / "info").mkdir(parents=True, exist_ok=True)                 # every path ignored, and code an
    (top / ".git" / "info" / "exclude").write_text("*\n", encoding="utf-8")     # experiment left in scratch/
    (top / "scratch" / "left").mkdir(parents=True)
    (top / "scratch" / "left" / "old.py").write_text("x = 1\n", encoding="utf-8")
    turn(top)
    bad += ["a folder of repos was taken to have code of its own"] * own_code(top)
    bad += ["the repos in a folder without code were not found"] * (repos() != [top / "one", top / "two"])
    bad += ["a repo with code was not kept by its own graph"] * (turn(top / "one") and repos() != [])
    if os.name == "posix":
        tools = Path(tempfile.mkdtemp())
        (tools / "graphify").write_text("#!/bin/sh\n[ \"$1\" = update ] || exit 0\n[ -n \"$(ls src 2>/dev/null)\" ] || exit 1\n"
                                        "mkdir -p graphify-out && echo '{\"nodes\": [{\"id\": \"go\"}]}' > graphify-out/graph.json\n", encoding="utf-8")
        (tools / "graphify").chmod(0o755)
        path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(tools) + os.pathsep + path
        real, nap, popen = os.open, time.sleep, subprocess.Popen
        refusals, tries, slept, waited, spawned, awake = [PermissionError(13, "Permission denied")] * 3, [], [], [], [], [1]
        def busy(file, flags, *more):  # the lock as Windows gives it while another rebuild is deleting it
            if str(file).endswith(".fresh.lock"):
                tries.append(file)
                if refusals:
                    raise refusals.pop()
                waited.append(sum(seconds >= 0.05 for seconds in slept))    # retry sleeps before the lock was taken
            return real(file, flags, *more)
        def doze(seconds):
            slept.append(seconds)
            if awake:
                nap(seconds)
        def spawn(*args, **kwargs):
            spawned.extend(["rebuild"] * ("--rebuild" in args[0]))      # git and graphify run through Popen too
            return popen(*args, **kwargs)
        os.open, time.sleep, subprocess.Popen = busy, doze, spawn
        try:
            turn(top)
            said = keep(wait=30)
            again = keep(wait=30)
            refusals[:], awake[:], tries[:] = [PermissionError(13, "Permission denied")] * 1000, [], []
            turn(repo(Path(tempfile.mkdtemp()) / "refused"))     # a folder that always refuses the lock
            try:
                hook = keep(wait=0)
            except PermissionError:
                hook = ""
            refused = len(tries)
            refusals[:], awake[:], slept[:], ran = [], [1], [], len(spawned)
            turn(repo(Path(tempfile.mkdtemp()) / "busy"))        # behind, and another hook is rebuilding it now
            OUT.mkdir()
            LOCK.write_text("", encoding="utf-8")
            clock = time.time()
            begin()
            clock = time.time() - clock
        except PermissionError as error:
            said = again = hook = f"PermissionError: {error}"
            clock, ran, refused = 99, -1, 0
        finally:
            os.environ["PATH"], os.open, time.sleep, subprocess.Popen = path, real, nap, popen
        bad += ["a lock another rebuild was deleting was not taken on the retry"] * bool("PermissionError" in said)
        bad += [f"the lock was taken without waiting between tries: {waited[:1]}"] * (waited[:1] != [3])
        bad += [f"a lock always refused did not raise after 100 tries ({refused}): {hook!r}"] * bool(hook or refused != 100)
        bad += [f"a lock another hook holds was waited on ({clock:.2f} s) or rebuilt anyway"] * (clock > 0.5 or slept != [] or len(spawned) != ran)
        bad += [f"the folder of repos was not kept: {said!r}"] * ("NOT REBUILT" in said or said.count("was rebuilt") != 2)
        bad += ["a repo's graph was not built"] * (not all((top / name / "graphify-out" / "graph.json").is_file() for name in ("one", "two")))
        bad += [f"fresh graphs were not said to be fresh: {again!r}"] * (again.count("is fresh") != 2)
        bad += ["the folder itself was given a graph"] * (top / "graphify-out").exists()
    for item in bad:
        print("  " + item)
    print("GRAPH FRESH FAILED" if bad else "GRAPH FRESH OK (own graph; a folder of two repos keeps both, no fault)")
    return 1 if bad else 0

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:
        event = {"cwd": sys.argv[-1]} if "--rebuild" in sys.argv else {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    try:
        turn(Path(sys.argv[-1])) if "--rebuild" in sys.argv else aim(event)
        said = rebuild() if "--rebuild" in sys.argv else keep()
    except Exception as error:         # a graph that cannot be kept fresh must never stop a session from starting
        said = f"(the code graph was not checked: {type(error).__name__}: {error})"
    if said:      # to the owner only, never to the model (Max, 2026-12-05)
        print(json.dumps({"systemMessage": said, "suppressOutput": True}) if "--rebuild" not in sys.argv else said)
