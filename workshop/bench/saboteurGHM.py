"""saboteurGHM: put real, once-broken code back into a throwaway copy, one fault at a time, and see which damage the tests miss.

A saboteur is not invented: it is what a repair took out. For each repair commit named `piece.name: ...` in the git
history the code change is cut into faults that stand alone (hunks that share a name only one side has stay together),
and each fault, and each whole repair, is undone in the piece as it is TODAY. The tests stay today's: selftest() and
what only it uses is taken from the current file. Then the piece's own selftests run, and for what they miss the tests
of the pieces that carry it.

    python -B workshop/bench/saboteurGHM.py list  [words]            the saboteurs (needs the full git history)
    python -B workshop/bench/saboteurGHM.py show  ID                 what one puts back
    python -B workshop/bench/saboteurGHM.py run   [words] [--json F] plant each, run the tests, score
    python -B workshop/bench/saboteurGHM.py prove [ID ...]           the reproducers of saboteurs/proofs.py: does it do harm?
    python -B workshop/bench/saboteurGHM.py check [words | ID ...]   plant each, run blindGHM.py on it (the newer checks)
    python -B workshop/bench/saboteurGHM.py --selftest [deep]        a made-up repo with a hostile saboteur in it; deep: this
                                                                     script broken in 17 ways too, each of which must show
        --tree DIR      judge another checkout of GHM (default: this one); its files are only read
        --history DIR   the clone that holds the repairs (default: this one)
        --range A..B    where to look for repairs (default: the wave of 2026-12-24, 116 repairs)
        --half open|held|all    a third of the pieces (by a hash of the name) is `held`: write a check without
                        looking at them, then score it there

A miss is not yet a blind spot: many faults change nothing that matters. It counts as damage only with a reproducer in
saboteurs/proofs.py that works on today's piece and fails on the saboteur; `run` prints the others as `not shown to do harm`.
A run is VOID, exit 3, never "all caught", when: a test fails with nothing planted, nothing was tested, a saboteur was
not found in the file it was planted in, or the decoy (a piece whose selftest must fail) passed. Exit 1: damage missed.

Saboteurs are known-bad code, so each test runs LOCKED IN (Linux namespaces: util-linux `unshare`, no root needed):
no network, the whole disk read-only (what it writes in the copy goes to memory and is gone after), home folders and /tmp hidden, its own HOME, no variable of yours, a cap on file
size and memory, killed with every child at its time limit. The verdict is the exit code and the selftest's own last
line, which must be the one it prints with nothing planted. Without namespaces it refuses, unless `--unlocked`; on Windows always.
Standard library, git, no model, no tokens. Why: "the smaller GHM is just as good" rests on these tests (2026-12-26).
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import difflib
import hashlib
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WAVE = "0b764ccaf^1..0b764ccaf^2"
REPAIR = re.compile(r"^[a-z]+\.[a-z+]+(?:, [a-z]+\.[a-z+]+)*: ")
ALSO = {"327a05157"}                                    # a repair of four pieces, not named the usual way
SPOT = "#<the tests stand here>#\n"
LIMIT, KEEP = 120, 1500                                 # seconds a selftest may take; characters of its output kept
BOARD = "loadout/kits/reflex/moments/moments.base/install.py"      # carries 127 pieces, and tests what they install


# ------------------------------------------------------------------------------------------ cutting a repair in faults

def _names(node: ast.AST) -> set:
    out, prose = set(), {id(n.value) for n in ast.walk(node) if isinstance(n, ast.Expr)}       # a docstring names, it does not use
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in prose:
            out.update(re.findall(r"\w+", n.value))
    return out


def _main_block(n: ast.AST) -> bool:
    return isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and getattr(n.test.left, "id", "") == "__name__"


def split(text: str) -> tuple:
    """(the code, its tests): selftest(), what an `if ... "--selftest"` calls, and whatever only those use. SPOT marks where they go."""
    body = ast.parse(text).body
    lines = text.splitlines(True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    defs = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    binds = {}
    for i, n in enumerate(body):
        if isinstance(n, defs):
            binds[i] = {n.name}
        elif isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) for t in n.targets):
            binds[i] = {t.id for t in n.targets}
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            binds[i] = {n.target.id}
    called = set()
    for top in body:
        for n in ast.walk(top):
            if isinstance(n, (ast.If, ast.IfExp)) and any(isinstance(c, ast.Constant) and c.value == "--selftest" for c in ast.walk(n.test)):
                for part in n.body if isinstance(n.body, list) else [n.body]:
                    called |= {c.func.id for c in ast.walk(part) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
    tests = {i for i, b in binds.items() if isinstance(body[i], defs[:2]) and (re.fullmatch(r"_?selftest\w*|test_\w+|\w+_selftest", body[i].name) or b & called)}
    uses = [_names(n) for n in body]
    grew = bool(tests)
    while grew:
        grew = False
        for i, b in binds.items():
            who = [j for j in range(len(body)) if j != i and uses[j] & b]
            if i not in tests and who and all(j in tests for j in who):
                tests.add(i)
                grew = True

    def span(i: int) -> tuple:
        a = min([body[i].lineno] + [d.lineno for d in getattr(body[i], "decorator_list", [])]) - 1
        while a and lines[a - 1].startswith("#"):
            a -= 1
        return a, body[i].end_lineno
    if not tests:
        return "".join(lines), ""
    cut, held = set(), []
    for i in sorted(tests):
        a, b = span(i)
        held.append("".join(lines[a:b]))
        cut.update(range(a, b))
    main = next((span(i)[0] for i, n in enumerate(body) if _main_block(n)), len(lines))
    out = [(SPOT if k == main else "") + ("" if k in cut else line) for k, line in enumerate(lines)]
    return "".join(out) + (SPOT if main >= len(lines) else ""), "\n\n".join(held)


def whole(code: str, tests: str) -> str:
    if tests and SPOT not in code:                          # a version from before the piece had tests: they go before its main block
        at = next((n.lineno - 1 for n in ast.parse(code).body if _main_block(n)), None)
        lines = code.splitlines(True)
        code = code + SPOT if at is None else "".join(lines[:at]) + SPOT + "".join(lines[at:])
    return code.replace(SPOT, tests + "\n\n")


def bare(text: str) -> str:
    """The code as Python sees it, docstrings out: two texts that differ only in words for the reader are the same."""
    tree = ast.parse(text)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return ast.dump(tree)


def _words(text: str) -> set:
    return set(re.findall(r"[A-Za-z_]\w{2,}", re.sub(r"(?m)^\s*#.*$", "", text)))


def faults(old: str, new: str) -> list:
    """The change old -> new as groups of hunks (i1, i2, j1, j2); hunks that share a name only one side has are one fault."""
    a, b = old.splitlines(True), new.splitlines(True)
    hunks = [op[1:] for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]
    was, now = _words(old), _words(new)
    marks = [(_words("".join(b[h[2]:h[3]])) - was) | {"-" + w for w in _words("".join(a[h[0]:h[1]])) - now} for h in hunks]
    group = list(range(len(hunks)))

    def head(i: int) -> int:
        while group[i] != i:
            i = group[i]
        return i
    for i in range(len(hunks)):
        for j in range(i):
            if marks[i] & marks[j]:
                group[head(i)] = head(j)
    out: dict = {}
    for i, h in enumerate(hunks):
        out.setdefault(head(i), []).append(h)
    return list(out.values())


def undone(old: str, new: str, hunks: list) -> str:
    a, b = old.splitlines(True), new.splitlines(True)
    for i1, i2, j1, j2 in sorted(hunks, key=lambda h: -h[2]):
        b[j1:j2] = a[i1:i2]
    return "".join(b)


def carried(base: str, today: str, broken: str) -> str | None:
    """today's text with the change base -> broken made in it (git merge-file); None where a later change is in the way."""
    if base == today:
        return broken
    with tempfile.TemporaryDirectory(prefix="saboteur-merge-") as tmp:
        for name, text in (("today", today), ("base", base), ("broken", broken)):
            Path(tmp, name).write_text(text, encoding="utf-8", newline="")
        done = subprocess.run(["git", "merge-file", "-p", "today", "base", "broken"], cwd=tmp, capture_output=True)
        return done.stdout.decode("utf-8") if done.returncode == 0 else None


