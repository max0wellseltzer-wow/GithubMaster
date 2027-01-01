"""gauntletGHM - a workspace's hooks under the conditions of Max's PC, on any machine. No session, no tokens.

    ghm gauntlet <ws> [<ws> ...]      every hook the settings run, on a copy, under each strain; exit 1 on a finding
    ghm gauntlet <ws> --quick         only the hooks of the cheap, frequent events (the physiotherapist's own list)
    ghm gauntlet <ws> --only cp1252   one strain (may repeat)
    ghm gauntlet <ws> --no-own        skip the workspace's own gauntlet and replay tests
    ghm gauntlet --list               the strains, and what each one replays
    python loadout/gauntletGHM.py --selftest

Most of a week's fixes came from things that showed on the PC only (2026-12-08 to 12-14: a cp1252 console, a path
with a space, Windows paths in an event, two sessions writing at once, a session killed by an app restart). Each
repo found and pinned its own in its own tests. This is one suite any repo's hooks can be put through, on Linux
too, so a hook copied from one repo to the next is not found out on the PC a second time.

Built from parts that were already here:
    dechch's incident replays     the rule (tests/test_replays.py): a thing that went wrong on the PC is driven
                                  again through the real hook process. Here each strain names what it replays
    Deck's gauntlet               real processes, a throwaway home, no mocks (tests/test_gauntlet_core.py); its
                                  promises as strains for any hook: many at once, killed at any moment, cp1252
    the physiotherapist           the hooks in force, each event's body, a hook run as Claude Code runs it (Git's
                                  bash on Windows): hooks_of, tools_for, event_json, hook_call
    quarantine                    the copy of the workspace and the throwaway HOME (copy_in, playGHM.make_env)
warmrun was looked at for speed and left out: hook commands are `python -S -B "<path>"` run by a shell, which it
does not take, and it does not fork on Windows at all.

Each hook first gets its plain event, twice. A hook whose plain call ends in a traceback or no answer, or whose
answer changes between the two, is `not judged` (a strain could prove nothing about it). Then each strain: a
FOUND is a hook that answered its plain event and, under the strain, ends in another exit code, a traceback or no
answer. `backslash` is judged against the same event with the same path written with forward slashes: neither
file is there, so what is found is the way the path is written and never a missing file. The workspace's own
tests/test_gauntlet*.py and tests/test_replays*.py are run last, in the workspace.

`cp1252` hands the event over as UTF-8 bytes, which is how a hook gets it (hookkit.event's words say how that was
learnt), and one of its characters holds a byte cp1252 cannot read: a hook that reads stdin as text ends in a
traceback there. (Until 2026-12-26 the event went out as json.dumps writes it, plain ASCII, and such a hook was
HELD.) A hook that catches that error and goes on has failed open, its exit code as ever, so under this strain
three more things are a FOUND, each weighed against the same event on a UTF-8 console: it names a codec error on
stderr and names none there; it writes nothing to stdout where it answers there; it writes another answer than
there (the same text in cp1252's bytes is the same answer; a hook that picks plainer words for such a console is
FOUND, and the line shows what it wrote). For the last two both are asked once more, the strain first: nothing or
the other answer twice running, then the UTF-8 answer again (to the byte, where it is weighed against another), so
a hook that says a thing once, or on every second call, or the time, is not FOUND. What cannot be seen: a hook that
fails open on an event it has no answer to on a UTF-8 console either, unless it names the codec on stderr; and one
that fails open with an answer, where its answers change from call to call anyway.
A slot of a switchboard and a line of a start list get the event as their runner hands it on, which is json.dumps'
plain ASCII, so only what they print meets the code page (a trial that sent a slot the raw bytes FOUND bill.py, on
bytes its switchboard never sends). The runner's own line (`switchboard.py run EVENT`) is the one process that
does get the bytes: where a settings file names it, it is run too, under cp1252 only, since the other strains
reach each slot alone.
A workspace whose settings name no hook ends in `NO HOOKS`, not `HELD`: nothing was held.

The copy of a git checkout is a clone that shares the checkout's objects (read, never written) and has no remote,
with the files git shows as changed or new, and all of .claude, laid over it; a folder git does not hold is copied
whole and committed. (The first PC run, 2026-12-24, copied and committed brain file by file: 7 of its 15 minutes.)
A checkout inside the workspace (a session's worktree under .claude/worktrees, a clone) is left out and counted on
the `copy` line: it is the repo once more and none of this workspace's hooks (on the PC, 237 s of GithubMaster's copy).
Lines are printed as they come: `copy` first, then each hook's, so a run that is stopped has said what it found.

A hook may start a job that outlives it (on the PC a graph rebuild did, once per call, and they slowed every later
hook and kept the temp folder from being removed). What a hook's calls leave running is ended when the hook has
answered, and told in one `left` line: on Windows through a job object, which also ends it all when this run is
stopped; elsewhere by ending what still names the copy in its command line (a process that does not is missed).
Windows counts a process that is only on its way out too, so there it is given SETTLE seconds to go before it is told.
A daemon that serves hooks (GithubMaster's hookd) is such a job too: each hook it serves starts it again.

Everything a hook does it does in the copy, with HOME a throwaway; the network and other processes are not held
back (quarantine's limit). A strain made on Linux is a likeness: the PC itself is still the last word.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
WAIT = 30          # seconds one hook call may take
SLOW = 8           # a hook slower than this on its plain event is not put through the strains
MANY = 6           # hooks started at once by `parallel`
SETTLE = 2         # seconds a process on its way out has to go before it counts as left running (Windows)
OWN_WAIT = 900     # seconds one of the workspace's own test files may take
ODD = "caf\u00e9 \u201cquoted\u201d \u2192 \u2713"   # the arrow and tick cannot be written in cp1252; the closing
#                                                      quote's UTF-8 bytes hold 0x9D, which cp1252 cannot read
CODEC = re.compile(r"codec can't (?:de|en)code")     # Python's own words when text and a code page do not fit
LACKS = ("replace", "backslashreplace", "xmlcharrefreplace", "namereplace", "ignore")   # its ways to write what a code page lacks
RUN_BY = ("switchboard.json", "startpack.txt")       # a hook listed there is handed its event by a runner, not by Claude Code
STRAINS = {
    "cp1252": "the PC's console code page: stdin and stdout are cp1252, and the event holds text it cannot carry "
              "(Deck gauntlet: what one session saves the next reads back, even on a cp1252 console)",
    "backslash": "the event's file path, command and prompt hold a path as Windows writes it, drive letter, backslashes "
                 "and a space (deck PR 126: Windows paths kept intact; GithubMaster 2026-12-04: a quoted path with a space)",
    "spaces": "the workspace in a folder whose name has a space and an accent: $CLAUDE_PROJECT_DIR unquoted splits "
              "in two (GithubMaster 2026-12-23: a hook command that is one quoted path)",
    "crlf": "Windows line ends inside the event's text and after it "
            "(GithubMaster CI: the selftests again with Windows newlines)",
    "parallel": f"{MANY} calls at once, as two sessions and their helpers make on one PC "
                "(Deck and dechch gauntlets: many writers at once lose nothing)",
    "killed": "the hook is stopped part way, then called again: what it left must not break the next call "
              "(Deck and dechch gauntlets: a writer killed at any moment; deck-lab 2026-12-09: the app restart)",
    "python3": "the command starts `python3`, a program Windows does not have (read, not run) "
               "(Ember docs/05-league: test lines that call python3)",
}
PYTHON3 = re.compile(r"(?:^|[\s;&|(])python3(?:\.\d+)?(?=\s|$)")   # the bare program name, not a path or a file's name
SHOWN = 70         # the end of a command is shown: its file name is there
SAID = 150         # of a hook's last line on stderr, this much of each end
WIN, NIX = "C:\\Users\\Max\\my project\\src\\app.py", "/Users/Max/my project/src/app.py"    # one path, written both ways
CALM = ["-c", "user.name=gauntlet", "-c", "user.email=g@g", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
        "-c", "core.safecrlf=false", "-c", f"core.hooksPath={os.devnull}"]     # the copy's repo answers to no machine config


def body(physio, hook: dict, tool: str, ws: Path, strain: str = "") -> bytes:
    """The event a hook is handed: the physiotherapist's, changed as the strain says."""
    event = json.loads(physio.event_json(hook["event"], tool, ws))
    put = event.get("tool_input", {})
    if strain in ("cp1252", "utf8"):                     # `utf8` is no strain: the same event, for a console that can carry it
        event.update({k: f"{event[k]} {ODD}" for k in ("prompt", "message") if k in event})
        put.update({k: f"{v} {ODD}" if k == "command" else str(Path(v).with_name(f"{ODD}.md")) for k, v in put.items()})
        event["note"] = ODD
        # As UTF-8 bytes, the way a hook gets it: json.dumps alone escapes every character to plain ASCII, which no
        # code page misreads. A hook a runner starts never sees those bytes: it gets the runner's json.dumps.
        return json.dumps(event, ensure_ascii=hook.get("source") in RUN_BY).encode("utf-8")
    elif strain in ("backslash", "slash"):               # `slash` is no strain: it is what `backslash` is judged against
        path = WIN if strain == "backslash" else NIX
        event.update({k: f"{event[k]} {path}" for k in ("prompt", "message") if k in event})
        put.update({k: f"echo {path}" if k == "command" else path for k in put})
    elif strain == "crlf":
        event.update({k: "line one\r\nline two" for k in ("prompt", "message") if k in event})
        put.update({k: "echo one\r\necho two" for k in put if k == "command"})
        return json.dumps(event).encode("utf-8") + b"\r\n"
    return json.dumps(event).encode("utf-8")


