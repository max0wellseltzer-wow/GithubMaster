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
Standard library only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WARM = ("argparse", "json", "re", "shutil", "subprocess", "tempfile", "textwrap", "fnmatch", "hashlib", "pathlib",
        "collections", "datetime", "glob", "difflib", "settings_merge")


def usable(command: list, env: dict | None, server_env: dict | None) -> str:
    """The script a warm child can run for COMMAND, or "" where only a fresh interpreter gives the same result."""
    import socket
    if not hasattr(os, "fork") or not hasattr(socket, "send_fds") or sys.platform == "win32" \
            or os.environ.get("GHM_WARMRUN") == "0":
        return ""
    if len(command) < 2 or os.path.realpath(command[0]) != os.path.realpath(sys.executable):
        return ""
    rest = command[1:]
    if rest[0] == "-B":
        rest = rest[1:]
    if not rest or not rest[0].endswith(".py") or not os.path.isfile(rest[0]):
        return ""
    if server_env is not None and dict(os.environ if env is None else env) != server_env:
        return ""
    return rest[0]


class Runner:
    """Callable like subprocess.run(command).returncode, with stdin, cwd and a timeout. The server starts on the
    first command it can take, with that command's environment."""

    def __init__(self, env: dict | None = None):
        self.env = None if env is None else dict(env)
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
            self.server = subprocess.Popen([sys.executable, "-B", os.path.abspath(__file__), "--serve", str(theirs.fileno())],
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
            input: str | None = None) -> subprocess.CompletedProcess:
        """subprocess.run(command, env=, cwd=, stdin=DEVNULL if stdin_null, input=, timeout=, capture_output=capture
        (text, utf-8, errors replaced), start_new_session=new_session), warm where it can be. A timeout stops the
        child's whole process group, so a warm child with a timeout gets a session of its own, as new_session gives.
        INPUT (text, utf-8) is the child's whole stdin, as subprocess.run(input=) gives it."""
        env = dict(os.environ if (env or self.env) is None else (env or self.env))
        script = usable(command, env, self.server_env)
        if script and self.server is None and not self._start(env):
            self.close()
            self.server_env, script = None, ""
        if not script or self.server is None or self.server.poll() is not None:
            return self._cold(command, env, cwd, stdin_null, timeout, capture, new_session, input)
        import socket
        import tempfile
        sys.stdout.flush()
        sys.stderr.flush()
        request = json.dumps({"script": script, "argv": command[command.index(script):], "cwd": cwd or os.getcwd(),
                              "no_bytecode": command[1] == "-B", "session": bool(new_session or timeout is not None)}).encode() + b"\n"
        # captured output goes to two unnamed temp files, read after the exit: a pipe could fill and stop the child
        outs = [tempfile.TemporaryFile() for _ in range(2)] if capture else []
        null = os.open(os.devnull, os.O_RDONLY) if stdin_null else None
        given = None
        if input is not None:          # the input waits in an unnamed temp file, read from its start: no pipe to fill
            given = tempfile.TemporaryFile()
            given.write(input.encode("utf-8"))
            given.seek(0)
            null = os.dup(given.fileno())
        try:
            socket.send_fds(self.sock, [request], [0 if null is None else null,
                                                   *([out.fileno() for out in outs] if capture else [1, 2])])
            pid = int(self._line() or 0)
        except (OSError, ValueError):
            pid = 0
        finally:
            if null is not None:
                os.close(null)
            if given is not None:
                given.close()
        if not pid:
            for out in outs:
                out.close()
            self.close()
            self.server_env = None
            return self._cold(command, env, cwd, stdin_null, timeout, capture, new_session, input)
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
    def _cold(command, env, cwd, stdin_null, timeout, capture, new_session, input=None) -> subprocess.CompletedProcess:
        return subprocess.run(command, env=env, cwd=cwd, stdin=subprocess.DEVNULL if stdin_null and input is None else None,
                              input=input, timeout=timeout, capture_output=capture, start_new_session=new_session,
                              **({"encoding": "utf-8", "errors": "replace"} if capture or input is not None else {}))


_SHARED: list = []         # [the thread-local holder, every Runner made], made on the first shared() call


