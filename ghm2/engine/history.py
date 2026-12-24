"""history: what a repo's own past says. The almanac (records from one `git log --numstat` pass, cached in the git
dir by HEAD) and the fortune (one lesson from the repo's notes: LESSONS.md, memory/, rejected ideas, CONSTITUTION.md).
"""

from __future__ import annotations

import datetime
import json
import os
import random
import re
import statistics
import subprocess
from collections import Counter
from pathlib import Path

# ------------------------------------------------------------------ the almanac

STOP = set("""a an and are as at be by for from in into is it its of on or that the this to with via not no do
does did we you i my our their so but if then than too up out off over use used using add adds added fix fixes fixed
make makes made get gets set new more all any can will should when only also still now""".split())
CACHE = "ghm-almanac-cache.json"


def _env() -> dict:
    """The environment for git, minus anything git lent us, with no pager."""
    kept = dict(os.environ)
    for key in [k for k in kept if k.startswith("GIT_")]:
        del kept[key]
    return {**kept, "GIT_PAGER": "cat"}


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(repo), *args], capture_output=True, text=True,
                          errors="replace", env=_env())


def _log(repo: Path, rev: str) -> list[dict]:
    out = _git(repo, "log", "--no-renames", "--numstat", "--format=%x01%H%x02%ai%x02%s", rev)
    if out.returncode:
        raise subprocess.CalledProcessError(out.returncode, "git log", out.stdout, out.stderr)
    stat = re.compile(r"(\d+|-)\t(\d+|-)\t(.+)$")
    commits = []
    for chunk in out.stdout.split("\x01")[1:]:
        head, _, body = chunk.partition("\n")
        sha, ai, subject = head.split("\x02", 2)
        files = []
        for record in body.splitlines():
            m = stat.match(record)
            if m:
                files.append((m[3], int(m[1]) if m[1] != "-" else 0, int(m[2]) if m[2] != "-" else 0))
        commits.append({"sha": sha, "date": ai[:10], "hour": int(ai[11:13]), "subj": subject, "files": files,
                        "size": sum(a + d for _, a, d in files)})
    return commits


def only_recent(repo: Path) -> bool:
    """Does this copy hold only recent history (a shallow clone)? Then no count, streak or oldest file can be told."""
    return _git(repo, "rev-parse", "--is-shallow-repository").stdout.strip() == "true"


def commits_of(repo: Path) -> tuple[list[dict], set]:
    """Commits newest first, and the files git tracks now. Parsed commits are cached by HEAD, a shallow clone's never:
    HEAD stays the same when the rest is fetched."""
    born = _git(repo, "rev-parse", "--verify", "-q", "HEAD")
    if born.returncode:
        return [], set()
    head = born.stdout.strip()
    cache = Path(_git(repo, "rev-parse", "--absolute-git-dir").stdout.strip()) / CACHE
    old, base = [], ""
    try:
        saved = json.loads(cache.read_text())
        if not saved["whole"]:
            raise ValueError
        if saved["head"] == head:
            old, base = saved["commits"], head
        elif _git(repo, "merge-base", "--is-ancestor", saved["head"], head).returncode == 0:
            old, base = saved["commits"], saved["head"]
    except (OSError, ValueError, KeyError):
        pass
    new = _log(repo, f"{base}..{head}" if base else head) if base != head else []
    commits = new + old
    if (new or not old) and not only_recent(repo):
        try:
            cache.write_text(json.dumps({"head": head, "commits": commits, "whole": True}))
        except OSError:
            pass
    return commits, set(_git(repo, "ls-files", "-z").stdout.split("\x00")) - {""}


def _top(counter: Counter, key):
    return max(counter.items(), key=key)


def almanac(repo: Path, today: datetime.date | None = None) -> dict:
    today = today or datetime.date.today()
    if only_recent(repo):
        return {"commits": None, "cut_short": True}
    commits, tracked = commits_of(repo)
    r: dict = {"commits": len(commits)}
    if not commits:
        return r
    days = Counter(c["date"] for c in commits)
    d, n = _top(days, lambda kv: (kv[1], kv[0]))
    r["busiest_day"] = {"date": d, "commits": n}
    h, n = _top(Counter(c["hour"] for c in commits), lambda kv: (kv[1], -kv[0]))
    r["busiest_hour"] = {"hour": h, "commits": n}
    ords = sorted({datetime.date.fromisoformat(x).toordinal() for x in days})
    best = run = 1
    end = ords[0]
    for a, b in zip(ords, ords[1:]):
        run = run + 1 if b == a + 1 else 1
        if run > best:
            best, end = run, b
    r["longest_streak"] = {"days": best, "ends": datetime.date.fromordinal(end if best > 1 else ords[0]).isoformat()}
    touches, last = Counter(), {}
    for c in commits:
        for f, _, _ in c["files"]:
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
        big = max(sized, key=lambda c: c["size"])
        r["biggest_commit"] = {"sha": big["sha"][:8], "lines": big["size"], "subject": big["subj"][:70]}
        r["median_commit_lines"] = statistics.median(c["size"] for c in sized)
    words = Counter(w for c in commits for w in re.findall(r"[a-z][a-z'-]{2,}", c["subj"].lower()) if w not in STOP)
    if words:
        w, n = _top(words, lambda kv: (kv[1], kv[0]))
        r["top_word"] = {"word": w, "count": n}
    month = today.isoformat()[:7]
    if not any(c["date"].startswith(month) for c in commits):
        month = commits[0]["date"][:7]
    grow = Counter()
    for c in commits:
        if c["date"].startswith(month):
            for f, a, dl in c["files"]:
                p = f.split("/")
                grow["/".join(p[:2]) if len(p) > 2 else p[0] if len(p) > 1 else "."] += a - dl
    if grow:
        f, n = _top(grow, lambda kv: (kv[1], kv[0]))
        r["fastest_folder"] = {"month": month, "folder": f, "net_lines": n}
    r["night_owl"] = {"share_pct": round(100 * sum(1 for c in commits if c["hour"] < 5) / len(commits), 1)}
    here = [c for c in commits if c["date"][8:10] == today.isoformat()[8:10] and c["date"][:7] < today.isoformat()[:7]]
    r["on_this_day"] = {"count": len(here), "examples": [f'{c["date"]} {c["subj"][:60]}' for c in here[:3]]}
    return r


