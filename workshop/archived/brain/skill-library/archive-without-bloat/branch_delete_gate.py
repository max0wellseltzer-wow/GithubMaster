"""branch_delete_gate.py - the last check before deleting an archived remote branch (D157): asks the remote NOW
(git ls-remote) that the archive tag exists and points at the branch's current head, and that a mailbox (#41) notice
naming the branch and its tag was posted at least --wait-hours ago with nobody naming the branch since. Prints GO
and the delete command, or HOLD with the reasons. Never deletes, tags or pushes.

    gh api --paginate "repos/<owner>/<repo>/issues/41/comments?per_page=100" > comments.json
    python branch_delete_gate.py --repo <repo> --branch claude/x --tag archive/x --comments comments.json --notice <comment number> [--wait-hours 12] [--remote origin] [--now ISO]
    python branch_delete_gate.py --selftest

Exit 0 GO, 1 HOLD, 2 bad input, 3 the branch is already gone from the remote.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def ls_remote(repo: Path, remote: str, *refs: str) -> dict:
    r = subprocess.run(["git", "-C", str(repo), "ls-remote", remote, *refs], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"git ls-remote failed: {r.stderr.strip()[:200]}")
    return {ln.split("\t")[1]: ln.split("\t")[0] for ln in r.stdout.splitlines() if "\t" in ln}


def load_comments(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        obj, j = dec.raw_decode(text, i)
        out.extend(obj["comments"] if isinstance(obj, dict) else obj)
        i = j
        while i < len(text) and text[i].isspace():
            i += 1
    return out


def when(c: dict) -> datetime:
    return datetime.fromisoformat((c.get("createdAt") or c.get("created_at") or "").replace("Z", "+00:00"))


def gate(refs: dict, branch: str, tag: str, comments: list[dict], notice: str | None, now: datetime,
         wait: timedelta) -> tuple[int, list[str]]:
    head = refs.get(f"refs/heads/{branch}")
    if head is None:
        return 3, [f"GONE   {branch} is not on the remote (already deleted?) - nothing to do"]
    tag_sha = refs.get(f"refs/tags/{tag}^{{}}") or refs.get(f"refs/tags/{tag}")
    lines, why = [f"BRANCH {branch} @ {head[:9]} on the remote now"], []
    if tag_sha is None:
        why.append(f"no tag {tag} on the remote: archive first (archive-without-bloat step b/c)")
    elif tag_sha != head:
        why.append(f"tag {tag} -> {tag_sha[:9]} but the branch is at {head[:9]}: the branch moved after it was "
                   f"archived (someone pushed) - re-archive or ask on #41")
    else:
        lines.append(f"TAG    {tag} -> {tag_sha[:9]} (matches the head)")
    c = None
    if not notice:
        why.append("no --notice: post the branch name and its archive tag on #41 first, then wait")
    else:
        key = (re.search(r"(\d{6,})\s*$", notice) or re.search(r"(.+)", notice)).group(1)
        c = next((x for x in comments if (x.get("url") or x.get("html_url") or "").endswith("issuecomment-" + key)
                  or str(x.get("id", "")) == key), None)
        if c is None:
            why.append(f"notice {notice} not among the saved comments")
        else:
            body, t = c.get("body") or "", when(c)
            if branch not in body or tag not in body:
                why.append("the notice must name both the branch and the archive tag")
            if now - t < wait:
                why.append(f"notice is {(now - t).total_seconds() / 3600:.1f} h old; wait until "
                           f"{wait.total_seconds() / 3600:.0f} h (one cycle for cloud sessions to see it)")
            later = [x for x in comments if when(x) > t and x is not c and branch in (x.get("body") or "")]
            for x in later:
                why.append(f"a later comment names the branch ({when(x):%m-%d %H:%M}Z "
                           f"{(x.get('url') or '')[-24:]}): read it - someone may still use the branch")
    if why:
        return 1, lines + ["HOLD   " + w for w in why]
    return 0, lines + [f"GO     notice {(c.get('url') or notice)} is {(now - when(c)).total_seconds() / 3600:.1f} h old, "
                       f"nobody named the branch since",
                       f"  git push origin --delete {branch}",
                       f"  git ls-remote origin refs/heads/{branch}      # must print nothing"]


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="delgate_"))

    def g(repo, *a):
        r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
        assert r.returncode == 0, (a, r.stderr)
        return r.stdout.strip()

    origin, work = d / "origin.git", d / "w"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    g(work, "config", "user.email", "t@t")
    g(work, "config", "user.name", "t")
    g(work, "checkout", "-q", "-b", "claude/x")
    (work / "f.txt").write_text("1", encoding="utf-8")
    g(work, "add", "f.txt")
    g(work, "commit", "-q", "-m", "x1")
    g(work, "push", "-q", "origin", "claude/x")
    g(work, "tag", "-a", "archive/x", "-m", "archive of claude/x")
    g(work, "push", "-q", "origin", "archive/x")
    base = "https://github.com/o/r/issues/41#issuecomment-"
    comments = [{"createdAt": "2026-10-13T08:00:00Z", "url": base + "2000001",
                 "body": "TOPIC: deleting claude/x tomorrow; archived as archive/x"},
                {"createdAt": "2026-10-13T20:00:00Z", "url": base + "2000002", "body": "TOPIC: claude/y is archived"},
                {"createdAt": "2026-10-13T21:00:00Z", "url": base + "2000003",
                 "body": "TOPIC: deleting claude/x; archive/x"},
                {"createdAt": "2026-10-13T07:00:00Z", "url": base + "2000005", "body": "TOPIC: deleting claude/x soon"}]
    now = datetime(2026, 10, 13, 22, 0, tzinfo=timezone.utc)
    h12 = timedelta(hours=12)
    refs = ls_remote(work, "origin")
    code, lines = gate(refs, "claude/x", "archive/x", comments[:2], "2000001", now, h12)
    ok["tag matches head, 14 h old notice, quiet since -> GO"] = code == 0 and "git push origin --delete claude/x" in "\n".join(lines)
    code, lines = gate(refs, "claude/x", "archive/x", comments, "2000003", now, h12)
    ok["1 h old notice -> HOLD"] = code == 1 and any("1.0 h old" in x for x in lines)
    code, lines = gate(refs, "claude/x", "archive/x", comments, None, now, h12)
    ok["no notice -> HOLD"] = code == 1
    code, lines = gate(refs, "claude/x", "archive/x", comments, "2000002", now, h12)
    ok["notice naming another branch -> HOLD"] = code == 1 and any("name both" in x for x in lines)
    code, lines = gate(refs, "claude/x", "archive/x", comments, "2000005", now, h12)
    ok["notice without the archive tag -> HOLD"] = code == 1 and any("name both" in x for x in lines)
    code, lines = gate(refs, "claude/x", "archive/nope", comments, "2000001", now, h12)
    ok["missing tag -> HOLD"] = code == 1 and any("no tag archive/nope" in x for x in lines)
    later = comments[:2] + [{"createdAt": "2026-10-13T21:30:00Z", "url": base + "2000004",
                         "body": "pushed a fix to claude/x"}]
    code, lines = gate(refs, "claude/x", "archive/x", later, "2000001", now, h12)
    ok["a later comment naming the branch -> HOLD"] = code == 1 and any("later comment" in x for x in lines)
    (work / "f.txt").write_text("2", encoding="utf-8")
    g(work, "commit", "-q", "-am", "x2")
    g(work, "push", "-q", "origin", "claude/x")
    code, lines = gate(ls_remote(work, "origin"), "claude/x", "archive/x", comments[:2], "2000001", now, h12)
    ok["branch moved after archive (a cloud push) -> HOLD"] = code == 1 and any("moved after it was archived" in x for x in lines)
    g(work, "push", "-q", "origin", "--delete", "claude/x")
    code, _ = gate(ls_remote(work, "origin"), "claude/x", "archive/x", comments, "2000001", now, h12)
    ok["branch already gone -> 3"] = code == 3
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo")
    ap.add_argument("--branch")
    ap.add_argument("--tag")
    ap.add_argument("--comments")
    ap.add_argument("--notice")
    ap.add_argument("--wait-hours", type=float, default=12.0)
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--now")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.repo and a.branch and a.tag):
        ap.print_usage()
        return 2
    try:
        refs = ls_remote(Path(a.repo), a.remote, f"refs/heads/{a.branch}", f"refs/tags/{a.tag}")
        comments = load_comments(Path(a.comments)) if a.comments else []
    except (OSError, ValueError) as exc:
        print(f"BAD INPUT {exc}")
        return 2
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    code, lines = gate(refs, a.branch, a.tag, comments, a.notice, now, timedelta(hours=a.wait_hours))
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
