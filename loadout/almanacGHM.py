"""almanacGHM - GithubMaster's almanac, from its own git history. Read-only, stdlib, one `git log --numstat` pass.

    python loadout/almanacGHM.py [--json] [--repo <folder>] [--today YYYY-MM-DD] [--selftest]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP = set("""a an and are as at be by for from in into is it its of on or that the this to with via not no do
does did we you i my our their so but if then than too up out off over use used using add adds added fix fixes fixed
make makes made get gets set new more all any can will should when only also still now""".split())


def _clean_env() -> dict:
    """No inherited GIT_DIR / GIT_INDEX_FILE (a commit hook sets them): git must look at the repo it is told."""
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["GIT_PAGER"] = "cat"
    return e


def _git(repo: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(repo), *a], capture_output=True, text=True,
                          errors="replace", env=_clean_env())


def cut_short(repo: Path) -> bool:
    """Does this copy hold only recent history (a shallow clone)? Then no count, streak or oldest file can be told."""
    return _git(repo, "rev-parse", "--is-shallow-repository").stdout.strip() == "true"


def parse(repo: Path) -> tuple[list[dict], set[str]]:
    """Commits newest first. git's numstat pass is slow on a big history (~15 s here), so the parsed commits are
    cached in the git dir keyed by HEAD; a later run only reads the commits since the cached head. A shallow clone's
    are never cached: once the rest is fetched, HEAD is the same and the short list would stay the answer."""
    born = _git(repo, "rev-parse", "--verify", "-q", "HEAD")
    if born.returncode:                                  # `git init` and no commit yet: git log HEAD would fail
        return [], set()
    head = born.stdout.strip()
    gd = _git(repo, "rev-parse", "--absolute-git-dir").stdout.strip()
    cache = Path(gd) / "ghm-almanac-cache.json"
    old: list[dict] = []
    base = ""
    try:
        d = json.loads(cache.read_text())
        if not d["whole"]:                               # written before 2026-12-24: maybe from a shallow clone
            raise ValueError
        if d["head"] == head:
            old, base = d["commits"], head
        elif _git(repo, "merge-base", "--is-ancestor", d["head"], head).returncode == 0:
            old, base = d["commits"], d["head"]
    except (OSError, ValueError, KeyError):
        pass
    new = _parse_log(repo, f"{base}..{head}" if base else head) if base != head else []
    commits = new + old
    if (new or not old) and not cut_short(repo):
        try:
            cache.write_text(json.dumps({"head": head, "commits": commits, "whole": True}))
        except OSError:
            pass
    tracked = set(_git(repo, "ls-files", "-z").stdout.split("\x00")) - {""}
    return commits, tracked


def _parse_log(repo: Path, rev: str) -> list[dict]:
    out = subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(repo), "log", "--no-renames", "--numstat",
                          "--format=%x01%H%x02%ai%x02%s", rev], capture_output=True, text=True,
                         errors="replace", env=_clean_env(), check=True).stdout
    commits = []
    num = re.compile(r"(\d+|-)\t(\d+|-)\t(.+)$")
    for chunk in out.split("\x01")[1:]:
        head, _, body = chunk.partition("\n")
        h, ai, subj = head.split("\x02", 2)
        files = []
        size = 0
        for rec in body.splitlines():
            m = num.match(rec)
            if m:
                x = int(m[1]) if m[1] != "-" else 0
                y = int(m[2]) if m[2] != "-" else 0
                files.append((m[3], x, y))
                size += x + y
        commits.append({"sha": h, "date": ai[:10], "hour": int(ai[11:13]), "subj": subj, "files": files, "size": size})
    return commits


def compute(commits, tracked, today):
    r: dict = {"commits": len(commits)}
    if not commits:
        return r
    days = Counter(c["date"] for c in commits)
    d, n = max(days.items(), key=lambda kv: (kv[1], kv[0]))
    r["busiest_day"] = {"date": d, "commits": n}
    hours = Counter(c["hour"] for c in commits)
    h, n = max(hours.items(), key=lambda kv: (kv[1], -kv[0]))
    r["busiest_hour"] = {"hour": h, "commits": n}
    ords = sorted({datetime.date.fromisoformat(x).toordinal() for x in days})
    best = cur = 1
    end = ords[0]
    for a, b in zip(ords, ords[1:]):
        cur = cur + 1 if b == a + 1 else 1
        if cur > best:
            best, end = cur, b
    r["longest_streak"] = {"days": best, "ends": datetime.date.fromordinal(end if best > 1 else ords[0]).isoformat()}
    touches: Counter = Counter()
    last: dict[str, str] = {}
    for c in commits:  # newest first
        for f, a, dl in c["files"]:
            touches[f] += 1
            last.setdefault(f, c["date"])
    live = [(f, n) for f, n in touches.items() if f in tracked]
    if live:
        f, n = max(live, key=lambda kv: (kv[1], kv[0]))
        r["most_rewritten"] = {"file": f, "commits": n}
        f = min((f for f, _ in live), key=lambda f: (last[f], f))
        r["fossil"] = {"file": f, "last_touched": last[f]}
    sized = [c for c in commits if c["size"] > 0]
    if sized:
        b = max(sized, key=lambda c: c["size"])
        r["biggest_commit"] = {"sha": b["sha"][:8], "lines": b["size"], "subject": b["subj"][:70]}
        r["median_commit_lines"] = statistics.median(c["size"] for c in sized)
    words = Counter(w for c in commits for w in re.findall(r"[a-z][a-z'-]{2,}", c["subj"].lower()) if w not in STOP)
    if words:
        w, n = max(words.items(), key=lambda kv: (kv[1], kv[0]))
        r["top_word"] = {"word": w, "count": n}
    month = today.isoformat()[:7]
    if not any(c["date"].startswith(month) for c in commits):
        month = commits[0]["date"][:7]
    grow: Counter = Counter()
    for c in commits:
        if c["date"].startswith(month):
            for f, a, dl in c["files"]:
                p = f.split("/")
                grow["/".join(p[:2]) if len(p) > 2 else p[0] if len(p) > 1 else "."] += a - dl
    if grow:
        f, n = max(grow.items(), key=lambda kv: (kv[1], kv[0]))
        r["fastest_folder"] = {"month": month, "folder": f, "net_lines": n}
    r["night_owl"] = {"share_pct": round(100 * sum(1 for c in commits if c["hour"] < 5) / len(commits), 1)}
    here = [c for c in commits if c["date"][8:10] == today.isoformat()[8:10] and c["date"][:7] < today.isoformat()[:7]]
    r["on_this_day"] = {"count": len(here), "examples": [f'{c["date"]} {c["subj"][:60]}' for c in here[:3]]}
    return r


def lines(r) -> list[str]:
    if r["commits"] == 0:
        return ["GithubMaster almanac: no commits yet."]
    if r.get("cut_short"):
        return ["GithubMaster almanac: cannot tell, this copy holds only recent history: run git fetch --unshallow, then ask again."]
    o = [f'GithubMaster almanac ({r["commits"]} commits)']
    g = r.get
    if g("busiest_day"):
        o.append(f'Busiest day: {r["busiest_day"]["date"]} with {r["busiest_day"]["commits"]} commits; busiest hour: '
                 f'{r["busiest_hour"]["hour"]:02d}:00 with {r["busiest_hour"]["commits"]}.')
    o.append(f'Longest streak: {r["longest_streak"]["days"]} days in a row with commits, ending {r["longest_streak"]["ends"]}.')
    if g("most_rewritten"):
        o.append(f'Most rewritten file: {r["most_rewritten"]["file"]} ({r["most_rewritten"]["commits"]} commits).')
        o.append(f'Fossil: {r["fossil"]["file"]}, untouched since {r["fossil"]["last_touched"]}.')
    if g("biggest_commit"):
        b = r["biggest_commit"]
        o.append(f'Biggest commit: {b["sha"]}, {b["lines"]} lines changed ({b["subject"]}).')
        o.append(f'Median commit: {r["median_commit_lines"]:g} lines changed.')
    if g("top_word"):
        o.append(f'Favourite word in commit subjects: "{r["top_word"]["word"]}" ({r["top_word"]["count"]} times).')
    if g("fastest_folder"):
        f = r["fastest_folder"]
        o.append(f'Fastest-growing folder in {f["month"]}: {f["folder"]} ({f["net_lines"]:+d} lines).')
    o.append(f'Night owl share (00:00-05:00): {r["night_owl"]["share_pct"]}% of commits.')
    t = r["on_this_day"]
    o.append(f'On this day: {t["count"]} commits on this day-of-month in earlier months'
             + (f': {"; ".join(t["examples"])}.' if t["count"] else "."))
    return o


def almanac(repo: Path, today=None) -> dict:
    if cut_short(repo):
        return {"commits": None, "cut_short": True}
    c, t = parse(repo)
    return compute(c, t, today or datetime.date.today())


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)

        def git(*a, when=None):
            env = dict(_clean_env(), GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                       GIT_COMMITTER_EMAIL="t@t")
            if when:
                env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when
            subprocess.run(["git", "-C", t, *a], env=env, check=True, capture_output=True)

        git("init", "-q")
        assert parse(repo)[0] == [], "a repo with no commits yet is an empty almanac, not a crash"
        plan = [("2026-11-10T03:00:00", "old.txt", 1, "alpha parser rewrite"),
                ("2026-11-11T14:00:00", "hot.txt", 2, "alpha parser tweak"),
                ("2026-11-12T14:30:00", "hot.txt", 3, "alpha cleanup"),
                ("2026-11-20T14:45:00", "hot.txt", 4, "beta fix"),
                ("2026-12-10T22:00:00", "src/app/big.txt", 50, "big alpha thing")]
        for when, f, n, s in plan:
            p = repo / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(f"{s} {i}\n" for i in range(n)))
            git("add", "-A")
            git("commit", "-q", "-m", s, when=when + " +0000")
        r = almanac(repo, datetime.date(2026, 12, 10))
        assert r["commits"] == 5, r
        assert r["busiest_hour"] == {"hour": 14, "commits": 3}, r
        assert r["longest_streak"]["days"] == 3 and r["longest_streak"]["ends"] == "2026-11-12", r
        assert r["most_rewritten"]["file"] == "hot.txt" and r["most_rewritten"]["commits"] == 3, r
        assert r["fossil"]["file"] == "old.txt", r
        assert r["biggest_commit"]["lines"] == 50, r
        assert r["top_word"]["word"] == "alpha", r
        assert r["fastest_folder"]["folder"] == "src/app", r
        assert r["night_owl"]["share_pct"] == 20.0, r
        assert r["median_commit_lines"] == 5, r
        assert r["on_this_day"]["count"] == 1 and "2026-11-10" in r["on_this_day"]["examples"][0], r
        assert len(lines(r)) == 11
        # a copy with only recent history is told so, and the short list does not stay after the rest is fetched
        short = repo / "short"
        git("clone", "-q", "--depth", "1", repo.resolve().as_uri(), str(short))
        got = lines(almanac(short, datetime.date(2026, 12, 10)))
        assert len(got) == 1 and "cannot tell" in got[0], got
        assert len(parse(short)[0]) == 1
        _git(short, "fetch", "-q", "--unshallow")
        got = almanac(short, datetime.date(2026, 12, 10))
        assert got["commits"] == 5, got
    print("almanacGHM selftest OK")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--today")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not Path(a.repo).is_dir():             # "no commits yet" was said of a folder that is not there
        print(f"REFUSED: {a.repo} is not a folder")
        return 1
    today = datetime.date.fromisoformat(a.today) if a.today else None
    r = almanac(Path(a.repo), today)
    print(json.dumps(r, indent=1) if a.json else "\n".join(lines(r)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
