"""Asks this machine what it does. The same list is asked of the pocket and of a real Mac, and the two answers are compared."""
import json, os, pty, shutil, subprocess, sys, tempfile, time
MISSING = "timeout setsid flock nproc tac md5sum sha1sum sha224sum sha256sum sha384sum sha512sum shuf numfmt ionice chrt taskset lscpu free ss ip systemctl journalctl strace ltrace lsb_release apt-get apt dpkg getent runuser".split()
ALSO = "realpath readlink shasum md5 seq truncate jq rg gsed gdate gtimeout ggrep gtar python python3 bash zsh pgrep pkill lsof script sw_vers perl column tree watch wget curl node npm gh".split()
HOME = os.getcwd(); D = tempfile.mkdtemp(); os.chdir(D)
open("f", "w").write("a\nb\nabc\n"); open("g", "w").write("one two\n"); os.mkdir("d"); open("d/x", "w").write("x" * 3000)
SH = r"""
base64 --wrap=0 < g
base64 -w0 < g
base64 -w 10 < d/x | wc -l
base64 --break=20 < g
base64 --input=g
base64 -h
base64 --help
printf 'aGk=\n' | base64 -di
sed -Ei '' 's/(z)/y/' f; ls f*
sed -ni '' p f; cat f
sed -i '' -e s/a/c/ f; cat f
sed -i '' -E -e 's/(c)/a/' f; cat f
sed -i'' s/a/b/ f; ls f*
sed -e s/a/b/ -i '' f; ls f*
sed --help
sed --quiet p f
sed --regexp-extended p f
sed --in-place s/a/b/ f
head --bytes=3 g
head --lines 1 g
head --lines=-1 g
head --help
head -n +1 g
head --quiet g
stat -Lf %z g
stat -f '%HT %a %c %l %d' g | tr 0-9 9
stat -f '%Sp %p %A' g
stat -f '%Sm' -t %Y g
stat -f %Sm g | wc -c
stat -n -f %z g
stat -x g | head -1
stat -s g | cut -c1-6
stat -qf %z nosuch
stat --help
stat g | wc -w
stat -f '%m' -L g | tr 0-9 9
stat -f %B g | tr 0-9 9
stat -f %T d
stat -f '%Dp %Mp%Lp %Fm' g | tr 0-9 9
date -ur 0 +%Y
date -u -v+1d -r 0 +%d
date -r 0 -u +%H
date -r 0 -u -v-1d +%F
date -jf %Y-%m-%d 2020-01-02 +%m
date -j -u -f '%Y-%m-%dT%H:%M:%SZ' 2020-01-02T03:04:05Z +%s
date -j -u -f '%Y-%m-%d %H:%M:%S' '2020-01-02 03:04:05' +%s
date -v -1d +%Y >/dev/null
date -v-1d -v-2H -u -r 100000 +%s
date -v1d -u -r 5000000 +%F
date -v+1m -u -r 0 +%F
date -v-1y -u -r 0 +%F
date -v+1w -u -r 0 +%F
date -v+90M -u -r 0 +%T
date -v+90S -u -r 0 +%T
date -j +%Y >/dev/null
date -j 010203042020 +%Y
date -Idate | tr 0-9 9
date -I | tr 0-9 9
date --help
date --rfc-3339=seconds
date -r f +%s | tr 0-9 9
find -s . -name g
find -x . -name g
find -d . -name g
find -X . -name g
find -LE . -name g
find -f . -name g
find . -perm +444 -name g
find . -perm -444 -name g
find . -regex './g'
find . -maxdepth 1 -type f -name 'g' -size -2
find . -newer f -name g
find . -mtime -1 -name g
find . -printf x
find . -executable -name d
find . -readable -name d
find . -writable -name d
find --version
find --help
find . -daystart -name g
find . -xtype f -name g
find . -name g -print -quit
find . -name g -execdir echo {} ';'
find . -name g -exec echo {} ';'
find . -empty -name g
find . -not -path './d/*' -name g
find . '(' -name g -o -name h ')'
find d g -name x
du -Ak g
du -ks g | cut -f2
du --help
du --bytes g
du -c g | tail -1 | cut -f2
du -a d | wc -l
du --summarize g
du -s --apparent-size g
grep -P a f
grep --help
grep --line-number one g
grep --recursive one g
grep --null -l one g | tr '\0' 0
grep --exclude=x -r one .
grep --no-messages one g
grep --include=g -r one .
grep -R one g
grep --quiet one g
grep --count one g
grep --extended-regexp 'one|x' g
grep -E '\d' g
grep -w one g
grep -oE '[a-z]+' g
grep --ignore-case ONE g
grep --max-count=1 one g
grep --files-with-matches one g
grep -y ONE g
grep -T one g
grep --line-buffered one g
wc --help
wc -l --files0-from=g
ln --help
ln -srf g l9
ln -rs g l9
ln -fs g l9; readlink l9
ln -sv g l10
md5sum g
md5sum < g
sha256sum g | cut -c1-9
sha256sum g > S; sha256sum -c S
sha256sum --check S
sha256sum --quiet -c S
sha256sum --status -c S
sha256sum -b g | cut -c60-
sha256sum --tag g | cut -c1-12
sha256sum --version
printf x | sha256sum
printf x | sha1sum -
sha512sum g d/x | wc -l
mktemp -d -t foo | sed 's/.*foo/foo/' | wc -c
mktemp -t foo | sed 's/.*foo/foo/;s/[A-Za-z0-9]*$//'
mktemp -d -t foo.XXXX | sed 's/.*foo/foo/;s/[A-Za-z0-9]*$/=/'
mktemp -t foo.XXXXXX | sed 's/.*foo\.//' | wc -c
mktemp -td foo
mktemp -u >/dev/null
mktemp -q nosuchdir/x.XXX
mktemp --directory >/dev/null
mktemp -d -p "$TMPDIR" foo.XXXX | sed 's/.*foo/foo/;s/[A-Za-z0-9]*$/=/'
mktemp --tmpdir foo.XXX >/dev/null
mktemp XXX >/dev/null
mktemp -d foo
readlink -f nosuch | sed 's,.*/,,'
readlink -f nosuch/x
readlink -m nosuch
readlink -e g
readlink -n -f g | wc -l
touch -d 2020-01-01T00:00:00Z t2
touch -d '2020-01-01 00:00:00' t2
touch -r g t8
ps -o cmd= -p $$ | tr '\n' ' '
ps -xo pid=,args= | wc -c >/dev/null
ps -eo pid= | wc -l >/dev/null
ps -axww -o pid= >/dev/null
ps axo pid= >/dev/null
ps axww -o pid= >/dev/null
ps -ef >/dev/null
ps -efww >/dev/null
ps -aux >/dev/null
ps auxww >/dev/null
ps -p 1 -ww -o pid=
ps -ww -p 1 -o pid= -o ppid=
ps -p1 -opid=
ps -g 1 -o pid= >/dev/null
ps -G 0 -o pid= >/dev/null
ps -t ttys000 -o pid=
ps -U root -o pid= >/dev/null
ps -o pid= -p 1 1
ps 1 >/dev/null
ps -o pid= 1
ps -M >/dev/null
ps -j -p 1 | head -1
ps -l -p 1 | head -1
ps -v -p 1 | head -1
ps -f -p 1 | head -1
ps u -p 1 | head -1
ps -r -A -o pid= >/dev/null
ps -m -A -o pid= >/dev/null
ps -c -A -o command= -p 1
ps -O ppid -p 1 | head -1
ps -o 'pid=P I D' -p 1
ps -o pid=X,ppid=Y -p 1
ps -o etime= -p 1 | tr 0-9 9 | wc -w
ps -o time= -p 1 | wc -w
ps -o state= -p 1
ps -o tty= -p 1
ps -o %mem= -p 1 | wc -w
ps -o nice= -p 1
ps -o pri= -p 1
ps -o uid= -p 1
ps -o ruser= -p 1
ps -o group= -p 1
ps -o sess= -p 1
ps -o tpgid= -p 1
ps -o utime= -p 1 | wc -w
ps -o stime= -p 1 | wc -w
ps -o thcount= -p 1
ps -o psr= -p 1
ps -o euid= -p 1
ps -o exe= -p 1
ps -o size= -p 1
ps -L
cat f nosuch
timeout 1 true
xargs --version
sort --version | head -1
which sort sed grep find stat date head base64 wc ln du ps mktemp tar awk git diff | tr '\n' ' '
""".strip().splitlines()
def go(cmd, **k):
    try: r = subprocess.run(["sh", "-c", cmd], capture_output=True, stdin=subprocess.DEVNULL, timeout=20, **k); return [r.returncode, r.stdout.decode("utf-8", "replace")[:2500], r.stderr.decode("utf-8", "replace")[:900]]
    except subprocess.TimeoutExpired: return ["hung", "", ""]
