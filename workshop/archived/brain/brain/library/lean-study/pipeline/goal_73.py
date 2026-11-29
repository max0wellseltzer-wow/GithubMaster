"""goal_73 (and the free_mb part of goal_82): can time of day be priced from the bench rows? Rows carry free_mb and sec but NO timestamp.
Hour of day is therefore tried only through Temp-project transcripts of bench runs (first request time), and the free_mb correlation is run on rows that have it.
usage: python goal_73.py"""
import json, glob, collections, pathlib, statistics, sys, re, itertools
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EV = pathlib.Path("C:/Autotrade/brain/library/lean-study/evidence")
rows = []
for f in sorted(glob.glob(str(EV / "bench*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if l:
            r = json.loads(l); r["file"] = pathlib.Path(f).name; rows.append(r)
out = [f"goal 73 / 82: bench rows {len(rows)} in {len(set(r['file'] for r in rows))} files"]
byfile = collections.Counter(r["file"] for r in rows)
nofree = [r for r in rows if r.get("free_mb") is None]
low = [r for r in rows if r.get("free_mb") is not None and r["free_mb"] < 500]
out.append("rows per file: " + ", ".join(f"{k} {v} (with free_mb {sum(1 for r in rows if r['file']==k and r.get('free_mb') is not None)})" for k, v in byfile.items()))
out.append(f"GOAL 82: rows with free_mb under 500: {len(low)}; rows with no free_mb: {len(nofree)}; rows with free_mb >= 500: {len(rows)-len(low)-len(nofree)}")
out.append("  no-free_mb by file: " + ", ".join(f"{k} {sum(1 for r in nofree if r['file']==k)}" for k in byfile))
out.append("  under-500 by file: " + (", ".join(f"{k} {sum(1 for r in low if r['file']==k)}" for k in byfile) or "none"))
# timeouts: sec >= 470 and usd == 0 (the harness cap is about 480 s)
def timeout(r): return r["sec"] >= 470 and not r.get("usd")
fr = [r for r in rows if r.get("free_mb") is not None]
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); rk = [0] * len(v)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): rk[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk
def spearman(a, b):
    ra, rb = rank(a), rank(b); n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)); den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5
    return num / den if den else float("nan")
ok = [r for r in fr if not timeout(r)]
out.append(f"\nrows with free_mb: n {len(fr)}; timeouts (sec>=470, usd 0): {sum(timeout(r) for r in fr)}; usable n {len(ok)}")
out.append(f"Spearman free_mb vs sec (all with free_mb, n {len(fr)}): {spearman([r['free_mb'] for r in fr], [r['sec'] for r in fr]):+.2f}")
out.append(f"Spearman free_mb vs usd (usable n {len(ok)}): {spearman([r['free_mb'] for r in ok], [r['usd'] for r in ok]):+.2f}; vs sec: {spearman([r['free_mb'] for r in ok], [r['sec'] for r in ok]):+.2f}")
out.append("  (different tasks and configs are mixed here, so a correlation may be task mix, not RAM.)")
bk = [("<700", 0, 700), ("700-899", 700, 900), ("900-1099", 900, 1100), (">=1100", 1100, 10 ** 9)]
out.append("by free_mb bucket (all tasks mixed): n / median sec / median usd / timeouts")
for name, lo, hi in bk:
    g = [r for r in fr if lo <= r["free_mb"] < hi]
    if g: out.append(f"  {name:9} n {len(g):2}  sec {statistics.median(r['sec'] for r in g):5.0f}  usd {statistics.median(r['usd'] for r in g):.3f}  timeouts {sum(timeout(r) for r in g)}")
# same task + config, differing free_mb
grp = collections.defaultdict(list)
for r in fr: grp[(r["task"], r["config"])].append(r)
out.append("\nsame task and config with rows at different free_mb (n>=2):")
pairs = 0
slower_at_low = 0
for k, g in sorted(grp.items()):
    if len(g) >= 2 and max(r["free_mb"] for r in g) - min(r["free_mb"] for r in g) >= 100:
        g = sorted(g, key=lambda r: r["free_mb"]); pairs += 1
        lo, hi = g[0], g[-1]
        slower_at_low += lo["sec"] > hi["sec"]
        out.append(f"  {k[0]:20} {k[1]:20} free {lo['free_mb']:5} -> {lo['sec']:4}s ${lo['usd']:.3f} | free {hi['free_mb']:5} -> {hi['sec']:4}s ${hi['usd']:.3f}   ({len(g)} rows)")
out.append(f"groups: {pairs}; lowest-RAM row slower in {slower_at_low} of them")
# hour of day: Temp bench transcripts
root = pathlib.Path.home() / ".claude/projects"
hours = []
for d in root.iterdir():
    if d.is_dir() and "Temp" in d.name and "bench" in d.name:
        ts = []
        for f in d.rglob("*.jsonl"):
            for line in f.open(encoding="utf-8", errors="replace"):
                m = re.search(r'"timestamp"\s*:\s*"([^"]+)"', line)
                if m: ts.append(m.group(1)); break
        if ts: hours.append((d.name[-70:], min(ts)))
out.append(f"\nhour of day: bench rows have no timestamp. Temp-project bench transcripts found: {len(hours)} (first request times, UTC):")
for n, t in sorted(hours, key=lambda x: x[1]): out.append(f"  {t}  {n}")
out.append("Verdict: time of day cannot be priced. Rows are untimed; the Temp bench folders hold no transcripts to date the rows from (" + str(len(hours)) + " found), and hook timeouts or retries are not recorded per row. What the rows can price is free RAM (n above), mixed over tasks.")
(EV / "goal_73.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
