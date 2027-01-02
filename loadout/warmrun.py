"""warmrun: run Python scripts one after another, each in a fresh child forked from one warm interpreter.

A preset or a stack runs ~40 installers, each its own program (`python -B install.py <repo> ...`), and a bench
selftest applies presets many times: 283 starts in everywhereGHM's alone, ~77 ms each, of which ~60 ms was the
interpreter starting and importing the same standard library and settings_merge again (2026-12-13). Here one server
process starts once, imports those, and forks a child per script: the child runs the script as `__main__`, with its
own argv, sys.path[0], cwd and stdin, and exits with the code `python script` would have. Nothing is shared between
two scripts but modules imported before any of them ran, which no script has touched.

    with warmrun.Runner(env) as run:
        code = run([sys.executable, "-B", "x/install.py", repo])    # the same list subprocess.run would take

Falls back to a plain subprocess wherever the result could differ: no os.fork (Windows), a command that is not
`<this python> [-B] script.py ...`, or an environment other than the one the server was started with (the
interpreter reads PYTHON* variables, and settings_merge reads HOME, only when it starts). GHM_WARMRUN=0 turns it off.

`python [-B] -m pytest ARGS` has a server of its own, Runner("pytest") (2026-12-13: deep.check ran ~20 pytest runs,
each importing pytest anew). That server imports pytest and nothing else: the modules this file imported for itself
are taken out of sys.modules first, so a child starts with what `python -m pytest` has before it reads its arguments.
Plugins, conftest files and the code under test load in the child, after the fork, from the disk as it is then (a
mutation run edits a file between runs), in the child's cwd (rootdir and conftest discovery), with the child's own
os.environ and a random module seeded anew. Plain subprocess instead when a name the server imported (pytest, its
own packages, the standard library it pulled in) is also a file or folder in the cwd, which would shadow it.
Standard library only.
"""

from __future__ import annotations

import sys

AT_START = frozenset(sys.modules)        # what the interpreter itself imported before this file ran
PYTEST_WARM: frozenset = frozenset()     # the pytest server's modules once pytest was imported (serve() sets it)

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WARM = ("argparse", "json", "re", "shutil", "subprocess", "tempfile", "textwrap", "fnmatch", "hashlib", "pathlib",
        "collections", "datetime", "glob", "difflib", "settings_merge")


KINDS = ("script", "pytest")
# a pytest child takes these from its request, and no interpreter reads them as it starts (PYTHONDONTWRITEBYTECODE
# becomes sys.dont_write_bytecode there): they may differ from the server's. The rest are what `sh -c` sets.
QUIET_KEYS = ("PYTHONDONTWRITEBYTECODE", "PWD", "OLDPWD", "SHLVL", "_")


def usable(command: list, env: dict | None, server_env: dict | None, kind: str = "script") -> str:
    """The script a warm child can run for COMMAND ("-m pytest" for kind "pytest"), or "" where only a fresh
    interpreter gives the same result."""
    import socket
    if not hasattr(os, "fork") or not hasattr(socket, "send_fds") or sys.platform == "win32" \
            or os.environ.get("GHM_WARMRUN") == "0":
        return ""
    if len(command) < 2 or os.path.realpath(command[0]) != os.path.realpath(sys.executable):
        return ""
    rest = list(command[1:])
    if rest[0] == "-B":
        rest = rest[1:]
    if kind == "pytest":
        if rest[:2] != ["-m", "pytest"]:
            return ""
        if server_env is not None:
            mine = dict(os.environ if env is None else env)
            if {k: v for k, v in mine.items() if k not in QUIET_KEYS} != \
                    {k: v for k, v in server_env.items() if k not in QUIET_KEYS}:
                return ""
        return "-m pytest"
    if not rest or not rest[0].endswith(".py") or not os.path.isfile(rest[0]):
        return ""
    if server_env is not None and dict(os.environ if env is None else env) != server_env:
        return ""
    return rest[0]


SHELL = set("$`\\!*?[]{}~;&|<>()#\n\r")


def words(command: str) -> list | None:
    """A shell command line as the argv `sh -c` would run, or None when the shell could do more than split words
    (a variable, a glob, a pipe, a redirect, an escape ...): only then may a list stand in for shell=True."""
    import shlex
    if not command or SHELL & set(command):
        return None
    try:
        argv = shlex.split(command)
    except ValueError:
        return None
    return argv or None


SH_ADDS: dict = {}          # {the env, as items: what `sh -c` changes in it}, asked once per env


