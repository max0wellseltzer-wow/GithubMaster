"""Read-only truth check after an interrupted step: what is actually on disk and in git.

Given file paths (and optionally a git repo dir), reports for each file whether it exists, its size,
mtime and sha256, and its git state (committed / modified / staged / untracked / ignored / deleted /
not-in-repo). For the repo it reports half-states: merge, cherry-pick, revert or rebase in progress,
an index.lock, and any *.part files. Optionally compares a file to its saved original (a planted-bug
runner's backup) and flags DIFFERS. Given what the step was meant to change, it names the step
LANDED / PARTLY / NOT RUN. It never writes to the repo; git is only queried.

Usage:
    from interrupted_check import file_facts, repo_half_states, verdict
    facts = [file_facts(p, repo="path/to/clone") for p in paths]
    repo_half_states("path/to/clone")              # [] when clean of half-states
    verdict(facts)                                 # LANDED / PARTLY / NOT RUN (did each intended file change?)
    python interrupted_check.py --repo <dir> <file> [<file> ...]
    python interrupted_check.py --selftest
"""
import hashlib
import os
import subprocess
import sys
import tempfile
import time


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout


def git_state(path, repo):
    """Return the git state of one path inside `repo`."""
    code, top = _git(repo, "rev-parse", "--show-toplevel")
    if code != 0:
        return "not-a-repo"
    top = top.strip()
    try:
        rel = os.path.relpath(os.path.abspath(path), os.path.abspath(top)).replace(os.sep, "/")
    except ValueError:
        return "not-in-repo"
    if rel.startswith(".."):
        return "not-in-repo"
    _, out = _git(top, "status", "--porcelain=v1", "--ignored", "--", rel)
    line = out.splitlines()[0] if out.strip() else ""
    if not line:
        code, _ = _git(top, "ls-files", "--error-unmatch", "--", rel)
        return "committed" if code == 0 else "absent"
    xy = line[:2]
    if xy == "??":
        return "untracked"
    if xy == "!!":
        return "ignored"
    if "D" in xy:
        return "deleted"
    if xy[0] not in " ?" and xy[1] == " ":
        return "staged"
    return "modified"


def file_facts(path, repo=None, original=None):
    """Facts for one file: exists, size, mtime, sha256, git state, and DIFFERS/SAME vs a saved original."""
    facts = {"path": path, "exists": os.path.isfile(path)}
    if facts["exists"]:
        st = os.stat(path)
        facts.update(size=st.st_size, mtime=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
                     sha256=_sha256(path))
    if repo:
        facts["git"] = git_state(path, repo)
    if original is not None:
        if not os.path.isfile(original):
            facts["vs_original"] = "NO ORIGINAL"
        elif not facts["exists"]:
            facts["vs_original"] = "FILE MISSING"
        else:
            facts["vs_original"] = "SAME" if _sha256(original) == facts["sha256"] else "DIFFERS"
    return facts


def repo_half_states(repo):
    """List half-states left in a repo: merge/cherry-pick/revert/rebase in progress, index.lock, *.part files."""
    code, gitdir = _git(repo, "rev-parse", "--absolute-git-dir")
    if code != 0:
        return ["not a git repo: %s" % repo]
    gitdir = gitdir.strip()
    found = []
    for name, label in (("MERGE_HEAD", "merge in progress"), ("CHERRY_PICK_HEAD", "cherry-pick in progress"),
                        ("REVERT_HEAD", "revert in progress"), ("rebase-merge", "rebase in progress"),
                        ("rebase-apply", "rebase/am in progress"), ("index.lock", "index.lock present")):
        if os.path.exists(os.path.join(gitdir, name)):
            found.append(label)
    _, top = _git(repo, "rev-parse", "--show-toplevel")
    for root, dirs, files in os.walk(top.strip()):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            if f.endswith(".part"):
                found.append("partial file: %s" % os.path.join(root, f))
    return found


def verdict(facts):
    """Given facts for the files the step was MEANT to change, name the step LANDED / PARTLY / NOT RUN.

    A file counts as changed when git shows it modified/staged/untracked/deleted, or (no git) it exists.
    """
    if not facts:
        return "NOT RUN"
    changed = 0
    for f in facts:
        g = f.get("git")
        if g is None:
            changed += 1 if f["exists"] else 0
        else:
            changed += 1 if g in ("modified", "staged", "untracked", "deleted") else 0
    if changed == len(facts):
        return "LANDED"
    return "PARTLY" if changed else "NOT RUN"


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    with tempfile.TemporaryDirectory() as d:
        repo = os.path.join(d, "repo")
        os.makedirs(repo)
        env_git = ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath="]
        subprocess.run(["git", "init", "-q", repo], check=True)
        for name in ("a.py", "b.py"):
            with open(os.path.join(repo, name), "w") as f:
                f.write("x = 1\n")
        subprocess.run(env_git + ["add", "a.py", "b.py"], check=True)
        subprocess.run(env_git + ["commit", "-q", "-m", "init"], check=True)

        a, b = os.path.join(repo, "a.py"), os.path.join(repo, "b.py")
        check("untouched committed file reads 'committed'", file_facts(a, repo)["git"] == "committed")
        check("verdict NOT RUN when no intended file changed",
              verdict([file_facts(a, repo), file_facts(b, repo)]) == "NOT RUN")

        backup = os.path.join(d, "a.py.orig")
        with open(backup, "w") as f:
            f.write("x = 1\n")
        with open(a, "w") as f:
            f.write("x = 2  # planted mutant\n")
        fa = file_facts(a, repo, original=backup)
        check("modified file reads 'modified' and DIFFERS from its saved original",
              fa["git"] == "modified" and fa["vs_original"] == "DIFFERS")
        check("verdict PARTLY when one of two intended files changed",
              verdict([fa, file_facts(b, repo)]) == "PARTLY")

        c = os.path.join(repo, "c.py")
        with open(c, "w") as f:
            f.write("new\n")
        check("new file reads 'untracked' with a sha256",
              file_facts(c, repo)["git"] == "untracked" and len(file_facts(c, repo)["sha256"]) == 64)
        check("missing file reported as not existing",
              file_facts(os.path.join(repo, "nope.py"), repo)["exists"] is False)

        check("clean repo has no half-states", repo_half_states(repo) == [])
        with open(os.path.join(repo, "dl.csv.part"), "w") as f:
            f.write("")
        open(os.path.join(repo, ".git", "MERGE_HEAD"), "w").close()
        hs = repo_half_states(repo)
        check("planted MERGE_HEAD and *.part file are both caught",
              "merge in progress" in hs and any("dl.csv.part" in h for h in hs))
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    repo = None
    if argv[0] == "--repo":
        repo, argv = argv[1], argv[2:]
    facts = [file_facts(p, repo) for p in argv]
    for f in facts:
        print(f)
    if repo:
        for h in repo_half_states(repo) or ["no half-states"]:
            print("REPO:", h)
    print("VERDICT:", verdict(facts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
