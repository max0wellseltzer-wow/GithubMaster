"""historyGHM: counterfactual history. Which kind of fix is each commit, and which piece we have today would have prevented it?
No session, no tokens.

Every non-merge commit subject of `git log` is put in the first kind whose words it holds (RULES, in order). Each kind
names the piece that now stands against that mistake (a guard, a check or a kit) and a word that must appear in
workshop/maps/PIECES.md or in the repo's checks for the claim to count. A kind whose piece is present counts as
"unneeded today": its commits would not have had to be made. Kinds with no piece are the open work: commits a
new piece could remove. The classification is by words in the subject, so it is a count to argue with, not a proof.

    python -B workshop/bench/historyGHM.py                 per kind: commits, the piece, present or not; then the totals
    python -B workshop/bench/historyGHM.py --list <kind>   the subjects of one kind
    python -B workshop/bench/historyGHM.py --learning      per kind: is GHM learning? (a power-law learning curve)
    python -B workshop/bench/historyGHM.py --selftest

--learning puts the non-merge commits in order, oldest first (x = 1, 2, ... N: age counted in commits, so a busy day
is not mistaken for a sloppy one) and, per kind, fits the cumulative count of that kind's commits as a power law,
count(x) = a * x^alpha (least squares on log count against log x, one point at each commit of the kind). Its rate per
commit then goes as x^-(1-alpha): b = 1 - alpha is the learning exponent, the analogue of Wright's law (cost of the
x-th unit = K * x^-b; T. P. Wright 1936) and of the power law of practice (Newell and Rosenbloom 1981). b > 0: that
kind of fix gets rarer as the repo ages (LEARNING); b < 0: more frequent (WORSENING); within 2 standard errors of 0:
FLAT. The cumulative points are not independent, so the error is too small: read a verdict as a lead. A kind with
under MIN_LEARN commits reads `thin`. nurseGHM --chart plots these curves (learning_points).

Reads: git log (non-merge subjects), workshop/maps/PIECES.md. Writes: nothing.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULES = [   # (kind, regex on the subject, piece that stands against it, proof word that must be in PIECES.md or the repo)
    ("windows", r"windows|\bwin\b|\\x85|usercprofile|userprofile|crlf|drive path|powershell|macos|ci \d", "checkup win order + native parity", "checkup"),
    ("stale copy", r"stale|out of date|drift|twin|copy|mirror|resync|rebuild|regenerat", "doctor.base + rebuild guard", "doctor.base"),
    ("long lines", r"2000|line over|wide|tall|keep lines|line breaks?|splitlines", "clinic `wide`/`tall` + layout guard", "layout"),
    ("start-load growth", r"start[- ]load|session start|trim|carry|context|tokens?\b|bytes|too big|growth|slim|lean", "trim.pointer + sleep.brief + clinic `shallow`", "trim.pointer"),
    ("duplicate name", r"dupe|duplicate|twin|already used|same name|slug_of", "dupes guard", "dupes"),
    ("selftest", r"selftest|self-test|test fail|flaky|pin home|etxtbsy|timeout|oversleep", "checkup + gate.still", "gate.still"),
    ("port/salvage", r"salvage|port |ported|\bpr \d+|closed pr|#\d+", "mergeGHM + review of closed PRs", "mergeGHM"),
    ("secret/guard", r"secret|guard|refuse|deny|permission|leak", "secrets.write + guards", "secrets.write"),
    ("proof/bench", r"bench|proof|exam|verify|usage\.txt|sheet|surface", "verifyGHM + benchGHM", "verifyGHM"),
    ("docs/handoff", r"handoff|readme|docs?\b|map|note", "deck handoff + readmeGHM", "handoff"),
]
OTHER = "other"
MIN_LEARN = 8


def classify(subject: str) -> str:
    low = subject.lower()
    for kind, pat, _, _ in RULES:
        if re.search(pat, low):
            return kind
    return OTHER


def present(proof: str, pieces_text: str, repo: Path) -> bool:
    """The proof word is a piece name in PIECES.md, or a tool file name in the repo (loadout/, workshop/bench/)."""
    if proof in pieces_text:
        return True
    return any(repo.glob(f"loadout/**/{proof}*")) or any(repo.glob(f"workshop/bench/{proof}*"))


def tally(subjects: list, pieces_text: str, repo: Path) -> list:
    """[(kind, count, piece, present)] biggest first, with `other` last."""
    counts, rows = {}, []
    for s in subjects:
        counts[classify(s)] = counts.get(classify(s), 0) + 1
    for kind, _, piece, proof in RULES:
        if counts.get(kind):
            rows.append((kind, counts[kind], piece, present(proof, pieces_text, repo)))
    rows.sort(key=lambda r: -r[1])
    if counts.get(OTHER):
        rows.append((OTHER, counts[OTHER], "none named", False))
    return rows


def subjects_of(repo: Path) -> list:
    got = subprocess.run(["git", "log", "--no-merges", "--format=%s"], cwd=repo, capture_output=True, text=True)
    return [x for x in got.stdout.splitlines() if x.strip()]


def dated_subjects(repo: Path) -> list:
    """[(day, subject)] of the non-merge commits, oldest first."""
    got = subprocess.run(["git", "log", "--no-merges", "--reverse", "--format=%cs %s"], cwd=repo, capture_output=True, text=True)
    return [(x[:10], x[11:]) for x in got.stdout.splitlines() if len(x) > 11]


def learning_points(subjects: list) -> dict:
    """{kind: [(x, cumulative count)]}: x is the commit's place (1 = oldest) among all subjects, oldest first."""
    out: dict = {}
    for x, s in enumerate(subjects, 1):
        pts = out.setdefault(classify(s), [])
        pts.append((x, len(pts) + 1))
    return out


