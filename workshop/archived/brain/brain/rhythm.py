"""The brain's EEG: its rhythms and avalanches, read from its own git history. Reads only.

A living brain has rhythms (circadian, and faster ones) and its activity comes in avalanches whose sizes follow a power law,
the sign of a system near criticality (Beggs and Plenz 2003): most bursts are tiny, a few are huge, and no size is typical.
This script reads every commit that touched brain/ and prints: activity by hour of the day and day of the week (an ASCII
trace), the bursts (commits less than two hours apart), the longest silence, and whether commit sizes (lines changed) are
heavy-tailed: a power law is fitted by maximum likelihood above the median and compared with an exponential. A yes means
the brain changes the way living systems do; a no means its changes have a typical size. Neither is a verdict.
Usage: python -I -B brain/rhythm.py [--since DATE] [--selftest]
"""
import argparse
import datetime
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
RAMP = " .:-=+*#%@"
DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()
BURST_GAP = 2 * 3600


def git_log(since=None):
    cmd = ["git", "log", "--format=@%aI %h %s", "--numstat"] + (["--since", since] if since else []) + ["--", "."]
    r = subprocess.run(cmd, cwd=BRAIN, capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.stdout


def parse(text):
    """[(when, sha, subject, lines_changed)] oldest first. Binary files ('-') count 0."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("@"):
            when, sha, subject = line[1:].split(" ", 2)
            cur = [datetime.datetime.fromisoformat(when), sha, subject, 0]
            out.append(cur)
        elif cur and line and line[0].isdigit() or (cur and line.startswith("-\t")):
            a, d = line.split("\t")[:2]
            cur[3] += (int(a) if a.isdigit() else 0) + (int(d) if d.isdigit() else 0)
    return [tuple(c) for c in reversed(out)]


def trace(counts, keys):
    top = max(counts.values(), default=0) or 1
    return "".join(RAMP[min(9, round(9 * counts.get(k, 0) / top))] for k in keys)


def bursts(commits):
    runs, run = [], []
    for c in commits:
        if run and (c[0] - run[-1][0]).total_seconds() > BURST_GAP:
            runs.append(run)
            run = []
        run.append(c)
    if run:
        runs.append(run)
    return runs


def heavy_tail(sizes):
    """Discrete power law vs exponential above the median, by log-likelihood. Returns (alpha, better, n)."""
    xs = sorted(s for s in sizes if s > 0)
    if len(xs) < 20:
        return None
    xmin = max(2, xs[len(xs) // 2])
    tail = [x for x in xs if x >= xmin]
    n = len(tail)
    if n < 10:
        return None
    alpha = 1 + n / sum(math.log(x / (xmin - 0.5)) for x in tail)
    ll_pl = n * math.log(alpha - 1) - n * math.log(xmin - 0.5) - alpha * sum(math.log(x / (xmin - 0.5)) for x in tail)  # continuous approx
    mean_excess = sum(x - xmin for x in tail) / n or 1e-9
    lam = 1 / mean_excess
    ll_exp = n * math.log(lam) - lam * sum(x - xmin for x in tail)
    return round(alpha, 2), "power law" if ll_pl > ll_exp else "exponential", n, xmin, round(ll_pl - ll_exp, 1)


def report(commits):
    if not commits:
        return "SILENT     no commits touched brain/"
    hours = Counter(c[0].hour for c in commits)
    days = Counter(c[0].weekday() for c in commits)
    first, last = commits[0][0], commits[-1][0]
    span = (last - first).total_seconds() / 86400
    lines = [f"EEG        {len(commits)} commits touched brain/ over {span:.0f} days ({first.date()} to {last.date()}), {sum(c[3] for c in commits)} lines changed"]
    lines.append(f"HOURS      |{trace(hours, range(24))}|  0h to 23h in the committer's clock; peak {max(hours, key=hours.get)}h")
    lines.append(f"DAYS       |{trace(days, range(7))}|  {' '.join(DAYS)}; peak {DAYS[max(days, key=days.get)]}")
    runs = bursts(commits)
    big = max(runs, key=lambda r: sum(c[3] for c in r))
    gaps = [(commits[i][0] - commits[i - 1][0]).total_seconds() for i in range(1, len(commits))]
    lines.append(f"BURSTS     {len(runs)} bursts (commits under 2 h apart); median gap between commits {sorted(gaps)[len(gaps) // 2] / 60:.0f} min" if gaps else "BURSTS     1")
    lines.append(f"  biggest: {len(big)} commits, {sum(c[3] for c in big)} lines, {big[0][0]:%Y-%m-%d %H:%M} to {big[-1][0]:%H:%M}: {big[0][2][:70]}")
    if gaps:
        i = max(range(len(gaps)), key=gaps.__getitem__)
        lines.append(f"  longest silence: {gaps[i] / 3600:.0f} h, {commits[i][0]:%Y-%m-%d %H:%M} to {commits[i + 1][0]:%Y-%m-%d %H:%M}")
    ht = heavy_tail([c[3] for c in commits])
    if ht:
        alpha, better, n, xmin, d = ht
        lines.append(f"AVALANCHE  commit sizes above {xmin} lines (n={n}): {better} fits better (alpha {alpha}, log-likelihood gap {d}); "
                     + ("heavy-tailed, as in a living system" if better == "power law" else "a typical size exists; not scale-free"))
    else:
        lines.append("AVALANCHE  too few commits to fit a tail (needs 20)")
    return "\n".join(lines)


def selftest():
    text = "\n".join([                                   # git log order: newest first
        "@2026-10-29T22:00:00+11:00 ccc third\n1\t1\tx.md",
        "@2026-10-27T07:10:00+11:00 bbb second\n300\t0\tsleep.py",
        "@2026-10-27T06:30:00+11:00 aaa first\n10\t2\tCLAUDE.md\n-\t-\tpic.png", ""])
    cs = parse(text)
    assert [c[1] for c in cs] == ["aaa", "bbb", "ccc"] and cs[0][3] == 12 and cs[1][3] == 300, cs
    assert len(bursts(cs)) == 2 and len(bursts(cs)[0]) == 2
    out = report(cs)
    assert "3 commits" in out and "peak Tue" in out and "longest silence: 63 h" in out and "too few" in out, out
    import random
    rng = random.Random(3)
    pl = [int(2 * (1 - rng.random()) ** (-1 / 1.5)) for _ in range(400)]          # alpha 2.5 tail
    ex = [int(2 + rng.expovariate(1 / 20)) for _ in range(400)]
    assert heavy_tail(pl)[1] == "power law" and heavy_tail(ex)[1] == "exponential", (heavy_tail(pl), heavy_tail(ex))
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", help="only commits after this date")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(parse(git_log(a.since))))


if __name__ == "__main__":
    sys.exit(main())