def shell_env(env: dict | None, cwd: str, argv0: str) -> dict:
    """The environment `sh -c "<argv0> ..."` hands its command, run in CWD: dash and bash set PWD (bash also SHLVL
    and _). Asked of this machine's sh once per env (`exec env`, ~2 ms); a value that was the cwd or env's own path
    stands for CWD or ARGV0."""
    env = dict(os.environ if env is None else env)
    key = frozenset(env.items())
    if key not in SH_ADDS:
        import shutil
        import tempfile
        where, program = tempfile.gettempdir(), shutil.which("env") or "/usr/bin/env"
        try:
            said = subprocess.run(["/bin/sh", "-c", f"exec '{program}' -0"], env=env, cwd=where, capture_output=True,
                                  timeout=30).stdout.decode("utf-8", "surrogateescape")
            got = dict(row.split("=", 1) for row in said.split("\0") if "=" in row)
            SH_ADDS[key] = {k: (None if k not in got else "<cwd>" if got[k] == where else "<argv0>" if got[k] == program
                                else got[k]) for k in set(got) | set(env) if got.get(k) != env.get(k)}
        except (OSError, subprocess.SubprocessError, ValueError):
            SH_ADDS[key] = None
    if SH_ADDS[key] is None:
        return {}
    for k, v in SH_ADDS[key].items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = cwd if v == "<cwd>" else argv0 if v == "<argv0>" else v
    return env


def stop_tree(job: subprocess.Popen, grace: float = 5) -> None:
    """Stop a program started in a group of its own (GROUP), and every program it started. First as Ctrl+C would: python
    then runs its `finally` blocks, so a throwaway worktree or folder goes too; what is left GRACE seconds later is
    killed. Stopping only the installer left graphify building a huge repo after apply had said STOPPED (2026-12-11)."""
    import signal
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(job.pid), "/T", "/F"], capture_output=True, timeout=60)
        else:
            os.killpg(job.pid, signal.SIGINT)
            try:
                job.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                pass
            os.killpg(job.pid, signal.SIGKILL)
    except OSError:
        pass                            # nothing of it is left
    try:
        job.wait(timeout=60)
    except subprocess.TimeoutExpired:
        job.kill()


GROUP = {"creationflags": 0x200} if os.name == "nt" else {"start_new_session": True}    # CREATE_NEW_PROCESS_GROUP


def limited(command, timeout: float | None, grace: float = 5, **how) -> subprocess.CompletedProcess:
    """subprocess.run(command, timeout=...), but past the time limit (or on Ctrl+C here) everything the program started
    is stopped with it. subprocess.run stops the program alone: each noargsGHM left metabolismGHM's four workers running
    for good (2026-12-31)."""
    given = how.pop("input", None)
    if how.pop("capture_output", False):
        how["stdout"] = how["stderr"] = subprocess.PIPE
    if given is not None:
        how["stdin"] = subprocess.PIPE
    with subprocess.Popen(command, **{**GROUP, **how}) as job:
        try:
            out, err = job.communicate(given, timeout=timeout)
        except BaseException as why:
            stop_tree(job, grace)
            if os.name == "nt" and isinstance(why, subprocess.TimeoutExpired):      # there it is read only after the end
                why.stdout, why.stderr = job.communicate()
            raise
    return subprocess.CompletedProcess(command, job.returncode, out, err)


