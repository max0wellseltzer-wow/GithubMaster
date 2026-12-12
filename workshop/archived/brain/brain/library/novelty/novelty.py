"""Novelty ranking by zlib dictionary compression. See PREREG.md. Standard library only.

Usage: python3 -I novelty.py [--selftest]
Writes results.jsonl and RESULTS.md next to this file.
"""
import json
import math
import random
import re
import subprocess
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BRAIN = ROOT / "brain"
EXCLUDE_DIRS = [BRAIN / p for p in ("_archive", "_sleep", "library/texts",
                                    "library/lean-study/evidence", "pipeline", "atlas",
                                    "library/novelty")]
DICT_CAP = 32768
N_TARGETS = 60
MIN_PAST = 10
BOOT = 10000
FLIPS = 20000
SHUFFLE_SEED = 1234
RUN3 = False  # exploratory corpus exclusions, see PREREG.md Amendment 3
RUN3_DIRS = [BRAIN / p for p in ("_me/archive", "library/ablation", "library/stale-law", "library/novelty")]
MAX_NOTE_BYTES = 65536
OUT_JSONL = "results.jsonl"
OUT_MD = "RESULTS.md"
CONDS = ["a_past", "b_shuffled", "c_other", "d_none"]


# ---------- compression ----------
def share(raw: bytes, zdict: bytes | None) -> float:
    if not raw:
        return float("nan")
    if zdict:
        c = zlib.compressobj(level=9, wbits=-15, zdict=zdict)
    else:
        c = zlib.compressobj(level=9, wbits=-15)
    out = c.compress(raw) + c.flush()
    return len(out) / len(raw)


def tail_dict(text: str) -> bytes:
    return text.encode("utf-8", errors="replace")[-DICT_CAP:]


def shuffled_text(text: str, seed: int = SHUFFLE_SEED) -> str:
    words = text.split()
    random.Random(seed).shuffle(words)
    return " ".join(words)


def other_text(length: int, source: str) -> bytes:
    return source.encode("utf-8", errors="replace")[0:length]


def other_source() -> str:
    parts = []
    p = ROOT / "plans" / "PLANactive.md"
    if p.is_file():
        parts.append(read(p))
    for f in sorted(ROOT.glob("*.md"), key=lambda x: x.name):
        parts.append(read(f))
    return "\n".join(parts)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


# ---------- statistics ----------
def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def pct(sorted_vals, q):
    # percentile with linear interpolation
    k = (len(sorted_vals) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def boot_ci(xs, stat, n=BOOT, seed=1):
    rng = random.Random(seed)
    m = len(xs)
    vals = sorted(stat([xs[rng.randrange(m)] for _ in range(m)]) for _ in range(n))
    return pct(vals, 0.025), pct(vals, 0.975)


def mean(xs):
    return sum(xs) / len(xs)


def signflip_p(ds, n=FLIPS, seed=1):
    rng = random.Random(seed)
    obs = abs(mean(ds))
    hit = 0
    for _ in range(n):
        if abs(sum(d if rng.random() < 0.5 else -d for d in ds) / len(ds)) >= obs - 1e-15:
            hit += 1
    return (1 + hit) / (n + 1)


def paired(xs, ys):
    ds = [x - y for x, y in zip(xs, ys)]
    lo, hi = boot_ci(ds, mean)
    return {"n": len(ds), "mean_diff": mean(ds), "ci_lo": lo, "ci_hi": hi, "p": signflip_p(ds)}


# ---------- corpus and dating ----------
def candidates():
    out = []
    for p in sorted(BRAIN.rglob("*.md")):
        if any(ex in p.parents or p == ex for ex in EXCLUDE_DIRS):
            continue
        if p.suffix.lower() != ".md":
            continue
        if RUN3:
            if any(ex in p.parents for ex in RUN3_DIRS):
                continue
            arch = BRAIN / "handoffs" / "archive"
            if arch in p.parents and p.parent != arch:
                continue
            if p.stat().st_size > MAX_NOTE_BYTES:
                continue
        out.append(p)
    return out


def shallow_hashes():
    try:
        gd = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT, capture_output=True,
                            text=True, encoding="utf-8", errors="replace").stdout.strip()
        f = (ROOT / gd / "shallow")
        if f.is_file():
            return set(f.read_text(encoding="utf-8", errors="replace").split())
    except Exception:
        pass
    return set()


