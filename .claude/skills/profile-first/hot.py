"""hot: profile a slow Python command and name where the time goes, before anyone parallelizes it.

Usage: python hot.py [-n N] -- SCRIPT.py [ARGS...]     profile a run (cProfile, in this process)
       python hot.py --import MODULE [--path DIR]       profile importing a module (top-level work is the usual culprit)
       python hot.py --selftest

Prints the N functions with the most cumulative time that live in this repo (not the standard library), and a
REPEATS line for any filesystem walk or subprocess called many times: one walk per call of a lookup is the pattern
that made `import benchGHM` cost 7-11 s (settings_merge.find_piece: 307 rglob walks of loadout/, 2026-12-04; the
gate went 2m45s -> 47s once it walked once). Parallelizing first had hidden it: the pool ran it 280 times faster
in wall time, not in work.
"""
import cProfile, os, pstats, runpy, sys, tempfile
from pathlib import Path

WALKS = ("rglob", "glob", "walk", "scandir", "iterdir", "listdir", "run", "check_output", "Popen", "read_text", "stat")
REPEAT = 50
LAZY = ("rglob", "glob", "walk")   # return a generator: the walking is timed under other names (3.13: select_recursive),
                                     # so their own share can fall under 5% (CI 3.13, 2026-12-05); the count alone decides


def profile(fn):
    prof = cProfile.Profile()
    try:
        prof.runcall(fn)
    except SystemExit:
        pass
    return pstats.Stats(prof)


def report(stats, root, n=12, out=print):
    root = str(Path(root).resolve())
    rows = []
    real = {}
    for (file, line, func), (cc, nc, tt, ct, callers) in stats.stats.items():
        if file not in real:    # resolved like root: macOS hands out /var as /private/var (the bench's symlinked scratch caught it)
            real[file] = str(Path(file).resolve()) if file and not file.startswith(("<", "~")) else file
        rows.append((ct, nc, real[file], line, func))
    total = max((r[0] for r in rows), default=0) or 1e-9
    me = str(Path(__file__).resolve())
    mine = sorted((r for r in rows if r[2].startswith(root) and r[2] != me and "/site-packages/" not in r[2]), reverse=True)[:n]
    out(f"hot: {total:.2f}s profiled; top {len(mine)} in {root}")
    for ct, nc, file, line, func in mine:
        out(f"  {ct:7.2f}s {100 * ct / total:5.1f}%  {nc:6} calls  {os.path.relpath(file, root)}:{line} {func}")
    best = {}
    for ct, nc, file, _, func in rows:      # one line per name: a method and its wrapper both carry the count
        if func in WALKS and nc >= REPEAT and (func in LAZY or ct >= 0.05 * total) and ct > best.get(func, (0, 0))[1]:
            best[func] = (nc, ct, func, file)
    repeats = sorted(best.values(), reverse=True)
    for nc, ct, func, file in repeats[:5]:
        out(f"  REPEATS {func} x{nc} = {ct:.2f}s ({100 * ct / total:.0f}%): walk or call once and keep the answer?")
    return repeats


def main(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    n = 12
    if argv[:1] == ["-n"]:
        n, argv = int(argv[1]), argv[2:]
    if argv[:1] == ["--import"]:
        module = argv[1]
        path = argv[argv.index("--path") + 1] if "--path" in argv else os.getcwd()
        sys.path.insert(0, path)
        report(profile(lambda: __import__(module)), os.getcwd(), n)
        return 0
    if argv[:1] == ["--"]:
        argv = argv[1:]
    if not argv:
        print(__doc__)
        return 2
    script = argv[0]
    sys.argv = argv
    sys.path.insert(0, str(Path(script).resolve().parent))
    report(profile(lambda: runpy.run_path(script, run_name="__main__")), os.getcwd(), n)
    return 0


def selftest():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for i in range(40):
            (t / f"d{i}").mkdir()
            (t / f"d{i}" / "install.py").write_text("")
        (t / "slow.py").write_text(
            "from pathlib import Path\nimport sys\nroot = Path(sys.argv[1])\n"
            "def find(name):\n    return [p for p in root.rglob(name + '/install.py')]\n"
            "for i in range(120):\n    find(f'd{i % 40}')\n")
        lines = []
        old = sys.argv
        sys.argv = [str(t / "slow.py"), str(t)]
        try:
            hits = report(profile(lambda: runpy.run_path(str(t / "slow.py"), run_name="__main__")), t, 5, lines.append)
        finally:
            sys.argv = old
        # what the 120 walks show as differs by Python: rglob x120 (3.13), x240 (3.12 on CI), only scandir (3.14)
        assert any(nc >= 120 for nc, _, func, _ in hits), lines
        assert any("slow.py" in line and "find" in line for line in lines), lines
    print("hot selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