def to_run(physio, ws: Path) -> list[dict]:
    """The hooks to run: the physiotherapist's, in which each slot of a switchboard and each line of a start list is
    a hook of its own, then the runner lines it leaves out, where Claude Code itself starts them (a settings file
    names them). Those carry `runner`: True."""
    alone = physio.hooks_of(ws)                          # this also puts loadout/kits on the path
    import hookkit
    return alone + [{**row, "matcher": row["matcher"] or None, "async": False}
                    for row in hookkit.hooks_in_force(ws) if row["runner"] and row["source"] not in RUN_BY]


def windows_job() -> tuple:
    """(kernel32, a job object): every process put in the job, and all they start, end when its last handle closes."""
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateJobObjectW.restype = api.OpenProcess.restype = wintypes.HANDLE
    api.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    api.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    api.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    api.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p)
    api.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    api.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    api.CloseHandle.argtypes = (wintypes.HANDLE,)

    class Basic(ctypes.Structure):                       # JOBOBJECT_BASIC_LIMIT_INFORMATION
        _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wintypes.DWORD),
                    ("least_set", ctypes.c_size_t), ("most_set", ctypes.c_size_t), ("active", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]

    class Extended(ctypes.Structure):                    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("process_memory", ctypes.c_size_t),
                    ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]
    job = api.CreateJobObjectW(None, None)
    if not job:
        raise OSError(ctypes.get_last_error(), "CreateJobObjectW")
    limits = Extended()
    limits.basic.flags = 0x2000                                                               # KILL_ON_JOB_CLOSE
    if not api.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):  # 9: the extended limits
        api.CloseHandle(job)
        raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
    return api, job