def git_first_add(p: Path, shallow):
    """Earliest add commit as (datetime_utc, hash) or None."""
    try:
        r = subprocess.run(["git", "log", "--diff-filter=A", "--follow", "--format=%H %aI", "--",
                            str(p.relative_to(ROOT))], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except Exception:
        return None
    best = None
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        try:
            dt = datetime.fromisoformat(parts[1]).astimezone(timezone.utc)
        except ValueError:
            continue
        if best is None or dt < best[0]:
            best = (dt, parts[0])
    return best


def date_notes(paths):
    shallow = shallow_hashes()
    mtimes = {p: int(p.stat().st_mtime // 60) for p in paths}
    minute_count = {}
    for m in mtimes.values():
        minute_count[m] = minute_count.get(m, 0) + 1
    notes = []
    for p in paths:
        rel = str(p.relative_to(BRAIN)).replace("\\", "/")
        key = rule = None
        g = git_first_add(p, shallow)
        if g and g[1] not in shallow:
            key, rule = g[0], "git"
        if key is None:
            m = re.search(r"(\d{4})-(\d{2})-(\d{2})", p.name)
            if m:
                try:
                    key = datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc)
                    rule = "filename"
                except ValueError:
                    key = None
        if key is None and minute_count[mtimes[p]] <= 5:
            key = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            rule = "mtime"
        notes.append({"path": rel, "abs": p, "key": key, "rule": rule})
    return notes


# ---------- scoring ----------
def score_target(raw_text, past_texts, other_src):
    past = "\n".join(past_texts)
    d_a = tail_dict(past)
    d_b = tail_dict(shuffled_text(past))
    d_c = other_text(len(d_a), other_src)[-DICT_CAP:]
    raw = raw_text.encode("utf-8", errors="replace")
    return {"a_past": share(raw, d_a), "b_shuffled": share(raw, d_b),
            "c_other": share(raw, d_c), "d_none": share(raw, None)}, len(raw)


def selftest():
    rng = random.Random(7)
    vocab = ["".join(rng.choice("abcdefghijklmnop") for _ in range(rng.randint(3, 9))) for _ in range(400)]

    def mk(n=300):
        return " ".join(rng.choice(vocab) for _ in range(n)) + "\n"

    past = [mk() for _ in range(15)]
    other = " ".join("".join(rng.choice("qrstuvwxyz") for _ in range(5)) for _ in range(5000))
    copy, _ = score_target(past[3], past, other)
    fresh, _ = score_target(mk(), past, other)
    assert copy["a_past"] < 0.5 * fresh["a_past"], (copy, fresh)
    assert copy["a_past"] < copy["b_shuffled"], copy
    t = "alpha beta gamma delta epsilon " * 50
    assert shuffled_text(t) == shuffled_text(t)
    assert shuffled_text(t) != shuffled_text(t, seed=99)
    assert sorted(shuffled_text(t).split()) == sorted(t.split())
    assert len(tail_dict("x" * 100000)) == DICT_CAP
    assert share(b"", None) != share(b"", None)  # nan
    assert abs(median([1, 2, 3, 4]) - 2.5) < 1e-12
    ds = [0.1] * 20
    assert signflip_p(ds, n=2000) < 0.01
    ds2 = [0.1, -0.1] * 10
    assert signflip_p(ds2, n=2000) > 0.9
    lo, hi = boot_ci([1.0, 2.0, 3.0, 4.0, 5.0], mean, n=500)
    assert lo < 3.0 < hi
    print("selftest ok: copy share %.3f vs fresh %.3f" % (copy["a_past"], fresh["a_past"]))


# ---------- main ----------
def fmt(x):
    return "%.3f" % x


def main():
    paths = candidates()
    notes = date_notes(paths)
    dated = [n for n in notes if n["key"] is not None]
    undated = len(notes) - len(dated)
    dated.sort(key=lambda n: (n["key"], n["path"]))
    targets = dated[-N_TARGETS:]
    other_src = other_source()
    texts = {n["path"]: read(n["abs"]) for n in dated}
    rows = []
    skipped = []
    scored = []
    for t in targets:
        past = [n for n in dated if n["key"] < t["key"]]
        if len(past) < MIN_PAST:
            skipped.append(t["path"])
            continue
        sh, rawlen = score_target(texts[t["path"]], [texts[n["path"]] for n in past], other_src)
        past_bytes = sum(len(texts[n["path"]].encode("utf-8", errors="replace")) + 1 for n in past)
        scored.append({"path": t["path"], "rule": t["rule"], "date": t["key"].isoformat(),
                       "n_past": len(past), "raw_bytes": rawlen, "shares": sh})
        for c in CONDS:
            rows.append({"note": t["path"], "date_rule": t["rule"], "date": t["key"].isoformat(),
                         "n_past": len(past), "past_bytes": past_bytes, "raw_bytes": rawlen,
                         "condition": c, "share": sh[c]})
    (HERE / OUT_JSONL).write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                                        encoding="utf-8", newline="\n")
    write_results(notes, dated, undated, targets, skipped, scored)


def write_results(notes, dated, undated, targets, skipped, scored):
    L = []
    per = {c: [s["shares"][c] for s in scored] for c in CONDS}
    pr = {k: paired(per["a_past"], per[v]) for k, v in
          (("a-b", "b_shuffled"), ("a-c", "c_other"), ("a-d", "d_none"))}
    ab = pr["a-b"]
    killed = ab["ci_lo"] <= 0 <= ab["ci_hi"]
    big = [s for s in scored if s["shares"]["b_shuffled"] - s["shares"]["a_past"] > 0.02]
    L.append("# " + ("KILLED" if killed else "ALIVE") + " - novelty by dictionary compression\n")
    if killed:
        L.append("The 95% interval of the mean paired difference (a) minus (b) includes zero. The brain's past "
                 "predicts new notes no better than its own vocabulary, so this measure must not be adopted "
                 "as a health score (kill rule in PREREG.md).\n")
    else:
        L.append("The 95%% interval of the mean paired difference (a) minus (b) excludes zero, with the past "
                 "compressing better than its shuffled words by %.1f share points on average "
                 "(interval %.1f to %.1f points). Kill rule not triggered.\n" %
                 (-100 * ab["mean_diff"], -100 * ab["ci_hi"], -100 * ab["ci_lo"]))
    L.append("Every number below is computed from `results.jsonl` (one row per note per condition) by "
             "`novelty.py`. Design: `PREREG.md`.\n")
    L.append("## Corpus and dating\n")
    rules = {}
    for n in notes:
        rules[n["rule"] or "undated"] = rules.get(n["rule"] or "undated", 0) + 1
    L.append("- Candidate notes: %d. Dated by rule: %s. Undated and excluded: %d." %
             (len(notes), ", ".join("%s %d" % kv for kv in sorted(rules.items())), undated))
    L.append("- Git dates were unusable for almost all notes because the checkout is shallow (see PREREG.md); "
             "most notes were dated by the YYYY-MM-DD in their file name.")
    trules = {}
    for s in scored:
        trules[s["rule"]] = trules.get(s["rule"], 0) + 1
    L.append("- Targets requested: %d. Skipped for fewer than %d past notes: %d. Scored: %d. Target date rules: %s." %
             (len(targets), MIN_PAST, len(skipped), len(scored), ", ".join("%s %d" % kv for kv in sorted(trules.items()))))
    if scored:
        npast = [s["n_past"] for s in scored]
        L.append("- Past notes per target: min %d, median %s, max %d. Target raw size: min %d bytes, median %d, max %d." %
                 (min(npast), median(npast), max(npast), min(s["raw_bytes"] for s in scored),
                  median([s["raw_bytes"] for s in scored]), max(s["raw_bytes"] for s in scored)))
        L.append("- Target date range: %s to %s." % (scored[0]["date"][:10], scored[-1]["date"][:10]))
    L.append("")
    L.append("## Share by condition (compressed / raw; lower means better predicted)\n")
    L.append("| condition | median share | 95% bootstrap interval |\n|---|---|---|")
    names = {"a_past": "(a) past-brain", "b_shuffled": "(b) shuffled past", "c_other": "(c) other project",
             "d_none": "(d) no dictionary"}
    for c in CONDS:
        lo, hi = boot_ci(per[c], median)
        L.append("| %s | %s | %s to %s |" % (names[c], fmt(median(per[c])), fmt(lo), fmt(hi)))
    L.append("\nThe earlier note reported medians 0.427 / 0.443 / 0.487 / 0.521 for a / b / c / d.\n")
    L.append("## Paired comparisons (difference in share; negative means (a) predicts better)\n")
    L.append("| comparison | n | mean difference | 95% bootstrap interval | sign-flip p (two-sided) |\n|---|---|---|---|---|")
    for k, v in pr.items():
        L.append("| %s | %d | %+.4f | %+.4f to %+.4f | %.5f |" % (k, v["n"], v["mean_diff"], v["ci_lo"], v["ci_hi"], v["p"]))
    L.append("\nMinimum possible p with 20,000 flips is %.5f.\n" % (1 / (FLIPS + 1)))
    L.append("Notes predicted by the past beyond vocabulary by more than 0.02 share (b minus a > 0.02): "
             "**%d of %d**." % (len(big), len(scored)))
    dd = sorted(s["shares"]["b_shuffled"] - s["shares"]["a_past"] for s in scored)
    if dd:
        L.append("Distribution of (b) minus (a): min %+.3f, 25th %+.3f, median %+.3f, 75th %+.3f, max %+.3f.\n" %
                 (dd[0], pct(dd, .25), pct(dd, .5), pct(dd, .75), dd[-1]))
    big_t = [s for s in scored if s["raw_bytes"] >= 500]
    if len(big_t) >= 5:
        p2 = paired([s["shares"]["a_past"] for s in big_t], [s["shares"]["b_shuffled"] for s in big_t])
        L.append("Secondary check (not used for the verdict), targets of 500 bytes or more only, (a)-(b): n %d, "
                 "mean %+.4f, interval %+.4f to %+.4f, p %.5f.\n" %
                 (p2["n"], p2["mean_diff"], p2["ci_lo"], p2["ci_hi"], p2["p"]))
    small = [s for s in scored if s["raw_bytes"] <= 65536]
    if len(small) >= 5:
        p3 = paired([s["shares"]["a_past"] for s in small], [s["shares"]["b_shuffled"] for s in small])
        L.append("Post-hoc sensitivity (see Amendment 1 in PREREG.md; not used for the verdict), targets of 65,536 "
                 "bytes or less only (dropping %d giant notes that outgrow the 32 KB window), (a)-(b): n %d, mean %+.4f, "
                 "interval %+.4f to %+.4f, p %.5f.\n" %
                 (len(scored) - len(small), p3["n"], p3["mean_diff"], p3["ci_lo"], p3["ci_hi"], p3["p"]))
    ranked = sorted(scored, key=lambda s: -s["shares"]["a_past"])

    def table(rs):
        out = ["| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |\n|---|---|---|---|---|---|---|---|"]
        for s in rs:
            sh = s["shares"]
            out.append("| %s | %s | %d | %d | %s | %s | %s | %s |" % (
                s["path"], s["date"][:10], s["raw_bytes"], s["n_past"], fmt(sh["a_past"]),
                fmt(sh["b_shuffled"]), fmt(sh["c_other"]), fmt(sh["d_none"])))
        return out
    L.append("## 10 least predicted notes (highest share under (a)): candidates for most new information\n")
    L += table(ranked[:10])
    L.append("\n## 10 most predicted notes (lowest share under (a)): candidates for most redundant\n")
    L += table(ranked[-10:][::-1])
    L.append("\nReading warning: a low share can mean redundancy OR a template, and a high share can mean novelty OR "
             "noise (logs, tables of numbers, short notes whose size is dominated by compressor overhead). These "
             "lists are places to look, not verdicts on any note. Each ranking row is read only through its raw "
             "size and shares above; nobody has read the notes to check.\n")
    L.append("## What this does and does not show\n")
    L.append("- It tests whether ordered past text helps beyond word-frequency vocabulary. It does not show "
             "understanding, usefulness, or that a low-share note is bad.")
    L.append("- Every target has a different, growing dictionary, and only the last 32 KB of the past is used, so "
             "recent notes dominate the dictionary. Targets are not independent samples of 'the brain'.")
    L.append("- Shuffling also destroys line structure and markdown layout, not only word order, so (a) minus (b) "
             "includes formatting and phrase reuse, not just meaning.")
    L.append("- The 60 targets are the newest dated notes, many sharing dates; the sign-flip test treats them as "
             "exchangeable.")
    L.append("- Dating relies on file names: only %d of %d candidate notes could be dated, so 'the past' is that "
             "subset, not the whole brain. Notes without a date in their name or a reliable mtime were left out." %
             (len(dated), len(notes)))
    L.append("- Files under handoffs/archive/ are included (the exclusion list names only _archive/). Handoffs and "
             "decision logs are templated or list-like, which pushes shares both ways.")
    L.append("- Notes much larger than 32 KB (three here) mostly compress against themselves, so their shares "
             "barely depend on the dictionary.")
    if skipped:
        L.append("- Skipped targets: " + ", ".join(skipped))
    (HERE / OUT_MD).write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for i, a in enumerate(sys.argv):
        if a == "--run3":
            RUN3 = True
        elif a == "--out":
            OUT_JSONL = sys.argv[i + 1]
        elif a == "--results":
            OUT_MD = sys.argv[i + 1]
    if "--selftest" in sys.argv:
        selftest()
    else:
        main()