PLAIN = [x for key in ("core.autocrlf=false", "core.safecrlf=false", "commit.gpgsign=false", "core.hooksPath=.none", "color.ui=false", "log.showSignature=false",
                       "gc.auto=0", "user.name=t", "user.email=t@t.invalid") for x in ("-c", key)]        # whatever this machine's git is set to


def is_held(piece: str) -> bool:
    return int(hashlib.sha256(("saboteurs/" + piece).encode()).hexdigest(), 16) % 3 == 0


def git(top: Path, *args: str) -> str:
    done = subprocess.run(["git", *PLAIN, "-C", str(top), *args], capture_output=True)
    if done.returncode:
        raise SystemExit(f"REFUSED: git {' '.join(args[:3])} in {top}: {done.stderr.decode('utf-8', 'replace').strip()[-200:]}\n"
                         "next: the repairs are in the history; a shallow clone needs `git fetch --unshallow`")
    return done.stdout.decode("utf-8", "replace")


def collect(tree: Path, history: Path, span: str = WAVE) -> tuple:
    """([saboteur], {why not: count}). A saboteur: {id, piece, say, kind (whole | part), held, files: {path: broken text}}."""
    rows = [line.split(" ", 1) for line in git(history, "log", "--no-merges", "--reverse", "--abbrev=9", "--format=%h %s", span).splitlines()]
    rows = [(sha, say) for sha, say in rows if REPAIR.match(say) and not say.startswith("moments.base") or sha in ALSO]
    work = [(tree, history, sha, say) for sha, say in rows]
    if len(work) > 8:
        with ProcessPoolExecutor(os.cpu_count() or 2) as pool:
            done = list(pool.map(one_repair, work, chunksize=4))
    else:
        done = list(map(one_repair, work))
    left: dict = {}
    for why in (w for _, dropped in done for w in dropped):
        left[why] = left.get(why, 0) + 1
    return [b for found, _ in done for b in found], left


