"""speciation - how reproductively isolated are two branches? (speciation skill)

Two populations split from a common ancestor; while they can still interbreed they are one species. Two branches
split at their merge-base; while they still merge cleanly they are one codebase. Measures:
    ahead/behind since the merge-base, days diverged, files touched on both sides,
    conflict count of a trial merge (`git merge-tree --write-tree`, else the legacy 3-arg form) - in memory only,
    and the TREND: conflicts between points sampled at equal fractions along each side's first-parent history.
Verdict: INTERFERTILE (clean merge), HYBRID ZONE (1..hybrid_max conflicts), ISOLATED (more conflicts, divergence
older than isolated_days, or no common ancestor).

    python speciation.py REPO REF_A REF_B [--samples 4] [--hybrid-max 3] [--isolated-days 365]
    python speciation.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
import tempfile
import time
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "ship-of-theseus"))
from theseus import GitError, build, git, git_rc, make_repo, require_repo, rmtree  # noqa: E402

_MODERN = None


def has_write_tree(repo) -> bool:
    """git >= 2.38 has `merge-tree --write-tree`."""
    global _MODERN
    if _MODERN is None:
        m = re.search(r"(\d+)\.(\d+)", git(repo, "--version"))
        _MODERN = bool(m) and (int(m.group(1)), int(m.group(2))) >= (2, 38)
    return _MODERN


def conflicts(repo, a, b, legacy=False) -> list:
    """Paths that would conflict merging a and b (nothing written to refs, index or working tree)."""
    if not legacy and has_write_tree(repo):
        rc, out = git_rc(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", a, b)
        if rc not in (0, 1):
            raise GitError(f"merge-tree failed for {a} {b}")
        return sorted(set(ln for ln in out.splitlines()[1:] if ln.strip()))
    base = git(repo, "merge-base", a, b).strip()
    out = git(repo, "merge-tree", base, a, b)
    hits, cur, path = set(), False, None
    for ln in out.splitlines():
        if ln and not ln[0].isspace() and ln[0] not in "+-@\\":
            cur, path = True, None                                     # new section header ("changed in both")
        elif cur and re.match(r"\s+(our|their|base)\s+\d+ [0-9a-f]+ ", ln):
            path = ln.split(None, 3)[3]
        elif ln.startswith("+<<<<<<<") and path:
            hits.add(path)
    return sorted(hits)


def classify(n_conflicts, days, hybrid_max=3, isolated_days=365):
    if n_conflicts > hybrid_max:
        return "ISOLATED", f"{n_conflicts} conflicts"
    if days > isolated_days:
        return "ISOLATED", f"diverged {days:.0f} days"
    if n_conflicts == 0:
        return "INTERFERTILE", "clean trial merge"
    return "HYBRID ZONE", f"{n_conflicts} conflict(s)"


def _side(repo, base, tip) -> list:
    return git(repo, "rev-list", "--reverse", "--first-parent", f"{base}..{tip}").split()


def diverge(repo, a, b, samples=4, hybrid_max=3, isolated_days=365, legacy=False) -> dict:
    top = require_repo(repo)
    if a.startswith("-") or b.startswith("-"):
        raise GitError(f"refs may not start with '-': {a} {b}")
    rc, out = git_rc(top, "rev-parse", f"{a}^{{commit}}", f"{b}^{{commit}}")   # one spawn for both
    if rc != 0 or len(out.split()) != 2:
        raise GitError(f"unknown revision among: {a} {b}")
    sa, sb = out.split()
    rc, out = git_rc(top, "merge-base", sa, sb)
    if rc != 0:
        return {"a": a, "b": b, "base": None, "verdict": "ISOLATED", "why": "no common ancestor", "trend": [],
                "conflicts": [], "ahead": None, "behind": None, "days": None, "both_files": []}
    base = out.strip()
    ahead, behind = map(int, git(top, "rev-list", "--left-right", "--count", f"{sa}...{sb}").split())
    times = list(map(int, git(top, "show", "-s", "--format=%ct", base, sa, sb).split()))
    days = (max(times[1], times[2]) - times[0]) / 86400
    fa = set(git(top, "diff", "--name-only", base, sa).split("\n")) - {""}
    fb = set(git(top, "diff", "--name-only", base, sb).split("\n")) - {""}
    final = conflicts(top, sa, sb, legacy)
    trend = []
    if samples > 0:
        la, lb = _side(top, base, sa), _side(top, base, sb)
        for k in range(1, samples + 1):
            f = k / samples
            pa = la[max(0, math.ceil(f * len(la)) - 1)] if la else base
            pb = lb[max(0, math.ceil(f * len(lb)) - 1)] if lb else base
            trend.append((round(f, 3), len(conflicts(top, pa, pb, legacy))))
    verdict, why = classify(len(final), days, hybrid_max, isolated_days)
    return {"a": a, "b": b, "base": base, "ahead": ahead, "behind": behind, "days": days,
            "both_files": sorted(fa & fb), "conflicts": final, "trend": trend, "verdict": verdict, "why": why}


def report(r) -> str:
    if r["base"] is None:
        return f"{r['a']} vs {r['b']}: ISOLATED - no common ancestor"
    out = [f"{r['a']} vs {r['b']}: base {r['base'][:7]}, {r['a']} +{r['ahead']}, {r['b']} +{r['behind']}, "
           f"diverged {r['days']:.1f} days",
           f"  files touched on both sides: {len(r['both_files'])} {r['both_files'][:8]}",
           f"  trial-merge conflicts: {len(r['conflicts'])} {r['conflicts'][:8]}"]
    if r["trend"]:
        out.append("  isolation trend (fraction of each side's history -> conflicts): " +
                   ", ".join(f"{f:g}:{n}" for f, n in r["trend"]))
    out.append(f"VERDICT: {r['verdict']} ({r['why']})")
    return "\n".join(out)


def _selftest() -> bool:
    ok, t0 = {}, time.time()
    repo = make_repo("speciation_")
    try:
        body = lambda tag5, tag1="x": "\n".join([tag1, "b", "c", "d", tag5]) + "\n"   # noqa: E731
        files0 = {f"f{i}.txt": body("e") for i in range(1, 6)}
        h = [{"msg": "ancestor", "files": files0, "day": 0}]
        for i in range(1, 6):                                             # main edits line 1 of f1..f5, one per commit
            h.append({"msg": f"main f{i}", "files": {f"f{i}.txt": body("e", "MAIN")}, "day": i})
        h.append({"msg": "iso f1", "branch": "iso", "start": 0, "files": {"f1.txt": body("e", "ISO")}, "day": 1})
        for i in range(2, 6):
            h.append({"msg": f"iso f{i}", "branch": "iso", "files": {f"f{i}.txt": body("e", "ISO")}, "day": i})
        h.append({"msg": "clean", "branch": "clean", "start": 0, "files": {"f1.txt": body("CLEAN")}, "day": 2})
        h.append({"msg": "hyb", "branch": "hyb", "start": 0, "files": {"f2.txt": body("e", "HYB")}, "day": 3})
        h.append({"msg": "orphan", "branch": "orphan", "files": {"z.txt": "z\n"}, "day": 4})
        build(repo, h)
        tip_before = git(repo, "rev-parse", "main").strip()
        r = diverge(repo, "main", "clean", samples=0)
        ok["edits to distant lines of the same file -> INTERFERTILE"] = r["verdict"] == "INTERFERTILE" and r["both_files"] == ["f1.txt"]
        ok["ahead/behind 5/1"] = (r["ahead"], r["behind"]) == (5, 1)
        r = diverge(repo, "main", "hyb", samples=0)
        ok["one conflicting file -> HYBRID ZONE"] = r["verdict"] == "HYBRID ZONE" and r["conflicts"] == ["f2.txt"]
        r = diverge(repo, "main", "iso", samples=5)
        ok["five conflicting files -> ISOLATED"] = r["verdict"] == "ISOLATED" and len(r["conflicts"]) == 5
        ok["isolation trend rises 1,2,3,4,5"] = [n for _f, n in r["trend"]] == [1, 2, 3, 4, 5]
        ok["legacy 3-arg merge-tree agrees (5 conflicts)"] = len(conflicts(repo, "main", "iso", legacy=True)) == 5
        ok["long divergence alone -> ISOLATED"] = (classify(0, 400)[0] == "ISOLATED" and classify(0, 5)[0] == "INTERFERTILE"
                                                   and classify(3, 5)[0] == "HYBRID ZONE")
        ok["no common ancestor -> ISOLATED"] = diverge(repo, "main", "orphan", 0)["why"] == "no common ancestor"
        ok["trial merges moved no ref"] = git(repo, "rev-parse", "main").strip() == tip_before
        try:
            diverge(repo, "main", "no-such-ref")
            ok["planted unknown ref raises GitError"] = False
        except GitError:
            ok["planted unknown ref raises GitError"] = True
        bad = tempfile.mkdtemp(prefix="speciation_nonrepo_")
        try:
            diverge(bad, "a", "b")
            ok["non-repo path raises GitError"] = False
        except GitError:
            ok["non-repo path raises GitError"] = True
        finally:
            rmtree(bad)
    finally:
        rmtree(repo)
    ok["temp repo cleaned up"] = not repo.exists()
    ok["under 30 s"] = time.time() - t0 < 30
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    ap = argparse.ArgumentParser(description="branch divergence / reproductive isolation")
    ap.add_argument("repo")
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--hybrid-max", type=int, default=3)
    ap.add_argument("--isolated-days", type=float, default=365)
    ap.add_argument("--legacy", action="store_true", help="force the 3-arg merge-tree form")
    x = ap.parse_args(argv)
    try:
        print(report(diverge(x.repo, x.a, x.b, x.samples, x.hybrid_max, x.isolated_days, x.legacy)))
    except GitError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
