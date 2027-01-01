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
are links into /private; TMPDIR is a long path under /var/folders; `ps` is the BSD one and calls Python `Python`, deep
inside a framework folder; GNU-only tools are missing (timeout, flock, setsid, nproc, tac); and sed -i, stat, date, grep,
find, head, base64, mktemp and wc behave the BSD way.
Why: a draft pull request got no Mac, and a ready one waited hours for it (2026-12-24: 57 jobs waiting, the oldest 8 h);
since 2026-12-31 GitHub Actions runs nothing, so no Mac runs GithubMaster's checks at all and this is the only Mac look.
Measured: on the five versions of guard.running that 94 real Mac jobs had tested, the pocket gives the runner's verdict 94
times. On 2026-12-31 a real Mac (macOS 26.7) answered about 660 questions, and the pocket was wrong in what raises
false alarms: `ps` never cut a line there, with a terminal or without one, md5sum and the sha sums are there, and `find -L`,
`head --lines`, `stat -f%z`, `date -v` and their like work. CLAIMS holds what it said; a real Mac
(pocketmacGHM.py --selftest there) is the only way to ask it again now that CI runs nothing.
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
MISSING = "timeout setsid flock nproc tac shuf numfmt ionice chrt taskset lscpu free ss ip systemctl journalctl strace ltrace lsb_release apt-get apt dpkg getent runuser".split()
FRAME = "/Library/Frameworks/Python.framework/Versions/{}/Resources/Python.app/Contents/MacOS/Python"
BSD = {   # each runs the real tool from $G after refusing or reshaping what a BSD one would
    "sed": '''n=$#; open=1; while [ $n -gt 0 ]; do a=$1; shift; n=$((n-1)); [ -z "$open" ] || case $a in
  -i|-[nEru]*i) [ "$a" = -i ] || set -- "$@" "${a%i}"; s=${1-}; case $s in ''|.*|-[eEnr]) shift; n=$((n-1)); a=-i$s;; *) echo "sed: 1: \\"$s\\": invalid command code" >&2; exit 1;; esac;;
  -e|-f) set -- "$@" "$a"; a=$1; shift; n=$((n-1));; -s|-z) echo "sed: illegal option -- ${a#-}" >&2; exit 1;; --*) echo "sed: illegal option -- -" >&2; exit 1;; -*) ;; *) open=;; esac; set -- "$@" "$a"; done; exec "$G/sed" "$@"''',
    "stat": '''f=; L=; c=--format; while :; do case ${1-} in -c*|--*) echo "stat: illegal option -- ${1#-}" >&2; exit 1;; -L) L=-L; shift;; -f|-Lf) [ $1 = -f ] || L=-L; f=$2; shift 2;; -f*) f=${1#-f}; shift;; -n) c=--printf; shift;; *) break;; esac; done; [ -n "$f" ] || exec "$G/stat" $L "$@"
  f=$(printf %s "$f" | "$G/sed" 's/%O\\?Lp/\\x01a/g; s/%Sp/\\x01A/g; s/%Su/\\x01U/g; s/%Sg/\\x01G/g; s/%HT/\\x01F/g; s/%z/\\x01s/g; s/%m/\\x01Y/g; s/%c/\\x01Z/g; s/%a/\\x01X/g; s/%N/\\x01n/g; s/%B/\\x01W/g; s/%A/\\x01a/g; s/%l/\\x01h/g; s/\\x01/%/g'); exec "$G/stat" $L "$c=$f" "$@"''',
    "date": '''u=; at=; v=; j=; while :; do case ${1-} in -d*|--*) echo "date: illegal option -- ${1#-}" >&2; exit 1;; -u) u=-u; export TZ=UTC0; shift;; -j) j=1; shift;; -r|-ur) [ $1 = -r ] || { u=-u; export TZ=UTC0; }; case $2 in *[!0-9]*) at=@$("$G/stat" -c %Y -- "$2") || exit 1;; *) at=@$2;; esac; shift 2;;
  -v) v="$v $2"; shift 2;; -v*) v="$v ${1#-v}"; shift;; -f|-jf) j=; at=@$(python3 -S -c 'import sys,time;print(int(time.mktime(time.strptime(sys.argv[2],sys.argv[1]))))' "$2" "$3") || exit 1; shift 3;; *) break;; esac; done
  for a in $v; do n=${a%?}; case $a in [+-]*y) w=year;; [+-]*m) w=month;; [+-]*w) w=week;; [+-]*d) w=day;; [+-]*H) w=hour;; [+-]*M) w=minute;; [+-]*S) w=second;; *) echo "date: $a: Cannot apply date adjustment" >&2; exit 1;; esac; at="$("$G/date" $u -d "${at:-now}" '+%F %T %z') $n $w"; done
  case $j${1-} in 1[!+]*) echo "date: the pocket never sets a clock, and does not know -j $1" >&2; exit 1;; esac; exec "$G/date" $u ${at:+-d "$at"} "$@"''',
    "grep": '''for a in "$@"; do case $a in --) break;; --perl-regexp|-P*|-[a-zA-Z]P*|-[a-zA-Z][a-zA-Z]P*) echo "grep: invalid option -- P" >&2; exit 2;; -*) ;; *) break;; esac; done; exec "$G/grep" "$@"''',
    "find": '''p=; E=; while :; do case ${1-} in -[HLP]) p="$p $1"; shift;; -E) E=1; shift;; -LE) p=-L; E=1; shift;; -[sxdX]) shift;; -*) echo "find: illegal option -- ${1#-}" >&2; exit 1;; ''|'(') echo "usage: find [-H | -L | -P] [-EXdsx] [-f path] path ... [expression]" >&2; exit 1;; *) break;; esac; done
  for a in "$@"; do case $a in -printf|-regextype|-executable|-readable|-writable|-daystart|-xtype) echo "find: $a: unknown primary or operator" >&2; exit 1;; esac; done
  n=$#; was=; while [ $n -gt 0 ]; do a=$1; shift; n=$((n-1)); case $E$a in 1-*|'1('|'1!') set -- "$@" -regextype posix-extended; E=2;; esac; case $was$a in -perm/*) echo "find: -perm: $a: illegal mode string" >&2; exit 1;; -perm+*) a=/${a#+};; esac; set -- "$@" "$a"; was=$a; done; exec "$G/find" $p "$@"''',
    "head": '''case "${1-} ${2-}" in "-n -"*|-n-*|"-c -"*|-c-*|"-n 0"|-n0|"-c "*[kKmMbB]|-q*|--lines=-*|--bytes=-*) echo "head: illegal line count -- ${2-}" >&2; exit 1;; --lines*|--bytes*) ;; --*) echo "head: illegal option -- -" >&2; exit 1;; esac; exec "$G/head" "$@"''',
    "base64": '''w=0; d=; in=/dev/stdin; while [ $# -gt 0 ]; do case $1 in -w|-b) w=$2; shift 2;; -w*|-b*) w=${1#-?}; shift;; --wrap=*|--break=*) w=${1#*=}; shift;; -d|-D|--decode) d=-d; shift;; -i) in=$2; shift 2;; --input=*) in=${1#*=}; shift;; *) echo "base64: invalid argument $1" >&2; exit 64;; esac; done
  "$G/base64" -w "$w" $d < "$in" || exit; [ -n "$d" ] || [ "$w" != 0 ] || echo''',
    "wc": '''case ${1-} in --?*) echo "wc: illegal option -- -" >&2; exit 1;; esac; "$G/wc" "$@" | "$G/awk" '{ out=""; for (i=1;i<=NF;i++) if ($i ~ /^[0-9]+$/ && !name) out=out sprintf("%8d",$i); else { out=out " " $i; name=1 } name=0; print out }\'''',
    "ln": '''case ${1-} in --*|-*r*) echo "ln: illegal option -- r" >&2; exit 1;; esac; exec "$G/ln" "$@"''',
    "du": '''case ${1-} in -A*) a=${1#-A}; shift; set -- --apparent-size ${a:+"-$a"} "$@";; --*|-*b*) echo "du: illegal option -- b" >&2; exit 64;; esac; exec "$G/du" "$@"''',
    "mktemp": '''o=; t=; while :; do case ${1-} in --suffix*) echo "mktemp: unrecognized option \\`$1'" >&2; exit 1;; -t) t=$2; shift 2;; -dt) o=-d; t=$2; shift 2;; -[dqu]) o="$o $1"; shift;; *) break;; esac; done; exec "$G/mktemp" $o ${t:+"${TMPDIR%/}/$t.XXXXXXXXXX"} "$@"''',
}