def learning_fit(points: list) -> dict | None:
    """Least squares of log count on log x: {alpha, b, se, a, n, verdict}; None under 3 distinct x."""
    if len({x for x, _ in points}) < 3:
        return None
    lx = [math.log(x) for x, _ in points]
    ly = [math.log(y) for _, y in points]
    n = len(points)
    mx, my = sum(lx) / n, sum(ly) / n
    sxx = sum((v - mx) ** 2 for v in lx)
    alpha = sum((u - mx) * (v - my) for u, v in zip(lx, ly)) / sxx
    a = math.exp(my - alpha * mx)
    resid = sum((v - (my + alpha * (u - mx))) ** 2 for u, v in zip(lx, ly))
    se = math.sqrt(resid / max(1, n - 2) / sxx)
    b = 1 - alpha
    verdict = "thin" if n < MIN_LEARN else "LEARNING" if b - 2 * se > 0 else "WORSENING" if b + 2 * se < 0 else "FLAT"
    return {"alpha": alpha, "b": b, "se": se, "a": a, "n": n, "verdict": verdict}


def learning_lines(subjects: list) -> list:
    """One line a kind, biggest first: count, alpha, b +- se, verdict, and the share of the first and last half."""
    pts, total = learning_points(subjects), len(subjects)
    lines = []
    for kind, p in sorted(pts.items(), key=lambda kv: -len(kv[1])):
        fit = learning_fit(p)
        if not fit:
            lines.append(f"{kind:18} {len(p):4} commits  too few to fit")
            continue
        early = sum(x <= total // 2 for x, _ in p)
        lines.append(f"{kind:18} {len(p):4} commits  alpha {fit['alpha']:.2f}  b {fit['b']:+.2f} +- {fit['se']:.2f}  "
                     f"{fit['verdict']:9}  first half {early}, second half {len(p) - early}")
    fits = [learning_fit(p) for k, p in pts.items() if k != OTHER]
    learn = sum(1 for f in fits if f and f["verdict"] == "LEARNING")
    worse = sum(1 for f in fits if f and f["verdict"] == "WORSENING")
    lines.append(f"LEARNING {learn} of {len(fits)} kinds get rarer as the repo ages, {worse} get more frequent "
                 f"(b = 1 - alpha; rate per commit ~ x^-b; {total} non-merge commits)")
    return lines


def selftest() -> int:
    assert classify("Pieces work on Windows: nap.lock") == "windows" and classify("Stale copy of the hook") == "stale copy"
    assert classify("Writers keep lines under 2000 characters") == "long lines" and classify("zzz qqq") == OTHER
    assert classify("Trim what a session carries at start") == "start-load growth"
    rows = tally(["Windows path", "Windows CI", "zzz"], "| `x/trim.pointer` |", ROOT)
    assert rows[0][:2] == ("windows", 2) and rows[-1][:3] == (OTHER, 1, "none named"), rows
    assert present("trim.pointer", "a trim.pointer b", ROOT) and not present("nonexistent-xyz", "", ROOT)
    # learning: windows fixes thin out (at 1, 2, 4, 8, ... 512), stale copies come every 10th commit throughout
    plant = ["zzz"] * 600
    for i in range(10):
        plant[2 ** i - 1] = "Windows path"
    for i in range(9, 600, 10):
        plant[i] = "Stale copy"
    pts = learning_points(plant)
    assert pts["windows"][:3] == [(1, 1), (2, 2), (4, 3)], pts["windows"][:3]
    fw, fs = learning_fit(pts["windows"]), learning_fit(pts["stale copy"])
    assert fw["verdict"] == "LEARNING" and fw["b"] > 0.5, fw
    assert fs["verdict"] == "FLAT" and abs(fs["b"]) < 0.1, fs
    late = ["zzz"] * 300 + ["Stale copy" if i % 3 == 0 else "zzz" for i in range(300)]
    assert learning_fit(learning_points(late)["stale copy"])["verdict"] == "WORSENING"
    assert learning_fit([(1, 1), (1, 2)]) is None
    lines = learning_lines(plant)
    assert lines[-1].startswith("LEARNING 1 of 2 kinds") and any(x.startswith("windows") and "LEARNING" in x for x in lines), lines
    print("historyGHM selftest ok")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    subjects = subjects_of(ROOT)
    if "--learning" in argv:
        print("\n".join(learning_lines([s for _, s in dated_subjects(ROOT)])))
        return 0
    if "--list" in argv:
        want = " ".join(argv[argv.index("--list") + 1:])
        print("\n".join(s for s in subjects if classify(s) == want) or f"no commits of kind {want!r}")
        return 0
    sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
    import mapGHM          # PIECES.md is generated, not committed: written first when missing
    pieces = mapGHM.text(ROOT)
    rows = tally(subjects, pieces, ROOT)
    for kind, n, piece, ok in rows:
        print(f"{kind:18} {n:4} commits  {'STANDS' if ok else 'OPEN  '}  {piece}")
    unneeded = sum(n for _, n, _, ok in rows if ok)
    print(f"{unneeded} of {len(subjects)} non-merge commits are of a kind a piece we have today stands against; "
          f"{sum(n for k, n, _, ok in rows if not ok and k != OTHER)} more are of a kind with no piece; {dict((k, n) for k, n, _, _ in rows).get(OTHER, 0)} are unclassified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
