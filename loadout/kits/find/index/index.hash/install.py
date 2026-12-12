"""Say which files changed since a named job last digested them, from content hashes kept in one file, with no model.

    python <GithubMaster>/loadout/kits/find/index/index.hash/install.py <repo>
    python install.py --selftest

Copies digests.py to <repo>/.claude/hooks/ (its docstring is how it works) and adds its record, .claude/digests.json,
to .gitignore: the record is this clone's, never committed. `digests.py mark <job>` records the files as digested;
`digests.py changed <job>` names each file new, changed or gone since. Why: a job that redoes only what changed (an
index rebuilt for changed files, a summary of new notes: card 82, `sleep.index`) needs to know what changed since
it last ran, which git does not say (git says since a commit, and nothing of untracked files). Restic's design: a
file whose size and time of change are as recorded is not read again.
Cost every session: nothing. No hook, nothing read at start; it runs when a job or a person runs it.
Quality floor (card 35): the same answer as git's own on a real repo. The card's other half, a Rust build at least
5x faster than this one, is not built (Python only, by the brief): no kill test on speed was run.
Seen on real data, 2026-11-24: marked at an older commit, then the newer commit checked out, its list equalled
`git diff --name-status --no-renames` exactly every time. Re-run by the checker at the later HEADs: /home/user/brain
1 and 10 commits back (6 and 73 files differ; brain had only 11 first-parent commits, so no 40-back run exists) and
this repo 1, 10 and 40 back (5, 44, 198). On brain (7,932 files, 149 MB) a first mark took 0.54 s, a check with
nothing changed 0.16 s (no file read: size and time matched); the record was 899 KB.
The selftest does the same against `git status` in a repo of this repo's kits/find files: an edit, a delete, a new file, a touched
file and a file rewritten with its own bytes (those two must not be named), then a full mark that must forget the
gone file; and in a bare repo: run from a subfolder (one record, at the top), two retargeted symlinks named as git
names them, a named file git does not list refused. Safe to run again.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import digests  # noqa: E402
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "digests.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((HERE / "digests.py").read_bytes())
    settings_merge.ignore(repo, [digests.KEPT], "index.hash: this clone's record of what each job digested")
    return dest


def small(tool: Path) -> list:
    """A bare repo where it was not installed: run from a subfolder, symlinks, its own record."""
    bad, repo = [], Path(tempfile.mkdtemp())
    git = lambda *args: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *SAFE, *args], capture_output=True, text=True)  # noqa: E731
    run = lambda where, *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], cwd=where, capture_output=True, text=True)  # noqa: E731
    git("init", "-q", "--template=")
    (repo / "sub").mkdir()
    for name in ("a", "c", "sub/f.txt"):
        (repo / name).write_text("same\n", encoding="utf-8")
    try:
        os.symlink("a", repo / "link")
        os.symlink("gone1", repo / "dangling")
        links = True
    except OSError:
        links = False
    git("add", ".")
    git("commit", "-qm", "one")
    run(repo / "sub", "mark", "j")
    bad += ["run from a subfolder, the record was not written at the top folder only"] * ((repo / "sub" / ".claude").exists() or not (repo / digests.KEPT).exists())
    ran = run(repo / "sub", "changed", "j")
    bad += [f"right after mark, with no install, it named its own record or something else: {ran.stdout[:200]}"] * ((ran.returncode, ran.stdout) != (1, ""))
    ran = run(repo / "sub", "mark", "j", "sub/f.txt")
    bad += ["a name read from the top folder was not recorded"] * (ran.returncode != 0 or not ran.stdout.startswith("1 "))
    if links:
        os.unlink(repo / "link")
        os.symlink("c", repo / "link")
        os.unlink(repo / "dangling")
        os.symlink("gone2", repo / "dangling")
        status = git("status", "--porcelain").stdout
        found = run(repo, "changed", "j").stdout.split("\n")
        bad += [f"a retargeted link was not named as git names it: {found}, git: {status!r}"] * (sorted(filter(None, found)) != ["changed dangling", "changed link"] or status.count(" M ") != 2)
    shutil.rmtree(repo, ignore_errors=True)
    return bad


# 2026-12-04: fixture repos must not take the machine's signing, hooks or line-ending config
SAFE = ["-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]


def selftest() -> int:
    # A repo of this repo's real kits/find files (a few hundred), not a clone of all of it: the whole-repo clone
    # (14k files) made this selftest take 514 s on Max's Windows PC and the commit gate pass its hour (2026-12-12)
    bad, clone = [], Path(tempfile.mkdtemp()) / "repo"
    shutil.copytree(G / "kits" / "find", clone / "loadout" / "kits" / "find",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".claude"))
    long = ["-c", "core.longpaths=true"]       # Windows: skill eval files pass 260 chars in a temp dir
    subprocess.run(["git", "-C", str(clone), *SAFE, *long, "init", "-q", "--template="], check=True, stdin=subprocess.DEVNULL)
    subprocess.run(["git", "-C", str(clone), *SAFE, "config", "core.longpaths", "true"], check=True)
    subprocess.run(["git", "-C", str(clone), *SAFE, "add", "."], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", *SAFE, "commit", "-qm", "files"], check=True)
    tool = install(clone)
    install(clone)
    bad += ["the record is not ignored exactly once"] * ((clone / ".gitignore").read_text(encoding="utf-8").count(digests.KEPT) != 1)
    cli = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args, "--repo", str(clone)], capture_output=True, text=True)  # noqa: E731
    subprocess.run(["git", "-C", str(clone), *SAFE, "add", "."], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", *SAFE, "commit", "-qm", "installed"], check=True)
    cli("mark", "night")
    ran = cli("changed", "night")
    bad += [f"nothing changed, yet it said (exit {ran.returncode}): {ran.stdout[:200]}"] * ((ran.returncode, ran.stdout) != (1, ""))
    files = sorted(p for p in digests.listed(clone) if p.startswith("loadout/") and p.endswith(".py"))
    edited, gone, touched, same = files[:4]
    with open(clone / edited, "a", encoding="utf-8") as handle:
        handle.write("# one more line\n")
    (clone / gone).unlink()
    os.utime(clone / touched, (1e9, 1e9))
    (clone / same).write_bytes((clone / same).read_bytes())
    (clone / "loadout" / "added.txt").write_text("new\n", encoding="utf-8")
    status = subprocess.run(["git", "-C", str(clone), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    truth = {({" M": "changed", " D": "gone", "??": "new"}[line[:2]], line[3:]) for line in status.splitlines()}
    found = set(digests.changed(clone, "night"))
    bad += [f"not git's answer: it said {sorted(found)}, git said {sorted(truth)}"] * (found != truth or len(truth) != 3)
    ran = cli("changed", "night")
    bad += ["the installed tool did not print the three and exit 0"] * (ran.returncode != 0 or len(ran.stdout.splitlines()) != 3)
    cli("mark", "night", str(clone / edited))
    bad += ["marking one file did not clear only it"] * (set(digests.changed(clone, "night")) != truth - {("changed", edited)})
    bad += ["a job never marked did not find every file new"] * (len(digests.changed(clone, "other")) != len(digests.listed(clone)))
    cli("mark", "night")
    ran = cli("changed", "night")
    bad += [f"a full mark kept a record of a gone file: {ran.stdout[:200]}"] * ((ran.returncode, ran.stdout) != (1, ""))
    ran = cli("mark", "night", "no/such/file.py")
    bad += ["a named file git does not list was not refused with exit 2"] * (ran.returncode != 2 or "Traceback" in ran.stderr)
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "changed", "x", "--repo", tempfile.mkdtemp()], capture_output=True, text=True)
    bad += ["a folder that is not a git repository did not exit 2 cleanly"] * (ran.returncode != 2 or "Traceback" in ran.stderr)
    bad += small(tool)
    shutil.rmtree(clone.parent, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("INDEX HASH FAILED" if bad else "INDEX HASH OK (git's own answer on this repo's kits/find files; a touch and a same-bytes rewrite not named)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("index.hash installed")