class Runner:
    """Callable like subprocess.run(command).returncode, with stdin, cwd and a timeout. The server starts on the
    first command it can take, with that command's environment. KIND "script": `python [-B] x.py ...`; "pytest":
    `python [-B] -m pytest ...`, from a server that has imported pytest."""

    def __init__(self, env: dict | None = None, kind: str = "script"):
        assert kind in KINDS, kind
        self.env = None if env is None else dict(env)
        self.kind = kind
        self.server: subprocess.Popen | None = None
        self.server_env: dict | None = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _start(self, env: dict) -> bool:
        """Requests go over a Unix socket, each with the caller's stdin, stdout and stderr as they are at that moment
        (SCM_RIGHTS): a child writes where `subprocess.run` would have had it write, even after a redirect."""
        import socket
        ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.server = subprocess.Popen([sys.executable, "-B", os.path.abspath(__file__), "--serve", str(theirs.fileno()),
                                            *([self.kind] if self.kind != "script" else [])],
                                           env=env, pass_fds=(theirs.fileno(),), stdin=subprocess.DEVNULL)
        except OSError:
            ours.close()
            return False
        finally:
            theirs.close()
        self.sock, self.server_env = ours, env
        return self._line() == "ready"

    def _line(self) -> str:
        """One answer from the server, up to its newline ("" if the server is gone)."""
        out = b""
        while not out.endswith(b"\n"):
            got = self.sock.recv(1)
            if not got:
                return ""
            out += got
        return out.decode().strip()

    def close(self) -> None:
        if self.server is not None:
            try:
                self.sock.close()
                self.server.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                self.server.kill()
            self.server = None

    def __call__(self, command: list, **how) -> int:
        return self.run(command, **how).returncode

    def run(self, command: list, env: dict | None = None, cwd: str | None = None, stdin_null: bool = False,
            timeout: float | None = None, capture: bool = False, new_session: bool = False,
            input: str | None = None, outs: tuple | None = None,
            warm_only: bool = False) -> subprocess.CompletedProcess | None:
        """subprocess.run(command, env=, cwd=, stdin=DEVNULL if stdin_null, input=, timeout=, capture_output=capture
        (text, utf-8, errors replaced), start_new_session=new_session), warm where it can be. A timeout stops the
        child's whole process group, so a warm child with a timeout gets a session of its own, as new_session gives.
        INPUT (text, utf-8) is the child's whole stdin, as subprocess.run(input=) gives it. OUTS: two open files the
        child writes its stdout and stderr to (not with capture). WARM_ONLY: None instead of a plain run, for a caller
        that runs it its own way."""
        env = dict(os.environ if (env or self.env) is None else (env or self.env))
        script = usable(command, env, self.server_env, self.kind)
        if script and self.server is None and not self._start(env):
            self.close()
            self.server_env, script = None, ""
        if not script or self.server is None or self.server.poll() is not None:
            return None if warm_only else self._cold(command, env, cwd, stdin_null, timeout, capture, new_session, input, outs)
        import socket
        import tempfile
        sys.stdout.flush()
        sys.stderr.flush()
        argv = command[command.index("pytest") + 1:] if self.kind == "pytest" else command[command.index(script):]
        request = json.dumps({"script": script, "argv": argv, "cwd": os.path.abspath(cwd or os.getcwd()),
                              "no_bytecode": command[1] == "-B", "session": bool(new_session or timeout is not None),
                              **({"env": env} if self.kind == "pytest" else {})}).encode() + b"\n"
        # captured output goes to two unnamed temp files, read after the exit: a pipe could fill and stop the child
        given_outs, outs = outs, [tempfile.TemporaryFile() for _ in range(2)] if capture else []
        null = os.open(os.devnull, os.O_RDONLY) if stdin_null else None
        given = None
        if input is not None:          # the input waits in an unnamed temp file, read from its start: no pipe to fill
            given = tempfile.TemporaryFile()
            given.write(input.encode("utf-8"))
            given.seek(0)
            null = os.dup(given.fileno())
        try:
            socket.send_fds(self.sock, [request], [0 if null is None else null,
                                                   *([out.fileno() for out in outs] if capture else
                                                     [given_outs[0].fileno(), given_outs[1].fileno()] if given_outs else [1, 2])])
            answer = self._line()
            pid = -1 if answer == "cold" else int(answer or 0)
        except (OSError, ValueError):
            pid = 0
        finally:
            if null is not None:
                os.close(null)
            if given is not None:
                given.close()
        if pid <= 0:                    # -1: the server is fine but says only a fresh interpreter matches
            for out in outs:
                out.close()
            if not pid:
                self.close()
                self.server_env = None
            return None if warm_only else self._cold(command, env, cwd, stdin_null, timeout, capture, new_session, input, given_outs)
        try:
            if timeout is not None:
                self.sock.settimeout(timeout)
            try:
                code = int(self._line())
            except BaseException as why:        # a timeout, or Ctrl+C in the caller: the child goes, with its group
                try:
                    os.killpg(pid, 9) if json.loads(request)["session"] else os.kill(pid, 9)
                except OSError:
                    pass
                if not isinstance(why, socket.timeout):
                    self.close()
                    raise
                self.sock.settimeout(None)
                self._line()
                raise subprocess.TimeoutExpired(command, timeout) from None
            finally:
                if self.server is not None:
                    self.sock.settimeout(None)
            said = []
            for out in outs:
                out.seek(0)
                said.append(out.read().decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n"))
            return subprocess.CompletedProcess(command, code, *(said or (None, None)))
        finally:
            for out in outs:
                out.close()

    @staticmethod
    def _cold(command, env, cwd, stdin_null, timeout, capture, new_session, input=None, outs=None) -> subprocess.CompletedProcess:
        where = {"stdout": outs[0], "stderr": outs[1]} if outs and not capture else {}
        where |= {"encoding": "utf-8", "errors": "replace"} if capture or input is not None else {}
        if new_session or timeout is not None:          # its whole group goes at the limit, as a warm child's does
            where |= GROUP
        return (subprocess.run if timeout is None else limited)(
            command, env=env, cwd=cwd, stdin=subprocess.DEVNULL if stdin_null and input is None else None, input=input,
            timeout=timeout, capture_output=capture, **where)


_SHARED: list = []         # [the thread-local holder, every Runner made], made on the first shared() call


def shared(kind: str = "script") -> Runner:
    """This thread's own Runner of KIND, kept for the life of the process (a server answers one request at a time)."""
    import threading
    if not _SHARED:
        import atexit
        _SHARED[:] = [threading.local(), []]
        atexit.register(lambda: [runner.close() for runner in list(_SHARED[1])])
    local, made = _SHARED
    if not hasattr(local, kind):
        setattr(local, kind, Runner(kind=kind))
        made.append(getattr(local, kind))
    return getattr(local, kind)


def _fresh_stdio() -> None:
    """sys.stdin, stdout and stderr made anew over fds 0, 1 and 2, as python's startup makes them (create_stdio): the
    server's own were made over what its fds were then, and keep what they saw (a file can seek, a pipe cannot:
    `sys.stdout.reconfigure()` over a pipe then fails with "Illegal seek", 2026-12-13), and whether it was a terminal."""
    import io
    for fd, name, mode in ((0, "stdin", "r"), (1, "stdout", "w"), (2, "stderr", "w")):
        old = getattr(sys, name)
        if old is None:
            continue
        buffered = not old.write_through                # python -u (PYTHONUNBUFFERED) writes through
        try:
            buffer = io.open(fd, mode + "b", buffering=-1 if buffered or mode == "r" else 0, closefd=False)
        except OSError:
            setattr(sys, name, None)
            continue
        raw = getattr(buffer, "raw", buffer)
        raw.name = f"<{name}>"
        text = io.TextIOWrapper(buffer, old.encoding, old.errors, "\n" if os.name != "nt" else None,
                                line_buffering=buffered and (raw.isatty() or fd == 2), write_through=not buffered)
        text.mode = mode
        setattr(sys, name, text)
        setattr(sys, f"__{name}__", text)


def _child(request: dict) -> None:
    """In the forked child: become `python -B script argv...` (or `python -m pytest argv...`) and never
    return. As python 3.9+ runs a script: argv[0] as typed, __file__ and the code's file name absolute, sys.path[0] the script's real folder, __main__ with the same
    globals, an uncaught exception's traceback from the script's own frame (sys.excepthook), threads joined before the
    atexit functions, and an uncaught KeyboardInterrupt ending the process by SIGINT."""
    code, interrupted = 0, False
    try:
        if request["session"]:
            os.setsid()                 # its own group: a timeout stops it and everything it started
        for fd, target in zip(request["fds"], (0, 1, 2)):     # the caller's own, as subprocess would hand them
            os.dup2(fd, target)
            os.close(fd)
        _fresh_stdio()
        os.chdir(request["cwd"])
        if "random" in sys.modules:     # a fresh interpreter seeds it from the OS; a fork would share the server's
            sys.modules["random"].seed()
        if request["script"] == "-m pytest":
            _pytest_child(request)
            raise SystemExit(0)
        path = os.path.abspath(request["script"])
        sys.dont_write_bytecode = request["no_bytecode"]
        sys.argv = list(request["argv"])
        sys.path[:] = [os.path.dirname(os.path.realpath(path))] + BASE_PATH
        if not path.startswith(os.path.dirname(HERE) + os.sep):
            sys.modules.pop("settings_merge", None)     # another tree's script imports its own copy, not this one
        import builtins
        import importlib.machinery
        import types
        main = types.ModuleType("__main__")
        main.__loader__ = importlib.machinery.SourceFileLoader("__main__", path)
        if sys.version_info < (3, 14):
            main.__annotations__ = {}
        main.__builtins__, main.__file__, main.__cached__ = builtins, path, None
        compiled_code = request.get("code")         # compiled in the server, from these same bytes
        if compiled_code is None:
            with open(path, "rb") as handle:
                compiled_code = compile(handle.read(), path, "exec", dont_inherit=True)
        sys.modules["__main__"] = main
        exec(compiled_code, main.__dict__)
    except SystemExit as stop:
        if stop.code is None:
            code = 0
        elif isinstance(stop.code, int):
            code = stop.code
        else:
            print(stop.code, file=sys.stderr)
            code = 1
    except BaseException as error:
        tb = error.__traceback__
        while tb is not None and tb.tb_frame.f_code is _child.__code__:
            tb = tb.tb_next                         # python's traceback starts at the script's own frame
        sys.excepthook(type(error), error.with_traceback(tb), tb)
        interrupted, code = isinstance(error, KeyboardInterrupt), 1
    threading = sys.modules.get("threading")
    if threading is not None:
        try:
            threading._shutdown()                  # python waits for non-daemon threads before atexit
        except BaseException:
            pass
    try:
        import atexit
        atexit._run_exitfuncs()
    except BaseException:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except BaseException:
            pass
    if interrupted:                 # python re-raises an uncaught Ctrl+C as the signal itself
        import signal
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGINT)
    os._exit(code & 0xFF if code >= 0 else 1)


