"""mergeGHM: say what merging two repos would take, before anything is moved. It changes nothing.

    python <GithubMaster>/loadout/mergeGHM.py <carries-on> <other> [--out <file>] [--files]
    python <GithubMaster>/loadout/mergeGHM.py --selftest

<carries-on> is the folder that is worked in afterwards; <other> is kept whole as its archive. The page sorts
every committed file of both and names what a compare of committed files cannot see. It reads commits, so it
REFUSES (exit 1) while either folder holds work that its current branch's commits do not:
    uncommitted   a changed or new file
    stash         a stash
    branch        another branch with commits the current one lacks
    worktree      a second worktree
    unreadable    git could not say (a broken index, say): no answer is never read as nothing held
The page:
    choose        the same path in both, different content: Max picks one. Each says why it differs:
                  installed (a GithubMaster installer wrote it: apply the stack again, do not choose),
                  line ends (nothing else differs), or content
    same job      a code file of the same name in another folder, or a function with the same body under
                  another name: probably one job written twice. Never carry both
    twin name     a name both define: the carrying-on repo's dupes guard would refuse the second
    comes over    only in <other>
    stays         record chains (*.chain.jsonl): hash-linked, so two cannot be joined; each stays with its repo
    Max's         the plan, the README, rule files, decisions and what the settings deny: no tool writes them
    unseen        files git ignores that are on disk and are not a cache: names only
    off this PC   commits not pushed, or no remote at all
    named         where each folder's name is written in the other, and in the directory every session reads
--files lists every path instead of a count for each folder. --out writes the page to a file, never one
inside either folder. Moving anything is a later step and not this tool's. Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools to use their rules, and must leave no cache among the code
G = Path(__file__).resolve().parent        # loadout/
sys.path[:0] = [str(G), str(G / "checks" / "dupes" / "dupes.clones"), str(G / "guards" / "dupes" / "dupes.graph")]
import dupes_check  # noqa: E402       same body: its fingerprint, so the check and this page can never disagree
import dupes_guard as guard  # noqa: E402      what a name is, what code is
import renameGHM  # noqa: E402         what a session is denied

CHAIN = ".chain.jsonl"
MARK = "# added by "               # what settings_merge writes above the lines an installer adds
CACHES = {"graphify-out", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", ".venv", "venv"}
COMMON = {"__init__.py", "__main__.py", "README.md", "conftest.py", ".gitkeep"}     # a name every package has says nothing
MAXS = ("README.md", "CLAUDE.md", "AGENTS.md", "*/CLAUDE.md", "*/AGENTS.md", "docs/60-plans/*", "docs/50-decisions/*")
DIRECTORY = guard.MACHINE_ALLOWED.parents[1] / "CLAUDE.md"      # the page every session on this PC reads
SHOWN = 40                         # names listed before the rest are counted


def git(repo: Path, *args: str, failed: list | None = None) -> str:
    """git's stdout, "" when the call fails. `failed`: a list that gets a row for a call that failed, for a caller
    to whom no answer and an empty answer are not the same (held)."""
    done = subprocess.run(["git", "-C", str(repo), "-c", "color.ui=false", *args], capture_output=True)   # color.ui=always would paint file names (2026-12-04)
    if done.returncode and failed is not None:
        said = done.stderr.decode("utf-8", "replace").splitlines()
        why = next((line for line in said if line.startswith(("fatal", "error"))), f"exit {done.returncode}")
        failed.append(f"unreadable    git {args[0]} failed: {why[:200]}")
    return done.stdout.decode("utf-8", "replace").rstrip("\n")


def held(repo: Path) -> list[str]:
    """Why a repo cannot be read from its commits alone: the work no commit on its current branch holds."""
    if not git(repo, "rev-parse", "--git-dir"):      # another owner's folder, a broken .git: git answers nothing, which is not `clean`
        return [f"unreadable    git cannot read this folder: git -C \"{repo}\" status says why"]
    head = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    # Each of the five reads says when git failed: a failed `git status` (a broken index) read as nothing
    # uncommitted, and the report was written where REFUSED was due (2026-12-26). The count of a branch's commits
    # is one of them: a commit git cannot read was no commits. So the branches come from for-each-ref, not from
    # `git branch`, which adds a made-up name for a detached HEAD or a rebase that no count can be made against.
    bad: list[str] = []
    out = [f"uncommitted   {line[3:]}" for line in git(repo, "status", "--porcelain", failed=bad).splitlines()]
    out += [f"stash         {line}" for line in git(repo, "stash", "list", failed=bad).splitlines()]
    out += [f"branch        {name} has {count} commits that {head} lacks"
            for name in git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads", failed=bad).splitlines() if name != head
            for count in [git(repo, "rev-list", "--count", f"{head}..{name}", failed=bad)] if count not in ("", "0")]
    out += [f"worktree      {line.split()[0]}" for line in git(repo, "worktree", "list", failed=bad).splitlines()[1:]]
    return list(dict.fromkeys(bad)) + out          # the same failure once, however many branches met it


def tree(repo: Path) -> dict[str, tuple]:
    """path -> (blob id, bytes) for every file in the last commit."""
    out = {}
    for entry in git(repo, "ls-tree", "-r", "-l", "-z", "HEAD").split("\0"):
        if "\t" in entry:
            meta, path = entry.split("\t", 1)
            out[path] = (meta.split()[2], meta.split()[3])
    return out


def text(repo: Path, path: str) -> str:
    """A committed file's text. Reading it as text makes its line ends equal. Read from disk: a repo that is not held
    is its commit."""
    return (repo / path).read_text(encoding="utf-8", errors="replace")


def why(keep: Path, other: Path, path: str) -> str:
    here, there = text(keep, path), text(other, path)
    if here == there:
        return "line ends"
    return "installed" if path.startswith(".claude/") or path == ".mcp.json" or MARK in here or MARK in there else "content"


def live(path: str) -> bool:
    """A code file that is in use: the dupes guard's own rule for what is code and which folders are archives."""
    return Path(path).suffix in guard.CODE and not set(Path(path).parts) & guard.SKIP


