#!/usr/bin/env python3
"""pocketmacGHM: what would only break on a Mac, found on Linux, before a push waits for a Mac runner.

    python -B workshop/bench/pocketmacGHM.py changed [BASE]   every self-tested file touched since BASE (default: the merge
                                                              base with origin/master, and the working tree): ok, or
                                                              MAC ONLY with what it said; exit 1 on a MAC ONLY
    python -B workshop/bench/pocketmacGHM.py try FILE ...     the same for the files you name
    python -B workshop/bench/pocketmacGHM.py run COMMAND ...  run one command inside the pocket
    python -B workshop/bench/pocketmacGHM.py list             what the pocket changes
    python -B workshop/bench/pocketmacGHM.py --selftest

It is Linux dressed as a Mac in the ways that have really turned GithubMaster red: there is no /proc; /tmp, /var and /etc
are links into /private; TMPDIR is a long path under /var/folders; `ps` can cut `command` at 79 columns unless told -ww and
calls Python `Python`, deep inside a framework folder; GNU-only tools are missing (timeout, flock, setsid, nproc, tac,
md5sum); and sed -i, stat, date, grep, find, head, base64 and wc behave the BSD way.
Why: a draft pull request got no Mac, and a ready one waited hours for it (2026-12-24: 57 jobs waiting, the oldest 8 h);
since 2026-12-31 GitHub Actions runs nothing, so no Mac runs GithubMaster's checks at all and this is the only Mac look.
Measured 2026-12-24: on the five versions of guard.running that 94 real Mac jobs had tested, the pocket gave the runner's
verdict 94 times, after one fix to the pocket. The same day it raised a false alarm: it cut `ps -o args=` too, which a
real Mac does not. Its selftest put the same claims to the real Mac in CI until CI stopped (2026-12-31).
What it is not: a Mac. The kernel, sys.platform, bash 3.2, launchd and a file system that ignores case are not copied, so
a pass here is a good sign and only a real Mac is proof. A test that fails in the pocket and on plain Linux too is said
to be RED HERE TOO, not Mac trouble. Linux only; it needs root or user namespaces and says NOT TRIED without them. It
changes nothing outside its own mount namespace, which is gone when the command ends.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ME = Path(__file__).resolve()
IN = "/private/var/pocket"
MISSING = "timeout setsid flock nproc tac md5sum sha1sum sha224sum sha256sum sha384sum sha512sum shuf numfmt ionice chrt taskset lscpu free ss ip systemctl journalctl strace ltrace lsb_release apt-get apt dpkg getent runuser".split()
FRAME = "/Library/Frameworks/Python.framework/Versions/{}/Resources/Python.app/Contents/MacOS/Python"
BSD = {   # each runs the real tool from $G after refusing or reshaping what a BSD one would
    "sed": '''for a in "$@"; do case $a in -i) shift; case ${1-} in ''|.*) s=$1; shift; exec "$G/sed" -i"$s" "$@";; *) echo "sed: 1: \\"$1\\": invalid command code" >&2; exit 1;; esac;; -r|-n|-e|-E) break;; --*) echo "sed: illegal option -- -" >&2; exit 1;; *) break;; esac; done; exec "$G/sed" "$@"''',
    "stat": '''case ${1-} in -c*|--*) echo "stat: illegal option -- ${1#-}" >&2; exit 1;; -f) case $2 in %z) f=%s;; %m) f=%Y;; %Lp|%OLp) f=%a;; %N) f=%n;; %i) f=%i;; %u) f=%u;; *) f=$2;; esac; shift 2; exec "$G/stat" -c "$f" "$@";; esac; exec "$G/stat" "$@"''',
    "date": '''case ${1-} in -d*|--*) echo "date: illegal option -- ${1#-}" >&2; exit 1;; -r) shift; case $1 in *[!0-9]*) exec "$G/date" -r "$@";; *) t=$1; shift; exec "$G/date" -d "@$t" "$@";; esac;; esac; exec "$G/date" "$@"''',
    "grep": '''for a in "$@"; do case $a in --) break;; --perl-regexp|-P*|-[a-zA-Z]P*|-[a-zA-Z][a-zA-Z]P*) echo "grep: invalid option -- P" >&2; exit 2;; -*) ;; *) break;; esac; done; exec "$G/grep" "$@"''',
    "find": '''case ${1-} in -*) echo "find: illegal option -- ${1#-}" >&2; exit 1;; ''|'(') echo "usage: find [-H | -L | -P] [-EXdsx] [-f path] path ... [expression]" >&2; exit 1;; esac; for a in "$@"; do case $a in -printf|-regextype|-executable|-readable|-writable) echo "find: $a: unknown primary or operator" >&2; exit 1;; esac; done; exec "$G/find" "$@"''',
    "head": '''case "${1-} ${2-}" in "-n -"*|-n-*|"-c -"*|-c-*) echo "head: illegal line count -- ${2-}" >&2; exit 1;; --*) echo "head: illegal option -- -" >&2; exit 1;; esac; exec "$G/head" "$@"''',
    "base64": '''case ${1-} in -w*|--wrap*) echo "base64: invalid option -- w" >&2; exit 64;; esac; case $# in 0) exec "$G/base64" -w0;; esac; exec "$G/base64" "$@"''',
    "wc": '''"$G/wc" "$@" | "$G/awk" '{ out=""; for (i=1;i<=NF;i++) if ($i ~ /^[0-9]+$/ && !name) out=out sprintf("%8d",$i); else { out=out " " $i; name=1 } name=0; print out }\'''',
    "ln": '''case ${1-} in *r*) echo "ln: illegal option -- r" >&2; exit 1;; esac; exec "$G/ln" "$@"''',
    "du": '''case ${1-} in *b*|--*) echo "du: illegal option -- b" >&2; exit 64;; esac; exec "$G/du" "$@"''',
}


def ps(argv: list[str]) -> int:
    """BSD ps: every process asked for, a line cut at 79 columns unless -ww, Python under its framework name."""
    wide = sum(a.count("w") for a in argv if a.startswith("-") and set(a[1:]) <= set("Aaxewjlfuv")) + (1 if argv[:1] and not argv[0].startswith("-") and "w" in argv[0] else 0)
    cols, pids, every, i = [], None, False, 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "-O") or a.startswith("-o"): spec = a[2:] or argv[(i := i + 1)]; cols += [s for s in spec.split(",") if s]
        elif a == "-p" or a.startswith("-p"): spec = a[2:] or argv[(i := i + 1)]; pids = {int(x) for x in spec.replace(",", " ").split() if x.isdigit()}
        elif a.startswith("--"): print("ps: illegal option -- -\nusage: ps [-AaCcEefhjlMmrSTvwXx] [-O fmt | -o fmt] [-G gid[,gid...]]", file=sys.stderr); return 1
        elif "A" in a or "x" in a or "e" in a: every = True
        i += 1
    cols = cols or ["pid=PID", "tty=TTY", "time=TIME", "command=CMD"]
    head = [(c.split("=", 1)[0], c.split("=", 1)[1] if "=" in c else c.split("=")[0].upper()) for c in cols]
    # macOS 26 cuts a last `command` and not a last `args`: guard.running lost its names with the one, and gauntletGHM,
    # which reads the other without -ww, passed on the runner (2026-12-24) where this pocket had called it Mac trouble
    limit = None if wide > 1 or head[-1][0] == "args" else 132 if wide else 79
    out, seen = [], 0
    if any(h for _, h in head): out.append(" ".join(h.ljust(5) for _, h in head))
    mine = os.environ.get("POCKET_PY", "3.13")
    for d in sorted((p for p in os.listdir(IN + "/proc") if p.isdigit()), key=int):
        if pids is not None and int(d) not in pids: continue
        if pids is None and not every and int(d) not in (os.getppid(), os.getpid()): continue
        try:
            st = open(f"{IN}/proc/{d}/stat").read(); args = open(f"{IN}/proc/{d}/cmdline", "rb").read().rstrip(b"\0").split(b"\0")
        except OSError: continue
        comm, rest = st[st.index("(") + 1:st.rindex(")")], st[st.rindex(")") + 2:].split()
        args = ["".join(c if c >= " " else "^" + chr(ord(c) + 64) for c in a.decode("utf-8", "replace")) for a in args]   # a line break in an argument shows as ^J
        if comm.startswith("python"): comm = "Python"; args = [FRAME.format(mine)] + args[1:]
        if args == [""]: args = [f"({comm})"]
        val = {"pid": d.rjust(5), "ppid": rest[1].rjust(5), "pgid": rest[2].rjust(5), "stat": rest[0].ljust(4), "state": rest[0].ljust(4), "ucomm": comm.ljust(16), "comm": args[0], "command": " ".join(args), "args": " ".join(args), "etime": "00:01", "time": "0:00.01", "tty": "??", "tt": "??", "user": "root", "rss": "1024", "vsz": "4096", "%cpu": "0.0", "%mem": "0.0", "pcpu": "0.0", "pmem": "0.0", "lstart": "Thu Dec 24 06:00:00 2026", "uid": "0"}
        bad = [c for c, _ in head if c not in val]
        if bad: print(f"ps: {bad[0]}: keyword not found", file=sys.stderr); return 1
        line = " ".join(val[c] for c, _ in head); seen += 1; out.append(line if limit is None else line[:limit])
    try: sys.stdout.write("\n".join(out) + ("\n" if out else ""))
    except BrokenPipeError: pass
    return 0 if seen else 1


def mount(*a: str) -> None:
    subprocess.run(["mount", *a], check=True, capture_output=True, text=True)


def dress(root: Path, real_py: str) -> None:
    """Builds the pocket's root. Runs inside its own mount namespace."""
    mount("--make-rprivate", "/"); mount("-t", "tmpfs", "-o", "mode=755", "pocket", str(root))
    for name in sorted(os.listdir("/")):
        src, dst = Path("/") / name, root / name
        if name in ("proc", "sys", "tmp", "var", "etc", "dev", "run", "private", "lost+found"): continue
        if src.is_symlink(): os.symlink(os.readlink(src), dst)
        elif src.is_dir(): dst.mkdir(); mount("--rbind", str(src), str(dst))
    for d in ("private/tmp", "private/var", "private/etc", "dev"): (root / d).mkdir(parents=True, exist_ok=True)
    mount("--rbind", "/etc", str(root / "private/etc")); os.chmod(root / "private/tmp", 0o1777)
    for name in os.listdir("/var"):
        src, dst = Path("/var") / name, root / "private/var" / name
        if src.is_symlink(): os.symlink(os.readlink(src), dst)
        elif src.is_dir() and name not in ("tmp", "folders"): dst.mkdir(); mount("--rbind", str(src), str(dst))
    for name in ("tmp", "var", "etc"): os.symlink("private/" + name, root / name)
    pocket = root / IN.strip("/"); (pocket / "proc").mkdir(parents=True); mount("--rbind", "/proc", str(pocket / "proc"))
    (root / "private/var/tmp").mkdir(exist_ok=True); os.chmod(root / "private/var/tmp", 0o1777)
    (root / "private/var/folders/zz/zyxvpxvq6csfxvn_n0000000000000/T").mkdir(parents=True)
    for name in ("null", "zero", "random", "urandom", "tty", "full"):
        (root / "dev" / name).touch(); mount("--bind", "/dev/" + name, str(root / "dev" / name))
    for name, to in (("fd", "self/fd"), ("stdin", "self/fd/0"), ("stdout", "self/fd/1"), ("stderr", "self/fd/2")): os.symlink(f"{IN}/proc/{to}", root / "dev" / name)
    mine = Path.home() / ".gitconfig"                  # a cloud machine signs commits with a service that cannot see in here
    if mine.is_file():                                 # and a Mac runner signs none: this copy is the pocket's alone
        (pocket / "gitconfig").write_text(mine.read_text(encoding="utf-8", errors="replace") + "\n[commit]\n\tgpgsign = false\n", encoding="utf-8")
        mount("--bind", str(pocket / "gitconfig"), str(root / str(mine).lstrip("/")))
    # the tools: a layer over /usr/bin in which some are gone and some are BSD
    (pocket / "gnu").mkdir(); mount("--bind", "/usr/bin", str(pocket / "gnu"))
    over = pocket / "over"; (over / "up").mkdir(parents=True); (over / "work").mkdir()
    mount("-t", "overlay", "pocket", "-o", f"lowerdir=/usr/bin,upperdir={over}/up,workdir={over}/work", str(root / "usr/bin"))
    for name in MISSING:
        for d in ("usr/bin", "usr/sbin"):
            p = root / d / name
            if d == "usr/bin" and (p.exists() or p.is_symlink()): p.unlink()
    for name, body in BSD.items():
        p = root / "usr/bin" / name; p.unlink(missing_ok=True); p.write_text(f"#!/bin/sh\nG={IN}/gnu\n{body}\n"); p.chmod(0o755)
    for name in ("python", "python3"):                # a Mac runner starts `python`; its own name is part of what broke there
        p = root / "usr/bin" / name; p.unlink(missing_ok=True); os.symlink(real_py, p)
    p = root / "usr/bin/ps"; p.unlink(missing_ok=True); shutil.copy(ME, pocket / "pocketmacGHM.py")
    p.write_text(f"#!/bin/sh\nexec {real_py} -S -E {IN}/pocketmacGHM.py --ps \"$@\"\n"); p.chmod(0o755)