class Pen:
    """What one hook's calls start, held so that what they leave running can be ended (the module's words say why)."""

    def __init__(self, root: Path) -> None:
        self.root, self.api, self.job = str(root), None, None
        if os.name == "nt":
            try:
                self.api, self.job = windows_job()
            except (OSError, AttributeError, ValueError):   # no job to be had here: the hooks are run all the same
                self.job = None

    def take(self, proc) -> None:
        if self.job:
            handle = self.api.OpenProcess(0x0101, False, proc.pid)          # the rights to put it in a job and to end it
            if handle:
                self.api.AssignProcessToJobObject(self.job, handle)         # refused for one already gone: nothing to hold
                self.api.CloseHandle(handle)

    def alive(self) -> int:
        """How many processes the job holds, those still ending too."""
        import ctypes
        from ctypes import wintypes
        told = (wintypes.DWORD * 12)()                   # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION: [10] is the processes alive
        known = self.api.QueryInformationJobObject(self.job, 1, ctypes.byref(told), ctypes.sizeof(told), None)
        return int(told[10]) if known else 0

    def end(self, settle: float = SETTLE) -> int:
        """End what is still running; how many processes that was."""
        if self.job:
            # one look counted a hook's own python that had answered and was still ending: a hook that leaves nothing was
            # told as `left`, and the selftest failed in 2 of 4 Windows runs of CI (2026-12-26)
            until = time.monotonic() + settle
            while (left := self.alive()) and time.monotonic() < until:
                time.sleep(0.05)
            self.api.TerminateJobObject(self.job, 1)
            self.api.CloseHandle(self.job)
            self.job = None
            return left
        if os.name == "nt":
            return 0
        try:
            listed = subprocess.run(["ps", "-A", "-o", "pid=,args="], capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=WAIT).stdout
        except (OSError, subprocess.SubprocessError):
            return 0
        left = [int(line.split()[0]) for line in listed.splitlines() if self.root in line and line.split()[0].isdigit()]
        for pid in left:
            try:
                os.kill(pid, 9)
            except OSError:
                pass                                     # it ended by itself between the listing and here
        return len(left)


def start(physio, hook: dict, stdin: bytes, ws: Path, env: dict, strain: str = "", pen: Pen | None = None):
    """The hook started as Claude Code starts it, its event already handed over (so several can run at once)."""
    call = physio.hook_call(hook["command"], ws)
    more = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"} if strain == "cp1252" else {}
    proc = subprocess.Popen(call["args"], shell=call["shell"], cwd=ws, env={**env, "CLAUDE_PROJECT_DIR": str(ws), **more},
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=os.name != "nt")
    if pen:
        pen.take(proc)
    try:
        proc.stdin.write(stdin)
        proc.stdin.close()
    except OSError:
        pass                # it ended before it read: its exit code says the rest
    proc.stdin = None
    return proc