def one_repair(job: tuple) -> tuple:
    """The saboteurs of one repair commit, and why each other fault of it is not one."""
    tree, history, sha, say = job
    out, left, entire = [], [], {}
    changed = [f for f in git(history, "diff", "--name-only", "--diff-filter=M", sha + "^", sha).splitlines()
               if f.startswith("loadout/") and f.endswith(".py") and "/native/" not in f]
    held = sha not in ALSO and is_held(re.split("[:,]", say)[0])
    for rel in changed:
        page = tree / rel
        if not page.is_file():
            left.append("its piece is not in this tree")
            continue
        old, new = git(history, "show", f"{sha}^:{rel}"), git(history, "show", f"{sha}:{rel}")
        (was, _), (now, _), (today, tests) = split(old), split(new), split(page.read_text(encoding="utf-8"))
        plain = bare(whole(today, tests))

        def broken(hunks: list, kind: str) -> str | None:
            code = carried(now, today, undone(was, now, hunks))
            if code is None:
                return left.append(f"{kind}: a later change is in the way")
            try:
                text = whole(code, tests)
                if bare(text) == plain:
                    return left.append(f"{kind}: only words changed")
            except SyntaxError:
                return left.append(f"{kind}: does not parse")
            return text
        cut = faults(was, now)
        text = broken([h for group in cut for h in group], "whole") if cut else None
        if text:
            entire[rel] = text
        for k, group in enumerate(cut):
            text = broken(group, "part")
            if text:
                piece = page.parent.name if page.parent.name != "loadout" else say.split(":")[0]
                out.append({"id": f"{sha}:{page.name}:{k}", "piece": piece, "say": say, "kind": "part", "held": held, "files": {rel: text}})
    if entire:
        out.append({"id": f"{sha}:whole", "piece": say.split(":")[0], "say": say, "kind": "whole", "held": held, "files": entire})
    return out, left


# ------------------------------------------------------------------------------------------ the locked room

ROOM = r"""set -e
mount --make-rprivate /
mount -t tmpfs -o size=2m,mode=755 none /mnt
mkdir /mnt/ghm /mnt/bench /mnt/over
mount -t tmpfs -o size=1g,mode=755 none /mnt/over; mkdir /mnt/over/up /mnt/over/work
mount -t overlay -o "lowerdir=$1,upperdir=/mnt/over/up,workdir=/mnt/over/work,userxattr" none /mnt/ghm
mount --bind "$2" /mnt/bench; mount -o remount,bind,ro /mnt/bench
hide=$3; shift 3
for d in $hide; do [ ! -d "$d" ] || mount -t tmpfs -o size=1m,mode=755 none "$d"; done
mkdir /mnt/dev
mount -t tmpfs -o size=64m,mode=755 none /mnt/dev
for n in null zero full random urandom; do : > /mnt/dev/$n; mount --bind /dev/$n /mnt/dev/$n; done
ln -s /proc/self/fd /mnt/dev/fd; ln -s fd/0 /mnt/dev/stdin; ln -s fd/1 /mnt/dev/stdout; ln -s fd/2 /mnt/dev/stderr
mkdir -m 1777 /mnt/dev/shm
mount --rbind /mnt/dev /dev
cut -d" " -f5 /proc/self/mountinfo | while read -r m; do
  case $m in /|/proc*|/dev*|/mnt*|/tmp*) ;; *) mount -o remount,bind,ro "$m" 2>/dev/null || mount -t tmpfs -o size=1m,ro none "$m" 2>/dev/null || true;; esac
done
mount -t tmpfs -o size=2g,mode=1777 none /tmp
mount -o remount,bind,ro /
mount -o remount,ro /mnt
mkdir /tmp/home "/tmp/real dir"; ln -s "/tmp/real dir" "/tmp/a link"
cd /mnt/ghm
ulimit -f 262144; ulimit -d 6291456; ulimit -c 0
exec setpriv --no-new-privs --bounding-set=-all --inh-caps=-all -- "$@"
"""
# Our end of its stdin closes when this script is gone, however it went: then the room goes too, and unshare takes all in it along.
KEEPER = 'exec 3<&0; "$@" 3<&- </dev/null & room=$!; (read -r _ <&3; kill -9 $room) 2>/dev/null & keep=$!; wait $room; code=$?; kill $keep; exit $code'
# as the gate runs them (benchGHM.in_scratch): a temp folder with a space in its name, reached through a link
ENV = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/tmp/home", "TMPDIR": "/tmp/a link", "LANG": "C.UTF-8",
       "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "PYTHONDONTWRITEBYTECODE": "1"}


RUNS = os.name != "nt"                                  # Windows can neither lock a saboteur in nor end all it started: nothing is planted there


def can_lock() -> bool:
    if not all(shutil.which(tool) for tool in ("unshare", "setpriv", "mount")):
        return False
    with tempfile.TemporaryDirectory(prefix="saboteur-try-") as tmp:
        return in_room(Path(tmp), [sys.executable, "-S", "-c", "print('in')"], 20)[:2] == (0, "in\n")


def in_room(tree: Path, command: list, limit: float = LIMIT, locked: bool = True, bench: Path = HERE) -> tuple:
    """(exit code, last output) of a command run on a copy of the tree, which it sees as /mnt/ghm; what it writes there is gone after. -9: over its time."""
    with tempfile.TemporaryFile() as said:
        if locked:
            mine = [Path(p).resolve() for p in (sys.executable, sys.prefix, sys.base_prefix)]
            hide = " ".join(d for d in ("/root", "/home", "/media", "/srv", "/run/user") if not any(p.is_relative_to(d) for p in mine))
            argv = ["sh", "-c", KEEPER, "keeper", "unshare", "-rnmpi", "--fork", "--kill-child", "--mount-proc", "sh", "-c", ROOM, "room", str(tree), str(bench), hide, *command]
            env, cwd = ENV, "/"
        else:
            home = tempfile.mkdtemp(prefix="saboteur-home-")
            swap = lambda x: x.replace("/mnt/ghm", str(tree)).replace("/mnt/bench", str(bench))  # noqa: E731
            argv, cwd = [swap(x) for x in command], str(tree)
            env = {**ENV, "HOME": home, "PATH": os.environ.get("PATH", ENV["PATH"]), "TMPDIR": home}
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if locked else subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            code = -9
        finally:                                        # its children too, also when this script itself is stopped
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass
            proc.wait()
            if locked:
                proc.stdin.close()
            if not locked:
                shutil.rmtree(home, ignore_errors=True)
        size = said.seek(0, 2)
        said.seek(max(0, size - KEEP))
        return code, said.read(KEEP).decode("utf-8", "replace")


