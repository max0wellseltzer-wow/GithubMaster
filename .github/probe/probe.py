"""TEMPORARY Windows probe for the 5 failing selftests; removed before the PR is ready."""
import importlib.util, json, os, subprocess, sys, tempfile, traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
L = REPO / "loadout"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def outer():
    sys.path.insert(0, str(REPO / "workshop" / "bench"))
    sys.path.insert(0, str(L))
    import benchGHM, settings_merge

    def work():
        env = settings_merge.hostile(Path(tempfile.mkdtemp(prefix="ghm-machine-")), dict(os.environ))
        env["TMPDIR"] = tempfile.mkdtemp(prefix="tmp dir ")
        for case in ("pastecap", "reader", "dupe", "doctor"):
            print(f"===== {case}", flush=True)
            subprocess.run([sys.executable, "-B", __file__, case], env=env, stdin=subprocess.DEVNULL)
        for rel in ("doctorGHM.py", "kits/find/recall/recall.dupe/dupe.py", "kits/find/route/route.pastecap/route_pastecap.py",
                    "kits/find/route/route.reader/route_reader.py"):
            print(f"===== real {rel}", flush=True)
            subprocess.run([sys.executable, "-B", str(L / rel), "--selftest"], env=env, stdin=subprocess.DEVNULL)
    print("##### single scratch", flush=True)
    benchGHM.in_scratch(work)
    print("##### nested scratch", flush=True)
    benchGHM.in_scratch(lambda: benchGHM.in_scratch(work))


def pastecap():
    rp = load("route_pastecap", L / "kits/find/route/route.pastecap/route_pastecap.py")
    real = rp.absolute

    def absolute(text, cwd):
        new, done = real(text, cwd)
        tgt = cwd / "src" / "a.py"
        print("resolve twice", repr(str(tgt.resolve())), repr(str(tgt.resolve().resolve())))
        print("absolute cwd=", repr(str(cwd)), "done=", done, "tail=", repr(new[-200:]))
        for m in rp.REL.finditer(text):
            print("  match", repr(m.group(1)), "exists", (cwd / m.group(1)).exists())
        return new, done
    rp.absolute = absolute
    print("tempdir", tempfile.gettempdir())
    print("selftest ->", rp.selftest())


def reader():
    rr = load("route_reader", L / "kits/find/route/route.reader/route_reader.py")
    kit = rr.kit
    real_load, real_save, real_ar = kit.load, kit.save, rr.already_read

    def lo(top, name, *a):
        got = real_load(top, name, *a)
        print("load", repr(str(top)), name, json.dumps(got)[:300])
        return got

    def sa(top, name, state, *a):
        r = real_save(top, name, state, *a)
        print("save", repr(str(top)), name, json.dumps(state)[:300], "->", r)
        return r

    def ar(ev):
        got = real_ar(ev)
        cwd = Path(ev.get("cwd")).resolve()
        print("already_read cwd", repr(str(cwd)), "prompt", repr(ev["tool_input"]["prompt"]), "->", json.dumps(got)[:300])
        print("  /r/f0.py from cwd:", repr(str((cwd / "/r/f0.py").resolve())))
        return got
    kit.load, kit.save, rr.already_read = lo, sa, ar
    try:
        print("selftest ->", rr.selftest())
    except Exception:
        traceback.print_exc()


def dupe():
    d = load("dupe", L / "kits/find/recall/recall.dupe/dupe.py")
    root4 = Path(tempfile.mkdtemp())
    (root4 / "memory").mkdir()
    (root4 / "memory" / "MEMORY.md").write_text("- [a](a.md)\n", encoding="utf-8")
    (root4 / "memory" / "a.md").write_text("see [[b]] and [x](gone.md) and [web](http://x.io/y.md)\n", encoding="utf-8")
    (root4 / "memory" / "b.md").write_text("end\n", encoding="utf-8")
    (root4 / "memory" / "c.md").write_text("nobody links me\n", encoding="utf-8")
    print("root4", repr(str(root4)))
    print("files", [str(p) for p in d.dupe_files(root4)])
    print("default", d.dupe_links(root4))
    print("named", d.dupe_links(root4, "memory/a.md"))
    start = root4 / "memory/a.md"
    print("start", repr(str(start)), [(str(n), n == start, hash(n) == hash(start)) for n in d.dupe_files(root4)])
    print("selftest ->", d.selftest())


def doctor():
    doc = load("doctorGHM", L / "doctorGHM.py")
    real = doc.faults

    def faults(repo, *a, **k):
        got = real(repo, *a, **k)
        print("faults", repr(str(repo)), "HOME", os.environ.get("HOME"), "USERPROFILE", os.environ.get("USERPROFILE"),
              "home()", Path.home(), "user_servers", repr(doc.user_servers(repo)), "runs has graph_serve",
              "graph_serve" in doc.runners(repo))
        for f in got:
            print("   ", f)
        return got
    doc.faults = faults
    print("selftest ->", doc.selftest())


MAIN = 1


def _main():
    {"pastecap": pastecap, "reader": reader, "dupe": dupe, "doctor": doctor}.get(sys.argv[1] if sys.argv[1:] else "", outer)()


SNIPS = {
    "kits/find/route/route.pastecap/route_pastecap.py": '''
_real_abs = absolute
def absolute(text, cwd):
    new, done = _real_abs(text, cwd)
    print("DBG pastecap cwd", repr(str(cwd)), "getcwd", repr(os.getcwd()), "done", done,
          [(m.group(1), str(cwd / m.group(1)), (cwd / m.group(1)).exists()) for m in REL.finditer(text)][:5], file=sys.stderr)
    return new, done
''',
    "kits/find/route/route.reader/route_reader.py": '''
_real_ar = already_read
def already_read(ev):
    got = _real_ar(ev)
    print("DBG reader root", repr(str(kit.root(ev))), "home", repr(str(kit.home(kit.root(ev)))), "state", kit.load(kit.root(ev), NAME),
          "cwd", repr(ev.get("cwd")), "getcwd", repr(os.getcwd()), "got", got is not None, file=sys.stderr)
    return got
''',
    "kits/find/recall/recall.dupe/dupe.py": '''
_real_dl = dupe_links
def dupe_links(root, top=""):
    got = _real_dl(root, top)
    print("DBG dupe", repr(str(root)), repr(top), got, [str(p) for p in dupe_files(root)], file=sys.stderr)
    return got
''',
    "doctorGHM.py": '''
_real_faults = faults
def faults(repo, *a, **k):
    got = _real_faults(repo, *a, **k)
    print("DBG doctor", repr(str(repo)), "HOME", os.environ.get("HOME"), "USERPROFILE", os.environ.get("USERPROFILE"),
          "home", str(Path.home()), "us", repr(user_servers(repo)), "key", Path(repo).resolve().as_posix(), got, file=sys.stderr)
    return got
''',
}


def patch():
    for rel, snip in SNIPS.items():
        path = L / rel
        text = path.read_text(encoding="utf-8")
        mark = '\nif __name__ == "__main__":'
        assert mark in text, rel
        path.write_text(text.replace(mark, snip + mark, 1), encoding="utf-8")
        print("patched", rel)


if __name__ == "__main__":
    patch() if sys.argv[1:2] == ["patch"] else _main()
