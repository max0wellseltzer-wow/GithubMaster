"""Asks this machine what it does. The same list is asked of the pocket and of a real Mac, and the two answers are compared."""
import json, os, pty, shutil, subprocess, sys, tempfile, time
MISSING = "timeout setsid flock nproc tac md5sum sha1sum sha224sum sha256sum sha384sum sha512sum shuf numfmt ionice chrt taskset lscpu free ss ip systemctl journalctl strace ltrace lsb_release apt-get apt dpkg getent runuser".split()
ALSO = "realpath readlink shasum md5 seq truncate jq rg gsed gdate gtimeout ggrep gtar python python3 bash zsh pgrep pkill lsof script sw_vers perl column tree watch wget curl node npm gh".split()
HOME = os.getcwd(); D = tempfile.mkdtemp(); os.chdir(D)
open("f", "w").write("a\nb\nabc\n"); open("g", "w").write("one two\n"); os.mkdir("d"); open("d/x", "w").write("x" * 3000)
SH = r"""
sed -i s/a/b/ f
sed -i '' s/z/y/ f
sed -i.bak s/z/y/ f
sed -i -e s/z/y/ f; ls f*; rm -f f-e
sed -r 's/(a)/<\1>/' g
sed -E 's/(o)/<\1>/' g
sed -n -i '' p f
sed --version
sed --expression=s/a/b/ f
sed 's/a/x\ny/' f
sed 's/a\|b/X/' f
sed 's/\bone\b/X/' g
sed 's/\w/X/' g
sed '1a hello' f
sed '$!d' f
sed 's/A/X/I' f
sed -s p g
sed -u p g
sed -z s/a/b/ g
stat -c %s f
stat --format=%s f
stat --printf=%s f
stat -f %z f
stat -f %m f | tr 0-9 9
stat -f %Lp f
stat -f %OLp f
stat -f %N f
stat -f '%z %N' f
stat -f%z f
stat -L -f %z f
stat -f %Su f | wc -c | tr -d ' ' >/dev/null; echo $?
date -d yesterday
date --date=yesterday
date -d @0
date -u -d @0 +%Y
date --iso-8601
date -u -r 0 +%Y
date -r f +%Y
TZ=UTC date -r 0 +%Y
date -v-1d +%Y >/dev/null
date -j -f %Y-%m-%d 2020-01-02 +%Y
date -Iseconds | tr 0-9 9
date -u +%Y-%m-%dT%H:%M:%SZ | tr 0-9 9
date +%s%N | tr 0-9 9
date +%N | tr 0-9 9
date -R | wc -c
date --utc
echo a | grep -P a
echo a | grep -oP a
echo a | grep -oE a
echo a | grep -nP a
echo a | grep -Pq a
echo a | grep --perl-regexp a
echo ab | grep -o a
echo ab | grep --only-matching a
grep -rn --include='*' one g
grep -rl --exclude-dir=d a .
grep -c a f
echo 'a b' | grep '\bb'
echo 'a b' | grep '\w b'
echo ab | grep 'a\|z'
echo a | grep -E 'a{1,}'
echo 'a+' | grep 'a\+'
grep --color=never a f
grep -z a f | tr '\0' 0
grep -m1 a f
grep -A1 a f
grep --version | head -1 | cut -c1-20
grep -F -x a f
grep -H a f
grep -Z -l a f | tr '\0' 0
find
find -name f
find . -maxdepth 1 -name f
find . -name f -printf '%f\n'
find . -name f -print0 | tr '\0' 0
find . -regextype posix-extended -regex '.*f'
find . -executable
find . -type f -executable
find . -readable -name f
find . -writable -name f
find -E . -regex '.*(f)'
find . -name f -delete; echo a > f
find . -mmin -5 -name g
find . -newermt 2020-01-01 -name g
find . -name g -exec echo {} +
find . -perm /111 -name d
find . -perm +111 -name d
find . -size +1k -type f
find d -empty
find . -quit
find . -iname G
find . -name g -ls >/dev/null
find -L . -name g
find -H . -name g
find -P . -name g
find -O2 . -name g
find ./ -name g
find . -maxdepth 1 -not -name f -name g
find . -path './d/*'
find . -wholename './g'
find . -samefile g
find . -name g -true
head -n -1 g
head -n-1 g
head -c -1 g
head -c-1 g
head -n 1 g
head -1 g
head -c 3 g
head -n1 g
head -c3 g
head -q -n1 g g
head --lines=1 g
head -c 1k d/x | wc -c
head -n 0 g
tail -n 1 g
tail -n +1 g
tail -1 g
tail -c 3 g
tail --lines=1 g
base64 -w0 d/x | cut -c1-20
base64 -w 0 < g
base64 --wrap=0 g
base64 < d/x | wc -l
base64 d/x | wc -l
base64 -i g
base64 g
printf aGk= | base64 -d
printf aGk= | base64 -D
printf aGk= | base64 --decode
base64 -b 20 < g
echo hi | base64 -
wc -l g
wc -l < g
wc g
wc -c g
wc -w g f
wc -l g f
wc -lc g
wc --lines g
wc -m < g
wc -L < g
printf 'a\nb\n' | wc -l
printf '' | wc -c
printf x | wc
ln -r -s g l1; ls -l l1 | sed 's/.*l1/l1/'
ln -sr g l2; ls -l l2 | sed 's/.*l2/l2/'
ln -s g l3; readlink l3
ln -sf g l3
ln -sfn d l4
ln -snf d l4
ln -sfT d l5
ln --symbolic g l6
ln -s --relative g l7
du -b g
du -sb g
du -s g | cut -f2
du -sh g | cut -f2
du --max-depth=1 . >/dev/null
du -d1 . >/dev/null
du -k g | cut -f2
du --apparent-size g
du -A g
readlink -f g | sed 's,.*/,,'
readlink -e g | sed 's,.*/,,'
realpath g | sed 's,.*/,,'
realpath --relative-to=. g
realpath -m nosuch
sort -V f >/dev/null
sort -h f >/dev/null
sort -R f >/dev/null
sort -z f | tr '\0' 0 >/dev/null
sort -u f
sort --version-sort f >/dev/null
printf '' | xargs -r echo hi
printf '' | xargs echo hi
echo a | xargs -d '\n' echo
echo a | xargs -I{} echo {}
printf 'a\0b' | xargs -0 echo
touch -d '1 day ago' t1
touch -d 2020-01-01T00:00:00 t2
touch -d 2020-01-01 t2
touch -d @0 t2
touch -t 202001010000 t3
touch --date=2020-01-01 t4
mktemp -d >/dev/null
mktemp --suffix=.x
mktemp -t foo >/dev/null
mktemp foo.XXXX >/dev/null
mktemp foo.XXXX.txt | sed 's/foo\..*/foo/'
mktemp -p . >/dev/null
cp -a g g2
cp --preserve=mode g g3
cp -r d d2
cp -t d g
cp -u g g4
cp -n g g4
cp --reflink=auto g g5
mv -t d g2
mv -n g3 g6
mv -T g4 g7
rm --force nosuch
rm -rf --preserve-root nosuch
mkdir --parents a/b
mkdir -p a/b
ls --color=never g
ls -1 --group-directories-first d
ls -v d
ls --time-style=full-iso g
cut --delimiter=' ' -f1 g
cut -d' ' -f1 --output-delimiter=, g
cut -c1-3 g
tr --delete a < f
paste -sd, f
paste -sd,
seq 3
seq -s, 3
seq -w 8 10
truncate -s 3 g
truncate -s 0 zz
chmod --reference=f g
chmod u+x,g-w f
cat -A g
cat -e g
cat -n g
cat -v g
cat --number g
tee --append zz < g
uname -s
uname -o
uname -m
uname -r | cut -d. -f1
hostname -f >/dev/null
hostname -I
id -u >/dev/null
whoami >/dev/null
env -i echo a
env -u X echo a
env -S 'echo a'
env --ignore-environment echo a
env -C d pwd | sed 's,.*/,,'
sleep 0.01
sleep 1ms
kill -l >/dev/null
tar --version | cut -c1-6
tar -cf x.tar --transform 's/g/h/' g
tar -cf x.tar --exclude=f g
tar -czf x.tgz g && tar -tzf x.tgz
tar --wildcards -tf x.tar g
diff --color=never f f
diff -u f g >/dev/null
diff --strip-trailing-cr f f
cmp -s f f
cmp --silent f f
awk 'BEGIN{print length("abc")}'
awk 'BEGIN{print gensub("a","b","g","aa")}'
awk 'BEGIN{print strftime("%Y")}' >/dev/null
awk --version | cut -c1-3
awk 'BEGIN{print toupper("a")}'
awk 'BEGIN{print substr("hello",0,2)}'
perl -e 'print 1'
nl g
fold -w 3 g
expr length abc
expr abc : 'a.*'
printf '%q\n' 'a b'
echo -e 'a\tb'
echo -n a
bash -c 'echo ${BASH_VERSINFO[0]}'
bash -c 'declare -A x; echo ok'
bash -c 'x=Ab; echo ${x,,}'
bash -c 'mapfile -t a < f; echo ${#a[@]}'
bash -c 'printf "%(%Y)T" -1' >/dev/null
bash -c 'cat <(echo hi)'
bash -c 'set -u; a=(); echo "${a[@]}"'
bash -c 'wait -n'
bash -c 'echo ${EPOCHSECONDS:-none}' | tr 0-9 9
sh -c 'echo $0'
sh -c '[[ a == a ]] && echo yes'
sh -c 'cat <(echo hi)'
sh -c 'x=(1 2); echo ${x[1]}'
sh -c 'echo a &>/dev/null; echo b'
[ ! -e /proc ]; echo $?
[ -e /dev/shm ]; echo $?
[ -e /dev/full ]; echo $?
[ -e /dev/fd/0 ]; echo $?
[ -e /etc/os-release ]; echo $?
[ -e /etc/shadow ]; echo $?
[ -e /etc/passwd ]; echo $?
[ -e /usr/bin/env ]; echo $?
[ -e /bin/bash ]; echo $?
[ -e /bin/true ]; echo $?
[ -e /usr/bin/true ]; echo $?
[ -e /opt/homebrew/bin/bash ]; echo $?
[ -e /home ]; echo $?
[ -e /root ]; echo $?
touch Case; [ -e case ]; echo $?
cd /tmp && pwd -P
cd /var/tmp && pwd -P
cd /etc && pwd -P
ls -ld /tmp | sed 's/.*tmp ->/->/'
pgrep -f nosuchthing_$$x
pgrep -x launchd
ps --version
ps -ef | head -1
ps aux | head -1
ps -ax | head -1
ps -A -o pid,comm | head -1
ps -A -o pid= | head -1 | tr -d ' ' | tr 0-9 9 | cut -c1
ps -o pid,ppid,pgid,stat,etime -p $$ | head -1
ps -o etimes= -p $$
ps -o cmd= -p $$
ps -o comm= -p $$
ps -o ucomm= -p $$
ps -o command= -p $$
ps -o args= -p $$
ps -o lstart= -p $$ | tr 0-9 9 | cut -c1-3 | wc -c
ps -o sid= -p $$
ps -o nlwp= -p $$
ps -o wchan= -p $$ >/dev/null
ps -o rss=,vsz= -p $$ >/dev/null
ps -o start= -p $$ >/dev/null
ps -o user= -p $$ >/dev/null
ps -p 99999999
ps -C sh
ps --no-headers -p $$
ps -o pid= --ppid 1
ps -T
ps -L >/dev/null
ps -u $(id -u) >/dev/null
ps -p $$,1 -o pid= | wc -l
ps -p $$ -p 1 -o pid= | wc -l
ps -E -p $$ >/dev/null
ps eww -o command= -p $$ >/dev/null
(sleep 0.05 & echo $!) > orphan; sleep 0.5; kill -0 $(cat orphan)
ulimit -n
python -c 'import sys;print(sys.platform)'
python -c 'import os;print(os.path.basename(os.path.realpath(__import__("tempfile").gettempdir())))'
python -c 'import os,signal;print(hasattr(os,"sched_getaffinity"),hasattr(signal,"SIGPWR"),hasattr(os,"memfd_create"),hasattr(os,"setresuid"),hasattr(os,"O_TMPFILE"))'
python -c 'import multiprocessing as m;print(m.get_start_method())'
python -c 'import os;open("x_\u00e9","w");print([ascii(x) for x in os.listdir(".") if x.startswith("x_")])'
python -c 'import os;os.rename("d","d9")'
""".strip().splitlines()
def go(cmd, **k):
    try: r = subprocess.run(["sh", "-c", cmd], capture_output=True, stdin=subprocess.DEVNULL, timeout=20, **k); return [r.returncode, r.stdout.decode("utf-8", "replace")[:300], r.stderr.decode("utf-8", "replace")[:160]]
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