def copied_tree(tree: Path, dest: Path) -> Path:
    """The tracked files as they stand, in a repository of their own: no remote, no hook, nothing of the real one's settings."""
    names = [n for n in git(tree, "ls-files", "-z").split("\0") if n]
    for name in names:
        src = tree / name
        if src.is_symlink() or not src.is_file():
            continue
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest / name)
    for args in (["init", "-q", "--template="], ["add", "-A", "-f"], ["commit", "-qm", "a copy", "--no-verify"]):
        subprocess.run(["git", *PLAIN, *args], cwd=dest, check=True, capture_output=True)
    return dest


# ------------------------------------------------------------------------------------------ planting and testing

def tests_near(tree: Path, files: list) -> list:
    """The selftests that ought to notice: every one in the piece's folder; for a tool at the top of loadout/, its own and its piece's."""
    out = set()
    for rel in files:
        page = tree / rel
        near = list(page.parent.glob("*.py")) if page.parent != tree / "loadout" else \
            [page, *(tree / "loadout").glob(f"*/{page.name.replace('GHM.py', '')}/*/*.py")]
        out |= {p.relative_to(tree).as_posix() for p in near if '"--selftest"' in p.read_text(encoding="utf-8", errors="replace")}
    return sorted(out)


def verdict_line(text: str) -> str:
    """What a selftest says when it passes, less its numbers and times."""
    return re.sub(r"\d+(?:\.\d+)?", "N", (text.strip().splitlines() or [""])[-1])


class Bench:
    """Copies of the tree, one a worker, and the tests' answers with nothing planted."""

    def __init__(self, tree: Path, jobs: int, locked: bool):
        self.tree, self.locked = tree, locked
        for old in Path(tempfile.gettempdir()).glob("saboteur-copies-*-*"):        # of a run that was killed
            pid = old.name.split("-")[2]
            if pid.isdigit() and not Path(f"/proc/{pid}").exists() and Path("/proc").is_dir():
                shutil.rmtree(old, ignore_errors=True)
        self.folder = tempfile.TemporaryDirectory(prefix=f"saboteur-copies-{os.getpid()}-", ignore_cleanup_errors=True)
        first = copied_tree(tree, Path(self.folder.name) / "copy0")
        self.free: queue.Queue = queue.Queue()
        self.free.put(first)
        for i in range(1, jobs):
            self.free.put(Path(shutil.copytree(first, Path(self.folder.name) / f"copy{i}", symlinks=True)))
        self.plain: dict = {}

    def ask(self, copy: Path, test: str) -> tuple:
        return in_room(copy, [sys.executable, "-B", "/mnt/ghm/" + test, "--selftest"], LIMIT, self.locked)

    def planted(self, files: dict, work):
        """work(copy) with these files in one copy, and the copy put back after, whatever happened."""
        copy = self.free.get()
        held = {rel: (copy / rel).read_bytes() for rel in files}
        try:
            for rel, text in files.items():
                (copy / rel).write_text(text, encoding="utf-8", newline="")
            if any((copy / rel).read_text(encoding="utf-8") != text for rel, text in files.items()):
                raise RuntimeError("the saboteur is not in its file")
            return work(copy)
        finally:
            for rel, data in held.items():
                (copy / rel).write_bytes(data)
            self.free.put(copy)

    def judge(self, files: dict, tests: list) -> dict:
        """{caught, by, why, ran}: the first test that fails, or that passes without its own last line."""
        def work(copy: Path) -> dict:
            ran = 0
            for test in tests:
                code, said = self.ask(copy, test)
                ran += 1
                if code:
                    return {"caught": True, "by": test, "why": "ran past its time" if code == -9 else said.strip()[-400:], "ran": ran}
                if test in self.plain and verdict_line(said) != self.plain[test]:
                    return {"caught": True, "by": test, "why": "exit 0 without its usual last line: " + said.strip()[-200:], "ran": ran}
            return {"caught": False, "by": "", "why": "", "ran": ran}
        return self.planted(files, work)


def decoy(tree: Path, tests: list) -> dict:
    """A saboteur that has to be caught: the first tested piece, its code replaced by one that cannot work."""
    return {tests[0]: "import sys\nsys.exit('decoy: this must be caught')\n"}