def inside(argv: list[str]) -> int:
    """Second start, already in the new namespace: dress it, step in, become the command."""
    root, cwd, argv = Path(argv[0]), argv[1], argv[2:]
    dress(root, os.path.realpath(sys.executable))
    os.chroot(root)
    here = "/private" + cwd if cwd.startswith(("/tmp/", "/var/", "/etc/")) else cwd
    try: os.chdir(here)
    except OSError: os.chdir("/")
    os.environ.update(TMPDIR="/var/folders/zz/zyxvpxvq6csfxvn_n0000000000000/T/", POCKET_PY=f"{sys.version_info[0]}.{sys.version_info[1]}", POCKET_MAC="1")
    import ctypes
    ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0)            # a Mac's launchd clears away an orphan that ended; a container's
    child = os.fork()                                                  # first process may not, and a dead one then looks alive: do it here
    if not child:
        try: os.execvp(argv[0], argv)
        except OSError as e: print(f"pocketmacGHM: {argv[0]}: {e.strerror}", file=sys.stderr, flush=True); os._exit(127)
    while True:
        gone, status = os.wait()
        if gone == child: return os.waitstatus_to_exitcode(status) if os.WIFEXITED(status) else 128 + os.WTERMSIG(status)


def pocket(argv: list[str], cwd: str | None = None, timeout: float = 900, **kw) -> subprocess.CompletedProcess:
    root = tempfile.mkdtemp(prefix="pocketmac-")
    share = ["unshare", "-m"] if os.geteuid() == 0 else ["unshare", "-Urm"]
    try: return subprocess.run([*share, sys.executable, "-S", "-B", str(ME), "--inside", root, cwd or os.getcwd(), *argv], cwd=cwd, stdin=kw.pop("stdin", subprocess.DEVNULL), timeout=timeout, **kw)
    finally: os.rmdir(root)