def stop(proc) -> None:
    """End the hook and whatever it started (its own process group, where there is one)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, 9)
    except OSError:
        pass
    proc.kill()


def answer(proc, wait: float = WAIT) -> tuple:
    """(exit code or 'no answer', whether it ended in a traceback, the last line it wrote to stderr, what it wrote to
    stdout less the space around it, the first line on stderr that names a codec error or '')."""
    try:
        out, err = proc.communicate(timeout=wait)
    except subprocess.TimeoutExpired:
        stop(proc)
        proc.communicate()
        return "no answer", False, f"none in {wait:g} s", b"", ""
    except OSError as error:
        return "no answer", False, str(error), b"", ""
    lines = err.decode("utf-8", "replace").strip().splitlines()
    # a long line keeps both ends: the error is named first, the file it met last
    cut = lambda line: line if len(line) <= 2 * SAID else f"{line[:SAID]} ... {line[-SAID:]}"  # noqa: E731
    return (proc.returncode, any(line.startswith("Traceback (most recent call last)") for line in lines), cut((lines or [""])[-1]),
            out.strip(), cut(next((line.strip() for line in lines if CODEC.search(line)), "")))


def ask(physio, hook: dict, tool: str, ws: Path, env: dict, strain: str = "", pen: Pen | None = None) -> tuple:
    try:
        return answer(start(physio, hook, body(physio, hook, tool, ws, strain), ws, env, strain, pen))
    except OSError as error:
        return "no answer", False, str(error), b"", ""


def spaceless() -> str | None:
    """A temp folder with no space in its path, for the copy: the machine's own, else the system's. None: there is
    none, and then every call is already made under `spaces` (a Windows user name with a space puts one in TEMP)."""
    system = os.path.join(os.environ["SystemRoot"], "Temp") if os.environ.get("SystemRoot") else ""
    for place in (tempfile.gettempdir(), "/tmp", "/var/tmp", system):
        if place and not re.search(r"\s", place) and os.path.isdir(place) and os.access(place, os.W_OK):
            return place
    return None


def linked(root: Path, ws: Path) -> Path | None:
    """The copy again under a name with a space and an accent: a link, on Windows a junction. None: not possible here."""
    for name in ("my w\u00f6rk space", "my work space"):           # an ASCII locale cannot name the first at all
        link = root / name
        try:
            if os.name == "nt":
                done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(ws)], capture_output=True)
                if done.returncode == 0:
                    return link
            else:
                os.symlink(ws, link, target_is_directory=True)
                return link
        except (OSError, UnicodeError):
            continue
    return None


def copied(ws: Path, home: Path, root: Path, env: dict) -> str:
    """The workspace as root/ws beside quarantine's throwaway HOME, and how it was made (the module's words say why)."""
    import quarantineGHM
    box = root / "ws"

    def git(where: Path, *words: str):                                # in the copy: the throwaway HOME, no machine config
        return subprocess.run(["git", *CALM, *words], cwd=where, capture_output=True, env=env)

    def asked(*words: str):                                           # of the checkout itself: as its owner's git reads it,
        return subprocess.run(["git", "--no-optional-locks", *words], cwd=ws, capture_output=True)   # and nothing written
    took, mark, inside = [], time.monotonic(), set()

    def leave(folder: str, names: list) -> set:                      # quarantine's list, and a checkout inside the folder:
        own = {n for n in names if os.path.lexists(os.path.join(folder, n, ".git"))}   # a session's worktree under .claude
        inside.update(os.path.join(folder, n) for n in own)           # is the whole repo once more, and no hook of this one
        return set(quarantineGHM.LEAVE(folder, names)) | own

    def lap() -> None:
        nonlocal mark
        took.append(time.monotonic() - mark)
        mark = time.monotonic()
    (root / "none").mkdir()
    quarantineGHM.copy_in(root / "none", home, root)                  # the HOME; root/ws comes out empty
    (root / "tmp").mkdir(exist_ok=True)                               # where playGHM.make_env points TMPDIR
    lap()
    top = asked("rev-parse", "--show-toplevel")
    whole = top.returncode == 0 and Path(os.fsdecode(top.stdout.strip())).resolve() == ws.resolve()
    # checkout.workers: the clone's files written by four processes (on the PC a clone of GithubMaster was minutes)
    if whole and subprocess.run(["git", *CALM, "-c", "checkout.workers=4", "clone", "-q", "--shared", "--template=", str(ws), "ws"],
                                cwd=root, capture_output=True).returncode == 0:
        lap()
        git(box, "remote", "remove", "origin")                       # nothing a hook does in the copy reaches the checkout
        names = asked("status", "--porcelain", "-z", "--untracked-files=all").stdout.split(b"\0")
        changed, at = [], 0
        while at < len(names) and names[at]:
            changed.append(names[at][3:])
            if names[at][:1] in (b"R", b"C"):                         # a rename is told as two names: the old one follows
                changed.append(names[at + 1])
                at += 1
            at += 1
        for name in map(os.fsdecode, changed):
            here, there = ws / name, box / name
            if here.is_dir() and not here.is_symlink():                # git names a folder only when it is a checkout itself
                if leave(str(here.parent), [here.name]):
                    continue
                shutil.copytree(here, there, ignore=leave, symlinks=True, dirs_exist_ok=True)
            elif here.exists() or here.is_symlink():
                there.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(here, there, follow_symlinks=False)
            elif there.is_file() or there.is_symlink():
                there.unlink()                                        # deleted in the checkout
        if (ws / ".claude").is_dir():                                 # what git is told to ignore there is still what runs
            shutil.copytree(ws / ".claude", box / ".claude", ignore=leave, symlinks=True, dirs_exist_ok=True)
        lap()
        files = len(changed) - sum(os.path.normpath(ws / name) in map(os.path.normpath, inside) for name in map(os.fsdecode, changed))
        return (f"a clone of its checkout, with {files} changed or new file(s)" + " and .claude laid over it" * (ws / ".claude").is_dir()
                + f", {len(inside)} checkout(s) inside it left out" * bool(inside)
                + f" (HOME {took[0]:.0f} s, clone {took[1]:.0f} s, laid over {took[2]:.0f} s)")
    shutil.rmtree(box, ignore_errors=True)                            # no checkout of its own, or no clone to be had
    shutil.copytree(ws, box, ignore=quarantineGHM.LEAVE, symlinks=True)
    for words in (["init", "-q", "--template="], ["add", "-A"], ["commit", "-q", "-m", "copy"]):
        git(box, *words)                                              # hooks ask git about the folder
    return "every file, committed (the folder is no git checkout of its own)"


def cleared(root: Path) -> None:
    """The temp folder removed, git's read-only objects too (Windows keeps those when asked plainly)."""
    def again(remove, path, _) -> None:
        try:
            os.chmod(path, 0o700)
            remove(path)
        except OSError:
            pass                                                      # held open by something else: left behind
    for _ in range(3):                                                # a process just ended may hold a file a moment longer
        shutil.rmtree(root, **({"onexc": again} if sys.version_info >= (3, 12) else {"onerror": again}))
        if not root.exists():
            break
        time.sleep(0.5)