# the options each BSD tool was seen to refuse (macOS 26.7, 2026-12-31), as the exit code it gave and `case` patterns. Only the words before
# the first file are asked about, as BSD getopt does; a form not seen on a real Mac is not listed, so it raises no false alarm
REFUSES = {"cp": (64, "--?*|-[!-]*[tu]*|-[tu]*"), "mv": (64, "-[!-]*[tT]*|-[tT]*"), "rm": (64, "--?*"), "mkdir": (64, "--?*"), "chmod": (1, "--?*"), "cat": (1, "--?*|-[!-]*A*|-A*"), "tee": (1, "--?*"), "tr": (1, "--?*"), "cut": (1, "--?*"),
           "realpath": (1, "--?*|-m"), "readlink": (1, "-[em]"), "hostname": (1, "-I"), "ls": (1, "--group-directories-first|--time-style*"), "tar": (1, "--transform*|--wildcards"), "expr": (2, "length")}
for _tool, (_code, _words) in REFUSES.items():
    BSD[_tool] = f'''for a in "$@"; do case $a in --) break;; {_words}) echo "{_tool}: illegal option -- $a" >&2; exit {_code};; -*) ;; *) {':' if _tool == 'tar' else 'break'};; esac; done; exec "$G/{_tool}" "$@"'''
