"""fleetGHM - many sessions and pull requests at once, as one command (also: ghm fleet). Born 2026-12-15, the day
13 PRs were brought up to date and 104 fixes from 16 helper branches were folded into one PR by hand.

    python <GithubMaster>/loadout/fleetGHM.py census OWNER/REPO [--base BRANCH]          # every open PR: DONE, ONE MORE PASS, LIVE, STALE
    python <GithubMaster>/loadout/fleetGHM.py collisions <base> <branch> <branch> ...    # conflicts, files 2+ branches touched: selftests on the merged result
    python <GithubMaster>/loadout/fleetGHM.py leaks [<folder>]                           # caches inside template folders (they crashed the gate)
    python <GithubMaster>/loadout/fleetGHM.py drift [<folder> ...] [--all]              # what each workspace lacks that most have
    python <GithubMaster>/loadout/fleetGHM.py --selftest

census reads GitHub through `gh api` (REST), compares each PR with the repo's default branch unless --base names
another, and keeps a board (scratch/fleet-board.json) so each census says what moved
since the last one. collisions and leaks read the local checkout only. Nothing here pushes, merges or closes.
The skills behind each: loadout/skills/fleet/ (pr-census, branch-integrate-collisions; template-cache-leak in health).
"""

from __future__ import annotations

import json
import subprocess
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mergeGHM import git  # noqa: E402   the one git reader of loadout's tools: git(repo, *args) -> stdout

GM = HERE.parent
CENSUS = HERE / "skills" / "fleet" / "pr-census" / "pr_census.py"
ORDER = ("DONE", "ONE MORE PASS", "LIVE", "STALE")
LEAK_NAMES = {"__pycache__", "node_modules", ".DS_Store"}
LEAK_SUFFIXES = {".pyc", ".pyo"}
TEMPLATE_DIRS = ("skeleton", "templates", "template")
UNION = ("workshop/bench/surface/cases.txt", "config/renames.txt")   # append-only lists two sessions add to at once
USAGE = "usage: ghm fleet census OWNER/REPO | collisions <base> <branch> <branch> ... | leaks [<folder>] | drift [<folder> ...]"


def census_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pr_census", CENSUS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def board_line(counts: dict, before: dict | None) -> str:
    """One line a person reads in a glance: the four counts, what moved since the last census, a bar of done ones."""
    total = sum(counts.values()) or 1
    parts = []
    for cls in ORDER:
        n = counts.get(cls, 0)
        moved = n - (before or {}).get(cls, n)
        parts.append(f"{cls.lower()} {n}" + (f" ({moved:+d})" if moved else ""))
    filled = round(10 * counts.get("DONE", 0) / total)
    return f"fleet [{'#' * filled}{'.' * (10 - filled)}] " + " | ".join(parts)


def census(argv: list[str], module=None, store: Path | None = None) -> int:
    repo = next((a for a in argv if "/" in a and not a.startswith("-")), "")
    if not repo:
        print("REFUSED: name the repo as OWNER/REPO (e.g. ghm fleet census max0wellseltzer-wow/GithubMaster)", file=sys.stderr)
        return 2
    module = module or census_module()
    base = argv[argv.index("--base") + 1] if "--base" in argv else module.github_default_branch(repo)   # 6 of 7 repos use main
    rows = []
    for pr in module.gh(f"repos/{repo}/pulls?state=open&per_page=100"):
        row = module.facts(repo, pr["number"], base)
        row["class"], row["next"] = module.classify(row)
        rows.append(row)
    counts = {cls: sum(r["class"] == cls for r in rows) for cls in ORDER}
    store = store or GM / "scratch" / "fleet-board.json"
    saved = json.loads(store.read_text(encoding="utf-8")) if store.is_file() else {}
    print(board_line(counts, saved.get(repo)) + f" | base {base}")
    for cls in ORDER:
        for r in (r for r in rows if r["class"] == cls):
            print(f"  {cls:<13} #{r['number']:<5} {r['title'][:56]}\n{'':17}next: {r['next']}")
    store.parent.mkdir(parents=True, exist_ok=True)
    saved[repo] = counts
    store.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")
    return 0


def touched_twice(base: str, branches: list[str], cwd: Path) -> dict[str, list[str]]:
    """Each file two or more branches changed since they left the base, with the branches that changed it."""
    seen: dict[str, list[str]] = {}
    for branch in branches:
        for name in git(cwd, "diff", "--name-only", f"{base}...{branch}").split():
            seen.setdefault(name, []).append(branch)
    return {name: who for name, who in sorted(seen.items()) if len(who) > 1}


