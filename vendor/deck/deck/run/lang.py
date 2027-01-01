"""C++ and Rust: compile once, run many times, build and test whole projects.

Single files: the binary is cached by a hash of the source and compiler flags (DECK_HOME/bin), so a second run of an
unchanged file skips the compiler. Projects: Cargo.toml -> cargo; CMakeLists.txt -> cmake (Ninja when present).

As a string step (TOML inline table) next to plain shell steps:
    steps = [
      { rust = "tools/scan.rs", args = "--fast" },
      { cpp = "tools/pack.cpp", std = "c++20", flags = "-Wall", args = "in.txt" },
      { cargo = "test", dir = "{deck}/rust-tool" },          # any cargo subcommand
      { cmake = "test", dir = "{deck}/native" },            # build | test | run (target = "name")
    ]
From the command line: deck rust FILE [ARGS], deck cpp FILE [ARGS], deck build DIR, deck native-test DIR, deck tools.
"""
import hashlib
import os
import shlex
import shutil
import signal
import subprocess
import threading
import time

from deck.base import store

EXE = ".exe" if os.name == "nt" else ""


def tools() -> dict:
    cxx = os.environ.get("CXX") or next((c for c in ("c++", "g++", "clang++", "cl") if shutil.which(c)), None)
    return {"rustc": shutil.which("rustc"), "cargo": shutil.which("cargo"), "c++": cxx and (shutil.which(cxx) or cxx),
            "cmake": shutil.which("cmake"), "ninja": shutil.which("ninja")}


def _bin_dir() -> str:
    d = os.path.join(store.home(), "bin")
    os.makedirs(d, exist_ok=True)
    return d


STILL = "[still running after it was told to stop]"  # the last line of a timed-out step that could not be ended
END_WAIT = 3.0  # seconds a timed-out step gets to end by itself (git removes its lock files), then again once killed


told = threading.local()  # .pid: whom to tell which process a step of this thread is (runner.run, for its locks)


def _run(cmd, cwd: str, timeout: float, shell: bool = False) -> tuple[int, str]:
    """One step's command: (exit code, output). A timeout ends everything the command started, not only the shell in
    front of it, and 124 is answered once that is seen to have ended (STILL when it has not): the caller gives the
    step's lock away on this answer. The step stays in Deck's own process group: in a group or session of its own git and
    ssh could not ask for a password at the terminal, and whatever ends Deck's group would leave the step running."""
    mark = f"{os.getpid()}-{time.time_ns()}"
    env = {**os.environ, "DECK_STEPS": f"{os.environ.get('DECK_STEPS', '')} {mark}"}  # a step may run Deck: outer ones first
    try:
        p = subprocess.Popen(cmd, shell=shell, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        return 127, str(e) if shell else f"{cmd[0]}: {e}"
    getattr(told, "pid", id)(p.pid)
    try:
        out = p.communicate(timeout=timeout)[0]
        return p.returncode, out
    except subprocess.TimeoutExpired:
        ended, out = _end(p, mark)
        return 124, out + f"\n[timed out after {timeout:.0f}s]" + ("" if ended else "\n" + STILL)
    except BaseException:  # Ctrl+C
        _end(p, mark)
        raise


def _end(p: subprocess.Popen, mark: str) -> tuple[bool, str]:
    """End p and all it started. (seen to have ended?, what it had printed)"""
    out, closed, left, seen = "", False, [], {}
    for sig in ("SIGTERM", "SIGKILL"):
        if os.name != "nt":
            for pid in _started(p.pid, mark, seen):
                try:
                    os.kill(pid, getattr(signal, sig))
                except OSError:
                    pass  # it has ended since
        elif not closed:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=30)
            except (OSError, subprocess.SubprocessError):
                p.kill()
        end = time.monotonic() + END_WAIT
        try:
            out, closed = p.communicate(timeout=END_WAIT)[0] or out, True  # closed: nobody holds the step's output any more
        except subprocess.TimeoutExpired as e:
            out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else e.stdout or out
        except (OSError, ValueError):
            closed = True
        while os.name != "nt" and (left := _started(p.pid, mark, seen)) and time.monotonic() < end:
            time.sleep(0.05)  # it gave up the output and still runs
        if closed and not left:
            return True, out
    return False, out


