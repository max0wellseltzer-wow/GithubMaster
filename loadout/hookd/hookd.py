"""hookd: a per-session warm hook server. Each hook in .claude/settings.json used to start its own `python -S -B x.py`:
50-150 ms, almost all of it the interpreter starting and compiling imports, since -B keeps no bytecode (2026-12-13).
Now a hook command runs `sh loadout/hookd/hookrun python -S -B x.py`, a small client (hookc, C, or hookc.py), which
hands argv, cwd, an env hash and its fds 0/1/2 to this server over a Unix socket. The server forks a child from a warm
interpreter (warmrun._child: the same exit codes, cwd and stdio as a plain run) and sends back its exit code.

    socket   $TMPDIR/ghm-hookd-<uid>/<flags>-<hash of python + environment>.sock   (folder 0700, this user's own)
    no server, another environment, other flags, a refusal: the client execs `python -S -B x.py` as before, and with
             no server it starts one, detached, for the next hook
    warm     stdlib modules the hooks imported, and a compile of every script and repo module they ran (used only while
             the file's bytes are the same); a module in the script's own folder that shadows a warm one is dropped
    exits    idle GHM_HOOKD_IDLE seconds (600; 120 if never used), when a watched file changes (hookd, hookc.py,
             warmrun, the python binary, .claude/settings*.json, every script and module it compiled: mtime and size),
             or when CLAUDE_PID or the workspace is gone. GHM_HOOKD=0 turns the clients off. Windows keeps plain python (hookrun).

    python -B loadout/hookd/hookd.py build        build hookc from hookc.c (needs cc; else hookc.py is used)
    python -B loadout/hookd/hookd.py status       the servers running for this user, with what each served
    python -B loadout/hookd/hookd.py --selftest   both clients against plain python, then every wired hook (--quick: not)
    python -B loadout/hookd/hookd.py bench        hook -> before/after ms (median of 5), in a scratch clone
Standard library only.
"""

from __future__ import annotations

import sys

BOOT = set(sys.modules)     # what the interpreter loaded before any of ours: a script's folder never shadows these

import os                   # noqa: E402

from hookc import env_hash

HERE = os.path.dirname(os.path.abspath(__file__))
LOADOUT = os.path.dirname(HERE)
REPO = os.path.dirname(LOADOUT)
MAGIC = "GHMD1"
FLAG_LETTERS = "SBEsI"
WARM = ("argparse", "json", "re", "shutil", "subprocess", "tempfile", "textwrap", "fnmatch", "hashlib", "pathlib",
        "collections", "datetime", "glob", "difflib", "functools", "typing", "dataclasses", "shlex", "contextlib",
        "string", "random", "time", "io")
NEVER = {"__main__", "antigravity", "this", "idlelib", "tkinter", "turtle", "turtledemo", "readline", "rlcompleter",
         "curses", "webbrowser"}
TICK = 5                    # seconds between an idle server's looks at whether it is still wanted
MAX_SERVERS = 4             # one per environment; more means an environment that changes every call: stay cold


def folder(environ=None) -> str:
    environ = os.environ if environ is None else environ
    return f"{(environ.get('TMPDIR') or '/tmp').rstrip('/')}/ghm-hookd-{os.getuid()}"


def private(path: str) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return st.st_mode & 0o170000 == 0o040000 and st.st_uid == os.getuid() and not st.st_mode & 0o077


def split_flags(rest: list) -> tuple:
    """(flags, script, args) as the clients read `[FLAGS] SCRIPT.py [ARGS]`; script "" when it is not warmable."""
    flags = []
    for arg in rest:
        if not arg.startswith("-"):
            break
        if len(arg) < 2 or arg.count("-") != 1 or arg.strip("-" + FLAG_LETTERS):
            return flags, "", []
        flags.append(arg)
    tail = rest[len(flags):]
    if not flags or not tail or len(tail[0]) < 4 or not tail[0].endswith(".py"):
        return flags, "", []
    return flags, tail[0], tail[1:]


# ---------------------------------------------------------------------------------------------------------- server

