"""already: before fixing files, see whether the base branch or an open PR already changed them.

Usage: python already.py FILE... [--base master] [--prs N]
       python already.py --selftest

Fetches the base branch, then prints:
  BASE   commits on origin/<base> that this branch lacks and that touch the files (someone may have fixed it already)
  PR     open pull requests (the newest N, default 30) whose changes touch the files, with their branch
  CLEAR  when neither: nobody else is on these files right now
Why: on 2026-12-04 two sessions fixed guide.learn's `install.py --help` in parallel. The second learned it from a merge
conflict after its gate, push and CI had all run. This costs one fetch and a few `gh api` reads.
Reads only. The PR part needs `gh`; without it, it is skipped and says so.
"""
import json, subprocess, sys, tempfile
from pathlib import Path


def git(*args, cwd=None):
    out = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    return out.stdout.strip() if out.returncode == 0 else ""


def base_commits(files, base="master", cwd=None, fetch=True):
    if fetch:
        subprocess.run(["git", "fetch", "-q", "origin", base], capture_output=True, cwd=cwd)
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
    found = 0
    for line in base_commits(files, base):
        print(f"BASE   {line}")
        found += 1
    prs = open_prs(files, repo_slug(), limit, git("branch", "--show-current"))
    if prs is None:
        print("PR     (skipped: gh api not reachable)")
    for line in prs or []:
        print(f"PR     {line}")
        found += 1
    if not found:
        print(f"CLEAR  nobody else changed {', '.join(files)} on origin/{base} or in the newest {limit} open PRs")
    return 0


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
    print("already selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
