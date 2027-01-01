#!/usr/bin/env python3
"""nonsense.py: could this result have come out any other way? Feed the analysis nonsense and see.

    python3 nonsense.py TABLE.csv [--target COLUMN] [--time] [--times 40] -- ANALYSIS COMMAND with {file}
    python3 nonsense.py --selftest

The analysis is any command that reads a table and prints its result; the last number it prints is taken (or, with
--says 'REGEX', whether the words appear). It is run on the real table and then on five kinds of nonsense, many times:
    shuffled   the target column (default: the last) is dealt out anew, so nothing can foretell it
    slid       with --time: the target is slid along by a random stretch, so its own rhythm stays and the tie is cut
    noise      every number column is replaced by noise of the same size and spread
    moon       with --time: the target follows a wave of 29.5 rows that knows nothing of the table
    sham       a table of the same shape in which every column is only its own past plus luck
and the answer is one of:
    COULD HAVE FAILED     the real result lies outside what nonsense gives (at most 1 in 20 pieces of nonsense do as well)
    TRUE BY CONSTRUCTION  nonsense gives the same result, nearly to the digit: it says something about the method only
    NO BETTER THAN NONSENSE   nonsense often does as well: there is no finding yet
Keep the nonsense beside the analysis for good (--keep FILE adds a line for each run): when nonsense starts to do well, for
instance because the answer leaked into the inputs, an ALARM is given.
"""
import csv, json, math, os, random, re, shlex, statistics as st, subprocess, sys, tempfile, time


def num(v):
    try: x = float(v); return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None
def fmt(x): return f"{x:.6g}"
def number_columns(rows): return [i for i in range(len(rows[0])) if sum(num(r[i]) is not None for r in rows) > .9 * len(rows)]