BSD["xargs"] = '''case ${1-} in -d*|--version) echo "xargs: invalid option -- $1" >&2; exit 1;; esac; exec "$G/xargs" -r "$@"'''                 # with nothing to read, a Mac runs nothing
BSD["touch"] = '''d=; for a in "$@"; do case $d$a in 1????-??-??[T\\ ]??:??:??*) d=;; 1*) echo "touch: out of range or illegal time specification: YYYY-MM-DDThh:mm:SS[.frac][tz]" >&2; exit 1;; --) break;; --?*) echo "touch: illegal option -- -" >&2; exit 1;; -d) d=1;; esac; done; exec "$G/touch" "$@"'''


KEYWORDS = """%cpu %mem acflag acflg args blocked comm command cpu cputime etime f flags gid group inblk inblock jobc ktrace ktracep lim login logname
    lstart majflt minflt msgrcv msgsnd ni nice nivcsw nsignals nsigs nswap nvcsw nwchan oublk oublock p_ru paddr pagein pcpu pending pgid pid pmem ppid
    pri prsna pstime putime re rgid rgroup rss ruid ruser sess sig sigmask sl start stat state stime svgid svuid tdev time tpgid tsess tsiz tt tty ucomm
    uid upr user usrpri utime vsize vsz wchan wq wqb wql wqr xstat""".split()                             # what `ps -L` named on macOS 26.7
LAYOUTS = {"": "pid tty time command=CMD", "f": "uid pid ppid cpu=C start=STIME tty time command=CMD", "j": "user pid ppid pgid sess jobc stat tt time command",
           "u": "user pid %cpu %mem vsz rss tt stat start=STARTED time command"}


