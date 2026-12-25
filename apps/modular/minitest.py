"""A small pytest for the practice project: finds test_*.py, runs test functions and unittest classes, prints what pytest prints."""
import contextlib, importlib.util, inspect, io, json, os, pathlib, sys, tempfile, time, traceback, types, unittest


class Skipped(Exception): pass
class XFail(Exception): pass


def skip(reason="", **_): raise Skipped(reason)
def xfail(reason="", **_): raise XFail(reason)
def fail(reason="", **_): raise AssertionError(reason)


@contextlib.contextmanager
def raises(kind, match=None):
    got = types.SimpleNamespace(value=None)
    try: yield got
    except kind as e: got.value = e
    else: raise AssertionError(f"DID NOT RAISE {kind}")


class approx:
    def __init__(self, v, rel=1e-6, abs=1e-12): self.v, self.r, self.a = v, rel, abs
    def __eq__(self, o): return abs(o - self.v) <= max(self.r * abs(self.v), self.a)
    def __repr__(self): return f"approx({self.v})"


def fixture(f=None, **_):
    def mark_it(g): g._fixture = True; return g
    return mark_it(f) if callable(f) else mark_it


class _Mark:
    def __getattr__(self, name):
        def deco(*a, **k):
            def put(g):
                if name == "parametrize": g._params = (a[0], a[1])
                elif name in ("skip", "xfail") or name == "skipif" and a and a[0]: g._mark = name
                return g
            return put(a[0]) if len(a) == 1 and callable(a[0]) and name != "parametrize" else put
        return deco


mark = _Mark()


def collect(paths):
    out = []
    for given in paths or ["."]:
        path, _, name = given.partition("::"); p = pathlib.Path(path)
        files = sorted(x for x in p.rglob("*.py") if (x.name.startswith("test_") or x.name.endswith("_test.py")) and not any(q.startswith(".") for q in x.parts)) if p.is_dir() else [p]
        for f in files: out += [x for x in one_file(f) if not name or x[0].split("::", 1)[1].split("[")[0] in (name, name.split("[")[0])]
    return out


mods = {}
def one_file(f):
    key = str(f)
    if key not in mods:
        for d in (os.getcwd(), str(f.resolve().parent)):
            if d not in sys.path: sys.path.insert(0, d)
        spec = importlib.util.spec_from_file_location(f.stem, f); m = importlib.util.module_from_spec(spec); sys.modules[f.stem] = m
        try: spec.loader.exec_module(m)
        except BaseException as e: mods[key] = e
        else: mods[key] = m
    m = mods[key]; rel = f.as_posix()
    if isinstance(m, BaseException): return [(rel + "::(loading)", lambda: (_ for _ in ()).throw(m), None)]
    out = []
    for n, g in list(vars(m).items()):
        if n.startswith("test") and inspect.isfunction(g):
            names, rows = getattr(g, "_params", (None, [None]))
            for i, row in enumerate(rows):
                k = {} if names is None else dict(zip([x.strip() for x in names.split(",")] if isinstance(names, str) else names, row if isinstance(row, (tuple, list)) and ("," in names or not isinstance(names, str)) else [row]))
                out.append((f"{rel}::{n}" + (f"[{i}]" if names else ""), lambda g=g, k=k: call(g, k, m), g))
        elif inspect.isclass(g) and g.__module__ == m.__name__ and (issubclass(g, unittest.TestCase) or n.startswith("Test")):
            for t in [x for x in dir(g) if x.startswith("test")]:
                def go(g=g, t=t):
                    if not issubclass(g, unittest.TestCase): return call(getattr(g(), t), {}, m)
                    r = unittest.TestResult(); g(t).run(r)
                    for _, text in r.failures + r.errors: raise AssertionError(text.strip().splitlines()[-1])
                out.append((f"{rel}::{n}::{t}", go, getattr(g, t)))
    return out