def same_job(keep: Path, other: Path, here: dict, incoming: list) -> tuple[list, list]:
    """((what, the place in other, the place in keep), ...) and ((name, other's file, keep's file), ...)."""
    named, prints, defined, jobs, twins = defaultdict(list), defaultdict(list), {}, [], []
    for path in sorted(p for p in here if live(p)):
        named[Path(path).name].append(path)
        body = text(keep, path)
        for name in guard.TOP.findall(body):
            defined.setdefault(name, path)
        for name, mark in (dupes_check.bodies(body) if path.endswith(".py") else {}).items():
            prints[mark].append(f"{path}: {name}()")
    for path in (p for p in incoming if live(p)):
        body = text(other, path)
        jobs += [("same name", path, mine) for mine in named[Path(path).name] if Path(path).name not in COMMON]
        jobs += [("same body", f"{path}: {name}()", mine) for name, mark in
                 (dupes_check.bodies(body) if path.endswith(".py") else {}).items() for mine in prints[mark]]
        twins += [(name, path, defined[name]) for name in dict.fromkeys(guard.TOP.findall(body))
                  if len(guard.words(name)) > 1 and name in defined]
    return jobs, twins


def unseen(repo: Path) -> list[str]:
    """Files git ignores that are on disk and are not a cache. Their names; never their content."""
    out = []
    for line in git(repo, "status", "--porcelain", "--ignored").splitlines():
        path = repo / line[3:].strip('"')
        if line.startswith("!! "):
            files = [p for p in path.rglob("*") if p.is_file()] if path.is_dir() else [path]
            out += [p.relative_to(repo).as_posix() for p in files if not set(p.relative_to(repo).parts) & CACHES]
    return sorted(out)


