"""What changed since a date. Usage: bdiff.py PATH SINCE | bdiff.py selftest"""
import collections as C, subprocess, sys
def parse(text, prefix):
    files = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("commit ")]
    tops = C.Counter(f[len(prefix):].lstrip("/").split("/")[0] for f in files)
    return C.Counter(files), tops
a = sys.argv[1:]
if a == ["selftest"]:
    f, t = parse("commit 1\nbrain/a/x.md\nbrain/a/x.md\ncommit 2\nbrain/b.md\n", "brain")
    assert f["brain/a/x.md"] == 2 and t["a"] == 2 and t["b.md"] == 1
    print("selftest passed")
else:
    o = subprocess.run(["git", "log", f"--since={a[1]}", "--name-only", "--format=commit %h", "--", a[0]], capture_output=True, text=True, encoding="utf8").stdout
    f, t = parse(o, a[0])
    print(o.count("commit "), "commits;", len(f), "files")
    print("by folder:", t.most_common(10))
    print("most changed:", f.most_common(8))