def try_selftest(path: Path, repo: Path) -> tuple[str, str]:
    """ok | MAC ONLY | RED HERE TOO | NOT TRIED, and why. A failure in the pocket counts only if plain Linux passes."""
    quiet = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")
    cmd = [sys.executable, "-B", str(path), "--selftest"]
    here = pocket(["python", *cmd[1:]], cwd=str(repo), **quiet)
    if here.returncode == 0: return "ok", ""
    said = [x for x in (here.stdout + here.stderr).strip().splitlines() if x.strip()]
    if any("unshare failed" in x or "Operation not permitted" in x and "mount" in x for x in said): return "NOT TRIED", "this machine allows no namespaces"
    plain = subprocess.run(cmd, cwd=repo, stdin=subprocess.DEVNULL, timeout=900, **quiet)
    return ("MAC ONLY" if plain.returncode == 0 else "RED HERE TOO"), "\n    ".join(said[-6:])


def touched(repo: Path, base: str = "") -> list[Path]:
    """The self-tested files changed since base (committed or not), and the self-tested files that sit beside a changed one."""
    def names(*words):
        return {f for f in subprocess.run(["git", "-C", str(repo), *words], capture_output=True, text=True).stdout.split("\0") if f}
    if not base:
        base = subprocess.run(["git", "-C", str(repo), "merge-base", "HEAD", "origin/master"], capture_output=True, text=True).stdout.strip() or "HEAD"
    out = set()
    for f in names("diff", "--name-only", "-z", "--diff-filter=d", base) | names("ls-files", "-z", "--others", "--exclude-standard"):
        path = repo / f
        beside = path.parent.glob("*.py") if (path.parent / "install.py").is_file() else []     # a piece: its files are one thing
        out |= {q for q in [path, *beside] if q.suffix == ".py" and q.is_file() and "def selftest(" in q.read_text(encoding="utf-8", errors="replace")}
    return sorted(out)