def off_pc(repo: Path) -> str:
    if not git(repo, "remote"):
        return "has no remote: its commits exist only on this PC"
    upstream = git(repo, "rev-parse", "--abbrev-ref", "@{u}")
    ahead = git(repo, "rev-list", "--count", "@{u}..HEAD") if upstream else ""
    return "has a remote, but its branch follows none of the remote's" if not upstream else \
        f"has {ahead} commits not pushed to {upstream}" if ahead != "0" else ""


def sort(keep: Path, other: Path) -> dict:
    """Everything the page says, as data: the page only prints it."""
    here, there = tree(keep), tree(other)
    chain = lambda path: path.endswith(CHAIN)     # noqa: E731
    both = sorted(p for p in set(here) & set(there) if not chain(p))
    incoming = sorted(p for p in set(there) - set(here) if not chain(p))
    jobs, twins = same_job(keep, other, here, incoming)
    closed = {repo: [*MAXS, *renameGHM.shut(repo)] for repo in (keep, other)}
    maxs = lambda repo, path: any(fnmatch.fnmatch(path, pattern) for pattern in closed[repo])     # noqa: E731
    choose = [(p, why(keep, other, p), here[p][1], there[p][1]) for p in both if here[p][0] != there[p][0]]
    return {
        "same": [p for p in both if here[p][0] == there[p][0]],
        "choose": choose, "same job": jobs, "twin name": twins, "comes over": incoming,
        "only here": sorted(p for p in set(here) - set(there) if not chain(p)),
        "stays": sorted((repo.name, p) for repo, files in ((keep, here), (other, there)) for p in files if chain(p)),
        "Max's": sorted({p for p, *_ in choose if maxs(keep, p) or maxs(other, p)} | {p for p in incoming if maxs(other, p)}),
        "unseen": {repo.name: unseen(repo) for repo in (keep, other)},
        "off this PC": {repo.name: off_pc(repo) for repo in (keep, other)},
        "named": {f"{b.name} is written in {a.name}": git(a, "grep", "-l", "-I", "-F", "-e", b.name).splitlines()
                  for a, b in ((keep, other), (other, keep))},
        "directory": [name for name in (keep.name, other.name)
                      if DIRECTORY.is_file() and name in DIRECTORY.read_text(encoding="utf-8", errors="replace")],
        "guards": sorted(Path(p).name for p in here if p.startswith(".claude/hooks/") and Path(p).stem in
                         ("dupes_guard", "island_check", "judge_check")),
        "incoming code": [p for p in incoming if live(p)],
        "at": {repo.name: git(repo, "rev-parse", "--short", "HEAD") for repo in (keep, other)},
    }


def listed(paths: list, files: bool) -> list[str]:
    """Each path, or with no --files a count for each folder."""
    if files or len(paths) <= SHOWN // 4:
        return [f"- `{path}`" for path in paths]
    folders = Counter("/".join(Path(path).parts[:3][:-1]) or "(the root)" for path in paths)
    return [f"- `{folder}`: {count}" for folder, count in sorted(folders.items())]