def _pytest_child(request: dict) -> None:
    """`python [-B] -m pytest ARGV` in this forked child of the pytest server, as runpy runs a module."""
    # what the server imported for its own work after pytest was warm leaves: on 3.14 socket.recv_fds imports
    # `array` at its first call, which `python -m pytest` never has (CI py3.14, 2026-12-14)
    for name in set(sys.modules) - PYTEST_WARM if PYTEST_WARM else ():
        del sys.modules[name]
    os.environ.clear()
    os.environ.update(request["env"])           # pytest and the tests read it now, as a fresh process would
    sys.dont_write_bytecode = bool(request["no_bytecode"] or request["env"].get("PYTHONDONTWRITEBYTECODE"))
    sys.argv = ["-m"] + list(request["argv"])   # runpy puts pytest/__main__.py at [0], as -m does
    sys.path[:] = ([] if sys.flags.safe_path else [request["cwd"]]) + BASE_PATH
    import importlib
    importlib.invalidate_caches()
    import runpy
    runpy.run_module("pytest", run_name="__main__", alter_sys=True)


def shadowed(cwd: str) -> bool:
    """A file or folder in CWD named like a module this server imported: `python -m pytest` there, with CWD first
    on sys.path, would have imported that one instead."""
    if sys.flags.safe_path:
        return False
    from importlib.machinery import all_suffixes
    suffixes, names = all_suffixes(), set()
    try:
        for entry in os.scandir(cwd):
            if entry.is_dir():          # a package; a folder with no __init__ is a namespace and loses to ours
                if any(os.path.isfile(os.path.join(entry.path, "__init__" + s)) for s in suffixes):
                    names.add(entry.name)
            else:                       # x.py, x.pyc, x.cpython-313-x86_64-linux-gnu.so ...; not pytest.ini
                names |= {entry.name[:-len(s)] for s in suffixes if entry.name.endswith(s)}
    except OSError:
        return True                     # unreadable: plain python finds out
    return bool(names & {name.split(".")[0] for name in sys.modules})