def shared() -> Runner:
    """This thread's own Runner, kept for the life of the process (a server answers one request at a time)."""
    import threading
    if not _SHARED:
        import atexit
        _SHARED[:] = [threading.local(), []]
        atexit.register(lambda: [runner.close() for runner in list(_SHARED[1])])
    local, made = _SHARED
    if not hasattr(local, "runner"):
        local.runner = Runner()
        made.append(local.runner)
    return local.runner


def _child(request: dict) -> None:
    """In the forked child: become `python -B script argv...` and never return."""
    code = 0
    try:
        if request["session"]:
            os.setsid()                 # its own group: a timeout stops it and everything it started
        for fd, target in zip(request["fds"], (0, 1, 2)):     # the caller's own, as subprocess would hand them
            os.dup2(fd, target)
            os.close(fd)
        os.chdir(request["cwd"])
        script = request["script"]
        sys.dont_write_bytecode = request["no_bytecode"]
        sys.argv = list(request["argv"])
        sys.path[:] = [os.path.dirname(os.path.abspath(script))] + BASE_PATH
        if not os.path.abspath(script).startswith(os.path.dirname(HERE) + os.sep):
            sys.modules.pop("settings_merge", None)     # another tree's script imports its own copy, not this one
        if request.get("code") is None:
            import runpy
            runpy.run_path(script, run_name="__main__")
        else:       # compiled in the server, from these same bytes: run as `python script` runs it, in a fresh
            import builtins     # __main__ (not through runpy's private reader, whose arguments change between versions)
            import types
            main = types.ModuleType("__main__")
            main.__dict__.update(__file__=script, __cached__=None, __loader__=None, __package__=None, __spec__=None,
                                 __builtins__=builtins)
            sys.modules["__main__"] = main
            exec(request["code"], main.__dict__)
    except SystemExit as stop:
        if stop.code is None:
            code = 0
        elif isinstance(stop.code, int):
            code = stop.code
        else:
            print(stop.code, file=sys.stderr)
            code = 1
    except BaseException:
        import traceback
        traceback.print_exc()
        code = 1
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
    os._exit(code & 0xFF if code >= 0 else 1)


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
            held = CODES[path] = (source, compile(source, request["script"], "exec", dont_inherit=True))
        except (SyntaxError, ValueError):
            return None                 # runpy raises it in the child, where the caller sees it
    return held[1]


def serve(sock_fd: int) -> int:
    global BASE_PATH
    import socket
    BASE_PATH = list(sys.path[1:])           # the interpreter's own, without this file's folder
    sys.path.insert(0, HERE)
    import importlib
    for name in WARM:
        try:
            importlib.import_module(name)
        except ImportError:
            pass
    sys.path.remove(HERE)
    sock = socket.socket(fileno=sock_fd)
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
            bad += ["a later run failed after a timeout"] * (runner([sys.executable, "-B", script, "exit3"], cwd=folder) != 3)
            bad += ["a changed environment was run warm"] * bool(usable([sys.executable, "-B", script], dict(env, X="1"), runner.server_env))
            bad += ["a -c command was taken"] * bool(usable([sys.executable, "-c", "pass"], env, None))
            with open(script, "w", encoding="utf-8") as handle:      # edited: run anew, not from the kept compile;
                handle.write("def f(x: undefined_name): pass\nprint('edited')\n")   # and no `from __future__` of ours
            warm = runner.run([sys.executable, "-B", script], cwd=folder, capture=True)
            cold = subprocess.run([sys.executable, "-B", script], cwd=folder, env=env, capture_output=True,
                                  encoding="utf-8", errors="replace")    # NameError before 3.14, which defers annotations
            last = lambda text: (text.strip().splitlines() or [""])[-1]     # noqa: E731   the traceback's frames differ
            bad += [f"an edited script ran as before, or with our __future__: {warm.stdout!r} {warm.stderr[-80:]!r}"] * (
                (warm.returncode, warm.stdout, last(warm.stderr)) != (cold.returncode, cold.stdout, last(cold.stderr)))
    for item in bad:
        print("  " + item)
    print("WARMRUN FAILED" if bad else "WARMRUN OK (exit codes, output, captured output, cwd, stdin, input, timeout and fallbacks as plain python)")
    return 1 if bad else 0


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--serve":
    sys.exit(serve(int(sys.argv[2])))
elif __name__ == "__main__" and sys.argv[1:] == ["--selftest"]:
    sys.exit(selftest())