def almanac_lines(r: dict) -> list[str]:
    if r["commits"] == 0:
        return ["GithubMaster almanac: no commits yet."]
    if r.get("cut_short"):
        return ["GithubMaster almanac: cannot tell, this copy holds only recent history: run git fetch --unshallow, then ask again."]
    out = [f'GithubMaster almanac ({r["commits"]} commits)']
    if r.get("busiest_day"):
        out.append(f'Busiest day: {r["busiest_day"]["date"]} with {r["busiest_day"]["commits"]} commits; busiest hour: '
                   f'{r["busiest_hour"]["hour"]:02d}:00 with {r["busiest_hour"]["commits"]}.')
    out.append(f'Longest streak: {r["longest_streak"]["days"]} days in a row with commits, ending {r["longest_streak"]["ends"]}.')
    if r.get("most_rewritten"):
        out.append(f'Most rewritten file: {r["most_rewritten"]["file"]} ({r["most_rewritten"]["commits"]} commits).')
        out.append(f'Fossil: {r["fossil"]["file"]}, untouched since {r["fossil"]["last_touched"]}.')
    if r.get("biggest_commit"):
        b = r["biggest_commit"]
        out.append(f'Biggest commit: {b["sha"]}, {b["lines"]} lines changed ({b["subject"]}).')
        out.append(f'Median commit: {r["median_commit_lines"]:g} lines changed.')
    if r.get("top_word"):
        out.append(f'Favourite word in commit subjects: "{r["top_word"]["word"]}" ({r["top_word"]["count"]} times).')
    if r.get("fastest_folder"):
        f = r["fastest_folder"]
        out.append(f'Fastest-growing folder in {f["month"]}: {f["folder"]} ({f["net_lines"]:+d} lines).')
    out.append(f'Night owl share (00:00-05:00): {r["night_owl"]["share_pct"]}% of commits.')
    t = r["on_this_day"]
    out.append(f'On this day: {t["count"]} commits on this day-of-month in earlier months'
               + (f': {"; ".join(t["examples"])}.' if t["count"] else "."))
    return out


# ------------------------------------------------------------------ the fortune

SHORTEST, LONGEST = 25, 220


def _clean(t: str) -> str:
    """Markdown down to plain words: link citations dropped, links to their text, code and bold marks gone."""
    for pattern, put in ((r"\(\[[^\]]*\]\([^)]*\)\)", ""), (r"\[([^\]]*)\]\([^)]*\)", r"\1"), (r"[`*]", "")):
        t = re.sub(pattern, put, t)
    return " ".join(t.split())


def _fits(t: str) -> bool:
    return SHORTEST <= len(t) <= LONGEST and not t.startswith(("#", "|", "---", "http"))


def _items(body: str) -> list[str]:
    """A note's list items, one lesson each: bullets and numbers stripped, `1) ... 2) ...` runs split."""
    bare = (re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", row) for row in body.splitlines())
    parts = (piece for row in bare for piece in re.split(r"\s(?=\d{1,2}\)\s)", row))
    cleaned = (_clean(re.sub(r"^\d{1,2}\)\s*", "", piece)) for piece in parts)
    return list(filter(_fits, cleaned))


def lessons(root: Path) -> dict[str, list[str]]:
    """source (a path under root) -> its lessons."""
    found: dict = {}
    page = root / "workshop/vaults/sessions/LESSONS.md"
    if page.is_file():
        found[page.relative_to(root).as_posix()] = [x for x in (_clean(l[2:]) for l in page.read_text(errors="replace").splitlines()
                                                                if l.startswith("- ") and not l.startswith("- Propose")) if _fits(x)]
    for kind in ("failures", "decisions", "procedures"):
        for note in sorted((root / "memory" / kind).rglob("*.md")):
            text = note.read_text(errors="replace")
            body = text.split("---", 2)[2] if text.startswith("---") and text.count("---") >= 2 else text
            items = _items(body)
            if items:
                found[note.relative_to(root).as_posix()] = items
    turned = root / ".claude/state/rejected.jsonl"
    if turned.is_file():
        items = []
        for line in turned.read_text(errors="replace").splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            why = _clean(str(d.get("reason") or d.get("message") or "")) if isinstance(d, dict) else ""
            if _fits(why):
                items.append(why)
        if items:
            found[turned.relative_to(root).as_posix()] = items
    law = root / "CONSTITUTION.md"
    if law.is_file():
        found["CONSTITUTION.md"] = [x for x in (_clean(re.sub(r"^###\s+\d+\.\s*", "", l)) for l in law.read_text(errors="replace").splitlines()
                                                if re.match(r"###\s+\d+\.", l)) if _fits(x)]
    return {k: v for k, v in found.items() if v}


def fortune(root: Path, seed: int | None = None, today: bool = False) -> tuple[str, str] | None:
    pool = [(source, text) for source, texts in lessons(root).items() for text in texts]
    if not pool:
        return None
    return random.Random(datetime.date.today().toordinal() if today else seed).choice(pool)