# what the pocket says a Mac does. The selftest holds the pocket to these, and on a real Mac it holds the Mac to them: a line
# that is untrue there fails, so the pocket cannot go on believing it
PS = """import os, subprocess, sys
for cols in (["-o", "pid=,ucomm=,command="], ["-o", "pid=,command="], ["-o", "pid=,args="], ["-ww", "-o", "pid=,ucomm=,command="]):
    lines = subprocess.run(["ps", "-A", *cols], capture_output=True, text=True).stdout.splitlines()
    mine = [x for x in lines if x.split()[:1] == [str(os.getpid())]][0]
    print(cols[-1] if len(cols) == 2 else "-ww", "whole" if mine.rstrip().endswith("MARK") else len(mine))"""
CLAIMS = [("no /proc", "[ ! -e /proc ]", 0, None), ("/tmp is a link", 'cd /tmp && pwd -P', 0, "/private/tmp\n"), ("TMPDIR resolves elsewhere", 'cd "$TMPDIR" && [ "$(pwd -P)" != "${TMPDIR%/}" ]', 0, None), ("no timeout", "command -v timeout", 127, None),
    ("sed -i needs a suffix", "echo a > \"$TMPDIR/f\"; sed -i s/a/b/ \"$TMPDIR/f\"", 1, None), ("sed -i '' works", "echo a > \"$TMPDIR/f\"; sed -i '' s/a/b/ \"$TMPDIR/f\"; cat \"$TMPDIR/f\"", 0, "b\n"), ("stat -c refused", "stat -c %s /etc/passwd", 1, None), ("stat -f works", 'printf abc > "$TMPDIR/g"; stat -f %z "$TMPDIR/g"', 0, "3\n"),
    ("date -d refused", "date -d yesterday", 1, None), ("date -r SECONDS", "TZ=UTC date -r 0 +%Y", 0, "1970\n"), ("grep -P refused", "echo a | grep -P a", 2, None), ("grep -o fine", "echo ab | grep -o a", 0, "a\n"), ("wc pads", "printf 'a\\nb\\n' | wc -l", 0, "       2\n"),
    ("<( ) works", "bash -c 'cat <(echo hi)'", 0, "hi\n"), ("python runs", f"{sys.executable} -c 'import tempfile,ssl;print(1)'", 0, "1\n"), ("git runs", "cd \"$TMPDIR\" && git init -q r && GIT_CONFIG_GLOBAL=/dev/null git -C r status --short", 0, "")]