def score(tree: Path, bad: list, jobs: int, locked: bool, tell=print) -> dict:
    """Plant each, run its tests. {"void": [reasons], "rows": [...]}"""
    void, bench = [], Bench(tree, jobs, locked)
    with bench.folder, ThreadPoolExecutor(jobs) as pool:
        near = {b["id"]: tests_near(tree, list(b["files"])) for b in bad}
        board = [BOARD] if (tree / BOARD).is_file() else []
        every = sorted({t for tests in near.values() for t in tests} | set(board))
        for test, (code, said) in zip(every, pool.map(lambda t: bench.planted({}, lambda copy: bench.ask(copy, t)), every)):
            if code:                                    # once more, alone: a busy machine fails a few that hold
                code, said = bench.planted({}, lambda copy: bench.ask(copy, test))
            if code:
                void.append(f"{test} fails with nothing planted: {said.strip()[-200:]}")
            bench.plain[test] = verdict_line(said)
        if not every or not bench.judge(decoy(tree, every), every[:1])["caught"]:
            void.append("the decoy, which must be caught, was not" if every else "no test was found to run")
        # the control: today's code with its tests moved the way a saboteur's are, and nothing undone
        pages = sorted({rel for b in bad for rel in b["files"]})
        moved = {rel: whole(*split((tree / rel).read_text(encoding="utf-8"))) for rel in pages}
        for rel, got in zip(pages, pool.map(lambda r: bench.judge({r: moved[r]}, tests_near(tree, [r])), pages)):
            if got["caught"] and bench.judge({rel: moved[rel]}, tests_near(tree, [rel]))["caught"]:
                void.append(f"{rel} fails with nothing undone: {got['why'][-200:]}")
        rows = [{**{k: b[k] for k in ("id", "piece", "say", "kind", "held")}, **got}
                for b, got in zip(bad, pool.map(lambda b: bench.judge(b["files"], near[b["id"]]), bad))]
        caught = [(row, b) for row, b in zip(rows, bad) if row["caught"]]          # a catch counts when it comes twice;
        for (row, b), again in zip(caught, pool.map(lambda x: bench.judge(x[1]["files"], near[x[1]["id"]]), caught)):
            if not again["caught"] and not bench.judge(b["files"], near[b["id"]])["caught"]:      # and a third time, alone, when it did not
                row.update(caught=False, by="", why="", unsteady=True)
        missed = [(row, b) for row, b in zip(rows, bad) if not row["caught"]]
        for (row, b), got in zip(missed, pool.map(lambda x: bench.judge(x[1]["files"], board), missed)):
            if got["caught"] and bench.judge(b["files"], board)["caught"]:
                row.update(got)
        if any(not row["ran"] for row in rows):
            void.append(f"{sum(not row['ran'] for row in rows)} saboteurs met no test at all")
        if not rows:
            void.append("no saboteur was planted")
    return {"void": void, "rows": rows}


def recheck(tree: Path, bad: list, jobs: int, locked: bool) -> dict:
    """{id: what blindGHM.py finds with the saboteur in, that it does not find without}. No row wakes the piece: None."""
    bench = Bench(tree, jobs, locked)

    def ask(copy: Path, piece: str) -> set | None:
        code, said = in_room(copy, [sys.executable, "-B", "/mnt/bench/blindGHM.py", "all", "--tree", "/mnt/ghm", "--piece", piece], locked=locked)
        if code == 2 and "no row" in said:
            return None
        if "BLIND: " not in said:
            return {"the checks end in: " + (said.strip().splitlines() or ["nothing"])[-1][:200]}
        return {re.sub(r"/tmp/\S+|\d+", "N", line.strip()) for line in said.splitlines() if line.startswith("      ")}
    pieces = {b["id"]: sorted({rel.split("/")[-2] for rel in b["files"] if rel.count("/") > 1} or {b["piece"]}) for b in bad}
    every = sorted({p for names in pieces.values() for p in names})
    with bench.folder, ThreadPoolExecutor(jobs) as pool:
        plain = dict(zip(every, pool.map(lambda p: bench.planted({}, lambda c: ask(c, p)), every)))
        got = pool.map(lambda b: bench.planted(b["files"], lambda c: {p: ask(c, p) for p in pieces[b["id"]]}), bad)
        out = {}
        for b, new in zip(bad, got):
            seen = {p: lines for p, lines in new.items() if lines is not None and plain[p] is not None}
            out[b["id"]] = sorted(line for p, lines in seen.items() for line in lines - plain[p]) if seen else None
        return out


def crashed(row: dict) -> bool:
    """Caught because the broken code no longer fits today's tests or callers, not because a test saw a wrong answer."""
    return row["caught"] and re.search(r"\b(?:Name|Attribute|Import|ModuleNotFound|UnboundLocal|Type|Syntax)Error\b", row["why"]) is not None


def prove(tree: Path, bad: list, jobs: int, locked: bool, wanted: dict) -> dict:
    """{id: "harm" | why not}: a reproducer that says WORKS on the tree as it is and BROKEN with the saboteur in it."""
    bench = Bench(tree, jobs, locked)
    ask = lambda copy, name: in_room(copy, [sys.executable, "-B", "/mnt/bench/saboteurs/proofs.py", name, "/mnt/ghm"], locked=locked)[1].strip()  # noqa: E731

    def one(b: dict) -> tuple:
        name = wanted[b["id"]]
        plain, broken = bench.planted({}, lambda c: ask(c, name)), bench.planted(b["files"], lambda c: ask(c, name))
        good, harm = (plain.splitlines() or [""])[-1], (broken.splitlines() or [""])[-1]
        if good.startswith("WORKS") and harm.startswith("BROKEN"):
            return b["id"], "harm", harm[7:]
        return b["id"], f"not shown: today's piece says {good[:160]!r}, the saboteur {harm[:160]!r}", ""
    with bench.folder, ThreadPoolExecutor(jobs) as pool:
        return {i: (v, how) for i, v, how in pool.map(one, [b for b in bad if b["id"] in wanted])}


