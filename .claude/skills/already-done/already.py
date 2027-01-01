"""already: before fixing files, see whether the base branch or an open PR already changed them.

Usage: python already.py FILE... [--base master] [--prs N]
       python already.py --selftest

Fetches the base branch, then prints:
  BASE   commits on origin/<base> that this branch lacks and that touch the files (someone may have fixed it already)
  PR     open pull requests (the newest N, default 30) whose changes touch the files, with their branch
  CLEAR  when neither: nobody else is on these files right now
  UNSURE when neither, but the fetch failed or the open PRs were not read: it names which, and is no all-clear
Why: on 2026-12-04 two sessions fixed guide.learn's `install.py --help` in parallel. The second learned it from a merge
conflict after its gate, push and CI had all run. This costs one fetch and a few `gh api` reads.
Reads only. The PR part needs `gh`; without it, it is skipped and says so. A fetch that fails is said too.
"""
import json, subprocess, sys, tempfile
from pathlib import Path


def git(*args, cwd=None):
    out = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    return out.stdout.strip() if out.returncode == 0 else ""


def refresh(base="master", cwd=None):
    """Whether `git fetch origin <base>` worked. A step of its own, so base_commits() stays a list (preflight.py
    reads it as one) and main can say a fetch that failed. The fetch names origin/<base> as the place to write: a
    clone that follows one branch has no origin/<base> otherwise, and CLEAR was said of a base nobody had read."""
    return subprocess.run(["git", "fetch", "-q", "origin", f"+refs/heads/{base}:refs/remotes/origin/{base}"],
                          capture_output=True, cwd=cwd).returncode == 0


def base_commits(files, base="master", cwd=None, fetch=True):
    if fetch:
        refresh(base, cwd)
    log = git("log", "--format=%h %ad %s", "--date=short", f"HEAD..origin/{base}", "--", *files, cwd=cwd)
    return [line for line in log.splitlines() if line]


def repo_slug(cwd=None):
    url = git("remote", "get-url", "origin", cwd=cwd)
    tail = url.rstrip("/").removesuffix(".git").split("github.com")[-1].lstrip(":/")
    parts = tail.split("/")
    return "/".join(parts[-2:]) if len(parts) >= 2 else ""


def open_prs(files, slug, limit=30, mine=""):
    def gh(path):
        out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        return json.loads(out.stdout) if out.returncode == 0 and out.stdout else None
    pulls = gh(f"repos/{slug}/pulls?state=open&per_page={limit}&sort=updated&direction=desc")
    if pulls is None:
        return None
    want, hits = set(files), []
    for pr in pulls:
        if pr["head"]["ref"] == mine:
            continue
        changed = {f["filename"] for f in gh(f"repos/{slug}/pulls/{pr['number']}/files?per_page=100") or []}
        if changed & want:
            hits.append(f"#{pr['number']} {pr['head']['ref']}: {', '.join(sorted(changed & want))} - {pr['title'][:60]}")
    return hits


def main(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    base, limit, files, it = "master", 30, [], iter(argv)
    for a in it:
        if a == "--base":
            base = next(it)
        elif a == "--prs":
            limit = int(next(it))
        else:
            files.append(a)
    if not files:
        print(__doc__)
        return 2
    top = git("rev-parse", "--show-toplevel")
    files = [Path(f).resolve().relative_to(top).as_posix() if Path(f).exists() else f for f in files]
    fresh = refresh(base)
    commits = base_commits(files, base, fetch=False)
    print("\n".join(said(files, base, limit, commits, open_prs(files, repo_slug(), limit, git("branch", "--show-current")), fresh)))
    return 0


def said(files, base, limit, commits, prs, fresh=True):
    """The lines main prints. CLEAR only when both places were read: after a failed fetch and a skipped PR read it
    said CLEAR "on origin/master or in the newest 30 open PRs", having read neither (2026-12-26)."""
    out = [] if fresh else [f"BASE   (not refreshed: git fetch failed; origin/{base} is as old as this checkout's last fetch)"]
    out += [f"BASE   {line}" for line in commits]
    if prs is None:
        out.append("PR     (skipped: gh api not reachable)")
    out += [f"PR     {line}" for line in prs or []]
    unread = [f"origin/{base} as it is now"] * (not fresh) + [f"the newest {limit} open PRs"] * (prs is None)
    if not commits and not prs:
        out.append(f"UNSURE nothing found for {', '.join(files)}, but not read: {' and '.join(unread)}" if unread else
                   f"CLEAR  nobody else changed {', '.join(files)} on origin/{base} or in the newest {limit} open PRs")
    return out


def selftest():
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        run = lambda *a, cwd: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],  # noqa: E731
                                             cwd=cwd, capture_output=True, check=True)
        origin, mine, other = t / "origin.git", t / "mine", t / "other"
        run("init", "-q", "--bare", "-b", "master", str(origin), cwd=t)
        run("clone", "-q", str(origin), str(mine), cwd=t)
        (mine / "a.py").write_text("x = 1\n")
        (mine / "b.py").write_text("y = 1\n")
        run("add", ".", cwd=mine)
        run("commit", "-qm", "start", cwd=mine)
        run("push", "-q", "origin", "HEAD:master", cwd=mine)
        run("clone", "-q", str(origin), str(other), cwd=t)
        (other / "a.py").write_text("x = 2\n")
        run("commit", "-qam", "fix a.py --help", cwd=other)
        run("push", "-q", "origin", "HEAD:master", cwd=other)
        hit = base_commits(["a.py"], "master", cwd=mine)
        assert len(hit) == 1 and "fix a.py --help" in hit[0], hit
        assert base_commits(["b.py"], "master", cwd=mine, fetch=False) == [], "b.py was not touched"
        # a fetch that fails is said, and CLEAR is said only when the base and the PRs were both read
        assert refresh("master", cwd=mine), "a fetch that works was called failed"
        run("remote", "set-url", "origin", str(t / "gone.git"), cwd=mine)
        assert not refresh("master", cwd=mine), "a fetch from an origin that is not there was called fine"
        assert base_commits(["b.py"], "master", cwd=mine) == [], "base_commits must stay a list (preflight.py reads it)"
        last = lambda prs, fresh: said(["b.py"], "master", 30, [], prs, fresh)                      # noqa: E731
        assert last([], True)[-1].startswith("CLEAR  nobody else changed b.py on origin/master or in the newest 30"), last([], True)
        assert last([], False)[0].startswith("BASE   (not refreshed: git fetch failed") and last([], False)[-1] == (
            "UNSURE nothing found for b.py, but not read: origin/master as it is now"), last([], False)
        assert last(None, False)[-1].endswith("not read: origin/master as it is now and the newest 30 open PRs"), last(None, False)
        assert last(None, True)[-1].startswith("UNSURE") and not any(ln.startswith("CLEAR") for ln in last(None, True))
        assert said(["a.py"], "master", 30, hit, None, True) == [f"BASE   {hit[0]}", "PR     (skipped: gh api not reachable)"]
    print("already selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
