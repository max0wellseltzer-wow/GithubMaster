"""hot.py: profile a Python script and show the hot spots and repeated calls.

    python3 hot.py -- script.py [ARGS]      stdlib only; prints top 12 by cumulative time, then REPEATS
"""
import cProfile
import io
import pstats
import runpy
import sys
import time


def main(argv):
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    if not argv:
        print(__doc__)
        return 2
    sys.argv = argv
    prof = cProfile.Profile()
    start = time.perf_counter()
    try:
        prof.runcall(runpy.run_path, argv[0], run_name="__main__")
    except SystemExit:
        pass
    wall = time.perf_counter() - start
    stats = pstats.Stats(prof, stream=io.StringIO())
    stats.sort_stats("cumulative")
    print(f"wall {wall:.3f}s")
    print("TOP (cumulative):")
    rows = sorted(stats.stats.items(), key=lambda kv: -kv[1][3])[:12]
    for (file, line, name), (cc, nc, tt, ct, _) in rows:
        print(f"  {ct:8.3f}s  {nc:>7} calls  {name}  ({file.split('/')[-1]}:{line})")
    print("REPEATS (called 100+ times, by own time):")
    reps = [kv for kv in stats.stats.items() if kv[1][1] >= 100]
    for (file, line, name), (cc, nc, tt, ct, _) in sorted(reps, key=lambda kv: -kv[1][2])[:8]:
        print(f"  {nc:>7} calls  {tt:8.3f}s own  {name}  ({file.split('/')[-1]}:{line})")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
