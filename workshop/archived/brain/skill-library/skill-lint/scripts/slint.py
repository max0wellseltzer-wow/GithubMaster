"""Lint skills. Usage: slint.py [LIB] [--names A,B] | slint.py selftest"""
import collections as C, pathlib, re, sys, tempfile
def lint_one(d):
    t = (d / "SKILL.md").read_text(encoding="utf8", errors="replace")
    head = t.split("---")[1] if t.startswith("---") and t.count("---") >= 2 else ""
    name = re.search(r"^name:\s*(.+)$", head, re.M)
    desc = re.search(r"^description:\s*(.+)$", head, re.M)
    out = []
    if not name or name.group(1).strip() != d.name:
        out.append("name differs from folder")
    if not desc:
        out.append("no description")
    else:
        v = desc.group(1)
        if len(v) < 40:
            out.append("description too short")
        if len(v) > 1024:
            out.append("description over 1024 chars")
        if not re.search(r"\b(use|when|before|after)\b", v, re.I):
            out.append("description doesn't say when to use it")
    for rel in re.findall(r"\bscripts/[A-Za-z0-9_.-]+", t):
        if not (d / rel).exists():
            out.append(f"names missing {rel}")
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp()) / "x"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: y\ndescription: short\n---\nrun scripts/z.py\n")
    r = lint_one(d)
    assert len(r) == 4
    print("selftest passed")
else:
    names = a[a.index("--names") + 1].split(",") if "--names" in a else None
    lib = pathlib.Path(next((x for x in a if not x.startswith("--") and x != (",".join(names) if names else "")), "C:/Autotrade/skill-library"))
    bad, n = C.Counter(), 0
    for d in sorted(lib.iterdir()):
        if (d / "SKILL.md").exists() and (not names or d.name in names):
            n += 1
            for x in lint_one(d):
                bad[re.sub(r"scripts/.*", "scripts/...", x)] += 1
                if names:
                    print(d.name, x)
    print(n, "skills checked;", dict(bad) or "clean")