# the runner's Mac cut `command` on 2026-12-23 (guard.running lost its names) and gave it whole on 2026-12-30: either is a Mac,
# and the pocket plays the one that breaks things
CLAIMS += [("ps may cut `command` at 79 columns, and neither `args` nor -ww is cut", f"{shlex.quote(sys.executable)} -c {shlex.quote(PS)} {'x' * 300} MARK", 0,
            "pid=,ucomm=,command= 79\npid=,command= 79\npid=,args= whole\n-ww whole\n")]


def selftest() -> int:
    mac = sys.platform == "darwin"
    if not mac and (not sys.platform.startswith("linux") or pocket(["true"], capture_output=True).returncode):
        print("pocketmacGHM: NOT TRIED here: it needs Linux and mount namespaces (root, or user namespaces allowed)")
        return 0
    ask = subprocess.run if mac else pocket
    bad = 0
    for name, cmd, code, out in CLAIMS:
        r = ask(["sh", "-c", cmd], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        said = r.stdout.replace("command= whole", "command= 79") if mac and name.startswith("ps may") else r.stdout
        good = (r.returncode == code or (code == 127 and r.returncode in (1, 127))) and (out is None or said == out); bad += not good
        print(("ok   " if good else "FAIL ") + name + ("" if good else f": exit {r.returncode}, {r.stdout!r} {r.stderr[-200:]!r}"))
    if mac:
        print("pocketmacGHM selftest OK: this Mac does what the pocket says one does" if not bad else f"pocketmacGHM selftest FAILED: a real Mac does {bad} thing(s) the pocket gets wrong: mend the pocket, not the Mac")
        return 1 if bad else 0
    with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:              # not under /tmp: the pocket has its own
        repo = Path(tmp).resolve(); (repo / "piece").mkdir(); git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/nonexistent", *a], check=True, capture_output=True)  # noqa: E731
        head = "import os, sys\ndef selftest():\n    return "
        for name, code in (("fine.py", "0"), ("maconly.py", "int(not os.path.exists('/proc'))"), ("red.py", "1"), ("piece/install.py", "0"), ("piece/part.py", "0"), ("old.py", "0")):
            (repo / name).write_text(head + code + "\nsys.exit(selftest())\n", encoding="utf-8")
        (repo / "plain.py").write_text("x = 1\n", encoding="utf-8")
        words = [try_selftest(repo / f, repo)[0] for f in ("fine.py", "maconly.py", "red.py")]
        git("init", "-q"); git("add", "."); git("commit", "-qm", "a"); base = touched(repo)
        for name in ("piece/part.py", "plain.py", "maconly.py"): (repo / name).write_text((repo / name).read_text(encoding="utf-8") + "# more\n", encoding="utf-8")
        edited = [p.relative_to(repo).as_posix() for p in touched(repo)]; git("add", "."); git("commit", "-qm", "b"); (repo / "new.py").write_text(head + "0\n", encoding="utf-8")
        since = [p.relative_to(repo).as_posix() for p in touched(repo, "HEAD~1")]
    for good, name, got in ((words == ["ok", "MAC ONLY", "RED HERE TOO"], "three verdicts", words), (base == [], "nothing touched", base), (edited == ["maconly.py", "piece/install.py", "piece/part.py"], "an edited piece is tried whole", edited),
                            (since == ["maconly.py", "new.py", "piece/install.py", "piece/part.py"], "committed and untracked count", since),
                            (pocket(["sh", "-c", "exit 7"]).returncode == 7, "an exit code comes through", ""), (pocket(["nosuchprogram"], capture_output=True).returncode == 127, "no such program", "")):
        bad += not good; print(("ok   " if good else "FAIL ") + name + ("" if good else f": {got}"))
    print("pocketmacGHM selftest OK" if not bad else f"pocketmacGHM selftest FAILED: {bad}"); return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--ps"]: return ps(argv[1:])
    if argv[:1] == ["--inside"]: return inside(argv[1:])
    if argv[:1] == ["--selftest"]: return selftest()
    if argv[:1] == ["list"]:
        print("missing tools:", " ".join(MISSING)); print("BSD tools:    ", " ".join([*BSD, "ps"])); return 0
    if argv[:1] == ["run"] and argv[1:]: return pocket(argv[1:], stdin=None).returncode
    if argv[:1] in (["changed"], ["try"]) and (argv[0] == "changed" or argv[1:]):
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
        repo = Path(top or ".").resolve()
        files = touched(repo, *argv[1:2]) if argv[0] == "changed" else [Path(a).resolve() for a in argv[1:]]
        if not files: print("Nothing with a --selftest was touched."); return 0
        with ThreadPoolExecutor(4) as pool: got = list(pool.map(lambda f: try_selftest(f, repo), files))
        for f, (word, why) in zip(files, got): print(f"{word:12} {os.path.relpath(f, repo)}" + (f"\n    {why}" if why else ""))
        n = [w for w, _ in got].count("MAC ONLY")
        print(f"{len(files)} tried, {n} would fail only on a Mac" + (f", {[w for w, _ in got].count('NOT TRIED')} not tried" if any(w == "NOT TRIED" for w, _ in got) else ""))
        return 1 if n else 0
    print(__doc__); print("next: python -B workshop/bench/pocketmacGHM.py changed"); return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