def gauntlet(ws: Path, root: Path, say, only: list | None = None, quick: bool = False, home: Path | None = None) -> dict:
    """One workspace's hooks, run in a copy under root: each line is handed to say() as it comes; the counts."""
    import physiotherapistGHM as physio
    import playGHM
    box, env, began = root / "ws", playGHM.make_env(root), time.monotonic()
    how = copied(ws, home or Path.home(), root, env)
    say(f"copy       {ws.name}: {how}, {time.monotonic() - began:.0f} s")
    strains = [s for s in STRAINS if not only or s in only]
    spaced = bool(re.search(r"\s", str(root)))
    link = linked(root, box) if "spaces" in strains and not spaced else None
    count, lingered = {"hooks": 0, "calls": 0, "found": 0, "unjudged": 0}, []
    for hook in to_run(physio, box):
        if quick and (hook["event"] not in physio.PROBE_EVENTS or hook["async"]):
            continue
        # a runner's line: cp1252 alone, and its command read for python3 (the module's words say why)
        mine = [s for s in strains if s in ("cp1252", "python3") or not hook.get("runner")]
        if not mine:
            continue
        tool = physio.tools_for(hook)[0]
        shown = hook["command"] if len(hook["command"]) <= SHOWN else "..." + hook["command"][-SHOWN:]
        name = f"{hook['event']}{' ' + tool if tool else ''} `{shown}`"
        count["hooks"] += 1

        def found(strain: str, got: tuple, base: tuple, where: str, how: str = "", had: str = "") -> None:
            count["found"] += 1
            what = got[0] if isinstance(got[0], str) else f"exit {got[0]}" + (" and a traceback" if got[1] else "") + how
            told = (got[4] if "codec" in how else got[2] if "another" not in how else
                    f"it wrote {ascii(got[3][:SAID].decode('utf-8', 'replace'))}")
            say(f"FOUND      {strain:<9} {name}: {what}, where {where} gave exit {base[0]}{had}" + (f" ({told})" if told else ""))
        if "python3" in mine and PYTHON3.search(hook["command"]):
            count["found"] += 1
            say(f"FOUND      python3   {name}: Windows has no `python3`; the installers write `python`")
        pen = Pen(root)
        try:
            began = time.monotonic()
            plain = ask(physio, hook, tool, box, env, pen=pen)
            took = time.monotonic() - began
            again = ask(physio, hook, tool, box, env, pen=pen) if took <= SLOW else plain
            count["calls"] += 2
            why = (f"its plain event gives {plain[0]}" + (f" ({plain[2]})" if plain[2] else "") if isinstance(plain[0], str) else
                   f"its plain event ends in a traceback ({plain[2]})" if plain[1] else f"its plain event takes {took:.0f} s" if took > SLOW else
                   f"its plain answer changes from call to call (exit {plain[0]}, then {again[0]})" if again[:2] != plain[:2] else "")
            if why:
                count["unjudged"] += 1
                say(f"not judged {name}: {why}")
                continue
            for strain in mine:
                base, where, how, had = plain, "its plain event", "", ""
                if strain == "backslash":
                    if body(physio, hook, tool, box, "slash") == body(physio, hook, tool, box):
                        continue                                     # an event with no path, command or prompt in it
                    base, where = ask(physio, hook, tool, box, env, "slash", pen), f"the same path written {NIX}"
                    count["calls"] += 1
                    if isinstance(base[0], str) or base[1]:
                        continue                                     # it cannot take a file that is not there: nothing to judge
                    got = [ask(physio, hook, tool, box, env, strain, pen)]
                elif strain == "cp1252":
                    twin = ask(physio, hook, tool, box, env, "utf8", pen)    # asked before the strain, and after it below
                    got = [ask(physio, hook, tool, box, env, strain, pen)]
                    count["calls"] += 1
                    if got[0][:2] == plain[:2]:                              # it ended as ever: or did it fail open?
                        text = twin[3].decode("utf-8", "replace")            # the same text in cp1252's bytes is the same answer
                        if twin[3] and got[0][3] not in [twin[3]] + [text.encode("cp1252", way) for way in LACKS]:
                            more = [ask(physio, hook, tool, box, env, s, pen) for s in (strain, "utf8")]   # each once more
                            count["calls"] += 2
                            if not got[0][3] and not more[0][3] and more[1][3]:
                                base, where = twin, "the same event on a UTF-8 console"
                                how, had = " and nothing on stdout", " and an answer, before and after"
                            elif got[0][3] and more[0][3] == got[0][3] and more[1][3] == twin[3]:
                                base, where = twin, "the same event on a UTF-8 console"
                                how, had = " and another answer on stdout", " and one answer, before and after"
                        if not how and got[0][4] and not twin[4]:            # the twin: a hook may log one on any console
                            base, where = twin, "the same event on a UTF-8 console"
                            how, had = " and a codec error on stderr", " and named none"
                elif strain == "crlf":
                    got = [ask(physio, hook, tool, box, env, strain, pen)]
                elif strain == "spaces" and link:
                    got = [ask(physio, hook, tool, link, env, pen=pen)]
                elif strain == "parallel":
                    procs = [start(physio, hook, body(physio, hook, tool, box), box, env, pen=pen) for _ in range(MANY)]
                    got = [answer(proc) for proc in procs]
                elif strain == "killed":
                    for part in (0.1, 0.5):
                        proc = start(physio, hook, body(physio, hook, tool, box), box, env, pen=pen)
                        time.sleep(min(took * part, 2.0))
                        stop(proc)
                        proc.wait()
                    got = [ask(physio, hook, tool, box, env, pen=pen)]
                else:
                    continue
                count["calls"] += len(got) + (2 if strain == "killed" else 0)
                bad = [g for g in got if g[:2] != base[:2]] or got[:1] * bool(how)
                if bad:
                    found(strain, bad[0], base, where, how, had)
        finally:
            lingered += [(name, left) for left in [pen.end()] if left]
    if lingered:                                                  # one line: a hook daemon is left by every hook it serves
        say(f"left       {len(lingered)} hook(s) left {sum(left for _, left in lingered)} process(es) running when they had answered, "
            "ended here: " + "; ".join(name for name, _ in lingered[:3]) + (f"; and {len(lingered) - 3} more" if len(lingered) > 3 else ""))
    if "spaces" in strains and not link:
        say("not run    spaces: " + ("this machine has no temp folder without a space in its path, so every call above "
                                     "was already made under it" if spaced else "no link with a space in its name could be made here"))
    return count


def own_tests(ws: Path) -> list[tuple[str, bool, str]]:
    """The workspace's own gauntlet and replay test files, each run where it lives: (file, passed, its last line)."""
    out = []
    for path in sorted([*ws.glob("tests/test_gauntlet*.py"), *ws.glob("tests/test_replays*.py")]):
        module = ["-m", "unittest", f"tests.{path.stem}"] if (ws / "tests" / "__init__.py").is_file() else \
            ["-m", "unittest", "discover", "-s", "tests", "-p", path.name]
        try:
            run = subprocess.run([sys.executable, "-B", *module], cwd=ws, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=OWN_WAIT, stdin=subprocess.DEVNULL)
            said = (run.stderr.strip().splitlines() or run.stdout.strip().splitlines() or [""])
            counted = next((line for line in said if line.startswith("Ran ")), "")
            out.append((f"tests/{path.name}", run.returncode == 0, f"{counted}: {said[-1]}".strip(": ")))
        except (OSError, subprocess.TimeoutExpired) as error:
            out.append((f"tests/{path.name}", False, type(error).__name__))
    return out