class Server:
    def __init__(self, python: str, tag: str):
        import time
        import warmrun
        self.warmrun = warmrun
        self.python, self.tag = python, tag
        self.hash = env_hash(python)
        self.path = f"{folder()}/{tag}-{self.hash}.sock"
        self.running: dict = {}          # child pid: [client socket or None, the pipe the child says what it compiled on]
        self.modules: dict = {}          # path: (source bytes, code)
        self.watch: dict = {}            # path: (mtime_ns, size), or None when absent at first look
        self.served = self.refused = 0
        self.why: list = []              # the last refusals, for status and the selftest
        self.started = time.time()
        self.draining = False

    @staticmethod
    def look(path: str):
        try:
            st = os.stat(path)
            return st.st_mtime_ns, st.st_size
        except OSError:
            return None

    def watching(self, path: str) -> None:
        if path not in self.watch:
            self.watch[path] = self.look(path)

    def stale(self) -> str:
        for path, seen in self.watch.items():
            if self.look(path) != seen:
                return path
        return ""

    def preload(self, names) -> None:
        import importlib
        for name in names:
            if name in sys.modules or name.partition(".")[0] in NEVER:
                continue
            try:
                importlib.import_module(name)
            except BaseException:       # a module that fails or exits on import only stays cold
                pass

    def learn(self, fd: int) -> None:
        """After a child exits: compile the modules it compiled itself, import the stdlib modules it imported."""
        data = b""
        try:
            while chunk := os.read(fd, 1 << 16):
                data += chunk
        except OSError:
            pass
        os.close(fd)
        sources, _, stdlib = data.decode("utf-8", "surrogateescape").partition("\0")
        for path in [p for p in sources.split("\n") if p][:200]:
            try:
                with open(path, "rb") as handle:
                    source = handle.read(1 << 21)
                self.modules[path] = (source, compile(source, path, "exec", dont_inherit=True))
                self.watching(path)
            except (OSError, SyntaxError, ValueError):
                pass
        self.preload([name for name in stdlib.split("\n") if name][:300])

    @staticmethod
    def receive(conn):
        import socket
        conn.settimeout(5)
        data, fds = b"", []
        try:
            while len(data) < 4 or len(data) < 4 + int.from_bytes(data[:4], "big"):
                chunk, got, _, _ = socket.recv_fds(conn, 1 << 16, 3)
                fds += got
                if not chunk or len(data) > (1 << 20) + 4:
                    break
                data += chunk
        except OSError:
            pass
        conn.settimeout(None)
        return (data[4:4 + int.from_bytes(data[:4], "big")] if len(data) >= 4 else b""), fds

    def info(self) -> dict:
        import time
        return {"pid": os.getpid(), "served": self.served, "refused": self.refused, "modules": len(self.modules),
                "warm": len(sys.modules), "up": round(time.time() - self.started), "python": self.python, "tag": self.tag,
                "why": self.why}

    def answer(self, conn) -> None:
        import json
        data, fds = self.receive(conn)
        fields = [f.decode("utf-8", "surrogateescape") for f in data.split(b"\0")[:-1]]

        def refuse(why: str) -> None:
            self.refused += 1
            self.why = (self.why + [why])[-5:]
            for fd in fds:
                os.close(fd)
            try:
                conn.sendall(f"no {why}\n".encode())
            except OSError:
                pass
            conn.close()

        if fields[:1] in (["GHMSTAT"], ["GHMSTOP"]):
            conn.sendall((json.dumps(self.info()) + "\n").encode())
            conn.close()
            for fd in fds:
                os.close(fd)
            if fields[0] == "GHMSTOP":
                self.drain()
            return
        if len(fields) < 6 or fields[0] != MAGIC or len(fds) != 3:
            return refuse("message")
        _, hashed, tag, cwd, python, *rest = fields
        flags, script, args = split_flags(rest)
        if hashed != self.hash or python != self.python:
            return refuse("env")
        if tag != self.tag or "".join(f[1:] for f in flags) != self.tag or not script:
            return refuse("flags")
        where = os.path.join(cwd, script)
        if not os.path.isfile(where):
            return refuse("script")       # python says why, as it always did
        self.watching(os.path.abspath(where))
        changed = self.stale()
        if changed or self.draining:
            self.drain()
            return refuse("stale " + changed)
        # python 3.9+ gives __main__ an absolute __file__, while argv[0] stays as typed
        request = {"script": os.path.abspath(where), "argv": [script, *args], "cwd": cwd, "no_bytecode": "B" in tag,
                   "session": False, "fds": fds}
        request["code"] = self.warmrun.compiled(request)
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read)
            self.become(request, [python, *flags, script, *args], write, conn)
        os.close(write)
        for fd in fds:
            os.close(fd)
        self.served += 1
        try:
            conn.sendall(f"pid {pid}\n".encode())
        except OSError:
            pass
        self.running[pid] = [conn, read]
        self.selector.register(conn, 1, "client")

    def become(self, request: dict, orig_argv: list, write: int, conn) -> None:
        """In the forked child: drop the server's state, then run the script as warmrun does. Never returns."""
        import signal
        try:
            signal.set_wakeup_fd(-1)
            for sig in (signal.SIGCHLD, signal.SIGTERM):
                signal.signal(sig, signal.SIG_DFL)
            self.listener.close()
            conn.close()
            for fd in (self.wake_r, self.wake_w, self.lock, *[r for _, r in self.running.values()]):
                os.close(fd)
            for client, _ in self.running.values():
                if client is not None:
                    client.close()
            self.selector = None
            sys.orig_argv = orig_argv
            self.unshadow(os.path.dirname(os.path.abspath(os.path.join(request["cwd"], request["script"]))))
            missed = self.cache_imports()
            os.set_blocking(write, False)
            stdlib_dir = os.path.dirname(os.__file__) + os.sep
            known = set(sys.modules)

            def tell():                 # what the server should hold warm next time (atexit: after the script)
                new = []
                for name, module in list(sys.modules.items()):
                    origin = getattr(getattr(module, "__spec__", None), "origin", None) or ""
                    if name not in known and origin.startswith(stdlib_dir) and "site-packages" not in origin:
                        new.append(name)
                try:
                    os.write(write, ("\n".join(missed) + "\0" + "\n".join(new)).encode("utf-8", "surrogateescape"))
                except OSError:
                    pass
            import atexit
            atexit.register(tell)
        except BaseException:
            os._exit(70)
        self.warmrun._child(request)

    def unshadow(self, where: str) -> None:
        """A plain run puts the script's folder first on sys.path: a module there named as one held warm wins."""
        try:
            names = {entry.partition(".")[0] for entry in os.listdir(where)}
        except OSError:
            return
        for name in list(sys.modules):
            if name.partition(".")[0] in names and name not in BOOT and name not in sys.builtin_module_names:
                del sys.modules[name]

    def cache_imports(self) -> list:
        """Imports compile from the server's compile of the same bytes; the paths compiled anew are returned (filled
        in as the script imports), for the server to compile after this child exits."""
        import _frozen_importlib_external as external
        held, missed, original = self.modules, [], external.SourceLoader.source_to_code

        def source_to_code(loader, data, path, *, _optimize=-1):
            kept = held.get(path)
            if kept is not None and _optimize == -1 and kept[0] == data:
                return kept[1]
            missed.append(path)
            return original(loader, data, path, _optimize=_optimize)
        external.SourceLoader.source_to_code = source_to_code
        return missed

    def drain(self) -> None:
        """Take no more requests: the socket goes now, the server once its children are done."""
        if self.draining:
            return
        self.draining = True
        try:
            if os.stat(self.path).st_ino == self.inode:
                os.unlink(self.path)
        except OSError:
            pass
        try:
            self.selector.unregister(self.listener)
        except (KeyError, ValueError):
            pass
        self.listener.close()

    def reap(self) -> None:
        while self.running:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                return
            if pid == 0:
                return
            if pid not in self.running:
                continue
            conn, read = self.running.pop(pid)
            if conn is not None:
                try:
                    self.selector.unregister(conn)
                    conn.sendall(f"exit {os.waitstatus_to_exitcode(status)}\n".encode())
                except (OSError, KeyError, ValueError):
                    pass
                conn.close()
            self.learn(read)

    def gone(self, conn) -> None:
        """A client closed its socket while its child runs: it was killed, so its child goes too."""
        import signal
        for pid, held in self.running.items():
            if held[0] is conn:
                try:
                    if conn.recv(1):
                        return
                except OSError:
                    pass
                self.selector.unregister(conn)
                conn.close()
                held[0] = None
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
                return

    @staticmethod
    def claude_gone() -> bool:
        pid = os.environ.get("CLAUDE_PID", "")
        if not pid.isdigit():
            return False
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            return True
        except OSError:
            pass
        return False

    @staticmethod
    def homeless() -> bool:
        """Is the workspace this server was started for deleted? A bench's worktree leaves one behind at every run."""
        return not os.path.exists(__file__) or not os.path.isdir(os.environ.get("CLAUDE_PROJECT_DIR") or HERE)

    @staticmethod
    def clear_dead(place: str) -> None:
        """Remove the sockets of servers that were killed: a live one holds its .lock, so a lock to be had is a dead one's."""
        import fcntl
        for name in os.listdir(place):
            if not name.endswith(".sock"):
                continue
            try:
                lock = os.open(os.path.join(place, name[:-5] + ".lock"), os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
            except OSError:
                continue
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.unlink(os.path.join(place, name))
            except OSError:
                pass
            finally:
                os.close(lock)

    def run(self) -> int:
        import fcntl
        import selectors
        import signal
        import socket
        import time
        place = folder()
        try:
            os.makedirs(place, 0o700, exist_ok=True)
        except OSError:
            return 1
        if not private(place):
            return 1
        self.clear_dead(place)
        if sum(name.endswith(".sock") for name in os.listdir(place)) >= MAX_SERVERS:
            return 0
        self.lock = os.open(self.path[:-5] + ".lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0                    # another server for this environment is starting or running
        for path in (__file__, os.path.join(HERE, "hookc.py"), os.path.join(LOADOUT, "warmrun.py"),
                     os.path.realpath(sys.executable)):
            self.watching(os.path.abspath(path))
        project = os.environ.get("CLAUDE_PROJECT_DIR")
        if project:
            for name in ("settings.json", "settings.local.json"):
                self.watching(os.path.join(project, ".claude", name))
        while HERE in sys.path:
            sys.path.remove(HERE)
        while LOADOUT in sys.path:
            sys.path.remove(LOADOUT)
        self.warmrun.BASE_PATH = list(sys.path)     # the interpreter's own: no folder of ours
        self.preload(WARM)
        try:
            os.unlink(self.path)
        except OSError:
            pass
        self.listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.listener.bind(self.path)
        self.inode = os.stat(self.path).st_ino
        self.listener.listen(64)
        self.wake_r, self.wake_w = os.pipe()
        for fd in (self.wake_r, self.wake_w):
            os.set_blocking(fd, False)
        signal.set_wakeup_fd(self.wake_w)
        signal.signal(signal.SIGCHLD, lambda *_: None)
        signal.signal(signal.SIGTERM, lambda *_: self.drain())
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.listener, selectors.EVENT_READ, "listener")
        self.selector.register(self.wake_r, selectors.EVENT_READ, "wake")
        last = looked = time.monotonic()
        while not (self.draining and not self.running):
            idle = float(os.environ.get("GHM_HOOKD_IDLE") or (600 if self.served else 120))
            left = last + idle - time.monotonic()
            if not self.running and left <= 0:
                self.drain()
                continue
            events = self.selector.select(None if self.running else min(max(left, 0), TICK))
            if not self.running and time.monotonic() - looked >= TICK:     # by the clock: a poll is no reason to stay
                looked = time.monotonic()
                if self.claude_gone() or self.homeless():
                    self.drain()
            for key, _ in events:
                if key.data == "listener" and not self.draining:
                    try:
                        conn, _ = self.listener.accept()
                    except OSError:
                        continue
                    last = time.monotonic()
                    try:
                        self.answer(conn)
                    except Exception:       # a bad request costs that request, never the server
                        conn.close()
                elif key.data == "wake":
                    try:
                        while os.read(self.wake_r, 512):
                            pass
                    except OSError:
                        pass
                elif key.data == "client":
                    self.gone(key.fileobj)
            self.reap()
            if self.running:
                last = time.monotonic()
        self.drain()
        os.close(self.lock)
        return 0


# --------------------------------------------------------------------------------------------- build, status, ask

def build(quiet: bool = False, where: str = HERE) -> int:
    """hookc from hookc.c, built beside it (git ignores it); with no cc, hookrun uses hookc.py and this says so."""
    import shutil
    import subprocess
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if sys.platform == "win32" or not cc:
        quiet or print("hookd build: no C compiler (or Windows): hooks use hookc.py")
        return 0
    out = os.path.join(where, "hookc")
    made = subprocess.run([cc, "-O2", "-o", out + ".new", os.path.join(where, "hookc.c")], capture_output=True, text=True)
    if made.returncode != 0:
        print(f"hookd build: {cc} failed, hooks use hookc.py:\n{made.stderr[-600:]}")
        return 1
    os.replace(out + ".new", out)
    quiet or print(f"hookd build: {out} built")
    return 0


def ask(path: str, what: str = "GHMSTAT") -> dict:
    import json
    import socket
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(5)
        sock.connect(path)
        body = what.encode() + b"\0"
        sock.sendall(len(body).to_bytes(4, "big") + body)
        out = b""
        while not out.endswith(b"\n"):
            got = sock.recv(4096)
            if not got:
                break
            out += got
    return json.loads(out or b"{}")


def servers(environ=None) -> list:
    place = folder(environ)
    found = []
    for name in sorted(os.listdir(place)) if private(place) else []:
        if name.endswith(".sock"):
            try:
                found.append((os.path.join(place, name), ask(os.path.join(place, name))))
            except (OSError, ValueError):
                pass
    return found


def status() -> int:
    live = servers()
    for path, info in live:
        print(f"{os.path.basename(path)}  pid {info['pid']}  served {info['served']}  refused {info['refused']}  "
              f"modules {info['modules']}  warm {info['warm']}  up {info['up']} s")
    print(f"hookd: {len(live)} server(s) in {folder()}")
    return 0


def ping() -> int:
    """Run through hookrun with no server yet: the client has started one; wait until this environment's answers."""
    import time
    flags, _, _ = split_flags(sys.orig_argv[1:])
    # the server is named after the word the client was given for python; macOS' own launcher puts its full path there instead
    # (python.org's Mac/Tools/pythonw.c), so the plain names are tried too (2026-12-26: on a Mac this waited 5 s and said no)
    paths = [f"{folder()}/{''.join(f[1:] for f in flags)}-{env_hash(name)}.sock"
             for name in dict.fromkeys((sys.orig_argv[0], "python", "python3", sys.executable))]
    for _ in range(250):
        for path in paths:
            try:
                ask(path)
                return 0
            except (OSError, ValueError):
                pass
        time.sleep(0.02)
    return 1


# ----------------------------------------------------------------------------------------------- proof: selftest

SAMPLE = r'''import os, sys
import helper
what = sys.argv[1] if len(sys.argv) > 1 else ""
print("out", what, os.getcwd(), __name__, __file__, sys.argv, sys.path[0], helper.WORD, flush=True)
print("err", what, file=sys.stderr)
if what == "stdin": print("stdin:", repr(sys.stdin.read()))
if what == "exit3": sys.exit(3)
if what == "said": sys.exit("stopped by a word")
if what == "raise": raise ValueError("boom")
if what == "hard": sys.stdout.flush(); os._exit(5)
if what == "term": sys.stdout.flush(); os.kill(os.getpid(), 15)
if what == "sleep": print(os.getpid(), flush=True); import time; time.sleep(30)
if what == "json": import json; print(json.dumps({"a": 1}))
if what == "orig": print(sys.orig_argv[1:], sys.flags.no_site, sys.dont_write_bytecode)
print("end", what)
'''


def near() -> str | None:
    """Where a proof's folders go. A Unix socket's path ends at about 104 bytes, and a client past that quietly runs plain
    python, as it should: so a long TMPDIR (the gate's own is) proves nothing here, and /tmp takes its place."""
    import tempfile
    return "/tmp" if len(tempfile.gettempdir()) > 40 and os.path.isdir("/tmp") else None


def selftest(hooks: bool = True) -> int:
    """Both clients against plain python on a sample script (every exit path, stdin, cwd, a shadowing module, an edited
    module, another environment, a stale server, a killed client, side by side), then every wired hook."""
    import concurrent.futures
    import shutil
    import subprocess
    import tempfile
    import time
    bad = []
    if sys.platform == "win32" or not hasattr(os, "fork"):
        print("HOOKD OK (Windows: hooks run plain python; nothing to prove)")
        return 0
    with tempfile.TemporaryDirectory(prefix="hookd-", dir=near()) as top:
        tmp, work = os.path.join(top, "t"), os.path.join(top, "loadout", "hookd")
        os.makedirs(tmp)
        os.makedirs(work)
        for name in ("hookc.c", "hookc.py", "hookd.py", "hookrun"):
            shutil.copy(os.path.join(HERE, name), os.path.join(work, name))
        shutil.copy(os.path.join(LOADOUT, "warmrun.py"), os.path.join(top, "loadout", "warmrun.py"))
        with open(os.path.join(work, "x.py"), "w", encoding="utf-8") as handle:
            handle.write(SAMPLE)
        with open(os.path.join(work, "helper.py"), "w", encoding="utf-8") as handle:
            handle.write("WORD = 'one'\n")
        clients = ["py"] + ["c"] * (build(True, work) == 0 and os.path.exists(os.path.join(work, "hookc")))
        if "c" not in clients:
            print("  (no cc: only hookc.py is proven here)")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GHM_HOOKD", "CLAUDE_PID", "CLAUDE_PROJECT_DIR"))}
        env.update(TMPDIR=tmp, GHM_HOOKD_IDLE="60")
        python = "python3" if shutil.which("python3") else "python"
        x = os.path.join(work, "x.py")
        fronts = {"c": [os.path.join(work, "hookc")], "py": [python, "-S", "-B", os.path.join(work, "hookc.py")], None: []}

        def run(argv, client, extra=None):
            done = subprocess.run(fronts[client] + [python, "-S", "-B", *argv], cwd=work, input=b"given\n",
                                  capture_output=True, env=dict(env, **(extra or {})), timeout=60)
            return done.returncode, done.stdout, done.stderr

        def wait_server(want=True):
            for _ in range(300):
                if bool(servers(env)) == want:
                    return True
                time.sleep(0.02)
            return False

        def stop_all():
            for path, _ in servers(env):
                try:
                    ask(path, "GHMSTOP")
                except OSError:
                    pass
            wait_server(False)

        def sleeper(client):
            proc = subprocess.Popen(fronts[client] + [python, "-S", "-B", x, "sleep"], cwd=work, env=env,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            proc.stdout.readline()
            return proc, int(proc.stdout.readline().strip() or 0)

        cases = ["", "stdin", "exit3", "said", "raise", "hard", "term", "json", "orig"]
        for client in clients:
            stop_all()
            bad += [f"{client}: the first run (no server) differs from python"] * (run([x, "first"], client) != run([x, "first"], None))
            bad += [f"{client}: no server started after the first run"] * (not wait_server())
            for case in cases:
                for script in (x, "x.py"):
                    cold, warm = run([script, case], None), run([script, case], client)
                    bad += [f"{client} {case!r} {script}: python {cold!r}\n    warm {warm!r}"] * (cold != warm)
            served = sum(info["served"] for _, info in servers(env))
            bad += [f"{client}: the server took {served} runs, not {2 * len(cases)}"] * (served != 2 * len(cases))
            with concurrent.futures.ThreadPoolExecutor(8) as pool:
                got = list(pool.map(lambda n: run([x, f"p{n}"], client), range(16)))
            bad += [f"{client}: a run side by side differs"] * sum(g != run([x, f"p{n}"], None) for n, g in enumerate(got))
            shadow = os.path.join(top, f"shadow-{client}")
            os.makedirs(shadow)
            for name in ("x.py", "helper.py"):
                shutil.copy(os.path.join(work, name), shadow)
            with open(os.path.join(shadow, "json.py"), "w", encoding="utf-8") as handle:
                handle.write("def dumps(x): return 'shadowed'\n")
            cold, warm = run([os.path.join(shadow, "x.py"), "json"], None), run([os.path.join(shadow, "x.py"), "json"], client)
            bad += [f"{client}: a shadowing json.py: python {cold!r} warm {warm!r}"] * (cold != warm or b"shadowed" not in cold[1])
            before = sum(info["served"] for _, info in servers(env))
            other = {"X_HOOKD": "1"}
            bad += [f"{client}: another environment differs"] * (run([x], None, other) != run([x], client, other))
            bad += [f"{client}: another environment was run by this environment's server"] * (
                any(info["served"] > before for path, info in servers(env) if env_hash(python) in path))
            stop_all()
            run([x], client)
            wait_server()
            proc, child = sleeper(client)
            proc.kill()
            proc.wait()
            for _ in range(250):
                try:
                    os.kill(child, 0)
                    time.sleep(0.02)
                except ProcessLookupError:
                    break
            else:
                bad.append(f"{client}: a killed client's child kept running")
            proc, child = sleeper(client)
            proc.terminate()
            bad += [f"{client}: SIGTERM ended the client with {proc.wait(10)}; python ends with -15"] * (proc.returncode != -15)
            with open(os.path.join(work, "helper.py"), "w", encoding="utf-8") as handle:
                handle.write("WORD = 'two'\n")
            cold, warm = run([x], None), run([x], client)
            bad += [f"{client}: an edited module ran as before"] * (cold != warm or b"two" not in warm[1])
            with open(os.path.join(work, "helper.py"), "w", encoding="utf-8") as handle:
                handle.write("WORD = 'one'\n")
            stop_all()
            run([x], client)
            wait_server()
            run([x], client)                # served: the server now watches x.py
            first = [info["pid"] for _, info in servers(env)]
            bad += [f"{client}: no server to watch a change"] * (not first)
            os.utime(x, ns=(time.time_ns(), time.time_ns() + 10**9))
            bad += [f"{client}: a run after a change differs"] * (run([x], None) != run([x], client))
            for _ in range(250):
                if not set(first) & {info["pid"] for _, info in servers(env)}:
                    break
                time.sleep(0.02)
            else:
                bad.append(f"{client}: the server outlived a changed script")
        stop_all()
        for extra, how in (({"OSTYPE": "msys"}, "plain"), ({}, "warm")):
            alone = dict(env, TMPDIR=os.path.join(top, how), **extra)      # its own folder: no server of another case
            os.makedirs(alone["TMPDIR"])
            done = subprocess.run(["sh", os.path.join(work, "hookrun"), python, "-S", "-B", x], cwd=work,
                                  capture_output=True, input=b"given\n", env=alone)
            bad += [f"hookrun ({how}) differs from python"] * ((done.returncode, done.stdout, done.stderr) != run([x], None))
            for _ in range(100 if how == "plain" else 300):
                if servers(alone):
                    break
                time.sleep(0.02)
            started = servers(alone)
            bad += ["hookrun with OSTYPE=msys (Windows) started a server"] * (how == "plain" and bool(started))
            bad += ["hookrun did not start a server"] * (how == "warm" and not started)
            for path, _ in started:
                ask(path, "GHMSTOP")
        # sockets of killed servers fill no place: four of them kept every later hook cold, and each such hook started a
        # server that found no room and died (2026-12-25: 526 ms a PreToolUse against 377 ms with the server off)
        import socket
        full = dict(env, TMPDIR=os.path.join(top, "full"))
        os.makedirs(folder(full), 0o700)
        for number in range(MAX_SERVERS):
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as dead:
                dead.bind(os.path.join(folder(full), f"SB-{number:016x}.sock"))
        home = os.path.join(top, "home")
        os.makedirs(home)
        full["CLAUDE_PROJECT_DIR"] = home
        subprocess.run([*fronts["py"], python, "-S", "-B", x], cwd=work, capture_output=True, input=b"", env=full)
        for _ in range(250):
            if servers(full):
                break
            time.sleep(0.02)
        bad += ["dead sockets kept a new server out"] * (not servers(full))
        # a server whose workspace was deleted (a bench's worktree) goes at its next look, not after its idle time
        os.rmdir(home)
        for _ in range(int((TICK + 5) / 0.1)):
            if not servers(full):
                break
            time.sleep(0.1)
        bad += ["a server outlived its deleted workspace"] * bool(servers(full))
        for path, _ in servers(full):
            ask(path, "GHMSTOP")
    if hooks and not bad:
        bad += wired_hooks()
    for item in bad:
        print("  " + item)
    print("HOOKD FAILED" if bad else "HOOKD OK (both clients" + (" and every wired hook" if hooks else "") +
          ": stdout, stderr and exit codes as plain python)")
    return 1 if bad else 0


# ------------------------------------------------------------------------------- proof: the wired hooks, for real

EVENTS = ("PreToolUse", "PostToolUse", "UserPromptSubmit")     # the hooks that fire on every prompt and tool call
PLAIN = 'python -S -B "$CLAUDE_PROJECT_DIR/'


def wired(repo: str = REPO) -> list:
    """(event, matcher, warm command, plain command) for every python hook of EVENTS in .claude/settings.json: those
    already wired through hookrun, and those still run as `python -S -B "$CLAUDE_PROJECT_DIR/..."`, which hookrun
    would run (so the proof holds before the wiring as after it)."""
    from settings_merge import WARM_HOOK
    sys.path[:0] = [p for p in [os.path.join(LOADOUT, "kits")] if p not in sys.path]
    import hookkit
    # settings.json and the switchboard's slots: with the hooks in slots, settings.json alone held one line per
    # event and the proof ran none of the hooks (2026-12-18)
    rows = [row for row in hookkit.hooks_in_force(repo) if row["source"] in ("settings.json", "switchboard.json")]
    out = []
    for event in EVENTS:
        for row in rows:
            plain = row["command"].removeprefix(WARM_HOOK)
            if row["event"] == event and plain.startswith(PLAIN):
                out.append((event, row["matcher"], WARM_HOOK + plain, plain))
    return out


def samples(event: str, matcher: str, repo: str) -> list:
    """(label, stdin JSON) a hook of EVENT with MATCHER gets: one per tool its matcher names; two prompts."""
    import json
    base = {"session_id": "00000000-hookd-selftest", "transcript_path": os.path.join(repo, "no-transcript.jsonl"),
            "cwd": repo, "permission_mode": "default", "hook_event_name": event}
    inputs = {"Bash": {"command": "ls loadout && echo hi > notes.txt", "description": "list"},
              "PowerShell": {"command": "Get-ChildItem"},
              "Read": {"file_path": os.path.join(repo, "README.md")},
              "Edit": {"file_path": os.path.join(repo, "README.md"), "old_string": "GithubMaster", "new_string": "GHM"},
              "Write": {"file_path": os.path.join(repo, "loadout", "new_thing.py"), "content": "print('hi')\n"},
              "MultiEdit": {"file_path": os.path.join(repo, "README.md"), "edits": [{"old_string": "a", "new_string": "b"}]},
              "NotebookEdit": {"notebook_path": os.path.join(repo, "x.ipynb"), "new_source": "1"}}
    if event == "UserPromptSubmit":
        return [(f"prompt{n}", json.dumps(dict(base, prompt=text))) for n, text in enumerate(
            ["fix the slow hook and merge the open PRs", "goal: tidy the README | done: python -B workshop/bench/verifyGHM.py"])]
    out = []
    for tool in (matcher or "Bash").split("|"):
        given = dict(base, tool_name=tool, tool_input=inputs.get(tool, {}))
        if event == "PostToolUse":
            given["tool_response"] = ({"stdout": "line\n" * 400, "stderr": "", "interrupted": False}
                                      if tool in ("Bash", "PowerShell") else
                                      {"filePath": inputs.get(tool, {}).get("file_path", ""), "success": True})
        out.append((tool, json.dumps(given)))
    return out


def script_of(command: str) -> str:
    import shlex
    parts = shlex.split(command.replace("$CLAUDE_PROJECT_DIR/", ""))
    return " ".join(p for p in parts if not p.startswith("-") and not p.startswith("python")) or command


class Scratch:
    """A clone of this tree (its uncommitted changes too) at one path, with its own HOME and TMPDIR, put back to the
    same state before each sequence, so a plain and a warm sequence start alike."""

    def __init__(self, top: str):
        import shutil
        import subprocess
        self.repo, self.home, self.tmp = (os.path.join(top, name) for name in ("repo", "home", "tmp"))
        git = ["git", "-c", "user.name=hookd", "-c", "user.email=hookd@example.invalid", "-c", "commit.gpgsign=false",
               "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-C", self.repo]
        kept = subprocess.run(["git", "-C", REPO, "check-attr", "eol", "loadout/hookd/hookrun"], capture_output=True, text=True).stdout
        if not kept.strip().endswith(": lf"):       # sh dies on CRLF, and a clone under core.autocrlf=true writes it
            raise SystemExit("HOOKD FAILED: .gitattributes no longer keeps loadout/hookd/hookrun at LF")
        subprocess.run(["git", "clone", "-q", "--shared", "-c", "core.autocrlf=false", REPO, self.repo], check=True)
        # what differs from HEAD, staged too: in the middle of a merge the settings named hooks the scratch did not have (2026-12-24)
        ask_git = lambda *words: subprocess.run(["git", "-C", REPO, *words], capture_output=True,
                                                check=True).stdout.decode("utf-8", "surrogateescape").split("\0")
        for path in filter(None, ask_git("diff", "--name-only", "--no-renames", "-z", "HEAD") + ask_git("ls-files", "-z", "-o", "--exclude-standard")):
            source, target = os.path.join(REPO, path), os.path.join(self.repo, path)
            if os.path.isfile(source):
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy2(source, target)
            elif os.path.exists(target):
                os.remove(target)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-q", "--no-verify", "--allow-empty", "-m", "scratch"], check=True)
        build(True, os.path.join(self.repo, "loadout", "hookd"))
        self.pristine = os.path.join(top, "pristine")       # hooks keep state in .git too: the whole clone goes back
        shutil.copytree(self.repo, self.pristine, symlinks=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GHM_HOOKD", "CLAUDE_ENV_FILE", "CLAUDE_PID"))}
        self.env.update(HOME=self.home, TMPDIR=self.tmp, CLAUDE_PROJECT_DIR=self.repo, GHM_HOOKD_IDLE="300",
                        GHM_MAPS="0")       # the maps are made by a process that outlives its hook: it wrote into a repo being put back

    def reset(self) -> None:
        import shutil
        import subprocess
        self.stop()
        shutil.rmtree(self.repo)
        subprocess.run(["cp", "-a", self.pristine, self.repo], check=True)
        for place in (self.home, self.tmp):
            shutil.rmtree(place, ignore_errors=True)
            os.makedirs(place)

    def stop(self) -> None:
        import time
        if not os.path.isdir(self.tmp):
            return
        for path, _ in servers(self.env):
            try:
                ask(path, "GHMSTOP")
            except OSError:
                pass
        for _ in range(250):
            if not servers(self.env):
                return
            time.sleep(0.02)

    def start(self) -> bool:
        """A server started as a hook starts it: through hookrun, from the hooks' own shell and environment."""
        from settings_merge import WARM_HOOK
        return self.run(WARM_HOOK + PLAIN + 'loadout/hookd/hookd.py" --ping', "")[0] == 0

    def served(self) -> int:
        return sum(info["served"] for _, info in servers(self.env))

    def run(self, command: str, given: str, timeout: float = 120):
        import subprocess
        try:
            done = subprocess.run(["bash", "-c", command], cwd=self.repo, env=self.env, input=given.encode(),
                                  capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "timeout", b"", b""
        return done.returncode, done.stdout, done.stderr


def sequence(scratch: Scratch, warm: bool, plan: list) -> list:
    scratch.reset()
    if warm and not scratch.start():
        return [("no server", b"", b"")] * len(plan)
    return [scratch.run(warm_cmd if warm else plain_cmd, given) for _, _, warm_cmd, plain_cmd, _, given in plan]


def wired_hooks() -> list:
    """Every wired hook on every sample, in a scratch clone: a plain sequence, a second plain one (a hook whose output
    changes from run to run by itself cannot be compared), then a warm one; stdout, stderr and exit code compared."""
    import tempfile
    bad = []
    hooks = wired()
    if not hooks:
        return ["no python hook of " + ", ".join(EVENTS) + " in .claude/settings.json"]
    with tempfile.TemporaryDirectory(prefix="hookd-hooks-", dir=near()) as top:
        scratch = Scratch(top)
        plan = [(event, matcher, warm, plain, label, given)
                for event, matcher, warm, plain in hooks for label, given in samples(event, matcher, scratch.repo)]
        first, again, warm = (sequence(scratch, mode, plan) for mode in (False, False, True))
        first, again, warm = list(first), list(again), list(warm)
        took = scratch.served()             # the --ping that started it ran cold: not counted
        why = [w for _, info in servers(scratch.env) for w in info.get("why", [])]
        scratch.stop()
    same = 0
    for (event, _, _, plain, label, _), a, b, w in zip(plan, first, again, warm):
        name = f"{event} {label} {script_of(plain)}"
        if a != b:
            bad.append(f"{name}: two plain runs differ by themselves, so it cannot be compared")
        elif a != w:
            bad.append(f"{name}: plain {a[0]} {a[1][-300:]!r} {a[2][-300:]!r}\n    warm {w[0]} {w[1][-300:]!r} {w[2][-300:]!r}")
        else:
            same += 1
    if took < len(plan):
        bad.append(f"the server ran {took} of {len(plan)} hook runs (the rest fell back to plain python: {why})")
    print(f"  wired hooks: {same} of {len(plan)} runs ({len(hooks)} hooks, every sample) byte-identical to plain python; "
          f"{took} served warm")
    return bad


def bench(runs: int = 5) -> int:
    """Each wired hook on its first sample, RUNS times plain and RUNS times warm, in a scratch clone: the median ms."""
    import statistics
    import tempfile
    import time
    rows = []
    with tempfile.TemporaryDirectory(prefix="hookd-bench-", dir=near()) as top:
        scratch = Scratch(top)
        scratch.reset()
        if not scratch.start():
            print("hookd bench: no server started")
            return 1
        for event, matcher, warm_cmd, plain_cmd in wired():
            label, given = samples(event, matcher, scratch.repo)[0]
            times = {}
            for mode, command in (("before", plain_cmd), ("after", warm_cmd)):
                scratch.run(command, given)             # once untimed: the server learns what it imports
                taken = []
                for _ in range(runs):
                    started = time.perf_counter()
                    scratch.run(command, given)
                    taken.append((time.perf_counter() - started) * 1000)
                times[mode] = statistics.median(taken)
            rows.append((event, f"{script_of(plain_cmd)} ({label})", times["before"], times["after"]))
        served = scratch.served()
        scratch.stop()
    print("| event | hook (sample) | before ms | after ms | saved |\n|---|---|---|---|---|")
    for event, name, before, after in rows:
        print(f"| {event} | `{name}` | {before:.0f} | {after:.0f} | {before - after:.0f} ({1 - after / before:.0%}) |")
    total_b, total_a = sum(r[2] for r in rows), sum(r[3] for r in rows)
    print(f"| all | {len(rows)} hooks, one call each | {total_b:.0f} | {total_a:.0f} | "
          f"{total_b - total_a:.0f} ({1 - total_a / total_b:.0%}) |")
    print(f"(median of {runs}; each command through bash -c as Claude Code runs it; {served} runs served warm)")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    sys.path.insert(0, LOADOUT)
    if len(args) == 3 and args[0] == "--serve":
        sys.exit(Server(args[1], args[2]).run())
    if args == ["build"]:
        sys.exit(build())
    if args == ["status"]:
        sys.exit(status())
    if args == ["--ping"]:
        sys.exit(ping())
    if args in (["--selftest"], ["--selftest", "--quick"]):
        sys.exit(selftest(hooks="--quick" not in args))
    if args[:1] == ["bench"] and (len(args) == 1 or args[1].isdigit()):
        sys.exit(bench(int(args[1]) if len(args) > 1 else 5))
    print(__doc__)
    sys.exit(2)