BASE_PATH: list = []
CODES: dict = {}           # each script's path: (its bytes, their code), so a script run again is not compiled again


def compiled(request: dict):
    """The code runpy would compile for the request's script, from a compile kept in the server while the file's
    bytes are the same (ghmGHM.py takes ~20 ms to compile, and the surface runs it 31 times); None: let runpy read it."""
    path = os.path.join(request["cwd"], request["script"])          # where the child, in its cwd, opens it
    try:
        with open(path, "rb") as handle:
            source = handle.read()
    except OSError:
        return None
    held = CODES.get(path)
    if held is None or held[0] != source:
        import importlib.util
        if source.startswith(importlib.util.MAGIC_NUMBER):
            return None                 # a compiled file under a .py name: runpy reads it as such
        try:            # dont_inherit: not this file's own `from __future__` flags, as runpy's compile has none
            held = CODES[path] = (source, compile(source, os.path.abspath(path), "exec", dont_inherit=True))
        except (SyntaxError, ValueError):
            return None                 # runpy raises it in the child, where the caller sees it
    return held[1]


def serve(sock_fd: int, kind: str = "script") -> int:
    global BASE_PATH, PYTEST_WARM
    import socket
    import importlib
    BASE_PATH = list(sys.path[0 if sys.flags.safe_path else 1:])    # the interpreter's own, without this file's folder
    sock = socket.socket(fileno=sock_fd)
    pytest_ok = True
    if kind == "pytest":
        # only pytest is warm: what this file imported for itself leaves sys.modules (its code keeps its own
        # references), and pytest is imported as `python -m pytest` would, with no folder of ours on sys.path
        for name in set(sys.modules) - AT_START:
            del sys.modules[name]
        sys.path[:] = list(BASE_PATH)
        try:
            importlib.import_module("pytest")
        except Exception:
            pytest_ok = False           # every request goes plain: the child would fail as plain python fails
        PYTEST_WARM = frozenset(sys.modules)
    else:
        sys.path.insert(0, HERE)
        for name in WARM:
            try:
                importlib.import_module(name)
            except ImportError:
                pass
        sys.path.remove(HERE)
    sock.sendall(b"ready\n")
    pending, held = b"", []
    while True:
        while b"\n" not in pending:
            data, fds, _, _ = socket.recv_fds(sock, 1 << 16, 3)
            if not data:
                return 0
            pending += data
            held += fds
        line, pending = pending.split(b"\n", 1)
        request = json.loads(line)
        request["fds"], held = held, []
        if request["script"] == "-m pytest":
            if not pytest_ok or shadowed(request["cwd"]):
                for fd in request["fds"]:
                    os.close(fd)
                sock.sendall(b"cold\n")
                continue
            request["code"] = None
        else:
            request["code"] = compiled(request)
        pid = os.fork()
        if pid == 0:
            sock.close()
            _child(request)
        for fd in request["fds"]:
            os.close(fd)
        sock.sendall(f"{pid}\n".encode())
        _, status = os.waitpid(pid, 0)
        sock.sendall(f"{os.waitstatus_to_exitcode(status)}\n".encode())


