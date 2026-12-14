"""Wonders from the wide world: 11 read-only measurements of GHM through famous laws.

python -B wonders.py             reprints every number (reads git + files, writes nothing)
python -B wonders.py --selftest  checks each measure on a tiny constructed input

Standard library only. Counts exclude graphify-out/ and workshop/archived/.
Each w_* measure takes plain data (no git) so the selftest can feed it; the
w_load_* helpers read the repo.
"""
import collections
import math
import os
import random
import re
import subprocess
import sys
import zlib

W_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from matter import ncd  # noqa: E402  the soup's NCD, not a second one

W_EXCLUDE = ("graphify-out/", "workshop/archived/")
W_FIX = re.compile(r"\b(fix|fixes|fixed|repair|repairs|repaired|bug|bugs)\b", re.I)


# ---------------------------------------------------------------- helpers
def w_git(*args):
    return subprocess.run(["git", "-C", W_ROOT] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout


def w_keep(path):
    return not path.startswith(W_EXCLUDE)


def w_fit(xs, ys):
    """Least-squares slope and r^2."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    slope = sxy / sxx if sxx else 0.0
    r2 = (sxy * sxy) / (sxx * syy) if sxx and syy else 0.0
    return slope, r2


def w_auc(scores, labels):
    """Probability a random positive outscores a random negative (ties count half)."""
    pairs = sorted(zip(scores, labels))
    ranks = [0.0] * len(pairs)
    i = 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        for k in range(i, j + 1):
            ranks[k] = (i + j) / 2 + 1
        i = j + 1
    pos = sum(1 for _, y in pairs if y)
    neg = len(pairs) - pos
    if not pos or not neg:
        return float("nan")
    rsum = sum(r for r, (_, y) in zip(ranks, pairs) if y)
    return (rsum - pos * (pos + 1) / 2) / (pos * neg)


def w_load_files():
    return [p for p in w_git("ls-files").splitlines() if w_keep(p)]


def w_read(path, limit=None):
    try:
        with open(os.path.join(W_ROOT, path), "rb") as f:
            return f.read() if limit is None else f.read(limit)
    except OSError:
        return b""


def w_is_text(data):
    return b"\0" not in data[:4096]


def w_load_commits():
    """Oldest-first list of dicts: t, subject, files {path: (added, deleted)}. No merges, no rename detection."""
    out = w_git("log", "--no-merges", "--no-renames", "--reverse", "--numstat",
                "--format=\x01%H\x02%at\x02%s")
    commits = []
    for block in out.split("\x01")[1:]:
        head, _, body = block.partition("\n")
        sha, t, subject = head.split("\x02", 2)
        files = {}
        for line in body.splitlines():
            parts = line.split("\t")
            if len(parts) != 3 or not w_keep(parts[2]):
                continue
            a = int(parts[0]) if parts[0].isdigit() else 0
            d = int(parts[1]) if parts[1].isdigit() else 0
            files[parts[2]] = (a, d)
        commits.append({"sha": sha, "t": int(t), "subject": subject, "files": files})
    return commits


def w_load_status():
    """Oldest-first list of (t, [(status, path, newpath)]) with rename detection, for Lindy."""
    out = w_git("log", "--no-merges", "-M", "--reverse", "--name-status", "--format=\x01%at")
    res = []
    for block in out.split("\x01")[1:]:
        head, _, body = block.partition("\n")
        ch = []
        for line in body.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            st, p, q = parts[0][0], parts[1], parts[2] if len(parts) > 2 else None
            if st in "RC" and q and w_keep(p) and not w_keep(q):
                st, q = "D", None  # moved into archive = retired
            if not w_keep(p) and not (q and w_keep(q)):
                continue
            ch.append((st, p, q))
        res.append((int(head), ch))
    return res


# ---------------------------------------------------------------- 1 Benford
W_BENFORD_P = [math.log10(1 + 1 / d) for d in range(1, 10)]


def w_benford(line_counts):
    """First-digit counts of positive line counts vs Benford. Returns (n, observed shares, chi2, df=8)."""
    digits = [int(str(c)[0]) for c in line_counts if c > 0]
    n = len(digits)
    obs = [digits.count(d) for d in range(1, 10)]
    chi2 = sum((o - n * p) ** 2 / (n * p) for o, p in zip(obs, W_BENFORD_P))
    return {"n": n, "shares": [round(o / n, 3) for o in obs], "chi2": round(chi2, 1),
            "mad": round(sum(abs(o / n - p) for o, p in zip(obs, W_BENFORD_P)) / 9, 4)}


# ---------------------------------------------------------------- 2 Zipf
def w_zipf(tokens, top=1000):
    """Slope of log(freq) vs log(rank) for the top ranks."""
    freq = sorted(collections.Counter(tokens).values(), reverse=True)[:top]
    xs = [math.log(r + 1) for r in range(len(freq))]
    ys = [math.log(f) for f in freq]
    slope, r2 = w_fit(xs, ys)
    return {"distinct": len(set(tokens)), "tokens": len(tokens), "slope": round(slope, 3), "r2": round(r2, 3)}


# ---------------------------------------------------------------- 3 Lindy
def w_lindy(status, now):
    """Age at deletion of deleted files vs current age of survivors (days, medians).
    Renames carry the birth date. A file re-added after deletion is reborn."""
    born, dead_ages = {}, []
    for t, changes in status:
        for st, p, q in changes:
            if st == "A":
                born[p] = t
            elif st == "D" and p in born:
                dead_ages.append((t - born.pop(p)) / 86400)
            elif st in "RC" and q:
                b = born.get(p, t)
                if st == "R":
                    born.pop(p, None)
                born[q] = b
    alive = [(now - b) / 86400 for b in born.values()]
    med = lambda v: sorted(v)[len(v) // 2] if v else float("nan")
    # fair comparison: P(survive past age a) among files born early enough to reach a
    return {"deleted": len(dead_ages), "survivors": len(alive),
            "median_age_deleted_d": round(med(dead_ages), 2), "median_age_alive_d": round(med(alive), 2),
            "share_deleted_within_1d": round(sum(a < 1 for a in dead_ages) / max(1, len(dead_ages)), 3)}


# ---------------------------------------------------------------- 4 SOC / heavy tail
def w_soc(sizes, xmin=1):
    """Log-log slope of the complementary CDF of sizes >= xmin, plus max/median."""
    v = sorted(s for s in sizes if s >= xmin)
    n = len(v)
    xs, ys = [], []
    seen = set()
    for i, s in enumerate(v):
        if s in seen:
            continue
        seen.add(s)
        xs.append(math.log(s))
        ys.append(math.log((n - i) / n))
    slope, r2 = w_fit(xs, ys)
    return {"n": n, "ccdf_slope": round(slope, 2), "r2": round(r2, 3),
            "max_over_median": round(v[-1] / v[n // 2], 1), "max": v[-1], "median": v[n // 2]}


# ---------------------------------------------------------------- 5 Nagappan-Ball churn
def w_churn(commits, sizes):
    """Train on older half, test on newer half. Score = churn in train; label = touched by a fix commit in test.
    Returns AUC for relative churn (churn/size) and absolute churn."""
    half = len(commits) // 2
    train, test = commits[:half], commits[half:]
    churn = collections.Counter()
    for c in train:
        for p, (a, d) in c["files"].items():
            churn[p] += a + d
    fixed = set()
    for c in test:
        if W_FIX.search(c["subject"]):
            fixed.update(c["files"])
    files = [p for p in churn if sizes.get(p, 0) > 0]
    labels = [p in fixed for p in files]
    rel = [churn[p] / sizes[p] for p in files]
    ab = [churn[p] for p in files]
    return {"files": len(files), "fix_touched": sum(labels),
            "auc_relative": round(w_auc(rel, labels), 3), "auc_absolute": round(w_auc(ab, labels), 3)}


# ---------------------------------------------------------------- 6 Conway
def w_conway(commits, depth=1, max_files=30):
    """Fraction of co-changed pairs in the same folder (first `depth` parts) vs chance from touch shares."""
    def folder(p):
        parts = p.split("/")
        return "/".join(parts[:depth]) if len(parts) > depth else "."
    same = total = 0
    touches = collections.Counter()
    for c in commits:
        fs = list(c["files"])
        if len(fs) < 2 or len(fs) > max_files:
            continue
        ks = [folder(p) for p in fs]
        touches.update(ks)
        cnt = collections.Counter(ks)
        n = len(ks)
        total += n * (n - 1) // 2
        same += sum(k * (k - 1) // 2 for k in cnt.values())
    tt = sum(touches.values())
    chance = sum((v / tt) ** 2 for v in touches.values()) if tt else 0
    obs = same / total if total else 0
    return {"pairs": total, "same_share": round(obs, 3), "chance": round(chance, 3),
            "lift": round(obs / chance, 2) if chance else 0}


# ---------------------------------------------------------------- 7 NCD
def w_ncd_pair(x, y):
    """The soup's own NCD (matter.ncd), on bytes: one formula for the soup and its wonders."""
    return ncd(x.decode("utf-8", "replace"), y.decode("utf-8", "replace"))


def w_ncd(items):
    """items: list of (kind, bytes). Share whose NCD nearest neighbour has the same kind, vs chance."""
    n = len(items)
    hits = 0
    for i, (ki, xi) in enumerate(items):
        best = min((w_ncd_pair(xi, xj), j) for j, (_, xj) in enumerate(items) if j != i)
        hits += items[best[1]][0] == ki
    kinds = collections.Counter(k for k, _ in items)
    chance = sum(v * (v - 1) for v in kinds.values()) / (n * (n - 1))
    return {"n": n, "nn_same_kind": round(hits / n, 3), "chance": round(chance, 3),
            "lift": round(hits / n / chance, 2) if chance else 0}


# ---------------------------------------------------------------- 8 Heaps
def w_heaps(versions):
    """versions: list of texts. Fit log(distinct words) vs log(total words) across versions: V = K n^beta."""
    xs, ys = [], []
    for text in versions:
        words = re.findall(r"[a-z0-9_]+", text.lower())
        if words:
            xs.append(math.log(len(words)))
            ys.append(math.log(len(set(words))))
    beta, r2 = w_fit(xs, ys)
    return {"versions": len(xs), "beta": round(beta, 3), "r2": round(r2, 3),
            "words_first": round(math.exp(xs[0])), "words_last": round(math.exp(xs[-1]))}


# ---------------------------------------------------------------- 9 Pareto
def w_pareto(commits):
    """Share of commits touching the top 20% most-touched files, and those files' share of all touches."""
    touch = collections.Counter(p for c in commits for p in c["files"])
    ranked = [p for p, _ in touch.most_common()]
    top = set(ranked[:max(1, len(ranked) // 5)])
    hit = sum(1 for c in commits if top & set(c["files"]))
    with_files = sum(1 for c in commits if c["files"])
    return {"files": len(ranked), "commits": with_files,
            "commit_share": round(hit / with_files, 3),
            "touch_share": round(sum(touch[p] for p in top) / sum(touch.values()), 3)}


# ---------------------------------------------------------------- 10 streak
def w_streak(commits, window=10, need=2):
    """P(file in next commit | in >= need of last `window`) vs base P(any file of the universe in next commit)."""
    sets = [set(c["files"]) for c in commits]
    universe = set().union(*sets) if sets else set()
    hot_n = hot_hit = 0
    base = []
    for t in range(window - 1, len(sets) - 1):
        cnt = collections.Counter(p for s in sets[t - window + 1:t + 1] for p in s)
        hot = [p for p, k in cnt.items() if k >= need]
        nxt = sets[t + 1]
        hot_n += len(hot)
        hot_hit += sum(p in nxt for p in hot)
        base.append(len(nxt) / len(universe))
    p_hot = hot_hit / hot_n if hot_n else 0
    p_base = sum(base) / len(base) if base else 0
    return {"universe": len(universe), "p_hot": round(p_hot, 4), "p_base": round(p_base, 4),
            "lift": round(p_hot / p_base, 1) if p_base else 0}


# ---------------------------------------------------------------- 11 Kolmogorov proxy
def w_kolmogorov(groups):
    """groups: {name: bytes}. zlib-9 compressed/raw per group (lower = more repetitive)."""
    res = {}
    for name, data in groups.items():
        if data:
            res[name] = (round(len(zlib.compress(data, 9)) / len(data), 3), len(data))
    return dict(sorted(res.items(), key=lambda kv: kv[1][0]))


# ---------------------------------------------------------------- runner
def w_run():
    files = w_load_files()
    texts = {}
    for p in files:
        b = w_read(p)
        if b and w_is_text(b):
            texts[p] = b
    lines = {p: b.count(b"\n") + (not b.endswith(b"\n")) for p, b in texts.items()}
    commits = w_load_commits()
    now = commits[-1]["t"]

    print("1 Benford (first digit of line counts, text files):", w_benford(list(lines.values())))
    print("   same, counts >= 10 only (drops 1-9 line files, among them ~2,871 seven-line skill-eval files):",
          w_benford([c for c in lines.values() if c >= 10]))
    print("   Benford expects:", [round(p, 3) for p in W_BENFORD_P], " chi2 5% critical (df 8) = 15.5")

    toks = []
    for p, b in texts.items():
        if p.endswith(".py"):
            toks += re.findall(r"[A-Za-z_][A-Za-z0-9_]*", b.decode("utf-8", "replace"))
    print("2 Zipf (identifiers in *.py, top 1000 ranks):", w_zipf(toks))

    print("3 Lindy (renames followed):", w_lindy(w_load_status(), now))

    fpc = [len(c["files"]) for c in commits if c["files"]]
    per_day = collections.Counter(c["t"] // 86400 for c in commits)
    print("4 SOC files-per-commit:", w_soc(fpc))
    print("   SOC commits-per-day:", w_soc(list(per_day.values())))

    print("5 Nagappan-Ball churn (last 400 commits, older 200 train / newer 200 test):",
          w_churn(commits[-400:], lines))

    print("6 Conway top-level:", w_conway(commits, 1))
    print("   Conway second-level:", w_conway(commits, 2))

    picks = {}
    for kind in ("guards", "checks", "kits"):
        base = "loadout/%s/" % kind
        dirs = sorted({p[len(base):].split("/")[0] for p in files if p.startswith(base) and p.count("/") >= 3})
        for d in dirs:
            pys = [p for p in files if p.startswith(base + d + "/") and p.endswith(".py")
                   and "test" not in p.lower() and p in texts]
            if pys:
                picks.setdefault(kind, []).append(max(pys, key=lambda p: len(texts[p])))
    items, quota = [], {"kits": 7, "checks": 11, "guards": 12}
    for kind, q in quota.items():
        for p in picks.get(kind, [])[:q]:
            items.append((kind, texts[p]))
    print("7 NCD nearest neighbour (30 piece main .py, guards/checks/kits):", w_ncd(items))

    for doc in ("CLAUDE.md", "CONTRACT.md"):
        shas = w_git("log", "--reverse", "--format=%H", "--", doc).split()
        vers = [w_git("show", "%s:%s" % (s, doc)) for s in shas]
        print("8 Heaps (%s, every version):" % doc, w_heaps([v for v in vers if v]))

    print("9 Pareto (all non-merge commits):", w_pareto(commits))

    print("10 Streak (newest 300 commits):", w_streak(commits[-300:]))
    print("   Streak (older 300, same rule, for contrast):", w_streak(commits[-600:-300]))

    groups = collections.defaultdict(list)
    for p, b in texts.items():
        groups[p.split("/")[0] if "/" in p else "(root)"].append(b)
    print("11 Kolmogorov zlib ratio by top-level folder (ratio, bytes), most repetitive first:")
    for name, (r, n) in w_kolmogorov({k: b"".join(v) for k, v in groups.items()}).items():
        print("   %-20s %.3f  %d" % (name, r, n))


def w_selftest():
    ok = []
    # Benford: perfect Benford sample has chi2 ~0; all-9s is far off
    sample = []
    for d, p in zip(range(1, 10), W_BENFORD_P):
        sample += [d * 10] * round(p * 1000)
    ok.append(w_benford(sample)["chi2"] < 1 and w_benford([9] * 100)["chi2"] > 100)
    # Zipf: freq = 1000/r gives slope -1
    toks = [("t%d" % r) for r in range(1, 51) for _ in range(1000 // r)]
    ok.append(abs(w_zipf(toks)["slope"] + 1) < 0.05)
    # Lindy: a added day0 deleted day1; b added day0 alive at day10; c renamed to d
    st = [(0, [("A", "a", None), ("A", "b", None), ("A", "c", None)]),
          (86400, [("D", "a", None), ("R", "c", "d")])]
    r = w_lindy(st, 10 * 86400)
    ok.append(r["deleted"] == 1 and r["survivors"] == 2 and r["median_age_deleted_d"] == 1.0
              and r["median_age_alive_d"] == 10.0)
    # SOC: Pareto alpha=1 CCDF -> slope ~ -1
    sizes = [int(1000 / k) for k in range(1, 1001)]
    ok.append(-1.2 < w_soc(sizes)["ccdf_slope"] < -0.8)
    # churn: file x churned heavily relative to its size and is fixed later
    cs = [{"subject": "add", "files": {"x": (50, 0), "y": (50, 0), "z": (1, 0)}},
          {"subject": "fix x", "files": {"x": (1, 1)}}]
    r = w_churn(cs, {"x": 10, "y": 1000, "z": 1})
    ok.append(r["auc_relative"] == 1.0 and r["auc_absolute"] == 0.75)
    # Conway: pairs all within folders -> lift > 1
    cs = [{"files": {"a/1": 0, "a/2": 0}}, {"files": {"b/1": 0, "b/2": 0}}]
    r = w_conway(cs)
    ok.append(r["same_share"] == 1.0 and r["chance"] == 0.5 and r["lift"] == 2.0)
    # NCD: two families of near-identical texts
    rnd = random.Random(1)
    fa = bytes(rnd.randrange(256) for _ in range(400))
    fb = bytes(rnd.randrange(256) for _ in range(400))
    items = [("A", fa + b"%d" % i) for i in range(3)] + [("B", fb + b"%d" % i) for i in range(3)]
    ok.append(w_ncd(items)["nn_same_kind"] == 1.0)
    # Heaps: texts with all-distinct words -> beta 1
    ok.append(abs(w_heaps([" ".join("w%d" % i for i in range(n)) for n in (10, 100, 1000)])["beta"] - 1) < 1e-6)
    # Pareto: 5 files, f1 in every commit
    cs = [{"files": {"f1": 0}}, {"files": {"f1": 0, "f2": 0}}, {"files": {"f3": 0}},
          {"files": {"f4": 0}}, {"files": {"f5": 0, "f1": 0}}]
    r = w_pareto(cs)
    ok.append(r["commit_share"] == 0.6 and r["touch_share"] == 0.429)
    # streak: file h in every commit, others once -> p_hot 1
    cs = [{"files": {"h": 0, "o%d" % i: 0}} for i in range(15)]
    r = w_streak(cs, window=3, need=2)
    ok.append(r["p_hot"] == 1.0 and r["universe"] == 16)
    # Kolmogorov: repeated bytes compress far better than random
    r = w_kolmogorov({"rep": b"ab" * 5000, "rnd": bytes(rnd.randrange(256) for _ in range(10000))})
    ok.append(list(r)[0] == "rep" and r["rep"][0] < 0.05 and r["rnd"][0] > 0.9)
    names = ["benford", "zipf", "lindy", "soc", "churn", "conway", "ncd", "heaps", "pareto", "streak", "kolmogorov"]
    for n, good in zip(names, ok):
        print("%-11s %s" % (n, "ok" if good else "FAIL"))
    print("SELFTEST %s (%d/%d)" % ("OK" if all(ok) else "FAIL", sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if w_selftest() else 1)
    w_run()