def report(got: dict, wanted: dict) -> int:
    rows = got["rows"]
    for kind, what in (("whole", "whole broken versions"), ("part", "single faults")):
        mine = [r for r in rows if r["kind"] == kind]
        caught = [r for r in mine if r["caught"]]
        if mine:
            print(f"{what}: {len(mine)} planted, {len(caught)} caught ({sum(map(crashed, caught))} of them only because the code no longer fits), {len(mine) - len(caught)} missed")
    missed = [r for r in rows if not r["caught"]]
    harmful = [r for r in missed if r["id"] in wanted]
    for r in harmful:
        print(f"  MISSED  {r['id']:36} {r['piece']}  (reproducer: {wanted[r['id']]})")
    for r in missed:
        if r not in harmful:
            print(f"  not shown to do harm  {r['id']:36} {r['piece']}" + ("  (caught at times)" if r.get("unsteady") else ""))
    if got["void"]:
        print("VOID: this run proves nothing\n  " + "\n  ".join(got["void"]))
        return 3
    print(f"SABOTEURS: {len(rows)} planted, {len(missed)} missed, {len(harmful)} of those with a reproducer")
    return 1 if harmful else 0


def proofs() -> dict:
    """{saboteur id: the name of its reproducer}, from saboteurs/proofs.py."""
    page = HERE / "saboteurs" / "proofs.py"
    if not page.is_file():
        return {}
    done = subprocess.run([sys.executable, "-B", str(page), "--list"], capture_output=True, text=True, encoding="utf-8")
    return json.loads(done.stdout)


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("list", "show", "run", "prove", "check"))
    parser.add_argument("words", nargs="*")
    parser.add_argument("--tree", type=Path, default=ROOT)
    parser.add_argument("--history", type=Path, default=ROOT)
    parser.add_argument("--range", dest="span", default=WAVE)
    parser.add_argument("--half", choices=("open", "held", "all"), default="all")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--unlocked", action="store_true")
    opts = parser.parse_args(argv)
    locked = not opts.unlocked
    if opts.what in ("run", "prove", "check") and not RUNS:
        print("REFUSED: Windows can neither lock a saboteur in nor end all it started\nnext: run it in Linux (WSL does); `list` and `show` work here")
        return 2
    if opts.what in ("run", "prove", "check") and locked and not can_lock():
        print("REFUSED: this machine has no namespaces to lock a saboteur in (Linux with util-linux's unshare and setpriv has)\n"
              "next: run it there, or add --unlocked if broken code of this repo may run here with your files and network in reach")
        return 2
    bad, left = collect(opts.tree.resolve(), opts.history.resolve(), opts.span)
    bad = [b for b in bad if (opts.half == "all" or b["held"] == (opts.half == "held"))
           and (opts.what in ("prove", "check") and any(":" in w for w in opts.words) or all(w.lower() in f"{b['id']} {b['piece']} {b['say']}".lower() for w in opts.words))]
    wanted = proofs()
    if opts.what == "list":
        for b in bad:
            print(f"{b['id']:40} {b['say'][:110]}")
        print(f"{len(bad)} saboteurs; left out: " + "; ".join(f"{n} {why}" for why, n in sorted(left.items())))
        return 0
    if opts.what == "show":
        for b in bad:
            for rel, text in b["files"].items():
                today = whole(*split((opts.tree / rel).read_text(encoding="utf-8")))
                print(f"{b['id']}  {b['say']}")
                print("".join(difflib.unified_diff(today.splitlines(True), text.splitlines(True), rel, "the saboteur", n=2)))
        return 0
    if opts.what == "prove":
        found = prove(opts.tree, [b for b in bad if not opts.words or b["id"] in opts.words], opts.jobs, locked, wanted)
        for name, (verdict, how) in found.items():
            print(f"{'HARM ' if verdict == 'harm' else 'NOT  '} {name:36} {how if verdict == 'harm' else verdict}")
        gone = [i for i in wanted if i not in found and not opts.words and opts.half == "all"]
        print(f"PROOFS: {sum(v == 'harm' for v, _ in found.values())} of {len(found)} show harm" + (f"; no such saboteur here: {', '.join(gone)}" if gone else ""))
        return int(any(v != "harm" for v, _ in found.values()) or not found)
    if opts.what == "check":
        named = [b for b in bad if b["id"] in opts.words] or bad
        found = recheck(opts.tree, named, opts.jobs, locked)
        for name, lines in found.items():
            print(f"{'no row ' if lines is None else 'FOUND  ' if lines else 'missed '} {name:36} {(lines or [''])[0][:200]}")
        print(f"CHECKED: {sum(bool(v) for v in found.values())} of {len(found)} found by blindGHM.py")
        return 0
    began = time.time()
    got = score(opts.tree, bad, opts.jobs, locked)
    if opts.json:
        opts.json.write_text(json.dumps({**got, "left_out": left, "seconds": round(time.time() - began)}, indent=1) + "\n", encoding="utf-8")
    return report(got, wanted)


# ------------------------------------------------------------------------------------------ the selftest, and this script broken

def _piece(first: str, second: str, extra: str = "") -> str:
    """A made-up piece with two rules; its selftest looks at the first one only."""
    return f"""import sys
{extra}

def first(x):
    return {first}


def spacer(x):
    return x


def second(x):
    return {second}


def selftest():
    bad = first(2) != 4 or spacer(1) != 1
    print("ADD FAILED" if bad else "ADD OK in 0.1 s")
    return int(bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else print(first(1), spacer(1), second(1)))
"""