def nonsense(kind, rows, t, r):
    w = [list(x) for x in rows]; n = len(w); ns = number_columns(rows); col = lambda i: [x[i] for x in rows]; put = lambda i, vs: [x.__setitem__(i, v if isinstance(v, str) else fmt(v)) for x, v in zip(w, vs)]; stat = lambda i: (lambda v: (st.fmean(v), st.pstdev(v) or 1.0))([num(x) for x in col(i) if num(x) is not None])
    if kind == "shuffled": v = col(t); r.shuffle(v); put(t, v)
    elif kind == "slid": k = r.randrange(n // 5, n - n // 5); v = col(t); put(t, v[k:] + v[:k])
    elif kind == "noise": [put(i, [r.gauss(m, s) for _ in range(n)]) for i in ns for m, s in [stat(i)]]
    elif kind == "moon": m, s = stat(t); p = r.uniform(0, 6.283); put(t, [m + s * 1.41 * math.sin(6.283 * j / 29.5 + p) for j in range(n)])
    elif kind == "sham":
        for i in ns:
            v = [num(x) for x in col(i)]; v = [x if x is not None else 0.0 for x in v]; m, s = stat(i); a = sum((x - m) * (y - m) for x, y in zip(v, v[1:])) / max(1e-12, sum((x - m) ** 2 for x in v)); a = max(-.99, min(.995, a)); x = r.gauss(0, 1); out = []
            for _ in range(n): x = a * x + math.sqrt(1 - a * a) * r.gauss(0, 1); out.append(m + s * x)
            put(i, out)
    return w


def quoted(x): return subprocess.list2cmdline([x]) if os.name == "nt" else shlex.quote(x)     # a folder with a space in its name is ordinary


def ask(cmd, head, rows, says, d):
    fd, p = tempfile.mkstemp(suffix=".csv", dir=d); os.close(fd)
    with open(p, "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([head] + rows)
    try: out = subprocess.run(cmd.replace("{file}", quoted(p)), shell=True, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=60).stdout
    except subprocess.TimeoutExpired: return None
    finally: os.unlink(p)
    if says: return 1.0 if re.search(says, out) else 0.0
    m = re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", out.replace(",", "")); return float(m[-1]) if m else None


def judge(real, got, two=True):
    """got: {kind: [results]}. The most dangerous kind decides."""
    worst = ("COULD HAVE FAILED", "", 0.0)
    for k, v in got.items():
        v = [x for x in v if x is not None]
        if len(v) < 5: continue
        mid, spread = st.median(v), st.pstdev(v); near = sum(abs(x - real) <= max(1e-9, abs(real) * .02) for x in v) / len(v); far = sum(x >= real for x in v) if real >= mid else sum(x <= real for x in v); p = (far + 1) / (len(v) + 1) * (2 if two else 1)
        w = "TRUE BY CONSTRUCTION" if near > .8 else "NO BETTER THAN NONSENSE" if p > .1 else "COULD HAVE FAILED"
        order = ["COULD HAVE FAILED", "NO BETTER THAN NONSENSE", "TRUE BY CONSTRUCTION"]
        if order.index(w) > order.index(worst[0]): worst = (w, k, p)
    return worst


def test(head, rows, cmd, t, timed=False, times=40, says=None):
    d = tempfile.mkdtemp(prefix="nonsense-"); real = ask(cmd, head, rows, says, d)
    if real is None: raise SystemExit("the analysis printed no number for the real table")
    kinds = ["shuffled", "noise"] + ["slid", "moon", "sham"] * timed; got = {k: [ask(cmd, head, nonsense(k, rows, t, random.Random(f"{k} {i}")), says, d) for i in range(times)] for k in kinds}; return real, got, judge(real, got)


def keep(path, real, got):
    """Adds this run and says whether nonsense does better than it used to."""
    base = [json.loads(l) for l in open(path, encoding="utf-8")] if os.path.exists(path) else []; mid = {k: st.fmean([abs(x) for x in v if x is not None] or [0]) for k, v in got.items()}; alarm = []
    for k, m in mid.items():
        old = [b["mid"][k] for b in base if k in b["mid"]]
        if len(old) >= 3 and m > st.fmean(old) + max(4 * st.pstdev(old), .5 * abs(st.fmean(old))): alarm.append(f"ALARM: {k} nonsense now gives {m:.3g}, it used to give {st.fmean(old):.3g}. Look for a leak")
    open(path, "a", encoding="utf-8").write(json.dumps({"t": int(time.time()), "real": real, "mid": mid}) + "\n"); return alarm


TOOL = '''import csv, sys, math
r = list(csv.reader(open(sys.argv[2])))[1:]; x = [float(a[0]) for a in r]; y = [float(a[1]) for a in r]; n = len(x)
def corr(p, q):
    a, b = sum(p) / n, sum(q) / n; return sum((u - a) * (v - b) for u, v in zip(p, q)) / math.sqrt(sum((u - a) ** 2 for u in p) * sum((v - b) ** 2 for v in q))
k = sys.argv[1]
if k == "tie": print(corr(x, y))
if k == "part": print(corr(x, [u + v for u, v in zip(x, y)]))          # a part against the whole it belongs to
if k == "always": print("share explained", 0.93)
if k == "best": print(max(abs(corr(x, y[i:] + y[:i])) for i in range(n)))   # the best of many tries
if k == "leak": print(corr(y, y))                                        # the answer got into the inputs
'''


def selftest():
    d = tempfile.mkdtemp(prefix="construct-self-"); open(d + "/a.py", "w", encoding="utf-8").write(TOOL); r = random.Random(2); rows = [[fmt(x), fmt(.6 * x + r.gauss(0, 1))] for x in (r.gauss(0, 1) for _ in range(120))]; none = [[fmt(r.gauss(0, 1)), fmt(r.gauss(0, 1))] for _ in range(120)]; h = ["x", "y"]; bad = []; go = lambda k, w: test(h, w, f"{quoted(sys.executable)} {quoted(d + '/a.py')} {k} {{file}}", 1, times=20)
    for k, w, want in (("tie", rows, "COULD HAVE FAILED"), ("tie", none, "NO BETTER THAN NONSENSE"), ("always", rows, "TRUE BY CONSTRUCTION"), ("part", none, "NO BETTER THAN NONSENSE"), ("best", none, "NO BETTER THAN NONSENSE"), ("leak", none, "TRUE BY CONSTRUCTION")):
        v = go(k, w)[2]; bad += [f"{k}: {v}, wanted {want}"] * (v[0] != want)
    f = d + "/keep"; quiet = [keep(f, *go("tie", [[fmt(r.gauss(0, 1)), fmt(r.gauss(0, 1))] for _ in range(120)])[:2]) for _ in range(5)]; loud = keep(f, *go("leak", none)[:2]); bad += [f"no alarm without a leak: {quiet}"] * any(quiet) + ["a planted leak must ring"] * (not loud)
    print("selftest: " + ("FAIL: " + "; ".join(bad) if bad else "PASS")); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if "--" not in a or a[0] == "--": print(__doc__); sys.exit(2)
    i = a.index("--"); o = a[:i]; opt = lambda k, d=None: o[o.index(k) + 1] if k in o else d; rows = list(csv.reader(open(o[0], encoding="utf-8-sig", newline=""))); h, w = rows[0], [r for r in rows[1:] if len(r) == len(rows[0])]; t = h.index(opt("--target")) if opt("--target") else len(h) - 1
    real, got, (v, k, p) = test(h, w, a[i + 1] if len(a) == i + 2 else " ".join(x if "{file}" in x else quoted(x) for x in a[i + 1:]), t, "--time" in o, int(opt("--times", 40)), opt("--says"))
    print(f"{v}: the real table gives {real:g}" + (f", and {k} nonsense does as well" if k else "")); [print(f"  {n:9} usually {st.median(x):.3g}, from {min(x):.3g} to {max(x):.3g}") for n, v2 in got.items() for x in [[q for q in v2 if q is not None]] if x]
    if opt("--keep"): print("\n".join(keep(opt("--keep"), real, got)) or "nonsense behaves as before")
    sys.exit(v != "COULD HAVE FAILED")