PROBE_ENV = {"GIT_AUTHOR_NAME": "fleet", "GIT_AUTHOR_EMAIL": "fleet@probe", "GIT_COMMITTER_NAME": "fleet",
             "GIT_COMMITTER_EMAIL": "fleet@probe"}


def merge_tree(cwd: Path, one: str, two: str) -> tuple[str, list[str]]:
    """Merge two commits in git's object store only (no worktree, index or ref changes): (tree, conflicted files)."""
    done = subprocess.run(["git", "-C", str(cwd), "merge-tree", "--write-tree", "--name-only", "--no-messages", one, two],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = done.stdout.splitlines()
    if done.returncode not in (0, 1) or not lines:
        return "", [f"(git merge-tree failed: {(done.stderr.strip() or 'no output')[:80]})"]
    return lines[0], sorted(set(lines[1:])) if done.returncode == 1 else []


def conflicts(base: str, branches: list[str], cwd: Path) -> list[tuple[str, str, list[str]]]:
    """Each branch against the base, then each pair of branches: (one, two, files) for every pair that conflicts."""
    pairs = [(base, b) for b in branches] + [(a, b) for i, a in enumerate(branches) for b in branches[i + 1:]]
    return [(a, b, files) for a, b in pairs for files in [merge_tree(cwd, a, b)[1]] if files]


def merged_commit(base: str, branches: list[str], cwd: Path) -> tuple[str, list[str]]:
    """The base with every branch that merges cleanly folded in, as a dangling commit (no ref moves); the rest skipped."""
    import os
    head, skipped = git(cwd, "rev-parse", "--verify", f"{base}^{{commit}}").strip(), []
    for branch in branches:
        tree, files = merge_tree(cwd, head, branch)
        if files or not tree:
            skipped.append(branch)
            continue
        done = subprocess.run(["git", "-C", str(cwd), "commit-tree", tree, "-p", head, "-p", branch, "-m", "fleet collisions probe"],
                              capture_output=True, text=True, env={**os.environ, **PROBE_ENV})
        head = done.stdout.strip() or head
    return head, skipped


def collisions(argv: list[str], cwd: Path | None = None) -> int:
    """Git merges hunks, not meaning: two branches that each removed a different copy of one duplicate line merge
    cleanly into a file with neither (2026-12-15: NameError in the merged gate). So: name every textual conflict
    (with the base and between branches, by git merge-tree: nothing checked out), then run the selftests of what
    2+ branches touched in a temporary worktree of the merged result, removed afterwards. Your checkout is not touched."""
    import tempfile
    cwd = cwd or Path.cwd()
    if len(argv) < 3:
        print(USAGE, file=sys.stderr)
        return 2
    base, branches = argv[0], argv[1:]
    clashes = conflicts(base, branches, cwd)
    for one, two, files in clashes:
        print(f"CONFLICT: {two} with {one}: {', '.join(files)}")
    risky = touched_twice(base, branches, cwd)
    broken = 0
    merged, skipped = merged_commit(base, branches, cwd)
    if skipped:
        print(f"the merged result leaves out {', '.join(skipped)} (conflicts): their selftests were not run merged")
    with tempfile.TemporaryDirectory(prefix="ghm-fleet-") as tmp:
        tree = Path(tmp) / "merged"
        added = risky and subprocess.run(["git", "-C", str(cwd), "worktree", "add", "-q", "--detach", str(tree), merged],
                                         capture_output=True).returncode == 0
        if risky and not added:
            print("(could not make a temporary worktree of the merged result: the verdicts below are for this checkout)")
            tree = cwd
        try:
            for name, who in risky.items():
                broken += verdict(name, who, tree)
        finally:
            if added:
                subprocess.run(["git", "-C", str(cwd), "worktree", "remove", "--force", str(tree)], capture_output=True)
                subprocess.run(["git", "-C", str(cwd), "worktree", "prune"], capture_output=True)
    where = "on the merged result" if risky else ""
    print((f"collisions: {len(risky)} file(s) changed by 2+ branches, {broken} broken {where}" if risky
           else "collisions: no file changed by 2+ branches") + f"; {len(clashes)} conflicting pair(s)")
    return 1 if broken or clashes else 0


def verdict(name: str, who: list[str], tree: Path) -> int:
    """Print one touched-twice file's verdict in tree; 1 if it is broken there."""
    path, says, broken = tree / name, "gone in the merged result", 0
    if path.is_file():
        says = "no selftest"
        if path.suffix == ".py" and "--selftest" in path.read_text(encoding="utf-8", errors="ignore"):
            done = subprocess.run([sys.executable, "-B", str(path), "--selftest"], cwd=tree, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=600)
            last = ((done.stdout + done.stderr).strip().splitlines() or ["(no output)"])[-1][:90]
            says = ("selftest ok: " if done.returncode == 0 else "SELFTEST FAILED: ") + last
            broken += done.returncode != 0
        twin = tree / ".claude" / "hooks" / path.name
        if twin.is_file() and twin.resolve() != path.resolve() and twin.read_bytes() != path.read_bytes():
            says += f"; INSTALLED COPY DIFFERS: .claude/hooks/{path.name}"
            broken += 1
    print(f"{name}\n    changed by {', '.join(who)}: {says}")
    return broken


def leaks(root: Path) -> list[str]:
    """Caches and build leftovers inside folders copied as templates (outermost only): a copier reading them as text
    crashes, as the project start did on 2026-12-15 (UnicodeDecodeError on a .pyc in skeleton/)."""
    out = []
    for folder in (p for p in root.rglob("*") if p.is_dir() and p.name in TEMPLATE_DIRS and "archived" not in p.parts):
        for path in folder.rglob("*"):
            inside_leak = any(parent.name in LEAK_NAMES for parent in path.relative_to(folder).parents)
            if (path.name in LEAK_NAMES or path.suffix in LEAK_SUFFIXES) and not inside_leak:
                out.append(path.relative_to(root).as_posix())
    return sorted(set(out))


class FakeCensus:
    """pr_census without GitHub: a repo whose default branch is main, one open PR; records the base each PR is read against."""
    def __init__(self):
        self.bases = []

    def gh(self, path):
        return [{"number": 7}] if "/pulls" in path else {"default_branch": "main"}

    def github_default_branch(self, repo):
        return self.gh(f"repos/{repo}")["default_branch"]

    def facts(self, repo, number, base):
        self.bases.append(base)
        return {"number": number, "title": "t", "draft": False, "state": "dirty", "behind": 0, "checks": {}, "tip_hours": 0.2}

    def classify(self, row):
        return census_module().classify(row)


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        for argv, want in ((["o/r"], "main"), (["o/r", "--base", "dev"], "dev")):
            fake, out = FakeCensus(), io.StringIO()
            with contextlib.redirect_stdout(out):
                census(argv, fake, Path(tmp) / "board.json")
            bad += [f"census {argv}: read against {fake.bases}, not {want}"] * (fake.bases != [want])
            bad += [f"census: a fresh PR that conflicts shows as {out.getvalue()!r}, not STALE"] * ("STALE" not in out.getvalue() or "LIVE " in out.getvalue())
    counts = {"DONE": 3, "ONE MORE PASS": 1, "LIVE": 0, "STALE": 6}
    line = board_line(counts, {"DONE": 1, "ONE MORE PASS": 1, "LIVE": 0, "STALE": 9})
    bad += [f"board: {line}"] * ("done 3 (+2)" not in line or "stale 6 (-3)" not in line or "[###......." not in line)
    bad += ["board: a first census shows no moves"] * ("(" in board_line(counts, None).split("]", 1)[1])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # the bench runs this on settings_merge.hostile's machine: failing hooks, merge.ff=only, turned line ends
        for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                     ("config", "commit.gpgsign", "false"), ("config", "core.hooksPath", str(root / ".git" / "no-hooks")),
                     ("config", "merge.ff", "true"), ("config", "core.autocrlf", "false")):
            git(root, *args)
        tool = root / "tool.py"
        body = "\n\n# run: python tool.py --selftest\ndef selftest():\n    print(json.dumps(1))\n\n\nif __name__ == '__main__':\n    selftest()\n"
        tool.write_text("import json\nimport os\nimport sys\nimport json\n" + body, encoding="utf-8")   # apart: adjacent edits conflict
        (root / ".gitattributes").write_text("cases.txt merge=union\n", encoding="utf-8")
        (root / "cases.txt").write_text("01 | a\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        for branch, row in (("one", "02 | b\n"), ("two", "03 | c\n")):     # each drops a different copy of the import
            git(root, "checkout", "-q", "-b", branch, "main")
            lines = tool.read_text(encoding="utf-8").splitlines(keepends=True)
            del lines[0 if branch == "one" else 3]
            tool.write_text("".join(lines), encoding="utf-8")
            (root / "cases.txt").write_text("01 | a\n" + row, encoding="utf-8")
            git(root, "commit", "-q", "-am", branch)
        # on branch one, the old check ran tool.py as checked out (it works); the merged result has lost both imports
        git(root, "checkout", "-q", "one")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = collisions(["main", "one", "two"], root)
        said = out.getvalue()
        bad += [f"collisions: the merged result's broken tool.py was not caught (exit {code}): {said!r}"] * (code != 1 or "tool.py" not in said or "SELFTEST FAILED" not in said)
        bad += [f"collisions: two branches that merge cleanly were called conflicting: {said!r}"] * ("CONFLICT" in said)
        untouched = (git(root, "rev-parse", "--abbrev-ref", "HEAD"), git(root, "status", "--porcelain"), len(git(root, "worktree", "list").splitlines()))
        bad += [f"collisions: the checkout was touched (branch, status, worktrees): {untouched}"] * (untouched != ("one", "", 1))
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "one")
        git(root, "merge", "-q", "--no-edit", "two")
        rows = (root / "cases.txt").read_text(encoding="utf-8")
        bad += [f"union: two branches' rows were not both kept: {rows!r}"] * (not ("02 | b" in rows and "03 | c" in rows) or "<<<<" in rows)
        bad += ["collision: the merged tool.py should have lost both imports (the case this tool exists for)"] * ("import json" in tool.read_text(encoding="utf-8"))
        risky = touched_twice(git(root, "rev-list", "--max-parents=0", "main").strip(), ["one", "two"], root)
        bad += [f"collisions: tool.py not named as changed by both: {risky}"] * (risky.get("tool.py") != ["one", "two"])
        git(root, "checkout", "-q", "-b", "clash", "main")        # GithubMaster 2026-12-19: 4 PRs conflicted with master, "0 broken"
        (root / "note.txt").write_text("clash\n", encoding="utf-8")
        git(root, "add", "note.txt")
        git(root, "commit", "-q", "-m", "clash")
        git(root, "checkout", "-q", "main")
        (root / "note.txt").write_text("main\n", encoding="utf-8")
        git(root, "add", "note.txt")
        git(root, "commit", "-q", "-m", "main moved")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = collisions(["main", "clash", "two"], root)
        said = out.getvalue()
        bad += [f"collisions: a branch that conflicts with the base was not named (exit {code}): {said!r}"] * (code != 1 or "CONFLICT: clash with main: note.txt" not in said)
        bad += [f"collisions: the conflict check touched the checkout: {git(root, 'status', '--porcelain')!r}"] * (git(root, "status", "--porcelain") != "" or (root / "note.txt").read_text(encoding="utf-8") != "main\n")
        (root / "skeleton" / "tests" / "__pycache__").mkdir(parents=True)
        (root / "skeleton" / "tests" / "__pycache__" / "x.cpython-313.pyc").write_bytes(b"\xf3\r\r\n")
        (root / "skeleton" / "ok.txt").write_text("fine", encoding="utf-8")
        found = leaks(root)
        bad += [f"leaks: the planted cache folder was not the one finding: {found}"] * (found != ["skeleton/tests/__pycache__"])
    attributes = (GM / ".gitattributes").read_text(encoding="utf-8") if (GM / ".gitattributes").is_file() else ""
    bad += [f".gitattributes: {name} is not merge=union" for name in UNION if f"{name} merge=union" not in attributes]
    print("\n".join(bad) or "FLEET OK (census base and conflict, board, union merge, collisions on the merged result, conflicts, leaks, attributes)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    word, rest = (argv[0], argv[1:]) if argv else ("", [])
    if word == "census":
        return census(rest)
    if word == "collisions":
        return collisions(rest)
    if word == "leaks":
        found = leaks(Path(rest[0]) if rest else Path.cwd())
        print("\n".join(found) + f"\nleaks: {len(found)} cache(s) inside template folders: delete them; a copier should skip them"
              if found else "leaks: none in template folders")
        return 1 if found else 0
    if word == "drift":
        return drift(rest)
    print(USAGE, file=sys.stderr)
    return 2


def fleet_of(given: list[str]) -> list[str]:
    """The folders given; else the workspaces ghm tracks; else, with fewer than three, the git repos beside this one."""
    if given:
        return given
    data = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "workspaces.txt"
    lines = data.read_text(encoding="utf-8").splitlines() if data.is_file() else []
    found = [line.strip() for line in dict.fromkeys(lines) if line.strip() and not line.startswith("#") and Path(line.strip()).is_dir()]
    if len(found) < 3:
        here = Path.cwd().resolve()
        found = [p.as_posix() for p in sorted((here if not (here / ".git").exists() else here.parent).iterdir())
                 if (p / ".git").exists()]
    return found


def drift(rest: list[str]) -> int:
    """compareGHM's fleet mode over the fleet: per workspace, what most of the others have and it lacks, and what only it has."""
    folders = fleet_of([r for r in rest if not r.startswith("--")])
    if len(folders) < 3:
        print(f"REFUSED: a fleet is three folders or more; found {len(folders)}: name them (ghm fleet drift <a> <b> <c>)")
        return 2
    sys.path.insert(0, str(HERE))
    import compareGHM
    return compareGHM.main(folders + [r for r in rest if r.startswith("--")])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