out = {"which " + t: [0 if shutil.which(t) else 1, shutil.which(t) or "", ""] for t in MISSING + ALSO}
for c in SH: out[c] = go(c)
# ps and widths: my own line, with a long tail, under every way of starting it
long = [sys.executable, "-c", "import time;time.sleep(60)"] + ["x" * 40] * 8 + ["MARK"]
p = subprocess.Popen(long); time.sleep(1)
def ask_width(name, args, env=None, tty=False, **k):
    row = "ps width: " + name; whole_env = {a: b for a, b in {**os.environ, **(env or {})}.items() if b is not None}
    try:
        if tty:
            import fcntl, struct, termios
            _, s = pty.openpty()
            if tty > 1: fcntl.ioctl(s, termios.TIOCSWINSZ, struct.pack("HHHH", 24, tty, 0, 0))
            k = {"stdin": s, "stderr": s, **k}
        said = subprocess.run(["ps", *args, "-p", str(p.pid)], stdout=subprocess.PIPE, env=whole_env, **k)
        last = (said.stdout.decode("utf-8", "replace").splitlines() or [""])[-1]
        out[row] = [said.returncode, f"{len(last)} {'whole' if 'MARK' in last else 'cut'}", last[:200]]
    except OSError as e: out[row] = [1, repr(e), ""]