def ps(argv: list[str]) -> int:
    """BSD ps: every process asked for, each line whole, Python under its framework name."""
    cols, pids, every, layout, words = [], None, False, "", list(argv)
    if words and not words[0].startswith("-") and not words[0].isdigit():            # ps aux, ps axo pid=: here u is a layout and e asks for the environment
        every, layout = "a" in words[0] or "x" in words[0], "u" if "u" in words[0] else ""
        words[0] = "-" + "".join(c for c in words[0] if c in "opOtU"); words = words[words[0] == "-":]
    while words:
        a = words.pop(0)
        if a.isdigit(): pids = (pids or set()) | {int(a)}; continue
        if a.startswith("--") or not a.startswith("-"): print("ps: illegal option -- -\nusage: ps [-AaCcEefhjlMmrSTvwXx] [-O fmt | -o fmt] [-G gid[,gid...]]", file=sys.stderr); return 1
        for i, c in enumerate(a[1:], 2):
            if c in "oOpuUgGt":
                spec = a[i:] or (words.pop(0) if words else "")
                if c == "o": cols += [x for x in spec.split(",") if x]
                elif c == "O": cols += ["pid", *spec.split(","), "tt", "stat", "time", "command"]
                elif c == "p": pids = (pids or set()) | {int(x) for x in spec.replace(",", " ").split() if x.isdigit()}
                elif c == "u" and spec == "x": print("ps: No user named 'x'", file=sys.stderr); return 1       # ps -aux
                else: every = True
                break
            if c == "C": print(f"ps: illegal argument: {words[0] if words else ''}", file=sys.stderr); return 1
            if c in "Aaxe": every = True
            elif c in "fj": layout = c
    names = {"etime": "ELAPSED", "tt": "TT", "logname": "LOGIN"}
    head = [(c.split("=", 1)[0], c.split("=", 1)[1] if "=" in c else names.get(c, c.upper())) for c in cols or LAYOUTS[layout].split()]
    bad = [c for c, _ in head if c not in KEYWORDS]
    if bad: print(f"ps: {bad[0]}: keyword not found", file=sys.stderr); return 1
    rows, mine = [], os.environ.get("POCKET_PY", "3.13")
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
        val = {"pid": d, "ppid": rest[1], "pgid": rest[2], "stat": rest[0].ljust(4), "state": rest[0].ljust(4), "ucomm": comm.ljust(16), "comm": args[0], "command": " ".join(args), "args": " ".join(args), "etime": "00:01", "time": "0:00.01", "cputime": "0:00.01", "utime": "0:00.01", "stime": "0:00.01", "tty": "??", "tt": "??", "user": "root", "ruser": "root", "uid": "0", "ruid": "0", "gid": "0", "group": "0", "start": "12:00PM", "rss": "1024", "vsz": "4096", "vsize": "4096", "%cpu": "0.0", "%mem": "0.0", "pcpu": "0.0", "pmem": "0.0", "lstart": "Thu Dec 24 00:00:00 2026", "ni": "0", "nice": "0", "pri": "31", "sess": "0"}
        rows.append([val.get(c, "-") if c != "command" or i == len(head) - 1 else val[c][:16] for i, (c, _) in enumerate(head)])      # a command that is not last gets 16 places
    left = {"stat", "state", "ucomm", "comm", "command", "args", "tty", "user", "ruser", "lstart", "wchan"}
    wide = [max([len(h), 5 * (c in ("pid", "ppid", "pgid", "uid")), *(len(r[i]) for r in rows)]) for i, (c, h) in enumerate(head)]
    out = [" ".join(x if c in left and i == len(head) - 1 else x.ljust(wide[i]) if c in left else x.rjust(wide[i]) for i, (x, (c, _)) in enumerate(zip(row, head)))
           for row in ([[h for _, h in head]] if any(h for _, h in head) else []) + rows]
    try: sys.stdout.write("\n".join(out) + ("\n" if out else ""))
    except BrokenPipeError: pass
    return 0 if rows else 1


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
    (root / "dev/pts").mkdir(); mount("-t", "devpts", "-o", "newinstance,ptmxmode=0666,mode=0620", "devpts", str(root / "dev/pts")); os.symlink("pts/ptmx", root / "dev/ptmx")   # terminals of its own: openpty works on a Mac
    for name, to in (("fd", "self/fd"), ("stdin", "self/fd/0"), ("stdout", "self/fd/1"), ("stderr", "self/fd/2")): os.symlink(f"{IN}/proc/{to}", root / "dev" / name)
    mine = Path.home() / ".gitconfig"                  # a cloud machine signs commits with a service that cannot see in here
    if mine.is_file():                                 # and a Mac runner signs none: this copy is the pocket's alone
        (pocket / "gitconfig").write_text(mine.read_text(encoding="utf-8", errors="replace") + "\n[commit]\n\tgpgsign = false\n", encoding="utf-8")
        mount("--bind", str(pocket / "gitconfig"), str(root / str(mine).lstrip("/")))
    # the tools: a layer over /usr/bin in which some are gone and some are BSD
    (pocket / "gnu").mkdir(); mount("--bind", "/usr/bin", str(pocket / "gnu"))
    over = pocket / "over"; (over / "up").mkdir(parents=True); (over / "work").mkdir()
    mount("-t", "overlay", "pocket", "-o", f"lowerdir=/usr/bin,upperdir={over}/up,workdir={over}/work", str(root / "usr/bin"))
    if not (root / "usr/sbin").is_symlink():
        (over / "sup").mkdir(); (over / "swork").mkdir()
        mount("-t", "overlay", "pocket", "-o", f"lowerdir=/usr/sbin,upperdir={over}/sup,workdir={over}/swork", str(root / "usr/sbin"))
    for name in MISSING:
        for d in ("usr/bin", "usr/sbin"): (root / d / name).unlink(missing_ok=True)
    for name, body in BSD.items():
        p = root / "usr/bin" / name; p.unlink(missing_ok=True); p.write_text(f"#!/bin/sh\nG={IN}/gnu\n{body}\n"); p.chmod(0o755)
    says = pocket / "says"; says.mkdir()               # for a second look (see try_selftest): a Python that says it runs on a Mac
    (says / "sitecustomize.py").write_text("import os, sys, sysconfig\nos.environ['_PYTHON_SYSCONFIGDATA_NAME'] = sysconfig._get_sysconfigdata_name()\nsys.platform = 'darwin'\n", encoding="utf-8")
    (says / "_scproxy.py").write_text("def _get_proxy_settings(): return {}\ndef _get_proxies(): return {}\n", encoding="utf-8")   # urllib asks a Mac's own module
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
    if os.environ.pop("POCKET_SAYS", ""): os.environ["PYTHONPATH"] = os.pathsep.join(x for x in (f"{IN}/says", os.environ.get("PYTHONPATH", "")) if x)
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
    # Python says `linux` in the pocket, so a test that asks "is this Linux?" is held to what only Linux has (run.cpu wants
    # /proc/meminfo there, and passed on the real Mac, 2026-12-31). One that passes once Python says `darwin` is no Mac trouble
    if plain.returncode == 0 and pocket(["python", *cmd[1:]], cwd=str(repo), env={**os.environ, "POCKET_SAYS": "darwin"}, **quiet).returncode == 0: return "ok", ""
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
CLAIMS += [("ps cuts no line", f"{shlex.quote(sys.executable)} -c {shlex.quote(PS)} {'x' * 300} MARK", 0, "pid=,ucomm=,command= whole\npid=,command= whole\npid=,args= whole\n-ww whole\n"),
    ("a command that is not last gets 16 places", "ps -o command=,pid= -p 1 | cut -c17 | tr -d '\\n'", 0, " "), ("no Linux names for ps columns", "ps -o cmd= -p 1", 1, None), ("ps axo", "ps axo pid= | grep -cx ' *1'", 0, "1\n"),
    ("every tool the pocket hides is missing", f"for t in {' '.join(MISSING)}; do command -v $t; done; true", 0, "")]
