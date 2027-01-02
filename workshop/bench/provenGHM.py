"""provenGHM: the whole self-test gate, running only what a change can have broken.

    python -B workshop/bench/provenGHM.py --quick      while you edit: the reached tests, but a long one (over 10 s last
                                                       time) is left for the full run, named, and the verdict is then never
                                                       ALL OK (exit 3). A test beside the file you edited always runs
    python -B workshop/bench/provenGHM.py --now        the same tests and verdict as `benchGHM.py --selftests`; a test whose
                                                       every input is what it was when it last passed is not run again
    python -B workshop/bench/provenGHM.py --all        run everything afresh, and remember it (the first run does this)
    python -B workshop/bench/provenGHM.py --why NAME   what that test really depends on, and what changed since it passed
    python -B workshop/bench/provenGHM.py --touch FILE which tests a change to FILE would run
    ... [REPO] [--json]                                another checkout; the verdict as one JSON object
    python -B workshop/bench/provenGHM.py --selftest

How it knows: each test runs under strace, and every file it, or anything it started, read, looked at, listed or failed
to find is written down with a fingerprint. Next time those are compared. Nothing is guessed from file names, imports or
the folder a piece sits in, which is what `--selftests --changed` does; so a change to a shared file runs every test that
shared file reaches. The bench's own code still picks, names and judges the tests.
Never remembered: a failure, a test that ran while its inputs were being edited, one that writes in the checkout, one
whose trail could not be followed, and anything older than a week, since the date itself can change an answer.
Measured 2026-12-24, 4 CPUs, 840 tests: `--selftests` 303 s. Nothing changed: 12 s. --quick over 16 real commits of the
two days before, drawn at random: middle 25 s, 11 s to 169 s. --now is often no faster, and can be slower, when a change
reaches route.nerve (400 s under strace). The first run takes about 9 minutes. With 14 changes planted at once it named
the same 4 failing tests as a plain run.
Memory: ~/.cache/ghm/proven/, per checkout, so a fresh cloud session starts without it. Linux with strace; elsewhere it
runs everything, as the bench does. It is not the gate: config/checks.txt still runs the plain bench before a commit.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
DAYS = 7
QUICK = 10                                             # seconds: --quick leaves a longer test for the full run
FORMAT = 5
PASSING = ("/proc", "/dev", "/sys", "/run")            # the machine's moving parts, not inputs of a test
EPOCH = json.dumps([FORMAT, sys.version, os.uname().release if hasattr(os, "uname") else ""])


READS = re.compile(r"""(?:environ(?:\.get|\.pop)?\s*[\[(]|getenv\()\s*["'](\w+)|["'](\w+)["']\s+(?:not\s+)?in\s+os\.environ|\$\{?([A-Z][A-Z0-9_]+)""")


def asked(paths) -> set:
    """The environment variables the code among these files names. One built from parts, or read by a program outside
    the repo, is not seen: the DAYS limit is for those."""
    names = set()
    for path in paths:
        if path.endswith((".py", ".sh")):
            try: names |= {n for found in READS.findall(Path(path).read_text(encoding="utf-8", errors="replace")) for n in found if n}
            except OSError: pass
    return names


def settings(names, env: dict | None) -> dict:
    """{name: a hash of its value, "" when unset}: a value can be a secret, so it is never written down."""
    env = os.environ if env is None else env
    return {n: hashlib.sha1(env[n].encode("utf-8", "surrogateescape")).hexdigest()[:12] if n in env else "" for n in sorted(names)}


class Prints:
    """Fingerprints, each worked out once a run. In the repo a file is its bytes; outside it, its size and time."""

    def __init__(self, repo: Path):
        self.repo, self.known, self.marked = str(repo), {}, {}
        got = subprocess.run(["git", "-C", self.repo, "rev-parse", "--path-format=absolute", "--git-path", "index"], capture_output=True, text=True)
        self.git_index = got.stdout.strip() if not got.returncode else ""
        got = subprocess.run(["git", "-C", self.repo, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True)
        self.git_home = got.stdout.strip() if not got.returncode else ""

    def now(self, path: str, how: str) -> str:
        """The fingerprint at this moment: worked out again unless the clock marks say nothing touched the file since."""
        if path == self.git_index and how != "list": return self.index()
        try: st = os.stat(path)
        except OSError: return self.work(path, how)
        mark, key = (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode), (path, how)
        got = self.marked.get(key)
        if got and got[0] == mark: return got[1]
        value = self.work(path, how)
        if time.time_ns() - st.st_ctime_ns > 1_000_000_000: self.marked[key] = (mark, value)      # younger than a second: two edits could share a mark
        return value

    def of(self, path: str, how: str) -> str:
        key = (path, how)
        got = self.known.get(key)
        if got is None:
            got = self.known[key] = self.work(path, how)
        return got

    def index(self) -> str:
        """What is staged, without the clock marks git keeps beside it: any `git status` rewrites those, and no answer hangs on them."""
        out = b""
        for ask in (["ls-files", "-s", "-v"], ["diff", "--name-only", "--diff-filter=A"]):          # the second: files only promised (add -N)
            got = subprocess.run(["git", "-C", self.repo, *ask], capture_output=True, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
            if got.returncode: return f"unknown {time.time_ns()}"
            out += got.stdout + b"\0"
        return "staged " + hashlib.sha1(out).hexdigest()

    def work(self, path: str, how: str) -> str:
        if path == self.git_index and how != "list": return self.index()
        try:
            st = os.stat(path)
        except OSError:
            return "link" if os.path.islink(path) else "none"
        inside = path == self.repo or path.startswith(self.repo + "/")
        if stat.S_ISDIR(st.st_mode):
            if how != "list": return "dir"
            try: return "list " + hashlib.sha1("\0".join(sorted(os.listdir(path))).encode("utf-8", "surrogateescape")).hexdigest()
            except OSError: return "dir?"
        if how == "look": return f"file {st.st_size} {st.st_mode & 0o111}" if inside else f"file {st.st_size}"
        if not inside: return f"file {st.st_size} {st.st_mtime_ns}"
        try:
            with open(path, "rb") as f: return hashlib.sha1(f.read()).hexdigest() + f" {st.st_mode & 0o111}"
        except OSError:
            return "unreadable"


def inputs(seen: dict, repo: str, scratch: tuple, index: str = "", git_home: str = "") -> tuple[dict, str]:
    """The trail with the test's own litter taken out: {path: how}, and why it cannot be trusted, if it cannot.
    The checkout and its git folder are never litter, also when they sit in a scratch folder such as /tmp."""
    ours = tuple(h for h in (repo, git_home) if h)
    made = {p for p, hows in seen.items() if "made" in hows}               # folders the test created: what is in them is its own
    own = str(Path.home() / ".cache/ghm")
    def its_own(p):
        while p not in made:
            up = os.path.dirname(p)
            if up == p: return False
            p = up
        return True
    out, why = {}, ""
    for path, hows in seen.items():
        mine = path in ours or path.startswith(tuple(h + "/" for h in ours))
        if not mine and (path.startswith((*PASSING, *scratch, own)) or path == "/tmp" or path.startswith(("/tmp/", "/var/tmp/"))) or its_own(path): continue
        if path == index: out[path] = "open"; continue                      # keep() asks whether what is staged is as it was
        if path == index + ".lock": continue
        if "write" in hows or "made" in hows:
            if path.startswith(repo + "/"): why = why or "it writes " + path[len(repo) + 1:]
            elif "open" in hows or "look" in hows: out[path] = "look"
            continue
        out[path] = "list" if "list" in hows else "open" if "open" in hows else "look"
    return out, why


class Memory:
    def __init__(self, repo: Path):
        self.repo = repo
        self.at = Path.home() / ".cache/ghm/proven" / hashlib.sha1(str(repo).encode()).hexdigest()[:12]
        self.at.mkdir(parents=True, exist_ok=True)
        self.prints, self.fresh, self.ran, self.kept, self.unsure, self.quick, self.left = Prints(repo), False, [], [], {}, False, []

    def file(self, name: str) -> Path:
        return self.at / (hashlib.sha1(name.encode()).hexdigest()[:20] + ".json")

    def load(self, name: str) -> dict | None:
        try:
            got = json.loads(self.file(name).read_text(encoding="utf-8", errors="surrogateescape"))
        except (OSError, ValueError):
            return None
        return got if got.get("epoch") == EPOCH and got.get("name") == name else None

    def changed(self, rec: dict) -> list[str]:
        if time.time() - rec["when"] > DAYS * 86400: return [f"(older than {DAYS} days)"]
        return [p for p, (how, was) in rec["inputs"].items() if self.prints.of(p, how) != was]

    def still(self, name: str, argv_key: str, env: dict | None = None) -> dict | None:
        if self.fresh: return None
        rec = self.load(name)
        if not rec or rec["argv"] != argv_key or rec["env"] != settings(rec["env"], env): return None
        for p, (how, was) in rec["inputs"].items():
            if self.prints.of(p, how) != was: return None
        return rec if time.time() - rec["when"] <= DAYS * 86400 else None

    def waits(self, name: str, argv_key: str, env: dict | None = None) -> dict | None:
        """Under --quick: a long test that something reached, but not something of its own folder. It is left, and said to be."""
        rec = self.load(name)
        if not rec or rec["argv"] != argv_key or rec["took"] <= QUICK or rec["env"] != settings(rec["env"], env): return None
        script = next((w for w in name.split() if w.endswith(".py")), "workshop/bench/benchGHM.py")
        own = str(self.repo / (os.path.dirname(script) if script in name else script))
        return None if any(p == own or os.path.dirname(p) == own for p in self.changed(rec)) else rec

    def keep(self, name: str, argv_key: str, done, seen: dict, broken: str, scratch: tuple, began: float, took: float, env: dict | None = None) -> None:
        got, why = inputs(seen, str(self.repo), scratch, self.prints.git_index, self.prints.git_home); why = broken or why
        rec = {p: [how, self.prints.now(p, how)] for p, how in got.items()} if not done.returncode and not why else {}     # as it is now: an edit during the test must show
        index = self.prints.git_index
        if index in rec and rec[index][1] != self.prints.of(index, "open"): why = why or "what is staged changed while it ran"
        for p in rec if not why else ():
            try:
                if p.startswith(str(self.repo) + "/") and "/.git/" not in p and os.path.isfile(p) and os.stat(p).st_ctime > began: why = "changed while it ran: " + p[len(str(self.repo)) + 1:]; break
            except OSError: pass
        if done.returncode or why:
            if not done.returncode: self.unsure[name] = why
            self.file(name).unlink(missing_ok=True); return
        body = json.dumps({"epoch": EPOCH, "name": name, "argv": argv_key, "when": time.time(), "took": round(took, 2), "out": done.stdout[-4000:], "err": done.stderr[-4000:], "inputs": rec,
                           "env": settings(asked(p for p in rec if p.startswith(str(self.repo) + "/")), env)})
        tmp = self.file(name).with_suffix(".new" + str(threading.get_ident()))
        tmp.write_text(body, encoding="utf-8", errors="surrogateescape"); os.replace(tmp, self.file(name))


class Subprocess:
    """Stands where the bench keeps `subprocess`: a self-test it starts is looked up first, everything else goes through."""

    def __init__(self, real, memory: Memory, scratch):
        self.real, self.memory, self.scratch = real, memory, scratch

    def __getattr__(self, name): return getattr(self.real, name)

    def name(self, cmd) -> str | None:
        if not isinstance(cmd, list) or not cmd or cmd[0] != sys.executable: return None
        rest = [str(c) for c in cmd[1:]]
        if "--selftest" in rest or "-c" in rest and any("checkupGHM" in c for c in rest) or "--names-staged" in rest or "--homes" in rest or "--dying" in rest:
            return " ".join(c.replace(str(self.memory.repo) + "/", "") for c in rest)
        return None

    def run(self, cmd, **kw):
        name = self.name(cmd)
        if name and any(os.path.basename(str(c)) == os.path.basename(__file__) for c in cmd):     # its own test uses strace, and a
            self.memory.ran.append((name, 0.0)); name = None                                       # traced process can trace nothing
        if name is None: return self.real.run(cmd, **kw)
        done = self.proven(name, [str(c) for c in cmd], kw.get("cwd"), kw.get("env"), kw.get("timeout") or 900)
        if any(kw.get(k) for k in ("text", "universal_newlines", "encoding", "errors")): return done
        return self.real.CompletedProcess(done.args, done.returncode, done.stdout.encode("utf-8", "replace"), done.stderr.encode("utf-8", "replace"))    # asked for bytes

    def proven(self, name, cmd, cwd, env, timeout):
        m = self.memory
        key = json.dumps([cmd[1:], str(cwd or "")])
        rec = m.still(name, key, env)
        if rec:
            m.kept.append((name, rec["took"])); return self.real.CompletedProcess(cmd, 0, rec["out"], rec["err"])
        if m.quick and (rec := m.waits(name, key, env)):
            m.left.append((name, rec["took"])); return self.real.CompletedProcess(cmd, 0, "", "")
        if m.prints.git_index: m.prints.of(m.prints.git_index, "open")       # what is staged before it starts
        began = time.time()
        done, seen, broken = traced(cmd, str(cwd or os.getcwd()), dict(env) if env is not None else None, timeout)
        took = time.time() - began; m.ran.append((name, took)); m.keep(name, key, done, seen, broken, self.scratch(), began, took, env)
        return done


def gate(repo: Path, fresh: bool, quiet: bool = False, quick: bool = False) -> dict:
    bench_dir = repo / "workshop/bench"
    os.chdir(repo); sys.path.insert(0, str(bench_dir))
    import benchGHM
    memory = Memory(repo); memory.fresh, memory.quick = fresh, quick and not fresh
    real = subprocess
    scratch = lambda: (tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir()))  # noqa: E731
    began = time.time()
    if sys.platform.startswith("linux") and shutil.which("strace"):
        stand_in = Subprocess(real, memory, scratch); benchGHM.subprocess = stand_in
        # the bench's own checks are functions in its process: each becomes a child of its own, so it can be watched too
        def child(fn_name):
            code = f"import sys; sys.dont_write_bytecode = True; sys.path.insert(0, {str(bench_dir)!r}); import benchGHM; sys.exit(not benchGHM.{fn_name}())"
            def ask():
                done = stand_in.proven("bench:" + fn_name, [sys.executable, "-B", "-c", code], str(repo), dict(os.environ), 900)
                if done.returncode: print(done.stdout[-3000:] + done.stderr[-3000:], file=sys.stderr)
                return done.returncode == 0
            ask.__name__ = fn_name
            return ask
        for fn in [n for n in vars(benchGHM) if n.endswith("_selftest") and callable(getattr(benchGHM, n))]:
            setattr(benchGHM, fn, child(fn))
    tests = benchGHM.selftests()
    failed = [n for n, ok in tests if not ok]
    out = {"ok": not failed, "tests": len(tests), "failed": failed, "ran": len(memory.ran), "already_proven": len(memory.kept), "left": sorted(memory.left, key=lambda x: -x[1]), "seconds": round(time.time() - began, 1), "not_remembered": memory.unsure, "slowest": sorted(memory.ran, key=lambda x: -x[1])[:8]}
    if not quiet:
        for n in failed: print(f"FAILED  {n}")
        for n, t in out["left"]: print(f"NOT RUN {n} ({t:.0f} s last time)")
        word = f"FAILED ({len(failed)} of {len(tests)})" if failed else f"NOTHING FAILED SO FAR, {len(memory.left)} long tests left for the full run" if memory.left else f"ALL OK ({len(tests)} tests)"
        print(f"{word}: {len(memory.ran)} ran, {len(memory.kept)} already proven, {out['seconds']} s")
    return out


def records(memory: Memory):
    for f in memory.at.glob("*.json"):
        try: rec = json.loads(f.read_text(encoding="utf-8", errors="surrogateescape"))
        except (OSError, ValueError): continue
        if rec.get("epoch") == EPOCH: yield rec


FORKS = {"clone", "clone3", "fork", "vfork"}
CALLS = "trace=%file,getdents64,fchdir,clone,clone3,fork,vfork"
LINE = re.compile(r"^(\d+) +(\w+)\((.*)$")
# each path argument, with the folder it is relative to when the call names one
NAMED = re.compile(r'(?:(AT_FDCWD|\d+)<((?:[^>\\]|\\.)*)>(?:\(deleted\))?, )?"((?:[^"\\]|\\.)*)"(\.\.\.)?')
FD = re.compile(r"^\d+<((?:[^>\\]|\\.)*)>")
OCT = re.compile(rb"\\([0-7]{1,3})|\\x([0-9a-f]{2})|\\(.)", re.S)
PAIR = {"rename", "renameat", "renameat2", "link", "linkat"}                 # two paths, both matter
AIMED = {"symlink", "symlinkat"}                                             # the first is only text: where the link points
WRITES = PAIR | AIMED | {"mkdir", "mkdirat", "rmdir", "unlink", "unlinkat", "mknod", "mknodat", "truncate", "creat", "utimensat", "utime", "utimes", "futimesat", "chmod", "fchmodat", "fchmodat2", "chown", "lchown", "fchownat", "setxattr", "lsetxattr", "removexattr", "lremovexattr"}


def plain(text: str) -> str:
    def one(m):
        if m.group(1): return bytes([int(m.group(1), 8) & 255])
        if m.group(2): return bytes([int(m.group(2), 16)])
        return {b"n": b"\n", b"t": b"\t", b"r": b"\r", b"v": b"\v", b"f": b"\f"}.get(m.group(3), m.group(3))
    return OCT.sub(one, text.encode("utf-8", "surrogateescape")).decode("utf-8", "surrogateescape") if "\\" in text else text


def read_trail(path: str, start: str) -> tuple[dict, str]:
    """path -> set of how it was touched: open, look (stat, access), list, gone (not there), write, made (created here)."""
    seen: dict[str, set] = {}
    cwd: dict[str, str] = {}
    held: dict[str, str] = {}
    waiting: dict[str, list] = {}                       # a child can speak before its parent's fork is logged as done
    broken, first = "", None

    def handle(pid, call, args):
        nonlocal broken
        body, _, result = args.rpartition(" = ")
        result = result.strip(); ok = result[:1].isdigit()
        if call in FORKS:
            child = result.split()[0] if ok else ""
            if child and pid in cwd:
                cwd[child] = cwd.get(child) or cwd[pid]
                for late in waiting.pop(child, []): handle(child, *late)
            return
        if call == "getdents64":
            f = FD.match(body)
            if f: note(plain(f.group(1)), "list")
            return
        if call == "fchdir":
            f = FD.match(body)
            if f and ok: cwd[pid] = plain(f.group(1))
            return
        found = NAMED.findall(body)
        if not found: return
        if found[0][0] == "AT_FDCWD" and call not in AIMED: cwd[pid] = plain(found[0][1])   # the kernel tells us where it stands
        found = found[:2] if call in PAIR else found[1:2] if call in AIMED else found[:1]
        if pid not in cwd and any(not n.startswith("/") and not base for _, base, n, _ in found):
            waiting.setdefault(pid, []).append((call, args)); return
        gone = result.startswith("-1") and ("ENOENT" in result or "ENOTDIR" in result)
        for _, base, raw, cut in found:
            if cut and "ENAMETOOLONG" in result: continue                   # no machine can hold a file of that name
            if cut: broken = broken or "a path too long to follow"; continue
            p, where = plain(raw), plain(base) if base else cwd.get(pid, "")
            p = p if p.startswith("/") else os.path.join(where, p) if p else where
            if not p.startswith("/"): broken = broken or f"a path with no home ({call} {p})"; continue
            if call == "chdir" and ok: cwd[pid] = os.path.normpath(p)
            if call in WRITES:
                if ok: note(p, "made" if call in ("mkdir", "mkdirat") else "write")
                elif gone: note(p, "gone")
                else: note(p, "look")                                       # refused because it was there: that it was there matters
            elif gone: note(p, "gone")
            elif call in ("open", "openat", "openat2"): note(p, "write" if ok and re.search(r"O_(?:WRONLY|RDWR|TRUNC|CREAT)", body) else "open")
            else: note(p, "open" if call == "execve" else "look")

    def note(p, how): seen.setdefault("/" + os.path.normpath(p).lstrip("/"), set()).add(how)   # normpath keeps a double // in front

    with open(path, encoding="utf-8", errors="surrogateescape") as log:
        for row in log:
            pid, _, rest = row.partition(" ")
            if first is None: first = pid; cwd[pid] = start
            rest = rest.lstrip()
            if rest.startswith("<... "):                                    # the second half of a call another process cut into
                front = held.pop(pid, "")
                if not front: continue
                row = front + rest.split("resumed>", 1)[-1]
            elif rest.rstrip().endswith("<unfinished ...>"):
                held[pid] = row.split("<unfinished ...>")[0]; continue
            m = LINE.match(row)
            if m: handle(*m.groups())
    if waiting: broken = broken or f"{len(waiting)} processes whose folder is unknown"
    # a call still open when its process was killed changed nothing we rely on, unless it was a write
    return seen, broken


def read_apart(path: str, start: str) -> tuple[dict, str]:
    """The same, in a process of its own when the trail is long, so that several can be read at once."""
    if os.path.getsize(path) < 1_000_000: return read_trail(path, start)
    got = subprocess.run([sys.executable, "-I", "-S", "-B", os.path.abspath(__file__), "--read", path, start], capture_output=True)
    if got.returncode: return {}, "its trail could not be read"
    seen, broken = json.loads(got.stdout)
    return {p: set(hows) for p, hows in seen.items()}, broken


def traced(argv: list[str], cwd: str, env: dict | None = None, timeout: float = 900) -> tuple[subprocess.CompletedProcess, dict, str]:
    fd, log = tempfile.mkstemp(prefix="proven-", dir="/tmp"); os.close(fd)
    try:
        cmd = [shutil.which("strace") or "strace", "-f", "--seccomp-bpf", "-qq", "-y", "-s", "4096", "-e", CALLS, "-e", "signal=none", "-o", log, "--", *argv]
        done = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        done.args = argv
        return done, *read_apart(log, str(Path(cwd).resolve()))
    finally:
        os.unlink(log)


class Notices(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(dir=Path.home()); self.repo = Path(self.t.name).resolve() / "repo"; (self.repo / "lib/deep").mkdir(parents=True); self.home = os.environ["HOME"]; os.environ["HOME"] = self.t.name
        self.put("lib/a.txt", "a"); self.put("lib/deep/b.txt", "b"); self.put("other.txt", "o")
    def tearDown(self): os.environ["HOME"] = self.home; self.t.cleanup()
    def put(self, p, s): (self.repo / p).write_text(s); os.utime(self.repo / p, (1e9, 1e9))
    def go(self, code):
        """Runs the test through a new memory, as a new gate would; True if it really ran."""
        self.put("t.py", code) if not (self.repo / "t.py").exists() or (self.repo / "t.py").read_text() != code else None
        m = Memory(self.repo); s = Subprocess(subprocess, m, lambda: ("/nonexistent",)); self.last = s.run([sys.executable, "-B", str(self.repo / "t.py"), "--selftest"], cwd=str(self.repo), text=True); self.m = m; return bool(m.ran)

    def learned(self, code): self.assertTrue(self.go(code)); self.assertFalse(self.go(code), self.m.unsure)

    def test_an_edited_file_it_read(self):
        c = "open('lib/a.txt').read()"; self.learned(c); self.put("other.txt", "changed"); self.assertFalse(self.go(c)); self.put("lib/a.txt", "z"); self.assertTrue(self.go(c))
    def test_a_variable_it_reads_is_an_input(self):
        c = "import os; assert not os.environ.get('GHM_TEST_BROKE')"; os.environ.pop("GHM_TEST_BROKE", None); self.learned(c)
        os.environ["GHM_TEST_BROKE"] = "1"
        try: self.assertTrue(self.go(c)); self.assertEqual(self.last.returncode, 1)
        finally: del os.environ["GHM_TEST_BROKE"]
    def test_the_same_size_and_time_is_not_enough(self):
        c = "open('lib/a.txt').read()"; self.learned(c); self.put("lib/a.txt", "b"); self.assertTrue(self.go(c))
    def test_a_file_put_back_as_it_was_is_proven_again(self):
        c = "open('lib/a.txt').read()"; self.learned(c); self.put("lib/a.txt", "z"); self.put("lib/a.txt", "a"); self.assertFalse(self.go(c))
    def test_a_new_file_in_a_folder_it_listed(self):
        c = "import os; os.listdir('lib')"; self.learned(c); self.put("lib/a.txt", "zz"); self.assertFalse(self.go(c)); self.put("lib/new.txt", ""); self.assertTrue(self.go(c))
    def test_a_file_that_was_missing_turns_up(self):
        c = "import os; os.path.exists('lib/later.txt')"; self.learned(c); self.put("lib/later.txt", ""); self.assertTrue(self.go(c))
    def test_a_file_it_only_measured_changes_size(self):
        c = "import os; os.stat('lib/a.txt').st_size"; self.learned(c); self.put("lib/a.txt", "longer"); self.assertTrue(self.go(c))
    def test_what_a_child_of_a_child_read_from_another_folder(self):
        c = "import subprocess; subprocess.run(['sh', '-c', 'cd deep && cat b.txt'], cwd='lib', check=True, env={'PATH': '/usr/bin:/bin'})"; self.learned(c); self.put("lib/deep/b.txt", "z"); self.assertTrue(self.go(c))
    def test_a_python_started_with_no_site_and_no_environment(self):
        c = "import subprocess, sys; subprocess.run([sys.executable, '-I', '-S', '-c', 'open(\"lib/a.txt\")'], check=True, env={})"; self.learned(c); self.put("lib/a.txt", "z"); self.assertTrue(self.go(c))
    def test_the_test_itself(self):
        self.learned("1"); self.assertTrue(self.go("2"))
    def test_a_file_made_runnable(self):
        c = "import os; os.access('lib/a.txt', os.X_OK)"; self.learned(c); os.chmod(self.repo / "lib/a.txt", 0o755); self.assertTrue(self.go(c))
    def test_a_link_pointed_elsewhere(self):
        try:
            os.symlink("a.txt", self.repo / "lib/l")
        except OSError:
            self.skipTest("NOT RUN here (this account cannot make links: Windows without Developer Mode)")
        c = "open('lib/l').read()"; self.learned(c); os.unlink(self.repo / "lib/l"); os.symlink("deep/b.txt", self.repo / "lib/l"); self.assertTrue(self.go(c))
    def test_a_failure_is_never_remembered(self):
        c = "raise SystemExit(3)"; self.assertTrue(self.go(c)); self.assertEqual(self.last.returncode, 3); self.assertTrue(self.go(c))
    def test_a_test_that_writes_in_the_repo_is_never_remembered(self):
        c = "open('lib/out.txt', 'w').write('x')"; self.assertTrue(self.go(c)); self.assertTrue(self.go(c)); self.assertIn("lib/out.txt", list(self.m.unsure.values())[0])
    def test_its_own_scratch_folder_is_not_an_input(self):
        self.learned("import tempfile, os; d = tempfile.mkdtemp(dir=os.path.expanduser('~')); open(d + '/x', 'w').write('1'); open(d + '/x').read(); os.listdir(d)")
    def test_a_checkout_in_a_scratch_folder_is_no_scratch(self):
        """A project under /tmp: its files, its folders and what is staged count, a file beside it does not."""
        c = "import os, subprocess; open('lib/a.txt').read(); os.listdir('lib'); os.path.exists('/tmp/ghm-beside'); subprocess.run(['git', 'status', '--short'], check=True)"
        with tempfile.TemporaryDirectory(dir="/tmp") as t:
            self.repo = Path(t).resolve() / "repo"; (self.repo / "lib").mkdir(parents=True); self.put("lib/a.txt", "a"); self.put("other.txt", "o"); self.git("init", "-q"); self.git("add", "."); self.put("t.py", c)
            def go():
                m = Memory(self.repo); Subprocess(subprocess, m, lambda: (tempfile.gettempdir(),)).run([sys.executable, "-B", str(self.repo / "t.py"), "--selftest"], cwd=str(self.repo), text=True); self.m = m; return bool(m.ran)
            self.assertTrue(go()); self.assertFalse(go(), self.m.unsure); self.put("lib/a.txt", "b"); self.assertTrue(go()); self.assertFalse(go()); self.put("lib/new.txt", ""); self.assertTrue(go()); self.assertFalse(go()); self.git("add", "."); self.assertTrue(go())
    def test_what_it_said_is_said_again(self):
        c = "print('skipped: rtk not installed')"; self.go(c); self.go(c); self.assertEqual((self.last.returncode, self.last.stdout), (0, "skipped: rtk not installed\n"))
    def test_a_path_with_two_slashes_in_front(self):
        c = f"import os; os.stat('/' + {str(self.repo)!r} + '/lib/a.txt'); os.path.exists('//no/such')"; self.learned(c); self.put("lib/a.txt", "longer"); self.assertTrue(self.go(c))
    def git(self, *a): subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    def test_staging_counts_and_a_git_status_does_not(self):
        self.git("init", "-q"); self.git("add", "."); c = "import subprocess; subprocess.run(['git', 'status', '--short'], check=True)"; self.put("t.py", c); self.learned(c)
        os.utime(self.repo / "other.txt", (2e9, 2e9)); self.git("status"); self.git("update-index", "--refresh"); self.assertFalse(self.go(c)); self.put("lib/a.txt", "zz"); self.assertTrue(self.go(c)); self.assertFalse(self.go(c)); self.git("add", "."); self.assertTrue(self.go(c))
    def test_a_test_that_stages_is_never_remembered(self):
        self.git("init", "-q"); self.git("add", "lib"); c = "import subprocess; subprocess.run(['git', 'add', 'other.txt'], check=True)"; self.assertTrue(self.go(c)); self.assertIn("staged", " ".join(self.m.unsure.values()))
    def test_quick_leaves_a_long_test_and_says_so_but_never_one_beside_the_edit(self):
        (self.repo / "piece").mkdir(); self.put("piece/part.py", "1"); self.put("piece/t.py", "open('lib/a.txt'); open('piece/part.py')"); old = QUICK; globals()["QUICK"] = -1
        def quick():
            m = Memory(self.repo); m.quick = True; Subprocess(subprocess, m, lambda: ("/nonexistent",)).run([sys.executable, "-B", str(self.repo / "piece/t.py"), "--selftest"], cwd=str(self.repo), text=True); return len(m.ran), len(m.left), len(m.kept)
        try:
            self.assertEqual(quick(), (1, 0, 0)); self.assertEqual(quick(), (0, 0, 1)); self.put("lib/a.txt", "z"); self.assertEqual(quick(), (0, 1, 0)); self.assertEqual(quick(), (0, 1, 0))
            self.put("piece/part.py", "2"); self.assertEqual(quick(), (1, 0, 0)); self.assertEqual(quick(), (0, 0, 1))
        finally: globals()["QUICK"] = old
    def test_the_gate_and_its_verdict(self):
        (self.repo / "workshop/bench").mkdir(parents=True); (self.repo / "loadout").mkdir()
        self.put("workshop/bench/benchGHM.py", "import subprocess, sys\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[2]\ndef own_selftest(): return (ROOT / 'other.txt').read_text() != 'bad'\ndef selftests():\n    return [(f, subprocess.run([sys.executable, '-B', str(ROOT / f), '--selftest'], cwd=ROOT, capture_output=True, text=True).returncode == 0) for f in ('loadout/x.py', 'loadout/y.py')] + [('own', own_selftest()), ('bytes', b'' == subprocess.run([sys.executable, '-B', str(ROOT / 'loadout/y.py'), '--selftest', 'bytes'], cwd=ROOT, capture_output=True).stdout)]\n")
        self.put("loadout/x.py", "assert open('lib/a.txt').read() != 'bad'"); self.put("loadout/y.py", "open('lib/deep/b.txt')")
        def ask(*words):
            done = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), *words, str(self.repo)], capture_output=True, text=True); return done.returncode, done.stdout.strip().splitlines()
        first, again = ask("--quick"), ask("--quick"); self.assertEqual((first[0], again[0]), (0, 0), first); self.assertIn("ALL OK (4 tests): 4 ran, 0 already", first[1][-1]); self.assertIn("ALL OK (4 tests): 0 ran, 4 already", again[1][-1])
        self.put("lib/a.txt", "bad"); code, said = ask("--now"); self.assertEqual((code, said[0]), (1, "FAILED  loadout/x.py")); self.assertIn("FAILED (1 of 4): 1 ran, 3 already", said[-1]); self.put("lib/a.txt", "a"); self.assertIn("1 ran, 3 already", ask("--now")[1][-1])
        self.put("other.txt", "bad"); self.assertEqual(ask("--now")[1][0], "FAILED  own"); self.put("other.txt", "o"); self.assertIn("4 ran", ask("--all")[1][-1])
        self.assertIn("1 tests depend on lib/a.txt", ask("--touch", "lib/a.txt")[1][0]); self.assertIn("loadout/x.py", ask("--touch", "lib/a.txt")[1][1]); self.assertEqual(ask("--why", "nosuch")[1], ["No test of that name has been remembered."])
        self.put("lib/deep/b.txt", "z"); self.assertIn("lib/deep/b.txt", ask("--why", "loadout/y.py")[1][-1]); self.assertEqual(ask()[0], 2)
        f = next((Path(self.t.name) / ".cache/ghm/proven").rglob("*.json")); long = [p for p in f.parent.glob("*.json") if "loadout/y.py" in json.loads(p.read_text())["name"]][0]; rec = json.loads(long.read_text()); rec["took"] = 99; long.write_text(json.dumps(rec))
        code, said = ask("--quick"); self.assertEqual(code, 3); self.assertIn("NOT RUN", said[0]); self.assertIn("NOTHING FAILED SO FAR, 1 long", said[-1]); self.assertEqual(ask("--now")[0], 0)
    def test_the_real_bench_still_takes_its_answers(self):
        here = Path(__file__).resolve().parent                              # nothing is run: every test is answered as if it had passed
        code = ("import sys, subprocess; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import provenGHM as p\n"
                "p.traced = lambda argv, cwd, env=None, timeout=0: (subprocess.CompletedProcess(argv, 0, '', ''), {}, 'not run'); p.__file__ = 'nobody.py'\n"
                "o = p.gate(Path(sys.argv[1]).parents[1], True, True); print(o['ok'], o['ran'] >= o['tests'] > 100, o['failed'][:3])")
        if (here / "benchGHM.py").is_file():
            done = subprocess.run([sys.executable, "-B", "-c", code, str(here)], capture_output=True, text=True); self.assertEqual(done.stdout.strip().splitlines()[-1:], ["True True []"], done.stderr[-1500:])
    def test_a_name_too_long_to_exist(self):
        self.learned("import os; os.path.exists('x' * 9000)")
    def test_a_week_is_the_limit(self):
        self.learned("1"); m = Memory(self.repo); f = next(m.at.glob("*.json")); import json; d = json.loads(f.read_text()); d["when"] -= 8 * 86400; f.write_text(json.dumps(d)); self.assertTrue(self.go("1"))
    def test_a_broken_trail_says_so(self):
        log = Path(self.t.name) / "log"; log.write_text('10 openat(AT_FDCWD</r>, "a", O_RDONLY) = 3</r/a>\n11 access("b", R_OK) = 0\n'); seen, broken = read_trail(str(log), "/r"); self.assertIn("/r/a", seen); self.assertIn("unknown", broken)
        log.write_text('10 vfork( <unfinished ...>\n11 chdir("/x") = 0\n11 access("b", R_OK) = 0\n10 <... vfork resumed>) = 11\n10 access("c", R_OK) = -1 ENOENT (No such file or directory)\n'); self.assertEqual(read_trail(str(log), "/r"), ({"/x": {"look"}, "/x/b": {"look"}, "/r/c": {"gone"}}, ""))


def selftest() -> int:
    if not sys.platform.startswith("linux") or not shutil.which("strace"):
        print("provenGHM: NOT TRIED here: it needs Linux with strace; elsewhere every test runs, as the bench does")
        return 0
    done = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(Notices))
    print("provenGHM selftest OK" if done.wasSuccessful() else "provenGHM selftest FAILED")
    return 0 if done.wasSuccessful() else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--read"] and len(argv) == 3:                        # read_apart's own child
        found, stop = read_trail(argv[1], argv[2])
        print(json.dumps([{p: sorted(hows) for p, hows in found.items()}, stop])); return 0
    if argv[:1] == ["--selftest"]: return selftest()
    if not {"--quick", "--now", "--all", "--why", "--touch"} & set(argv):
        print(__doc__); print("next: python -B workshop/bench/provenGHM.py --quick"); return 2
    opt = lambda k: argv[argv.index(k) + 1] if k in argv[:-1] else None  # noqa: E731
    words = [a for i, a in enumerate(argv) if not a.startswith("--") and (not i or argv[i - 1] not in ("--why", "--touch"))]
    repo = Path(words[0]).resolve() if words else Path(__file__).resolve().parents[2]
    if not (repo / "workshop/bench/benchGHM.py").is_file():
        print(f"provenGHM: no GithubMaster at {repo}"); return 2
    memory = Memory(repo)
    if opt("--why"):
        hits = [r for r in records(memory) if opt("--why") in r["name"]]
        for r in hits[:5]:
            own = [p for p in r["inputs"] if p.startswith(str(repo) + "/")]; ch = memory.changed(r)
            print(f"{r['name']}\n  passed {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['when']))} in {r['took']} s; depends on {len(own)} things in the repo, {len(r['inputs']) - len(own)} outside")
            print("  still proven" if not ch else "  must run again, changed: " + ", ".join(c.replace(str(repo) + "/", "") for c in ch[:12]))
        if not hits: print("No test of that name has been remembered.")
        return 0
    if opt("--touch"):
        f = str((repo / opt("--touch")).resolve()); hits = sorted((r["took"], r["name"]) for r in records(memory) if f in r["inputs"])
        print(f"{len(hits)} tests depend on {opt('--touch')}, {sum(t for t, _ in hits):.0f} s of testing"); [print(f"  {t:6.1f} s  {n}") for t, n in hits[::-1][:40]]
        return 0
    out = gate(repo, "--all" in argv, "--json" in argv, "--quick" in argv)
    if "--json" in argv: print(json.dumps(out, indent=1))
    return 1 if not out["ok"] else 3 if out["left"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