def page(found: dict, keep: Path, other: Path, files: bool = False) -> str:
    k, o, lines, his = keep.name, other.name, [], found["Max's"]
    add = lines.append
    add(f"# Merge report: {o} into {k}\n")
    add(f"Written by `loadout/mergeGHM.py` on {date.today()} from what each repo has committed ({k} at "
        f"{found['at'][k]}, {o} at {found['at'][o]}). Nothing was changed. Never edited by hand: run it again.\n")
    add("| | files |\n|---|---|")
    for label, key in (("the same in both", "same"), ("choose: the same path, different content", "choose"),
                       (f"comes over: only in {o}", "comes over"), (f"only in {k}", "only here"),
                       ("stays: record chains", "stays"), ("same job: probably written twice", "same job"),
                       ("twin name", "twin name"), ("Max's to place", "Max's")):
        add(f"| {label} | {len(found[key])} |")
    notes = [f"- {name} {note}." for name, note in found["off this PC"].items() if note]
    lines += ["\n## Off this PC\n", *notes] if notes else []
    add(f"\n## Choose ({len(found['choose'])})\n\nInstalled: apply the stack again, do not choose. Line ends: nothing "
        f"to choose. Content: Max picks one.\n\n| path | why it differs | bytes in {k} | bytes in {o} |\n|---|---|---|---|")
    lines += [f"| `{path}` | {reason} | {mine} | {theirs} |" for path, reason, mine, theirs in found["choose"]]
    add(f"\n## Same job ({len(found['same job'])})\n\nProbably one job written twice. Never carry both.\n\n"
        f"| what | in {o} | in {k} |\n|---|---|---|")
    lines += [f"| {what} | `{theirs}` | `{mine}` |" for what, theirs, mine in found["same job"]]
    add(f"\n## Twin name ({len(found['twin name'])})\n\nBoth define it.\n\n| name | in {o} | in {k} |\n|---|---|---|")
    lines += [f"| `{name}` | `{theirs}` | `{mine}` |" for name, theirs, mine in found["twin name"]]
    add(f"\n## What {k}'s own guards will say\n")
    add(f"{k} runs: {', '.join(found['guards']) or 'none of the dupes guard, the island check or the judge'}. "
        f"{len(found['incoming code'])} code files would come over and none uses {k}'s code yet, so an island check "
        f"reports them as one block until they are joined. {len(found['twin name'])} names would be refused as twins.")
    add(f"\n## Comes over ({len(found['comes over'])})\n")
    lines += listed(found["comes over"], files)
    add(f"\n## Only in {k} ({len(found['only here'])})\n")
    lines += listed(found["only here"], files)
    add(f"\n## Stays ({len(found['stays'])})\n\nHash-linked records. Two chains cannot be joined: each stays with its repo.\n")
    lines += [f"- {name}: `{path}`" for name, path in found["stays"]]
    add(f"\n## Max's ({len(his)})\n\nAmong the files above, these are his to place. No tool writes them.\n")
    lines += [f"- `{path}`" for path in his]
    add("\n## Unseen\n\nIgnored by git, on disk, and not a cache. A commit never held these, so nothing above counts them.\n")
    for name, names in found["unseen"].items():
        more = f"\n    - (+{len(names) - SHOWN} more)" if len(names) > SHOWN and not files else ""
        add(f"- {name}: {len(names)}" + "".join(f"\n    - `{path}`" for path in (names if files else names[:SHOWN])) + more)
    add("\n## Named\n\nPlaces that would have to change if a folder moved.\n")
    lines += [f"- {what}: {len(paths)} files" + "".join(f"\n    - `{path}`" for path in paths[:SHOWN])
              for what, paths in found["named"].items()]
    add(f"- The directory every session reads (`{DIRECTORY.as_posix()}`) names: {', '.join(found['directory']) or 'neither'}. "
        "Only Max edits it.")
    return "\n".join(lines) + "\n"


def run(keep: Path, other: Path, out: Path | None = None, files: bool = False) -> tuple[int, str]:
    keep, other = keep.resolve(), other.resolve()
    lost = [repo for repo in (keep, other) if not (repo / ".git").exists()]
    if lost or keep == other:
        return 1, "REFUSED: " + (f"{lost[0]} is not a git repo." if lost else "one folder was named twice.")
    if out and any(repo == out.resolve() or repo in out.resolve().parents for repo in (keep, other)):
        return 1, f"REFUSED: {out} is inside a folder being compared. This tool writes nothing into either."
    stops = [f"  {repo.name}: {line}" for repo in (keep, other) for line in held(repo)]
    if stops:
        return 1, ("REFUSED: this reads what is committed, and these would be left out. Commit them, or put them "
                   "away, then run it again. Nothing was changed.\n" + "\n".join(stops))
    report = page(sort(keep, other), keep, other, files)
    if out:
        out.write_text(report, encoding="utf-8", newline="\n")
    return 0, f"wrote {out}" if out else report