IN_G = 'here="$(mktemp -d)" && cd "$here" && printf "one two\\n" > g && mkdir d && '                              # a folder of its own with a file g (8 bytes) and a folder d
CLAIMS += [(cmd, IN_G + cmd, code, out) for cmd, code, out in (
    # what a Mac accepts: the pocket once refused each of these, and a selftest that used one would have been called Mac trouble
    ("sed -n -i '' p g; cat g", 0, "one two\n"), ("sed -Ei '' 's/(one)/1/' g; cat g", 0, "1 two\n"), ("sed -i -e s/one/1/ g; ls", 0, "d\ng\ng-e\n"),
    ("stat -f%z g", 0, "8\n"), ("stat -L -f '%z %N' g", 0, "8 g\n"), ("chmod 640 g; stat -f %Lp g", 0, "640\n"),
    ("date -u -r 0 +%Y", 0, "1970\n"), ("date -r 0 -u -v-1d +%F", 0, "1969-12-31\n"), ("date -v-1d -v-2H -u -r 100000 +%s", 0, "6400\n"), ("date -j -u -f %Y-%m-%dT%H:%M:%SZ 2020-01-02T03:04:05Z +%s", 0, "1577934245\n"),
    ("find -L . -name g", 0, "./g\n"), ("find -E . -regex '.*/(g)'", 0, "./g\n"), ("find . -perm +444 -name g", 0, "./g\n"), ("find -s . -name g", 0, "./g\n"),
    ("head --lines=1 g", 0, "one two\n"), ("head --bytes=3 g", 0, "one"), ("base64 -w0 < g", 0, "b25lIHR3bwo=\n"), ("base64 -i g", 0, "b25lIHR3bwo=\n"), ("printf aGk= | base64 -D", 0, "hi"),
    ("du -Ak g", 0, "1\tg\n"), ("du -s g d | cut -f2", 0, "g\nd\n"), ("mktemp -t foo > t; grep -c 'foo[.]' t", 0, "1\n"), ("mkdir bar; du -a bar | cut -f2", 0, "bar\n"), ("mkdir r; ln g r/h; ls r", 0, "h\n"),
    ("md5sum g", 0, "d93a8e472924b95f416914d2fe376747  g\n"), ("sha256sum g > S; sha256sum -c S", 0, "g: OK\n"),
    # what it refuses, seen on the same Mac
    ("sed --quiet p g", 1, None), ("stat --format=%s g", 1, None), ("date --iso-8601", 1, None), ("find -name g", 1, None), ("find . -printf x", 1, None), ("find . -executable", 1, None), ("head -n -1 g", 1, None), ("head --quiet g", 1, None),
    ("base64 g", 64, None), ("ln -sr g h", 1, None), ("du -b g", 64, None), ("du --bytes g", 64, None), ("mktemp --suffix=.x", 1, None), ("ps --no-headers -p 1", 1, None),
    ("cp -t d g", 64, None), ("cp -u g h", 64, None), ("cp --preserve=mode g h", 64, None), ("mv -t d g", 64, None), ("mv -T g h", 64, None), ("rm --force nosuch", 64, None), ("mkdir --parents a/b", 64, None), ("chmod --reference=g d", 1, None),
    ("cat -A g", 1, None), ("cat --number g", 1, None), ("tee --append h < g", 1, None), ("tr --delete a < g", 1, None), ("cut --delimiter=' ' -f1 g", 1, None), ("realpath -m nosuch", 1, None), ("realpath --relative-to=. g", 1, None), ("readlink -e g", 1, None),
    ("touch -d '1 day ago' h", 1, None), ("touch -d 2020-01-01 h", 1, None), ("touch -d @0 h", 1, None), ("touch -d '2020-01-01 10:00' h", 1, None), ("touch --date=2020-01-01 h", 1, None), ("echo a | xargs -d '\\n' echo", 1, None),
    ("ls --group-directories-first", 1, None), ("ls --time-style=full-iso g", 1, None), ("tar -cf x.tar --transform s/g/h/ g", 1, None), ("expr length abc", 2, None), ("wc --lines g", 1, None), ("hostname -I", 1, None), ("sed -s p g", 1, None), ("sed -z s/a/b/ g", 1, None),
    ("find . -perm /111 -name d", 1, None), ("find . -xtype f", 1, None), ("find . -daystart -name g", 1, None), ("head -n 0 g", 1, None), ("head -q -n1 g g", 1, None), ("ps -C sh", 1, None),
    # and the neighbours of those that it takes, so that a refusal above does not spread
    ("cp -r d e; cp -a g h; cp -n g h; mv -f h i; ls", 0, "d\ne\ng\ni\n"), ("cp -- g h; mv -- h i; rm -f -- nosuch; cat -n g | wc -l", 0, "       1\n"), ("touch -d '2020-01-01 00:00:00' h; touch -d 2020-01-01T00:00:00Z h; touch -t 202001010000 h; ls", 0, "d\ng\nh\n"),
    ("printf '' | xargs echo hi", 0, ""), ("echo a | xargs -I{} echo {}", 0, "a\n"), ("cut -d' ' -f1 g | tr -d e", 0, "on\n"), ("readlink -f g | grep -c /g", 0, "1\n"), ("ls --color=never g", 0, "g\n"), ("tar -cf x.tar --exclude=f g; tar -tf x.tar", 0, "g\n"), ("expr abc : 'a.*'", 0, "3\n"))]


