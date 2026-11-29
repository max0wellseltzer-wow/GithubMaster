"""Same phrase, different numbers, different files. Usage: clash.py FOLDER [MIN] | clash.py selftest"""
import collections as C, pathlib, re, sys, tempfile
PAT = re.compile(r"\b([a-z]{4,} [a-z]{4,} [a-z]{3,}) (?:is |of |at |to |was |were )?(\d[\d,.]*)", re.I)
def clash(folder, min_files=2):
    seen = C.defaultdict(lambda: C.defaultdict(set))
    for f in pathlib.Path(folder).rglob("*.md"):
        if "_archive" in f.parts or "texts" in f.parts:
            continue
        for phrase, num in PAT.findall(f.read_text(encoding="utf8", errors="replace")):
            seen[phrase.lower()][num.rstrip(".,")].add(f.name)
    out = []
    for phrase, nums in seen.items():
        files = set().union(*nums.values())
        if len(nums) > 1 and len(files) >= min_files:
            out.append((phrase, {k: sorted(v)[:2] for k, v in nums.items()}))
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.md").write_text("the machine total memory is 4 here")
    (d / "b.md").write_text("the machine total memory is 8 here")
    (d / "c.md").write_text("some other phrase here is 9")
    r = clash(d)
    assert len(r) == 1 and r[0][0] == "machine total memory"
    print("selftest passed")
else:
    r = clash(a[0], int(a[1]) if len(a) > 1 else 2)
    print(len(r), "candidates")
    for p, n in r[:25]:
        print(str((p, n)).encode("ascii", "replace").decode()[:190])