N = subprocess.DEVNULL; P = subprocess.PIPE
for cols in ("pid=,ucomm=,command=", "pid=,command=", "pid=,args=", "command=", "args=", "pid=,command=,ucomm="):
    ask_width(f"{cols} no tty", ["-o", cols], stdin=N, stderr=P); ask_width(f"{cols} no tty -w", ["-w", "-o", cols], stdin=N, stderr=P); ask_width(f"{cols} no tty -ww", ["-ww", "-o", cols], stdin=N, stderr=P)
    ask_width(f"{cols} tty 80", ["-o", cols], tty=80); ask_width(f"{cols} tty 0", ["-o", cols], tty=1); ask_width(f"{cols} tty 80 stdin only", ["-o", cols], tty=80, stderr=P)
for env in ({"COLUMNS": "80"}, {"COLUMNS": "200"}, {"COLUMNS": ""}, {"COLUMNS": None, "TERM": None}, {"TERM": "dumb"}, {"TERM": "xterm"}): ask_width(f"command= no tty {env}", ["-o", "pid=,command="], env=env, stdin=N, stderr=P)
ask_width("COLUMNS=80 args", ["-o", "pid=,args="], env={"COLUMNS": "80"}, stdin=N, stderr=P); ask_width("plain -A like", [], stdin=N, stderr=P); ask_width("-f", ["-f"], stdin=N, stderr=P); ask_width("u", ["-u" if 0 else "u"], stdin=N, stderr=P)
p.kill(); p.wait()
out["env"] = [0, json.dumps({k: os.environ.get(k) for k in ("COLUMNS", "TERM", "TMPDIR", "PATH", "SHELL", "LANG", "LC_ALL")}), sys.version]
os.chdir(HOME); shutil.rmtree(D, ignore_errors=True)
json.dump(out, open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.stdout, indent=0)