def selftest() -> int:
    mac = sys.platform == "darwin"
    if not mac and (not sys.platform.startswith("linux") or pocket(["true"], capture_output=True).returncode):
        print("pocketmacGHM: NOT TRIED here: it needs Linux and mount namespaces (root, or user namespaces allowed)")
        return 0
    ask = subprocess.run if mac else pocket
    bad = 0
    for k in [k for k in os.environ if k.startswith("GIT_")]: del os.environ[k]      # run by a commit's gate, git's GIT_DIR names the real repository: the two commits below landed on its branch
    for name, cmd, code, out in CLAIMS:
        r = ask(["sh", "-c", cmd], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        good = (r.returncode == code or (code == 127 and r.returncode in (1, 127))) and (out is None or r.stdout == out); bad += not good
        print(("ok   " if good else "FAIL ") + name + ("" if good else f": exit {r.returncode}, {r.stdout!r} {r.stderr[-200:]!r}"))
    if mac:
        print("pocketmacGHM selftest OK: this Mac does what the pocket says one does" if not bad else f"pocketmacGHM selftest FAILED: a real Mac does {bad} thing(s) the pocket gets wrong: mend the pocket, not the Mac")
        return 1 if bad else 0
    with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:              # not under /tmp: the pocket has its own
        repo = Path(tmp).resolve(); (repo / "piece").mkdir(); git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/nonexistent", *a], check=True, capture_output=True)  # noqa: E731
        head = "import os, sys\ndef selftest():\n    return "
        for name, code in (("fine.py", "0"), ("maconly.py", "int(not os.path.exists('/proc'))"), ("red.py", "1"), ("asks.py", "int(sys.platform == 'linux' and not os.path.exists('/proc'))"), ("piece/install.py", "0"), ("piece/part.py", "0"), ("old.py", "0")):
            (repo / name).write_text(head + code + "\nsys.exit(selftest())\n", encoding="utf-8")
        (repo / "plain.py").write_text("x = 1\n", encoding="utf-8")
        words = [try_selftest(repo / f, repo)[0] for f in ("fine.py", "maconly.py", "red.py", "asks.py")]
        git("init", "-q"); git("add", "."); git("commit", "-qm", "a"); base = touched(repo)
        for name in ("piece/part.py", "plain.py", "maconly.py"): (repo / name).write_text((repo / name).read_text(encoding="utf-8") + "# more\n", encoding="utf-8")
        edited = [p.relative_to(repo).as_posix() for p in touched(repo)]; git("add", "."); git("commit", "-qm", "b"); (repo / "new.py").write_text(head + "0\n", encoding="utf-8")
        since = [p.relative_to(repo).as_posix() for p in touched(repo, "HEAD~1")]
    for good, name, got in ((words == ["ok", "MAC ONLY", "RED HERE TOO", "ok"], "three verdicts, and no alarm over a test that asks for Linux", words), (base == [], "nothing touched", base), (edited == ["maconly.py", "piece/install.py", "piece/part.py"], "an edited piece is tried whole", edited),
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