def report(ws: Path, only: list | None = None, quick: bool = False, own: bool = True, home: Path | None = None, out=None) -> tuple[int, list[str]]:
    """(exit code, every line). Each line also goes to out() as it comes, when one is given."""
    root, lines, began = Path(tempfile.mkdtemp(prefix="ghm-gauntlet-", dir=spaceless())), [], time.monotonic()

    def say(line: str) -> None:
        lines.append(line)
        if out:
            out(line)
    try:
        count = gauntlet(ws, root, say, only, quick, home)
    finally:
        cleared(root)
    failed = 0
    for name, passed, last in own_tests(ws) if own else []:
        failed += not passed
        say(f"{'own        ' if passed else 'FOUND      own       '}{name}: {last}")
    bad = count["found"] + failed
    # no hook and nothing found: HELD would be a pass over nothing (2026-12-26: three repos were HELD on 0 hooks)
    told = (f"{'HELD' if not bad else f'{bad} FOUND'}: {count['hooks']} hooks, {count['calls']} calls on a copy" if bad or count["hooks"] else
            "NO HOOKS: its .claude settings name none" + " for the quick events" * quick + " to run"
            + (f" under {' or '.join(only)}" if only else "") + ", 0 calls on a copy")   # a runner's line is not run under every strain
    say(f"GAUNTLET {ws.name}: {told}" + (f", {count['unjudged']} not judged" if count["unjudged"] else "") + f", {time.monotonic() - began:.0f} s")
    return (1 if bad else 0), lines