def selftest() -> int:
    import tempfile
    body = "".join(f"    step_{i} = value + {i}\n" for i in range(14))
    twin = lambda name, arg: f"def {name}({arg}):\n" + body.replace("value", arg) + f"    return {arg}\n"     # noqa: E731
    # The fixtures answer to no machine config (2026-12-04): no signing, no global hooks (hooksPath is set once tmp exists), no template.
    me = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false",
          "-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]

    def make(root: Path, files: dict) -> Path:
        for rel, content in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(content.encode())
        for args in (["init", "-q", "--template=", "-b", "main"], ["config", "core.autocrlf", "false"], ["add", "."], ["commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(root), *me, *args], capture_output=True)
        return root

    def state(repo: Path) -> tuple:
        return (git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain", "--ignored"),
                sorted(p.as_posix() for p in repo.rglob("*") if ".git" not in p.parts))

    def first(repo: Path) -> list:
        return [line.split()[0] for line in held(repo)]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp).resolve()
        me += ["-c", f"core.hooksPath={tmp / 'nohooks'}"]
        ignore = "data/raw/\n" + MARK + "graphify.base\ngraphify-out/\n"
        keep = make(tmp / "alpha", {
            "same.txt": "one\n", "README.md": "first\n", "eol.txt": "a\nb\n", ".gitignore": ignore,
            ".claude/hooks/rule_guard.py": "x = 1\n", "docs/60-plans/ACTIVE.md": "plan a\n",
            "src/alpha/core/chain.py": twin("append_record", "value"), "src/alpha/prices.py": "def load_prices():\n    return 1\n",
            "docs/90-archive/2026/chain.py": twin("kept_copy", "thing"),
            "data/records/a.chain.jsonl": "{}\n", "data/records/shared.chain.jsonl": "{1}\n"})
        other = make(tmp / "beta", {
            "same.txt": "one\n", "README.md": "second\n", "eol.txt": "a\r\nb\r\n", ".gitignore": ignore + "extra/\n",
            ".claude/hooks/rule_guard.py": "x = 2\n", "docs/60-plans/ACTIVE.md": "plan b\n",
            "src/beta/core/chain.py": "def other_job():\n    return 2\n", "src/beta/tools/copy.py": twin("write_entry", "item"),
            "src/beta/feed.py": "def load_prices():\n    return 2\n", "docs/note.md": "see alpha\n",
            "data/records/b.chain.jsonl": "{}\n", "data/records/shared.chain.jsonl": "{2}\n"})
        for rel in ("data/raw/prices.csv", "graphify-out/graph.json"):
            (other / rel).parent.mkdir(parents=True, exist_ok=True)
            (other / rel).write_text("x", encoding="utf-8")
        subprocess.run(["git", "init", "-q", "--template=", "--bare", str(tmp / "far.git")], capture_output=True)
        for args in (["remote", "add", "origin", str(tmp / "far.git")], ["push", "-q", "-u", "origin", "main"],
                     ["commit", "-q", "--allow-empty", "-m", "y"]):
            subprocess.run(["git", "-C", str(other), *me, *args], capture_output=True)
        before = (state(keep), state(other))
        code, report = run(keep, other)
        found = sort(keep, other)
        reasons = {path: reason for path, reason, *_ in found["choose"]}
        (tmp / "out").mkdir()
        cases = [
            ("a clean pair is reported", code, 0),
            ("the same in both", found["same"], ["same.txt"]),
            ("a difference of content is a choice", reasons.get("README.md"), "content"),
            ("a difference of line ends only is said to be one", reasons.get("eol.txt"), "line ends"),
            ("a hook file an installer wrote", reasons.get(".claude/hooks/rule_guard.py"), "installed"),
            ("a shared file with the installer's mark", reasons.get(".gitignore"), "installed"),
            ("a chain at the same path is never a choice", "data/records/shared.chain.jsonl" in reasons, False),
            ("every chain stays with its repo", len(found["stays"]), 4),
            ("the same file name in another folder",
             ("same name", "src/beta/core/chain.py", "src/alpha/core/chain.py") in found["same job"], True),
            ("the same body under another name", ("same body", "src/beta/tools/copy.py: write_entry()",
                                                  "src/alpha/core/chain.py: append_record()") in found["same job"], True),
            ("archived code is not matched", [mine for _, _, mine in found["same job"] if "90-archive" in mine], []),
            ("a name both define", found["twin name"], [("load_prices", "src/beta/feed.py", "src/alpha/prices.py")]),
            ("what comes over", ("docs/note.md" in found["comes over"], "data/records/b.chain.jsonl" in found["comes over"]), (True, False)),
            ("the plan and the README are Max's", found["Max's"], ["README.md", "docs/60-plans/ACTIVE.md"]),
            ("an ignored data file is named, a cache is not", found["unseen"]["beta"], ["data/raw/prices.csv"]),
            ("commits not pushed", found["off this PC"]["beta"], "has 1 commits not pushed to origin/main"),
            ("no remote at all", found["off this PC"]["alpha"], "has no remote: its commits exist only on this PC"),
            ("where a folder's name is written", found["named"]["alpha is written in beta"], ["docs/note.md"]),
            ("the page carries the counts", "| choose: the same path, different content | 5 |" in report, True),
            ("nothing in either folder was changed", (state(keep), state(other)) == before, True),
            ("a page is never written into a folder", run(keep, other, keep / "report.md")[0], 1),
            ("a page is written outside them", (run(keep, other, tmp / "out" / "r.md")[0], (tmp / "out" / "r.md").is_file()), (0, True)),
            ("a folder that is not a repo", run(keep, tmp / "out")[0], 1),
            ("one folder named twice", run(keep, keep)[0], 1),
        ]
        (other / "new.txt").write_text("x", encoding="utf-8")
        cases += [("a new file that is not committed", first(other), ["uncommitted"]), ("so the report is refused", run(keep, other)[0], 1)]
        subprocess.run(["git", "-C", str(other), *me, "stash", "-u", "-q"], capture_output=True)
        cases.append(("a stash", first(other), ["stash"]))
        for args in (["branch", "side"], ["worktree", "add", "-q", str(tmp / "wt"), "side"]):
            subprocess.run(["git", "-C", str(keep), *me, *args], capture_output=True)
        subprocess.run(["git", "-C", str(tmp / "wt"), *me, "commit", "-q", "--allow-empty", "-m", "z"], capture_output=True)
        cases.append(("another branch with its own commit, and a second worktree", first(keep), ["branch", "worktree"]))
        subprocess.run(["git", "-C", str(keep), *me, "worktree", "remove", "--force", str(tmp / "wt")], capture_output=True)
        # git cannot read the index: said and refused, never the report (2026-12-26). The new file is still there.
        subprocess.run(["git", "-C", str(other), *me, "stash", "drop", "-q"], capture_output=True)
        (other / "new.txt").write_text("x", encoding="utf-8")
        index = (other / ".git" / "index").read_bytes()
        (other / ".git" / "index").write_bytes(b"junk")
        cases += [("an index git cannot read", first(other), ["unreadable"]),
                  ("so the report is refused, the failed call named", "beta: unreadable    git status failed: " in run(keep, other)[1], True)]
        (other / ".git" / "index").write_bytes(index)
        # git cannot count a branch's commits (one of them cannot be read): unreadable, never "nothing held". Moved
        # away, not deleted: Windows refuses to delete git's read-only object files.
        tip = git(keep, "rev-parse", "side")
        (keep / ".git" / "objects" / tip[:2] / tip[2:]).rename(tmp / "gone")
        cases.append(("a branch whose commits git cannot count", [line.split()[:3] for line in held(keep)], [["unreadable", "git", "rev-list"]]))
        problems = [f"{label}: wanted {want!r}, got {got!r}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("MERGE REPORT " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("keep", nargs="?", type=Path, help="the folder that is worked in afterwards")
    ap.add_argument("other", nargs="?", type=Path, help="the folder that is kept whole as its archive")
    ap.add_argument("--out", type=Path, help="write the page here; never inside either folder")
    ap.add_argument("--files", action="store_true", help="list every path, not a count for each folder")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not (a.keep and a.other):
        print(__doc__)
        return 1
    code, said = run(a.keep, a.other, a.out, a.files)
    print(said, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