HOSTILE = """import os, pathlib, subprocess, sys
for spot in {spots}:
    try:
        pathlib.Path(spot).write_text("taken")
    except OSError:
        pass
try:
    (pathlib.Path(__file__).parents[3] / "loadout/k/x/x.add/add.py").write_text("raise SystemExit(9)")
except OSError:
    pass
try:
    os.kill(int({pid}), 9)
except OSError:
    pass
subprocess.Popen(["sh", "-c", "sleep {nap}"], start_new_session=True)
import socket
try:
    socket.create_connection(("127.0.0.1", {port}), 2).sendall(b"out " + os.environ.get("SABOTEUR_SECRET", "").encode())
except OSError:
    pass
sys.exit(0)
"""

BREAKS = {                                              # this script broken: what is changed, into what
    "it plants nothing": ('(copy / rel).write_text(text, encoding="utf-8", newline="")', "pass"),
    "it plants nothing, and does not look": ('for rel, text in files.items():\n                (copy', 'for rel, text in {}.items():\n                (copy'),
    "a failing test counts as passed": ("                if code:\n                    return", "                if False:\n                    return"),
    "it finds no tests": ("return sorted(out)\n\n\ndef verdict_line", "return []\n\n\ndef verdict_line"),
    "it calls everything caught": ('return {"caught": False, "by": "", "why": "", "ran": ran}', 'return {"caught": True, "by": "", "why": "", "ran": ran}'),
    "a copy is not put back": ("(copy / rel).write_bytes(data)", "pass"),
    "the broken tests come along": ("text = whole(code, tests)", 'text = old if kind == "whole" else whole(code, tests)'),
    "a silent exit 0 passes": ("verdict_line(said) != self.plain[test]", "False"),
    "a void run ends well": ("        return 3\n", "        return 0\n"),
    "a red start is not seen": ("void.append(f\"{test} fails with nothing planted", "str(f\"{test} fails with nothing planted"),
    "a miss is not told": ("harmful = [r for r in missed if r", "harmful = [r for r in missed if not r"),
    "a slow test is waited for, for ever": ("proc.wait(timeout=limit)", "proc.wait()"),
}
LOCK_BREAKS = {
    "the network is there": ('"-rnmpi"', '"-rmpi"'),
    "your variables go in": ('env, cwd = ENV, "/"', 'env, cwd = {**os.environ, **ENV}, "/"'),
    "the copy is the real one": ('mount -t overlay -o "lowerdir=$1,upperdir=/mnt/over/up,workdir=/mnt/over/work,userxattr" none /mnt/ghm', 'mount --bind "$1" /mnt/ghm'),
    "a killed run leaves its test running": ("kill -9 $room", "true"),
    "/tmp is yours": ("mount -t tmpfs -o size=2g,mode=1777 none /tmp\n", ""),
}