SAMPLE = """import os, sys
what = sys.argv[1]
print("out", what, os.getcwd(), __name__, flush=True)
if what == "exit3": sys.exit(3)
if what == "said": sys.exit("stopped by a word")
if what == "raise": raise ValueError("boom")
if what == "stdin": print("stdin:", repr(sys.stdin.read()))
if what == "sleep": import time; time.sleep(30)
if what == "module": import settings_merge; print("same", os.path.dirname(settings_merge.__file__))
"""


def running(pid: int) -> bool:
    """Whether a program runs, given two seconds to go. One that ended and that nobody has collected yet is a zombie: ended."""
    import time
    for _ in range(20):
        if os.name == "nt":
            alive = f" {pid} " in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
        else:
            alive = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")
        if not alive:
            return False
        time.sleep(0.1)
    return True


def selftest() -> int:
    """Every exit path gives the code `python script` gives, output in order, cwd and stdin as asked, a timeout stops
    the child, and a changed environment or a non-script command takes the plain subprocess."""
    import tempfile
    import time
    bad = []
    with tempfile.TemporaryDirectory() as folder:
        script = os.path.join(folder, "sample.py")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write(SAMPLE)
        out = os.path.join(folder, "out.txt")
        env = dict(os.environ, PYTHONPATH=HERE)

        def both(what: str, **how) -> tuple:
            """(code, output) from warmrun, then from a plain subprocess, for one sample run."""
            said = []
            for warm in (True, False):
                with open(out, "w+", encoding="utf-8") as handle:
                    saved = os.dup(1), os.dup(2)
                    os.dup2(handle.fileno(), 1)
                    os.dup2(handle.fileno(), 2)
                    try:
                        command = [sys.executable, "-B", script, what]
                        code = runner(command, cwd=folder, **how) if warm else subprocess.run(
                            command, cwd=folder, env=env, stdin=subprocess.DEVNULL if how.get("stdin_null") else None).returncode
                    finally:
                        sys.stdout.flush()
                        os.dup2(saved[0], 1)
                        os.dup2(saved[1], 2)
                        os.close(saved[0])
                        os.close(saved[1])
                    handle.seek(0)
                    text = handle.read()
                said.append((code, text if what != "raise" else text.splitlines()[-1]))
            return said

        with Runner(env) as runner:
            for what in ("ok", "exit3", "said", "raise", "module"):
                warm, cold = both(what)
                bad += [f"{what}: warm {warm!r}, python {cold!r}"] * (warm != cold)
            warm, cold = both("stdin", stdin_null=True)
            bad += [f"stdin: warm {warm!r}, python {cold!r}"] * (warm != cold)
            warmable = bool(usable([sys.executable, "-B", script], env, None))    # False on Windows: plain runs, by design
            bad += ["the server did not start"] * (warmable and runner.server is None)
            warm = runner.run([sys.executable, "-B", script, "stdin"], cwd=folder, capture=True, input="a\nb\u00e9")
            cold = subprocess.run([sys.executable, "-B", script, "stdin"], cwd=folder, env=env, capture_output=True,
                                  input="a\nb\u00e9", encoding="utf-8", errors="replace")
            bad += [f"input: warm {warm!r}, python {cold!r}"] * ((warm.returncode, warm.stdout) != (cold.returncode, cold.stdout))
            for what in ("exit3", "said"):
                warm = runner.run([sys.executable, "-B", script, what], cwd=folder, capture=True)
                cold = subprocess.run([sys.executable, "-B", script, what], cwd=folder, env=env, capture_output=True,
                                      encoding="utf-8", errors="replace")
                bad += [f"captured {what}: warm {warm!r}, python {cold!r}"] * (
                    (warm.returncode, warm.stdout, warm.stderr) != (cold.returncode, cold.stdout, cold.stderr))
            started = time.time()
            try:
                runner([sys.executable, "-B", script, "sleep"], cwd=folder, timeout=1)
                bad.append("a timeout did not stop the child")
            except subprocess.TimeoutExpired:
                bad += ["the timeout took too long"] * (time.time() - started > 10)
            kid = "import subprocess, sys, time; print(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']).pid, flush=True)\n"
            for limit in (2, 15):   # what it started goes with it, and a `finally` of its own still runs (a worktree taken out)
                try:
                    limited([sys.executable, "-c", kid + "try: time.sleep(60)\nfinally: open('tidied', 'w').close()"], limit, cwd=folder, capture_output=True, text=True)
                    bad.append("limited() did not stop at its limit")
                except subprocess.TimeoutExpired as late:
                    pid, tidied = int(late.stdout or 0), os.name == "nt" or os.path.exists(os.path.join(folder, "tidied"))
                    bad += ["a program stopped at its limit left what it started running"] * bool(pid and running(pid))
                if pid and tidied:
                    break           # else a loaded machine had not brought it to its `try` in 2 seconds: once more, with time
            else:
                bad.append("a program stopped at its limit had no time to tidy up")
            bad += ["a later run failed after a timeout"] * (runner([sys.executable, "-B", script, "exit3"], cwd=folder) != 3)
            bad += ["a changed environment was run warm"] * bool(usable([sys.executable, "-B", script], dict(env, X="1"), runner.server_env))
            bad += ["a -c command was taken"] * bool(usable([sys.executable, "-c", "pass"], env, None))
            with open(script, "w", encoding="utf-8") as handle:      # edited: run anew, not from the kept compile;
                handle.write("def f(x: undefined_name): pass\nprint('edited')\n")   # and no `from __future__` of ours
            cold = subprocess.run([sys.executable, "-B", script], cwd=folder, env=env, capture_output=True,
                                  encoding="utf-8", errors="replace")    # NameError before 3.14, which defers annotations
            warm = runner.run([sys.executable, "-B", script], cwd=folder, capture=True)
            bad += [f"an edited script ran as before, or with our __future__: {warm.stdout!r} {warm.stderr[-80:]!r}"] * (
                (warm.returncode, warm.stdout, warm.stderr) != (cold.returncode, cold.stdout, cold.stderr))
    said = selftest_pytest(bad)
    for item in bad:
        print("  " + item)
    print("WARMRUN FAILED" if bad else "WARMRUN OK (exit codes, output, captured output, cwd, stdin, input, timeout and "
          f"fallbacks as plain python; {said})")
    return 1 if bad else 0