def _started(pid: int, mark: str, seen: dict) -> list:
    """POSIX: what still runs of the step `pid`, parents first: its descendants, those seen at an earlier call whose
    parent has ended since, and (Linux) what left the family but not the session, known by the mark in its environment."""
    now = _processes()
    mine = [x for x in now if x == pid and not seen or seen.get(x) == now[x][2] or now[x][1] == os.getsid(0) and _marked(x, mark)]
    for x in mine:  # grows while it is read
        mine += [kid for kid, (parent, _, _) in now.items() if parent == x and kid not in mine]
    seen.update((x, now[x][2]) for x in mine)
    return mine


def _processes() -> dict:
    """POSIX: every process that runs (one that ended and was not collected does not): pid -> (parent, session, start)."""
    out = {}
    if not os.path.isfile("/proc/self/stat"):  # macOS
        rows = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,stat=,lstart="], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30).stdout.splitlines()
        return {int(w[0]): (int(w[1]), 0, w[3:]) for w in map(str.split, rows) if not w[2].startswith("Z")}
    for x in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{x}/stat", "rb") as f:
                w = f.read().rpartition(b")")[2].split()
        except OSError:
            continue
        if w[0] not in (b"Z", b"X"):
            out[int(x)] = (int(w[1]), int(w[3]), w[19])
    return out


def _marked(pid: int, mark: str) -> bool:
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            return mark.encode() in f.read()
    except OSError:
        return False


def compile_file(src: str, kind: str, std: str = "", flags: str = "", timeout: float = 600) -> tuple[int, str, str, bool]:
    """Returns (code, compiler output, binary path, cached)."""
    src = os.path.abspath(src)
    if not os.path.isfile(src):
        return 2, f"no file {src}", "", False
    t = tools()
    with open(src, "rb") as f:
        body = f.read()
    if kind == "rust":
        if not t["rustc"]:
            return 127, "rustc not found (install: https://rustup.rs)", "", False
        key = hashlib.sha256(body + b"|rust|" + flags.encode()).hexdigest()[:16]
        out = os.path.join(_bin_dir(), f"{os.path.splitext(os.path.basename(src))[0]}-{key}{EXE}")
        cmd = [t["rustc"], "-O", "--edition", "2021", *shlex.split(flags), src, "-o", out]
    elif kind == "cpp":
        if not t["c++"]:
            return 127, "no C++ compiler found (set CXX, or install g++ / clang++ / MSVC cl)", "", False
        std = std or "c++20"
        key = hashlib.sha256(body + f"|cpp|{std}|{flags}".encode()).hexdigest()[:16]
        out = os.path.join(_bin_dir(), f"{os.path.splitext(os.path.basename(src))[0]}-{key}{EXE}")
        if os.path.basename(t["c++"]).lower().startswith("cl"):
            cmd = [t["c++"], "/nologo", "/O2", "/EHsc", f"/std:{std}", *shlex.split(flags), src, f"/Fe:{out}"]
        else:
            cmd = [t["c++"], "-O2", f"-std={std}", *shlex.split(flags), src, "-o", out]
    else:
        return 2, f"unknown kind {kind}", "", False
    if os.path.isfile(out):
        return 0, "", out, True
    code, text = _run(cmd, os.path.dirname(src), timeout)
    return code, text, out, False


def run_file(src: str, kind: str, args: str = "", std: str = "", flags: str = "", cwd: str = "",
             timeout: float = 600) -> tuple[int, str]:
    code, text, exe, cached = compile_file(src, kind, std, flags, timeout)
    if code:
        return code, f"[compile failed]\n{text}"
    note = "[cached build]\n" if cached else f"[compiled]\n{text}"
    rc, out = _run([exe, *shlex.split(args, posix=os.name != "nt")], cwd or os.path.dirname(os.path.abspath(src)), timeout)
    return rc, note + out


