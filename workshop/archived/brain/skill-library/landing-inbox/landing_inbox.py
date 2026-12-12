"""landing_inbox.py - turn the mailbox's landing requests into one ordered queue: the newest posted head per branch,
the heads it supersedes, what git says about that head now, and the check each landing needs. Read-only.

    gh api --paginate "repos/<owner>/<repo>/issues/41/comments?per_page=100" > comments.json
    python landing_inbox.py comments.json                                   # parse only (no git)
    python landing_inbox.py comments.json --repo <root> --repo <root>/tv-screener [--base origin/main] [--ls-remote]
    python landing_inbox.py --selftest

Input: `gh api --paginate` output (one or several concatenated JSON arrays) or `gh issue view --json comments`.
A comment is a REQUEST when its TOPIC or NEEDS says land / ready to land, LANDED when its TOPIC says landed or merged
(not "NOT landed"); others are ignored. On each line a branch (claude/..., wip/..., feature/..., fix/...)
is paired with the first short sha after it on that line (a sha right after "from", "onto", "base" or "supersedes"
is skipped). With --repo, branch heads come from the repo's remote-tracking refs (run `git fetch` yourself first;
--ls-remote asks the server instead) and each head is classed MATCH / MOVED +n / REWRITTEN / GONE / UNKNOWN-SHA, and
IN BASE (already contained in the base: dropped from the queue). Never fetches, merges or posts. Exit 0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = re.compile(r"(?<![\w/.-])((?:claude|wip|feature|fix)/[A-Za-z0-9._/-]*[A-Za-z0-9_])")
SHA = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
SKIP_BEFORE = re.compile(r"(?:from|onto|base|supersedes?|replaces|was|old)\W{0,3}(?:\w+\W{1,3})?$", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
REQUEST = re.compile(r"ready to land|\bland\b|\blanding\b|\bto land\b", re.I)
LANDED = re.compile(r"\blanded\b|\bmerged\b", re.I)
NOT_LANDED = re.compile(r"\bnot\s+(?:yet\s+)?(?:landed|merged)\b", re.I)


def load_comments(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        obj, j = dec.raw_decode(text, i)
        out.extend(obj["comments"] if isinstance(obj, dict) else obj)
        i = j
        while i < len(text) and text[i].isspace():
            i += 1
    norm = [{"time": c.get("createdAt") or c.get("created_at") or "", "body": c.get("body") or "",
             "url": c.get("url") or c.get("html_url") or ""} for c in out]
    return sorted(norm, key=lambda c: c["time"])


def header(body: str, key: str) -> str:
    m = re.search(rf"^[\s*_>`]*{key}:[\s*_]*(.*?)\s*$", body, re.M)
    return m.group(1).strip("*` ") if m else ""


def kind_of(body: str) -> str:
    topic, needs = header(body, "TOPIC"), header(body, "NEEDS")
    if topic and LANDED.search(topic) and not NOT_LANDED.search(topic) and not re.search(r"ready to land", topic, re.I):
        return "LANDED"
    if REQUEST.search(topic) or REQUEST.search(needs):
        return "REQUEST"
    return "OTHER"


def looks_like_sha(tok: str) -> bool:
    """Hex with letters and digits; all digits only at short-sha length (7-9: a 10-digit run is a comment id); all
    letters only from 10 characters (shorter ones are words such as 'defaced')."""
    if tok.isdigit():
        return 7 <= len(tok) <= 9
    if not re.search(r"\d", tok):
        return len(tok) >= 10
    return True


def heads_in(body: str) -> list[tuple[str, str | None]]:
    """(branch, sha or None) for every branch named in the body; a sha belongs to the branch before it on its line."""
    out = []
    for line in body.splitlines():
        if re.match(r"^[\s*_>`]*FROM:", line):
            continue                     # the sender line names the session (and its branch), not a head
        bs =[(m.start(), m.end(), m.group(1)) for m in BRANCH.finditer(line)]
        for k, (s, e, name) in enumerate(bs):
            stop = bs[k + 1][0] if k + 1 < len(bs) else len(line)
            sha = None
            for m in SHA.finditer(line, e, stop):
                tok = m.group(1)
                if not looks_like_sha(tok):
                    continue
                if SKIP_BEFORE.search(line[max(e, m.start() - 24):m.start()]):
                    continue
                sha = tok
                break
            out.append((name, sha))
    return out


def build_queue(comments: list[dict]) -> tuple[dict, dict]:
    """-> (requests {branch: [ {sha, time, from, url}, ... ] oldest first}, landed {branch: {time, sha, url}})."""
    req: dict = {}
    landed: dict = {}
    for c in comments:
        k = kind_of(c["body"])
        if k == "OTHER":
            continue
        who = header(c["body"], "FROM") or "(no FROM header)"
        seen = set()
        for name, sha in heads_in(c["body"]):
            if (name, sha) in seen:
                continue
            seen.add((name, sha))
            rec = {"sha": sha, "time": c["time"], "from": who, "url": c["url"]}
            if k == "LANDED":
                landed[name] = rec
            else:
                lst = req.setdefault(name, [])
                if sha is None and any(r["sha"] for r in lst):
                    continue                      # a bare mention never replaces a posted head
                lst.append(rec)
    return req, landed


def git(repo: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout.strip()


def remote_heads(repo: Path, ls_remote: bool) -> dict:
    if ls_remote:
        _, out = git(repo, "ls-remote", "--heads", "origin")
        return {ln.split("\t")[1][len("refs/heads/"):]: ln.split("\t")[0] for ln in out.splitlines() if "\t" in ln}
    _, out = git(repo, "for-each-ref", "--format=%(objectname) %(refname)", "refs/remotes/origin")
    pre = "refs/remotes/origin/"
    return {r[len(pre):]: s for s, r in (ln.split(" ", 1) for ln in out.splitlines()) if r != pre + "HEAD"}


def classify(repo: Path, posted: str | None, current: str, base: str) -> tuple[str, bool]:
    """-> (state, contained in base)."""
    in_base = git(repo, "merge-base", "--is-ancestor", current, base)[0] == 0
    if in_base and posted and git(repo, "cat-file", "-e", posted + "^{commit}")[0] == 0:
        in_base = git(repo, "merge-base", "--is-ancestor", posted, base)[0] == 0   # the posted head too
    if posted is None:
        return "NO-SHA-POSTED", in_base
    if current.startswith(posted):
        return "MATCH", in_base
    if git(repo, "cat-file", "-e", posted + "^{commit}")[0] != 0:
        return "UNKNOWN-SHA (fetch, or another repo)", in_base
    if git(repo, "merge-base", "--is-ancestor", posted, current)[0] == 0:
        n = git(repo, "rev-list", "--count", f"{posted}..{current}")[1]
        return f"MOVED +{n}", in_base
    return "REWRITTEN (force-pushed?)", in_base


def check_hint(repo: Path) -> str:
    return ("check_all.bat until CHECK_ALL PASSED" if (repo / "check_all.bat").exists()
            else "project check, then check_all at the root")


def render(comments: list[dict], repos: list[Path], base: str | None, ls_remote: bool) -> list[str]:
    req, landed = build_queue(comments)
    heads = {r: remote_heads(r, ls_remote) for r in repos}
    bases = {}
    for r in repos:
        bases[r] = base or next((b for b in ("origin/main", "origin/master")
                                 if git(r, "rev-parse", "--verify", "-q", b)[0] == 0), "origin/main")
    queue, done = [], []
    for name, lst in req.items():
        last = lst[-1]
        lnd = landed.get(name)
        if lnd and lnd["time"] >= last["time"]:
            done.append(f"LANDED  {name} (said {lnd['time'][:16]} by {lnd['from']})")
            continue
        older = list({r["sha"]: r for r in lst[:-1] if r["sha"] and r["sha"] != last["sha"]}.values())
        state, repo_name, hint = "", "", ""
        if repos:
            where = [r for r in repos if name in heads[r]]
            if not where:
                state = "GONE (not on any given repo's remote)"
            else:
                r = where[0]
                st, in_base = classify(r, last["sha"], heads[r][name], bases[r])
                repo_name, hint = r.name, check_hint(r)
                if in_base:
                    done.append(f"IN BASE {name} @ {heads[r][name][:9]} (contained in {bases[r]} of {r.name})")
                    continue
                state = st + ("" if st == "MATCH" else f" now {heads[r][name][:9]}")
        queue.append((lst[0]["time"], name, last, older, state, repo_name, hint))
    lines = [f"LANDING QUEUE ({len(queue)} branches, oldest request first)"]
    for i, (_, name, last, older, state, repo_name, hint) in enumerate(sorted(queue), 1):
        lines.append(f"{i:>2}. {name} @ {last['sha'] or '?'}" + (f"  [{state}]" if state else "")
                     + (f"  repo {repo_name}" if repo_name else ""))
        lines.append(f"    asked by {last['from']} at {last['time'][:16]}  {last['url']}")
        if older:
            lines.append("    supersedes " + ", ".join(f"{r['sha']} ({r['time'][:16]})" for r in older))
        if hint:
            lines.append(f"    check: {hint}")
    if done:
        lines.append(f"DONE ({len(done)}): not in the queue")
        lines.extend("  " + d for d in done)
    return [EMAIL.sub("<email>", ln) for ln in lines]


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="inbox_"))

    env = dict(os.environ, GIT_AUTHOR_DATE="2026-10-12T00:00:00Z", GIT_COMMITTER_DATE="2026-10-12T00:00:00Z")

    def g(repo, *a):         # fixed dates: the same commits (and short shas) on every run
        r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=env)
        assert r.returncode == 0, (a, r.stderr)
        return r.stdout.strip()

    origin, work = d / "origin.git", d / "root"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    g(work, "config", "user.email", "t@t")
    g(work, "config", "user.name", "t")
    g(work, "checkout", "-q", "-b", "main")
    (work / "check_all.bat").write_text("echo ok\r\n", encoding="utf-8")
    g(work, "add", "check_all.bat")
    g(work, "commit", "-q", "-m", "base")
    g(work, "push", "-q", "origin", "main")

    def branch(name, n):
        g(work, "checkout", "-q", "-b", name, "main")
        shas = []
        for i in range(n):
            (work / f"{name.replace('/', '_')}_{i}.txt").write_text(str(i), encoding="utf-8")
            g(work, "add", ".")
            g(work, "commit", "-q", "-m", f"{name} {i}")
            shas.append(g(work, "rev-parse", "HEAD"))
        g(work, "push", "-q", "origin", name)
        g(work, "checkout", "-q", "main")
        return shas

    a = branch("claude/a", 2)          # posted twice; the second post is the head
    b = branch("claude/b", 3)          # posted at b[0], moved by 2 since
    c = branch("claude/c", 1)          # merged into main already
    g(work, "merge", "-q", "--no-ff", "-m", "land c", "claude/c")
    g(work, "push", "-q", "origin", "main")
    g(work, "fetch", "-q", "origin")

    def post(t, frm, topic, needs, body):
        return {"createdAt": t, "url": f"u{t}", "body": f"FROM: {frm}\nTO: pc\nTOPIC: {topic}\nNEEDS: {needs}\n{body}"}

    comments = [
        post("2026-10-12T01:00Z", "cloud/x (branch claude/zz-session)", "a READY TO LAND", "pc", f"branch `claude/a` head {a[0][:7]}"),
        post("2026-10-12T02:00Z", "cloud/y", "b ready", "a PC session to land", f"| 1 | root | `claude/b` (from main {c[0][:7]}) | {b[0][:7]} |"),
        post("2026-10-12T03:00Z", "cloud/x", "a fixed, ready to land (supersedes)", "pc", f"claude/a @ {a[1][:7]} supersedes {a[0][:7]}"),
        post("2026-10-12T04:00Z", "cloud/z", "c ready to land", "pc", f"claude/c {c[0][:7]} mail me at someone@example.com"),
        post("2026-10-12T05:00Z", "cloud/w ops@example.com", "d ready to land", "pc", "claude/d deadbee1"),
        post("2026-10-12T06:00Z", "pc/max-a1", "LANDED claude/e as 1234abc", "nothing", "claude/e 1234abc"),
        post("2026-10-12T00:30Z", "cloud/v", "e ready to land", "pc", "claude/e 0ff1ce5"),
        post("2026-10-12T07:00Z", "cloud/u", "intraday NOT landed: red on Windows", "nothing", "claude/f 5eed5ee"),
        post("2026-10-12T01:30Z", "pc/p", "LANDED claude/h", "nothing", "claude/h 1abc234"),
        post("2026-10-12T08:00Z", "cloud/h", "h fixed again, ready to land", "pc", "claude/h 2abc345"),
    ]
    cf = d / "comments.json"
    cf.write_text(json.dumps(comments[:4]) + "\n" + json.dumps({"comments": comments[4:]}), encoding="utf-8")
    loaded = load_comments(cf)
    ok["both gh formats, concatenated, sorted by time"] = len(loaded) == 10 and loaded[0]["time"].startswith("2026-10-12T00:30")
    req, landed = build_queue(loaded)
    ok["the newest post's head wins"] = req["claude/a"][-1]["sha"] == a[1][:7]
    ok["'from main <sha>' is not taken as the head"] = req["claude/b"][-1]["sha"] == b[0][:7]
    ok["'supersedes <sha>' is not a head"] = [r["sha"] for r in req["claude/a"]] == [a[0][:7], a[1][:7]]
    ok["short shas: 7-digit yes, 10-digit comment id no, 'defaced' no"] = looks_like_sha("1234567") and \
        not looks_like_sha("6118912044") and not looks_like_sha("defaced") and looks_like_sha("a572607")
    ok["LANDED topic recorded; NOT landed is not"] = "claude/e" in landed and "claude/f" not in landed and "claude/f" not in req
    out = render(loaded, [work], None, False)
    text = "\n".join(out)
    ok["queue holds a, b, d, h (re-requested after landing) in request order"] = out[0].startswith("LANDING QUEUE (4") and \
        [ln.split()[1] for ln in out if re.match(r"\s*\d+\. ", ln)] == ["claude/a", "claude/b", "claude/d", "claude/h"]
    ok["a MATCH, b MOVED +2, d GONE"] = "claude/a @ " + a[1][:7] + "  [MATCH]" in text and "[MOVED +2 now " + b[2][:9] in text \
        and "claude/d @ deadbee1  [GONE" in text
    ok["superseded head listed"] = f"supersedes {a[0][:7]}" in text
    ok["merged branch dropped as IN BASE"] = "IN BASE claude/c" in text and \
        not any(re.match(r"\s*\d+\. claude/c ", ln) for ln in out)
    ok["landed-after-request dropped as LANDED"] = "LANDED  claude/e" in text
    ok["root repo gets check_all hint"] = "check: check_all.bat until CHECK_ALL PASSED" in text
    ok["e-mail redacted"] = "example.com" not in text
    g(work, "push", "-q", "--force", "origin", "main:refs/heads/claude/a")    # rewritten onto main itself
    g(work, "fetch", "-q", "--force", "origin")
    ok["force-pushed head is REWRITTEN, not IN BASE (posted head not on main)"] = \
        "claude/a @ " + a[1][:7] + "  [REWRITTEN" in "\n".join(render(loaded, [work], None, False))
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("comments", nargs="?")
    ap.add_argument("--repo", action="append", default=[])
    ap.add_argument("--base")
    ap.add_argument("--ls-remote", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.comments:
        ap.print_usage()
        return 2
    print("\n".join(render(load_comments(Path(a.comments)), [Path(r) for r in a.repo], a.base, a.ls_remote)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