def call(g, k, m):
    for a in inspect.signature(g).parameters:
        if a in k: continue
        if a == "tmp_path": k = {**k, a: pathlib.Path(tempfile.mkdtemp())}
        elif hasattr(m, a) and getattr(getattr(m, a), "_fixture", 0):
            v = getattr(m, a)(); k = {**k, a: next(v) if inspect.isgenerator(v) else v}
        else: raise LookupError(f"fixture '{a}' is not known to this small pytest")
    return g(**k)


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv); opts = [x for x in a if x.startswith("-")]; k = a[a.index("-k") + 1] if "-k" in a else ""
    skip_next = {i + 1 for i, x in enumerate(a) if x in ("-k", "-p", "-n", "-m", "--timeout", "--maxfail")}
    paths = [x for i, x in enumerate(a) if not x.startswith("-") and i not in skip_next]; quiet = any(x.startswith("-q") for x in opts); t0 = time.time()
    if "--version" in opts: print("pytest 8.0 (a small one, for the practice project)"); return 0
    cache = pathlib.Path(".pytest_cache/v/cache/lastfailed")
    try: last = json.loads(cache.read_text())
    except (OSError, ValueError): last = {}
    gone = [p for p in paths if not os.path.exists(p.split("::")[0])]
    if gone: print(f"ERROR: file or directory not found: {gone[0]}"); return 4
    tests = [t for t in collect(paths) if not k or all(w in t[0] for w in k.split(" and "))]
    if any(x in ("--lf", "--last-failed") for x in opts) and last: tests = [t for t in tests if t[0] in last]
    if "--collect-only" in opts: print("\n".join(t[0] for t in tests) + f"\n\n{len(tests)} tests collected"); return 0 if tests else 5
    if not quiet: print(f"============ test session starts ============\ncollected {len(tests)} items\n")
    marks, bad, counts = "", [], {"passed": 0, "failed": 0, "skipped": 0, "xfailed": 0}
    for name, go, g in tests:
        out = io.StringIO()
        try:
            if getattr(g, "_mark", "") in ("skip", "skipif"): raise Skipped()
            with contextlib.redirect_stdout(out): go()
            counts["passed"] += 1; marks += "."; last.pop(name, None)
        except (Skipped, unittest.SkipTest): counts["skipped"] += 1; marks += "s"
        except XFail: counts["xfailed"] += 1; marks += "x"
        except BaseException as e:
            if getattr(g, "_mark", "") == "xfail": counts["xfailed"] += 1; marks += "x"; continue
            counts["failed"] += 1; marks += "F"; last[name] = True
            fr = [x for x in traceback.extract_tb(e.__traceback__) if x.filename != __file__][-1:] or [None]; bad.append((name, e, fr[0], out.getvalue()))
            if "-x" in opts: break
    print(marks)
    if bad:
        if "--tb=no" not in opts: print("\n============ FAILURES ============")
        for name, e, fr, out in bad if "--tb=no" not in opts else []:
            where = f"{os.path.relpath(fr.filename)}:{fr.lineno}" if fr else "?"
            if "--tb=line" in opts: print(f"{where}: {type(e).__name__}: {e}"); continue
            print(f"____ {name.split('::')[-1]} ____\n" + (f">   {fr.line}\n" if fr else "") + f"E   {type(e).__name__}: {str(e)[:400]}\n\n{where}: {type(e).__name__}" + (f"\n---- printed ----\n{out[:600]}" if out.strip() else ""))
        print("============ short test summary info ============"); [print(f"FAILED {n} - {type(e).__name__}: {str(e).splitlines()[0][:160] if str(e) else ''}") for n, e, *_ in bad]
    if "no:cacheprovider" not in a:
        cache.parent.mkdir(parents=True, exist_ok=True); cache.write_text(json.dumps(last))
    print((", ".join(f"{v} {n}" for n, v in counts.items() if v) or "no tests ran") + f" in {time.time() - t0:.2f}s"); return 1 if bad else 0 if tests else 5


if __name__ == "__main__":
    me = sys.modules["pytest"] = sys.modules["__main__"]; me.__spec__ = importlib.util.spec_from_file_location("pytest", __file__)
    try: rc = main()
    finally: sys.modules.pop("pytest", None)
    sys.exit(rc)