def detect(d: str) -> str:
    if os.path.isfile(os.path.join(d, "Cargo.toml")):
        return "cargo"
    if os.path.isfile(os.path.join(d, "CMakeLists.txt")):
        return "cmake"
    return ""


def cargo(sub: str, d: str, args: str = "", timeout: float = 1800) -> tuple[int, str]:
    if not tools()["cargo"]:
        return 127, "cargo not found (install: https://rustup.rs)"
    return _run([tools()["cargo"], *shlex.split(sub), *shlex.split(args)], d, timeout)


def cmake(action: str, d: str, target: str = "", args: str = "", timeout: float = 1800) -> tuple[int, str]:
    t = tools()
    if not t["cmake"]:
        return 127, "cmake not found"
    build = os.path.join(d, "build")
    log = ""
    if not os.path.isfile(os.path.join(build, "CMakeCache.txt")):
        gen = ["-G", "Ninja"] if t["ninja"] else []
        code, out = _run([t["cmake"], "-S", d, "-B", build, "-DCMAKE_BUILD_TYPE=Release", *gen], d, timeout)
        log += out
        if code:
            return code, log
    code, out = _run([t["cmake"], "--build", build, "--config", "Release", "--parallel"] +
                     (["--target", target] if target and action == "build" else []), d, timeout)
    log += out
    if code or action == "build":
        return code, log
    if action == "test":
        code, out = _run([shutil.which("ctest") or "ctest", "--test-dir", build, "-C", "Release",
                          "--output-on-failure"], d, timeout)
        return code, log + out
    if action == "run":
        name = target or os.path.basename(os.path.abspath(d))
        for cand in (os.path.join(build, name + EXE), os.path.join(build, "Release", name + EXE)):
            if os.path.isfile(cand):
                code, out = _run([cand, *shlex.split(args)], d, timeout)
                return code, log + out
        return 2, log + f"\nno built program named {name}; set target = \"NAME\""
    return 2, f"cmake action must be build, test or run, not {action}"


def project(action: str, d: str, args: str = "", timeout: float = 1800) -> tuple[int, str]:
    """build / test / run any Rust or C++ project folder, whichever kind it is."""
    kind = detect(d)
    if kind == "cargo":
        return cargo(("build --release" if action == "build" else "run --release" if action == "run" else action), d,
                     ("-- " + args) if args and action == "run" else args, timeout)
    if kind == "cmake":
        return cmake(action, d, args=args, timeout=timeout)
    return 2, f"{d}: no Cargo.toml or CMakeLists.txt"


def step(spec: dict, fill, cwd: str, timeout: float) -> tuple[int, str, str]:
    """Run one inline-table step from a string. Returns (code, output, label)."""
    g = lambda k, dflt="": fill(str(spec.get(k, dflt)))  # noqa: E731
    d = os.path.expanduser(g("dir", cwd))
    path = lambda p: p if os.path.isabs(p) else os.path.join(cwd, p)  # noqa: E731
    if "rust" in spec:
        return (*run_file(path(g("rust")), "rust", g("args"), flags=g("flags"), cwd=cwd, timeout=timeout),
                f"rust {g('rust')} {g('args')}".strip())
    if "cpp" in spec:
        return (*run_file(path(g("cpp")), "cpp", g("args"), std=g("std"), flags=g("flags"), cwd=cwd, timeout=timeout),
                f"cpp {g('cpp')} {g('args')}".strip())
    if "cargo" in spec:
        return (*cargo(g("cargo"), d, g("args"), timeout), f"cargo {g('cargo')} ({d})")
    if "cmake" in spec:
        return (*cmake(g("cmake"), d, g("target"), g("args"), timeout), f"cmake {g('cmake')} ({d})")
    if "project" in spec:
        return (*project(g("project"), d, g("args"), timeout), f"{g('project')} {d}")
    return 2, f"unknown step {spec}", str(spec)[:60]
