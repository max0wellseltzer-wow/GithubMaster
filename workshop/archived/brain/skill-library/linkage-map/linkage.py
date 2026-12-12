"""linkage - logical coupling from co-change history (linkage-map skill).

Genes that sit close on a chromosome are inherited together; files that are secretly coupled change together.
From `git log` (non-merge commits) count, for every pair of files changed in the same commit:
    support    = n(A and B changed together)
    conf(A->B) = n(A,B) / n(A)  = P(B changes | A changes)
then report the top couplings and the coupling clusters (union-find over strong pairs).

    python linkage.py REPO [--since 2026-01-01] [--max-files 30] [--min-support 2] [--min-conf 0.5] [--top 10]
                           [--path SUBDIR ...]
    python linkage.py --selftest
"""
from __future__ import annotations

import sys
import tempfile
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "ship-of-theseus"))
from theseus import GitError, build, log_commits, make_repo, require_repo, rmtree  # noqa: E402


def couplings(repo, since=None, max_files=30, paths=(), rev="HEAD") -> dict:
    """Return {n_commits, skipped_bulk, file_counts, pairs: [(a, b, support, conf_ab, conf_ba)] sorted}."""
    top = require_repo(repo)
    args = ["--no-merges", "--no-renames", rev]
    if since:
        args.append(f"--since={since}")
    args += ["--", *paths] if paths else []
    commits = log_commits(top, *args)
    fc, pc, skipped, used = Counter(), Counter(), 0, 0
    for c in commits:
        files = sorted({p for _a, _d, p in c["files"]})
        if not files:
            continue
        if len(files) > max_files:                       # bulk reformat / vendoring commits drown the signal
            skipped += 1
            continue
        used += 1
        fc.update(files)
        pc.update(combinations(files, 2))
    pairs = [(a, b, n, n / fc[a], n / fc[b]) for (a, b), n in pc.items()]
    pairs.sort(key=lambda t: (-t[2], -max(t[3], t[4]), t[0], t[1]))
    return {"n_commits": used, "skipped_bulk": skipped, "file_counts": fc, "pairs": pairs}


def clusters(pairs, min_support=2, min_conf=0.5) -> list:
    """Union-find over pairs with support >= min_support and max confidence >= min_conf; clusters of size >= 2."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, n, cab, cba in pairs:
        if n >= min_support and max(cab, cba) >= min_conf:
            parent[find(a)] = find(b)
    groups = {}
    for x in list(parent):
        groups.setdefault(find(x), []).append(x)
    return sorted((sorted(g) for g in groups.values() if len(g) > 1), key=lambda g: (-len(g), g))


def report(res, top=10, min_support=2, min_conf=0.5) -> str:
    out = [f"{res['n_commits']} commits used ({res['skipped_bulk']} bulk commits skipped), "
           f"{len(res['file_counts'])} files, {len(res['pairs'])} co-changed pairs"]
    strong = [p for p in res["pairs"] if p[2] >= min_support]
    for a, b, n, cab, cba in strong[:top]:
        out.append(f"  support={n:<4} conf {a} -> {b} = {cab:.2f}   {b} -> {a} = {cba:.2f}")
    cl = clusters(res["pairs"], min_support, min_conf)
    out.append(f"clusters (support>={min_support}, conf>={min_conf}): {len(cl)}")
    for g in cl[:top]:
        out.append(f"  [{len(g)}] " + ", ".join(g[:8]) + (" ..." if len(g) > 8 else ""))
    return "\n".join(out)


def _selftest() -> bool:
    ok, t0 = {}, time.time()
    repo = make_repo("linkage_")
    try:
        hist = []
        for i in range(6):        # api.py and client.py always together
            hist.append({"msg": f"api {i}", "files": {"api.py": f"v{i}\n", "client.py": f"v{i}\n"}})
        for i in range(4):        # api.py alone sometimes -> conf(api->client) = 6/10, conf(client->api) = 1
            hist.append({"msg": f"api solo {i}", "files": {"api.py": f"s{i}\n"}})
        hist.append({"msg": "docs", "files": {"README.md": "r\n", "api.py": "doc\n"}})   # support 1 only
        for i in range(3):        # schema + migration: a second cluster
            hist.append({"msg": f"db {i}", "files": {"db/schema.sql": f"{i}\n", "db/mig.sql": f"{i}\n"}})
        hist.append({"msg": "bulk reformat", "files": {f"f{k}.py": "x\n" for k in range(40)}})
        hist.append({"msg": "side", "branch": "side", "start": 0, "files": {"side.py": "s\n"}})
        hist.append({"msg": "merge side", "merge": len(hist) - 1, "files": {"api.py": "m\n", "client.py": "m\n"}})
        build(repo, hist)
        res = couplings(repo, max_files=30)
        top = res["pairs"][0]
        ok["top coupling is api.py <-> client.py (support 6, merges excluded)"] = top[:3] == ("api.py", "client.py", 6)
        ok["conf(api->client)=6/11, conf(client->api)=1.0"] = abs(top[3] - 6 / 11) < 1e-9 and top[4] == 1.0
        ok["bulk commit (40 files) skipped"] = res["skipped_bulk"] == 1 and "f0.py" not in res["file_counts"]
        cl = clusters(res["pairs"], 2, 0.5)
        ok["two clusters: {api, client} and {db/mig, db/schema}"] = cl == [["api.py", "client.py"], ["db/mig.sql", "db/schema.sql"]]
        ok["support-1 README pair not clustered"] = all("README.md" not in g for g in cl)
        ok["path filter restricts to db/"] = set(couplings(repo, paths=["db"])["file_counts"]) == {"db/schema.sql", "db/mig.sql"}
        ok["report renders"] = "support=6" in report(res)
        bad = tempfile.mkdtemp(prefix="linkage_nonrepo_")
        try:
            couplings(bad)
            ok["planted non-repo path raises GitError"] = False
        except GitError:
            ok["planted non-repo path raises GitError"] = True
        finally:
            rmtree(bad)
        try:
            couplings(repo, rev="no-such-branch")
            ok["unknown rev raises GitError"] = False
        except GitError:
            ok["unknown rev raises GitError"] = True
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
    ap = argparse.ArgumentParser(description="logical coupling (co-change) map from git history")
    ap.add_argument("repo")
    ap.add_argument("--since")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--max-files", type=int, default=30)
    ap.add_argument("--min-support", type=int, default=2)
    ap.add_argument("--min-conf", type=float, default=0.5)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--path", action="append", default=[])
    a = ap.parse_args(argv)
    try:
        res = couplings(a.repo, a.since, a.max_files, a.path, a.rev)
    except GitError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(report(res, a.top, a.min_support, a.min_conf))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
