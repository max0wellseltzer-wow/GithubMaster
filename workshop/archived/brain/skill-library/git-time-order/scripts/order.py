"""First-commit order of two files. Usage: order.py EARLIER LATER | order.py selftest"""
import os, subprocess, sys, tempfile
def first(path, cwd=None):
    # The last line is the oldest commit at this path. --follow is left out on purpose: its copy detection can date a new
    # file by an older look-alike, making a plan seem earlier than it was. A renamed file therefore dates from its rename.
    o = subprocess.run(["git", "log", "--format=%ct %h", "--", path], capture_output=True, text=True, cwd=cwd).stdout.split("\n")
    o = [x for x in o if x.strip()]
    return (int(o[-1].split()[0]), o[-1].split()[1]) if o else None
a = sys.argv[1:]
if a == ["selftest"]:
    d = tempfile.mkdtemp()
    def g(*x, **e):
        subprocess.run(["git", *x], cwd=d, capture_output=True, env={**os.environ, **e})
    g("init")
    g("config", "user.email", "t@t")
    g("config", "user.name", "t")
    for n, when in (("a", "2020-01-01T00:00:00"), ("b", "2021-01-01T00:00:00")):
        open(os.path.join(d, n), "w").write("x")
        g("add", n)
        g("commit", "-m", n, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    assert first("a", d)[0] < first("b", d)[0] and first("zz", d) is None
    print("selftest passed")
else:
    x, y = first(a[0]), first(a[1])
    if not x or not y:
        print("CANNOT TELL: a file was never committed", x, y)
    else:
        print(("IN ORDER" if x[0] < y[0] else "OUT OF ORDER"), x[1], y[1], f"{(y[0] - x[0]) / 3600:.1f} h apart")