FIXTURES = {
    "pytest.ini": "[pytest]\n",
    "conftest.py": "import sys, pytest\nopen('mods.txt', 'w').write('\\n'.join(sorted(sys.modules)))\n\n"
                   "@pytest.fixture\ndef base():\n    return 2\n",
    "calc.py": "def double(x):\n    return x * 2\n",
    "test_pass.py": "from calc import double\n\ndef test_double(base):\n    assert double(base) == 4\n\n"
                    "def test_state():\n    import calc\n    assert not hasattr(calc, 'touched')\n    calc.touched = 1\n",
    "test_fail.py": "def test_fails(base):\n    assert base + 1 == 4, 'off by one'\n",
    "test_error.py": "import pytest\n\n@pytest.fixture\ndef broken():\n    raise RuntimeError('fixture broke')\n\n"
                     "def test_errors(broken):\n    pass\n",
    "broken/test_broken.py": "import no_such_module_here\n",
    "sub/test_sub.py": "def test_sub(base):\n    print('from sub', base)\n    assert base == 2\n",
}


def selftest_pytest(bad: list) -> str:
    """Warm `python -m pytest` against plain, on passing, failing, erroring and uncollectable tests with a conftest:
    the same exit code, output (times masked) and modules at conftest time; code edited between runs is read anew,
    state a test leaves does not reach the next run, a cwd that would shadow pytest's own modules goes plain."""
    import importlib.util
    import re
    import shutil
    import tempfile
    import time
    if importlib.util.find_spec("pytest") is None:
        return "pytest not installed: its warm runs not tested"
    if not usable([sys.executable, "-B", "-m", "pytest"], None, None, "pytest"):
        return "no warm server here (no fork, or GHM_WARMRUN=0): pytest runs go plain"
    mask = lambda text: re.sub(r"0x[0-9a-fA-F]+", "0x?", re.sub(r"\d+\.\d+s", "?s", text))  # noqa: E731
    clock = {"warm": 0.0, "plain": 0.0}
    with tempfile.TemporaryDirectory() as top, Runner(kind="pytest") as runner:
        for name, text in FIXTURES.items():
            os.makedirs(os.path.dirname(os.path.join(top, name)), exist_ok=True)
            with open(os.path.join(top, name), "w", encoding="utf-8") as handle:
                handle.write(text)

        def both(args: list, where: str = top, env: dict | None = None, label: str = "") -> tuple:
            command = [sys.executable, "-B", "-m", "pytest", *args]
            started = time.time()
            warm = runner.run(command, cwd=where, env=env, capture=True, timeout=120, warm_only=True)
            clock["warm"] += time.time() - started
            mods = open(os.path.join(top, "mods.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(top, "mods.txt")) else ""
            started = time.time()
            cold = subprocess.run(command, cwd=where, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=120)
            clock["plain"] += time.time() - started
            cold_mods = open(os.path.join(top, "mods.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(top, "mods.txt")) else ""
            label = label or " ".join(args)
            if warm is None:
                bad.append(f"pytest {label}: not run warm")
                return cold.returncode, None
            got, want = (warm.returncode, mask(warm.stdout), mask(warm.stderr)), (cold.returncode, mask(cold.stdout), mask(cold.stderr))
            bad.extend([f"pytest {label}: warm {got!r}\\n    plain {want!r}"] * (got != want))
            extra, missing = set(mods.split()) - set(cold_mods.split()), set(cold_mods.split()) - set(mods.split())
            bad.extend([f"pytest {label}: modules at conftest time differ: warm also {sorted(extra)}, plain also {sorted(missing)}"] * bool(extra or missing))
            return warm.returncode, warm

        quiet = ["-q", "-p", "no:cacheprovider"]
        for args, code in ((["test_pass.py"], 0), (["test_fail.py"], 1), (["test_error.py"], 1), (["broken"], 2),
                           (["-k", "no_such_test", "test_pass.py"], 5), (["--no-such-option"], 4), ([], 2), (["-v", "test_pass.py"], 0)):
            got, _ = both(quiet + args)
            bad += [f"pytest {' '.join(args)}: exit {got}, not {code}"] * (got != code)
        got, warm = both(quiet + ["-s", "test_sub.py"], where=os.path.join(top, "sub"), label="from sub/ (rootdir, conftest above)")
        bad += [f"from sub/: {got} {warm and warm.stdout!r}"] * (got != 0 or "from sub 2" not in (warm.stdout if warm else ""))
        both(quiet + ["test_pass.py"], label="a second time (a test's state must not carry over)")
        with open(os.path.join(top, "calc.py"), "w", encoding="utf-8") as handle:     # a mutation run's edit
            handle.write("def double(x):\n    return x * 3\n")
        got, _ = both(quiet + ["test_pass.py"], label="after calc.py was edited")
        bad += [f"an edit to calc.py was not seen: exit {got}"] * (got != 1)
        for folder in [os.path.join(root, d) for root, dirs, _ in os.walk(top) for d in dirs if d == "__pycache__"]:
            shutil.rmtree(folder)
        both(quiet + ["test_pass.py"], env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), label="with PYTHONDONTWRITEBYTECODE")
        bad += ["-B or PYTHONDONTWRITEBYTECODE wrote a __pycache__"] * any("__pycache__" in dirs for _, dirs, _ in os.walk(top))
        with open(os.path.join(top, "pluggy.py"), "w", encoding="utf-8") as handle:   # shadows pytest's own pluggy
            handle.write("raise ImportError('a local pluggy.py')\n")
        bad += ["a cwd with pluggy.py in it was run warm"] * (
            runner.run([sys.executable, "-B", "-m", "pytest", "-q"], cwd=top, capture=True, warm_only=True) is not None)
        shadow = runner.run([sys.executable, "-B", "-m", "pytest", "-q"], cwd=top, capture=True)
        bad += [f"the plain run in a shadowing cwd did not fail as python does: {shadow.returncode}"] * (shadow.returncode == 0)
        bad += ["the pytest server is gone after a plain run"] * (runner.server is None or runner.server.poll() is not None)
        bad += ["-m pytest with an extra env key was taken"] * bool(usable([sys.executable, "-m", "pytest"], dict(runner.server_env, X="1"), runner.server_env, "pytest"))
        bad += ["a script command was taken by the pytest server"] * bool(usable([sys.executable, __file__], None, None, "pytest"))
    return f"pytest: 13 runs warm {clock['warm']:.1f} s, plain {clock['plain']:.1f} s, same results"


if __name__ == "__main__" and len(sys.argv) in (3, 4) and sys.argv[1] == "--serve":
    sys.exit(serve(int(sys.argv[2]), *sys.argv[3:]))
elif __name__ == "__main__" and sys.argv[1:] == ["--selftest"]:
    sys.exit(selftest())