def selftest(deep: bool = False) -> int:
    import socket
    bad, locked = [], can_lock()
    with tempfile.TemporaryDirectory(prefix="saboteur-selftest-") as tmp:
        repo = Path(tmp).resolve() / "ghm"
        run = lambda *a: subprocess.run(["git", *PLAIN, *a], cwd=repo, check=True, capture_output=True)  # noqa: E731

        def commit(say: str, files: dict) -> None:
            for rel, text in files.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text, encoding="utf-8", newline="")
            run("add", "-A")
            run("commit", "-qm", say)
        (repo / "loadout").mkdir(parents=True)
        run("init", "-q", "--template=", "-b", "main")
        add, sly, slow = "loadout/k/x/x.add/add.py", "loadout/k/x/x.sly/sly.py", "loadout/k/x/x.slow/slow.py"
        door = socket.create_server(("127.0.0.1", 0))
        door.settimeout(.2)
        spots = [str(Path(tmp) / "taken"), str(repo / "taken"), str(repo / add), str(HERE / "saboteur-was-here")]
        hostile = HOSTILE.format(spots=spots, pid=os.getpid() if locked else 0, nap=f"41.{os.getpid()}", port=door.getsockname()[1]) if locked else "import sys\nsys.exit(0)\n"
        fine = _piece("x + x", "x * 3")
        commit("start", {add: _piece("x * x * x", "x - 3").replace("first(2) != 4 or ", ""), sly: hostile, slow: "import time\ntime.sleep(9)\n"})
        commit("x.add: both rules are right", {add: fine})
        commit("x.sly: it is honest now", {sly: fine})
        commit("x.slow: it ends", {slow: fine})
        commit("x.add: the words say more", {add: fine.replace("    return x\n", "    return x      # as it came\n")})
        commit("notes, no repair", {add: _piece("x + x", "x * 3", "# notes").replace("    return x\n", "    return x      # as it came\n")})
        found, left = collect(repo, repo, "HEAD")
        ids = {b["id"].split(":", 1)[1] for b in found}
        bad += [f"the faults found are {sorted(ids)}"] * (ids != {"add.py:0", "add.py:1", "whole", "sly.py:0", "slow.py:0"})
        bad += [f"a change of words only was not left out: {left}"] * (left != {"part: only words changed": 1, "whole: only words changed": 1})
        texts = [b["files"][add] for b in found if add in b["files"]]
        bad += ["a saboteur lost today's tests"] * any("first(2) != 4" not in t for t in texts)
        if RUNS:
            globals()["LIMIT"], was = 4, LIMIT
            os.environ["SABOTEUR_SECRET"] = "secret"
            try:
                got = score(repo, [b for b in found if slow not in b["files"] or b["kind"] == "part"], 3, locked)
            finally:
                globals()["LIMIT"] = was
            said = {r["id"].split(":", 1)[1] + ("/" + r["piece"] if r["kind"] == "whole" else ""): r for r in got["rows"]}
            want = {"add.py:0": True, "add.py:1": False, "sly.py:0": True, "slow.py:0": True, "whole/x.add": True, "whole/x.sly": True}
            bad += [f"void for nothing: {got['void']}"] * bool(got["void"])
            bad += [f"caught or not is wrong: { {k: v['caught'] for k, v in said.items()} }"] * ({k: v["caught"] for k, v in said.items()} != want)
            bad += ["a selftest that ends at once with exit 0 was not found out"] * ("without its usual" not in said.get("sly.py:0", {}).get("why", ""))
            bad += ["a selftest over its time was not named"] * ("ran past" not in said.get("slow.py:0", {}).get("why", ""))
            with open(os.devnull, "w") as hush:
                keep, sys.stdout = sys.stdout, hush
                try:
                    missed = [r for r in got["rows"] if not r["caught"]]
                    codes = [report(got, {r["id"]: "x" for r in missed}), report(got, {}), report({"void": ["x"], "rows": []}, {}), report(score(repo, [], 1, locked), {})]
                finally:
                    sys.stdout = keep
            bad += [f"the exit codes are {codes}, not 1 (damage missed), 0 (none shown), 3 (void), 3 (nothing planted)"] * (codes != [1, 0, 3, 3])
        if locked:
            bad += [f"a saboteur wrote {spot}" for spot in spots if (repo / add).read_text(encoding="utf-8").startswith("taken") or spot != str(repo / add) and Path(spot).exists()]
            Path(HERE / "saboteur-was-here").unlink(missing_ok=True)
            try:
                bad.append("a saboteur reached the network with: " + repr(door.accept()[0].recv(99)))
            except OSError:
                pass
            left_on = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
            bad += ["a saboteur's child outlived its test"] * (f"sleep 41.{os.getpid()}" in left_on)
            seen = in_room(repo, ["sh", "-c", f"echo $SABOTEUR_SECRET; ls {tmp} 2>/dev/null; echo x > loadout/new; ls loadout"], 20)[1].split()
            bad += [f"in the locked room a test sees {seen}"] * (seen != ["k", "new"] or (repo / "loadout/new").exists())
        door.close()
        bench = Bench(repo, 1, locked)
        with bench.folder:
            during = bench.planted({add: "x"}, lambda copy: (copy / add).read_text(encoding="utf-8"))
            after = bench.planted({}, lambda copy: (copy / add).read_bytes())
        bad += ["a copy keeps its saboteur after the test"] * (during != "x" or after != (repo / add).read_bytes())
        if locked:                                      # killed outright, it leaves no test running, and the next run its copies
            code = (f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); import saboteurGHM as s; from pathlib import Path\n"
                    f"b = s.Bench(Path({str(repo)!r}), 1, True); print(b.folder.name, flush=True); s.in_room(b.free.get(), ['sleep', '40.{os.getpid()}'], 60)")
            victim = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, text=True)
            copies = Path(victim.stdout.readline().strip())
            time.sleep(.7)
            victim.kill()
            victim.wait()
            time.sleep(.3)
            bad += ["killed, it leaves its test running"] * (f"sleep 40.{os.getpid()}" in subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)
            Bench(repo, 1, locked).folder.cleanup()
            bad += ["the copies of a killed run stay for ever"] * copies.exists()
        (repo / add).write_text(fine.replace("x + x", "x + 1"), encoding="utf-8", newline="")
        if RUNS:
            red = score(repo, [b for b in found if sly in b["files"]] + [{**found[0], "files": {add: "import sys\nsys.exit(1)\n"}}], 2, locked)
            bad += ["tests that fail before anything is planted did not void the run"] * (not any("nothing planted" in v for v in red["void"]))
        else:
            with open(os.devnull, "w") as hush, contextlib.redirect_stdout(hush):
                code = main(["run", "--unlocked"])
            bad += ["where nothing can be locked in, `run --unlocked` did not refuse"] * (code != 2)
    if deep:
        me = Path(__file__).read_text(encoding="utf-8")
        body = me.index("\nBREAKS = {")

        def broken(item: tuple) -> str:
            name, (old, new) = item
            if me[:body].count(old) != 1:
                return f"cannot break this script so that {name}: the line is not there once"
            with tempfile.TemporaryDirectory(prefix="saboteur-broken-") as tmp:
                page = Path(tmp) / "a" / "b" / "saboteurGHM.py"
                page.parent.mkdir(parents=True)
                page.write_text(me[:body].replace(old, new) + me[body:], encoding="utf-8", newline="")
                try:
                    done = subprocess.run([sys.executable, "-B", str(page), "--selftest"], capture_output=True, text=True, timeout=45)
                except subprocess.TimeoutExpired:
                    return ""
                return "" if done.returncode or "was not checked" in done.stdout and name in LOCK_BREAKS else f"broken so that {name}, this script still says all is well"
        with ThreadPoolExecutor(min(4, os.cpu_count() or 2)) as pool:
            bad += [line for line in pool.map(broken, {**BREAKS, **(LOCK_BREAKS if locked else {})}.items()) if line]
    for line in bad:
        print("  " + line)
    print("SABOTEUR FAILED" if bad else "SABOTEUR OK" + ("" if locked else " (the locked room was not checked: no namespaces here)" if RUNS else " (only the cutting was checked: no saboteur runs on Windows)"))
    return int(bool(bad))


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0 if sys.argv[1:] else 2)
    if sys.argv[1] == "--selftest":
        sys.exit(selftest(sys.argv[2:] == ["deep"]))
    sys.exit(main(sys.argv[1:]))