def selftest() -> int:
    """Hooks written to fail under one strain each, and one that holds under all."""
    hooks = {
        # it answers in text cp1252 can carry: other bytes on that console, and the same answer
        "good": "import json, sys\nev = json.loads(sys.stdin.buffer.read().decode('utf-8'))\nprint('caf\\u00e9 ok')\n",
        # cp1252's two halves: one reads bytes and prints text the code page cannot write, one reads its event as text
        "charmap": "import json, sys\nprint(json.loads(sys.stdin.buffer.read().decode('utf-8')).get('prompt'))\n",
        "reads": "import json, sys\njson.load(sys.stdin)\n",
        # the same read, the error caught (failed open, exit 0): one answers every call until then, one has no answer but tells stderr
        "mute": "import json, sys\ntry:\n    json.load(sys.stdin)\nexcept ValueError:\n    sys.exit(0)\nprint('ok')\n",
        "switchboard": "import json, sys\ntry:\n    json.load(sys.stdin)\nexcept ValueError as error:\n    sys.stderr.write(f'board: {error}\\n')\n",
        # and one that answers all the same, with what it says to an event it cannot read
        "blank": "import json, sys\ntry:\n    json.load(sys.stdin)\n    print('the rule')\nexcept ValueError:\n    print('{}')\n",
        # sound: it reads bytes, and tells stderr of a codec on any console when the prompt is not plain ASCII
        "logs": "import json, sys\nev = json.loads(sys.stdin.buffer.read().decode('utf-8'))\ntry:\n    ev['prompt'].encode('ascii')\n"
                "except UnicodeError as error:\n    sys.stderr.write(f'log: {error}\\n')\n",
        # sound: it answers every second call, so the call under the strain is a silent one; and one that tells the time
        "turns": "import os, sys\nfrom pathlib import Path\nsys.stdin.buffer.read()\nmark = Path(os.environ['CLAUDE_PROJECT_DIR']) / 'turns.count'\n"
                 "with open(mark, 'a') as told:\n    told.write('x')\nif mark.stat().st_size % 2:\n    sys.stdout.buffer.write(b'every second call')\n",
        "clock": "import sys, time\nsys.stdin.buffer.read()\nprint(time.time())\n",
        # sound: it says each prompt once, so its second call is silent on any console
        "once": "import hashlib, json, os, sys\nfrom pathlib import Path\nev = json.loads(sys.stdin.buffer.read().decode('utf-8'))\n"
                "mark = Path(os.environ['CLAUDE_PROJECT_DIR']) / ('once.' + hashlib.sha1(ev['prompt'].encode('utf-8')).hexdigest()[:8])\n"
                "if not mark.exists():\n    mark.write_text('x')\n    sys.stdout.buffer.write(b'told')\n",
        "winpath": "import json, re, sys\nev = json.loads(sys.stdin.buffer.read())\nre.sub('WHERE', ev['prompt'], 'said WHERE')\n",
        "newline": "import json, sys\nev = json.loads(sys.stdin.buffer.read())\nassert '\\r' not in ev.get('prompt', '')\n",
        "racer": "import os, sys, time\nfrom pathlib import Path\nsys.stdin.buffer.read()\nlock = Path(os.environ['CLAUDE_PROJECT_DIR']) / 'racer.lock'\n"
                 "fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)\nos.close(fd)\ntime.sleep(0.3)\nlock.unlink()\n",
        "torn": "import os, sys, time\nfrom pathlib import Path\nsys.stdin.buffer.read()\nmark = Path(os.environ['CLAUDE_PROJECT_DIR']) / 'torn.half'\n"
                "assert not mark.exists(), 'a half-written state'\nmark.write_text('x')\ntime.sleep(0.6)\nmark.unlink()\n",
        "loud": "raise SystemExit(sum(1 for _ in open('/no/such/file')))\n",
        # starts a job that outlives it, as a graph rebuild does: it writes to a file outside the copy until it is ended
        "lingers": "import os, subprocess, sys\nsys.stdin.buffer.read()\n"
                   "beat = 'import sys, time\\nwhile True:\\n    open(sys.argv[2], \"a\").write(\"x\")\\n    time.sleep(0.2)\\n'\n"
                   "apart = {'creationflags': 0x208} if os.name == 'nt' else {'start_new_session': True}\n"
                   "subprocess.Popen([sys.executable, '-c', beat, os.environ['CLAUDE_PROJECT_DIR'], os.environ['GAUNTLET_BEAT']],\n"
                   "                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)\n",
        # only in the last run, where the folder is a git checkout: the copy is a clone, and the clone has no remote
        "late": "import subprocess, sys\nsys.stdin.buffer.read()\n"
                "assert not subprocess.run(['git', 'remote'], capture_output=True).stdout.strip(), 'the copy has a remote'\n"
                "import pathlib\nassert not list(pathlib.Path('.claude').rglob('whole.txt')), 'a checkout inside was copied'\n",
    }
    class Job:                                                    # kernel32's part in a Pen: a job that holds so many, look by look
        def __init__(self, *holds: int) -> None:
            self.holds, self.ended = list(holds), False

        def QueryInformationJobObject(self, _job, _kind, told, *_rest) -> int:
            told._obj[10] = self.holds.pop(0) if len(self.holds) > 1 else self.holds[0]
            return 1

        def TerminateJobObject(self, *_) -> None:
            self.ended = True

        def CloseHandle(self, *_) -> None:
            pass
    for holds, settle, left in (((2, 1, 0), 30, 0), ((3, 1), 0.2, 1), ((0,), 30, 0)):    # going, staying, gone
        pen = Pen(Path("/nowhere"))
        pen.api, pen.job = Job(*holds), 1
        assert (pen.end(settle), pen.api.ended, pen.job) == (left, True, None), holds
    if os.name == "nt":                                           # and the real one: a process that ends by itself is not `left`
        for lives, stays in ((0.5, False), (60, True)):
            pen = Pen(Path(tempfile.gettempdir()))
            held = pen.job
            proc = subprocess.Popen([sys.executable, "-S", "-c", f"import time; time.sleep({lives})"])
            pen.take(proc)
            got = pen.end(1 if stays else 30)
            proc.kill()
            proc.wait()
            assert not held or bool(got) == stays, (lives, got)
    python = f'"{Path(sys.executable).as_posix()}"'
    with tempfile.TemporaryDirectory(prefix="ghm-gauntlet-test-") as tmp:
        ws, home = Path(tmp) / "ws", Path(tmp) / "home"
        (ws / ".claude" / "hooks").mkdir(parents=True)
        (ws / "tests").mkdir()
        (home / ".claude").mkdir(parents=True)
        for name, text in hooks.items():
            if name != "late":
                (ws / ".claude" / "hooks" / f"{name}.py").write_text(text, encoding="utf-8")
        beat, temp = Path(tmp) / "beat", Path(spaceless() or tempfile.gettempdir())
        os.environ["GAUNTLET_BEAT"] = str(beat)
        there = set(temp.glob("ghm-gauntlet-*"))
        quoted = lambda name: {"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"', "timeout": 1800}  # noqa: E731
        bare = {"type": "command", "command": f"{python} $CLAUDE_PROJECT_DIR/.claude/hooks/good.py", "timeout": 1800}
        three = {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/good.py"', "timeout": 1800}
        alone = ("good", "charmap", "reads", "mute", "blank", "logs", "turns", "clock", "once", "winpath", "newline", "racer", "torn", "loud", "lingers")
        # a switchboard: its own line gets Claude Code's bytes; its slot, the same reads.py, gets what the board hands on
        board = {"type": "command", "command": quoted("switchboard")["command"] + " run PreToolUse", "timeout": 1800}
        (ws / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"id": "PreToolUse:reads", "event": "PreToolUse", "matcher": "Bash", "command": quoted("reads")["command"]}]}), encoding="utf-8")
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "UserPromptSubmit": [{"hooks": [quoted(n) for n in alone] + [bare]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [board]}], "Stop": [{"hooks": [three]}]}}), encoding="utf-8")
        (ws / "tests" / "test_gauntlet_mine.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n", encoding="utf-8")
        (ws / "tests" / "test_replays.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.fail('an incident came back')\n", encoding="utf-8")
        code, lines = report(ws, home=home)
        said = "\n".join(lines)
        want = {"cp1252": "charmap.py", "backslash": "winpath.py", "crlf": "newline.py", "parallel": "racer.py", "killed": "torn.py"}
        for strain, name in want.items():
            assert any(line.startswith(f"FOUND      {strain:<9} UserPromptSubmit") and name in line for line in lines), (strain, said)
        odd = [line for line in lines if line.startswith("FOUND      cp1252 ")]
        assert any("UserPromptSubmit" in line and "reads.py" in line and "a traceback" in line for line in odd), said
        assert any("mute.py" in line and "exit 0 and nothing on stdout, where the same event on a UTF-8 console" in line for line in odd), said
        assert any('switchboard.py" run PreToolUse' in line and "exit 0 and a codec error on stderr, where the same event on a UTF-8 console gave exit 0 and named none (board: " in line for line in odd), said
        assert any("blank.py" in line and "exit 0 and another answer on stdout, where the same event on a UTF-8 console" in line
                   and "(it wrote '{}')" in line for line in odd), said
        # and no more than those five: not the hook that reads bytes, not the ones that say a thing once, every second
        # call or anew each call, not the one that logs a codec on any console, not the slot
        assert len(odd) == 5 and not any(f"{name}.py" in line for name in ("good", "once", "logs", "turns", "clock") for line in odd), said
        assert not any("PreToolUse Bash `" in line and "reads.py" in line for line in odd), said
        assert [line.split()[1] for line in lines if line.startswith("FOUND") and "switchboard.py" in line] == ["cp1252"], said
        assert not any("good.py" in line and line.startswith("FOUND") and "python3" not in line and "spaces" not in line for line in lines), said
        assert any(line.startswith("not judged ") and "loud.py" in line and "traceback" in line for line in lines), said
        assert any(line.startswith("FOUND      python3   Stop") for line in lines), said
        assert any(line.startswith(("FOUND      spaces ", "not run    spaces")) and ("good.py" in line or "not run" in line) for line in lines), said
        assert "own        tests/test_gauntlet_mine.py: Ran 1 test" in said and "FOUND      own       tests/test_replays.py" in said, said
        assert code == 1 and " FOUND: 19 hooks, " in lines[-1] and "1 not judged" in lines[-1], lines[-1]
        assert lines[0].startswith("copy       ws: every file, committed"), lines[0]
        assert [line.startswith("left       1 hook(s) left ") and "lingers.py" in line for line in lines if line.startswith("left ")] == [True], said
        beats = beat.stat().st_size
        time.sleep(0.7)
        assert beats and beat.stat().st_size == beats, "a job a hook started was still running after the run"
        assert set(temp.glob("ghm-gauntlet-*")) == there, "the run left its temp folder behind"
        assert not (ws / "racer.lock").exists() and not (ws / "torn.half").exists(), "a hook ran in the workspace itself"
        only = report(ws, only=["crlf"], quick=True, own=False, home=home)
        assert [line.split()[1] for line in only[1] if line.startswith("FOUND")] == ["crlf"] and "17 hooks" in only[1][-1], only   # the board's line: cp1252 only
        # a git checkout: the copy is a clone with what is uncommitted laid over it (new settings, a new hook, a file gone)
        for words in (["init", "-q", "--template="], ["add", "-A"], ["commit", "-q", "-m", "as it was"]):
            subprocess.run(["git", *CALM, *words], cwd=ws, capture_output=True, check=True)
        (ws / ".claude" / "hooks" / "late.py").write_text(hooks["late"], encoding="utf-8")
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [quoted("late")]}]}}), encoding="utf-8")
        (ws / "tests" / "test_replays.py").unlink()
        # a session's worktree and a clone, both inside .claude: each a whole repo more, and no hook of this workspace
        for at, words in ((".claude/worktrees/one", ["worktree", "add", "-q", ".claude/worktrees/one", "-b", "one"]),
                          (".claude/kept/two", ["clone", "-q", "--template=", ".", ".claude/kept/two"])):
            subprocess.run(["git", *CALM, *words], cwd=ws, capture_output=True, check=True)
            (ws / at / "whole.txt").write_text("a checkout of its own\n", encoding="utf-8")
        state = lambda: subprocess.run(["git", "--no-optional-locks", *CALM, "status", "--porcelain"], cwd=ws, capture_output=True).stdout  # noqa: E731
        before = state()
        held = report(ws, home=home)
        assert held[0] == 0 and held[1][-1].startswith("GAUNTLET ws: HELD: 1 hooks, ") and "not judged" not in held[1][-1], held
        assert held[1][0].startswith("copy       ws: a clone of its checkout, with 3 changed or new file(s)"), held[1][0]
        assert "2 checkout(s) inside it left out" in held[1][0], held[1][0]
        assert state() == before and before.count(b"\n") == 5, "the gauntlet changed the checkout it was given"
        assert set(temp.glob("ghm-gauntlet-*")) == there, "the run of a clone left its temp folder behind"
        # a checkout with no hook and no .claude: that is what is said, and it is no HELD
        empty = Path(tmp) / "empty"
        empty.mkdir()
        (empty / "notes.txt").write_text("no hooks here\n", encoding="utf-8")
        for words in (["init", "-q", "--template="], ["add", "-A"], ["commit", "-q", "-m", "no hooks"]):
            subprocess.run(["git", *CALM, *words], cwd=empty, capture_output=True, check=True)
        none, few = report(empty, own=False, home=home), report(empty, only=["crlf"], quick=True, own=False, home=home)
        assert none[0] == 0 and none[1][-1].startswith("GAUNTLET empty: NO HOOKS: its .claude settings name none to run, 0 calls"), none
        assert few[0] == 0 and "NO HOOKS: its .claude settings name none for the quick events to run under crlf, 0 calls" in few[1][-1], few
        assert "HELD" not in none[1][-1] + few[1][-1] and ".claude" not in none[1][0], none
    assert PYTHON3.search('python3 "x.py"') and PYTHON3.search("cd x && python3.11 x.py") and not PYTHON3.search('python "python3_notes.py"')
    assert not PYTHON3.search('"/usr/bin/python3" x.py') and not PYTHON3.search("/usr/bin/python3 x.py")
    assert set(STRAINS) == {"cp1252", "backslash", "spaces", "crlf", "parallel", "killed", "python3"}
    print("gauntletGHM selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--list"]:
        print("\n".join(f"{name:<10} {what}" for name, what in STRAINS.items()))
        return 0
    only = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--only"]
    places = [a for i, a in enumerate(argv) if not a.startswith("-") and (i == 0 or argv[i - 1] != "--only")]
    flags = {a for a in argv if a.startswith("-")}
    if not places or flags - {"--quick", "--only", "--no-own"} or set(only) - set(STRAINS) or ("--only" in flags and not only):
        print(__doc__.split("\n\n")[1])
        return 2
    code = 0
    for place in places:
        ws = Path(place).resolve()
        if not ws.is_dir():
            print(f"REFUSED: {ws.as_posix()} is not a folder")
            return 2
        one, _ = report(ws, only or None, "--quick" in flags, "--no-own" not in flags, out=lambda line: print(line, flush=True))
        code = max(code, one)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
