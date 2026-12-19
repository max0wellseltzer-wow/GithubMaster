"""fleetGHM - many sessions and pull requests at once, as one command (also: ghm fleet). Born 2026-12-15, the day
13 PRs were brought up to date and 104 fixes from 16 helper branches were folded into one PR by hand.

    python <GithubMaster>/loadout/fleetGHM.py census OWNER/REPO [--base master]          # every open PR: DONE, ONE MORE PASS, LIVE, STALE
    python <GithubMaster>/loadout/fleetGHM.py collisions <base> <branch> <branch> ...    # files 2+ branches touched: their selftests, twins
    python <GithubMaster>/loadout/fleetGHM.py leaks [<folder>]                           # caches inside template folders (they crashed the gate)
    python <GithubMaster>/loadout/fleetGHM.py drift [<folder> ...] [--all]              # what each workspace lacks that most have
    python <GithubMaster>/loadout/fleetGHM.py --selftest

census reads GitHub through `gh api` and keeps a board (scratch/fleet-board.json) so each census says what moved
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


def census(argv: list[str]) -> int:
    repo = next((a for a in argv if "/" in a and not a.startswith("-")), "")
    if not repo:
        print("REFUSED: name the repo as OWNER/REPO (e.g. ghm fleet census max0wellseltzer-wow/GithubMaster)", file=sys.stderr)
        return 2
    base = argv[argv.index("--base") + 1] if "--base" in argv else "master"
    module = census_module()
    rows = []
    for pr in module.gh(f"repos/{repo}/pulls?state=open&per_page=100"):
        row = module.facts(repo, pr["number"], base)
        row["class"], row["next"] = module.classify(row)
        rows.append(row)
    counts = {cls: sum(r["class"] == cls for r in rows) for cls in ORDER}
    store = GM / "scratch" / "fleet-board.json"
    saved = json.loads(store.read_text(encoding="utf-8")) if store.is_file() else {}
    print(board_line(counts, saved.get(repo)))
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


def collisions(argv: list[str], cwd: Path | None = None) -> int:
    """Git merges hunks, not meaning: two branches that each removed a different copy of one duplicate line merge
    cleanly into a file with neither (2026-12-15: NameError in the merged gate). Test what both touched."""
    cwd = cwd or Path.cwd()
    if len(argv) < 3:
        print(USAGE, file=sys.stderr)
        return 2
    risky = touched_twice(argv[0], argv[1:], cwd)
    broken = 0
    for name, who in risky.items():
        path, verdict = cwd / name, "gone in this tree"
        if path.is_file():
            verdict = "no selftest"
            if path.suffix == ".py" and "--selftest" in path.read_text(encoding="utf-8", errors="ignore"):
                done = subprocess.run([sys.executable, "-B", str(path), "--selftest"], cwd=cwd, capture_output=True,
                                      text=True, encoding="utf-8", errors="replace", timeout=600)
                last = ((done.stdout + done.stderr).strip().splitlines() or ["(no output)"])[-1][:90]
                verdict = ("selftest ok: " if done.returncode == 0 else "SELFTEST FAILED: ") + last
                broken += done.returncode != 0
            twin = cwd / ".claude" / "hooks" / path.name
            if twin.is_file() and twin.resolve() != path.resolve() and twin.read_bytes() != path.read_bytes():
                verdict += f"; INSTALLED COPY DIFFERS: .claude/hooks/{path.name}"
                broken += 1
        print(f"{name}\n    changed by {', '.join(who)}: {verdict}")
    print(f"collisions: {len(risky)} file(s) changed by 2+ branches, {broken} broken" if risky else "collisions: no file changed by 2+ branches")
    return 1 if broken else 0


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


def selftest() -> int:
    import tempfile
    bad = []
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
        body = "\n\ndef selftest():\n    print(json.dumps(1))\n\n\nif __name__ == '__main__':\n    selftest()\n"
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
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "one")
        git(root, "merge", "-q", "--no-edit", "two")
        rows = (root / "cases.txt").read_text(encoding="utf-8")
        bad += [f"union: two branches' rows were not both kept: {rows!r}"] * (not ("02 | b" in rows and "03 | c" in rows) or "<<<<" in rows)
        bad += ["collision: the merged tool.py should have lost both imports (the case this tool exists for)"] * ("import json" in tool.read_text(encoding="utf-8"))
        risky = touched_twice(git(root, "rev-list", "--max-parents=0", "main").strip(), ["one", "two"], root)
        bad += [f"collisions: tool.py not named as changed by both: {risky}"] * (risky.get("tool.py") != ["one", "two"])
        (root / "skeleton" / "tests" / "__pycache__").mkdir(parents=True)
        (root / "skeleton" / "tests" / "__pycache__" / "x.cpython-313.pyc").write_bytes(b"\xf3\r\r\n")
        (root / "skeleton" / "ok.txt").write_text("fine", encoding="utf-8")
        found = leaks(root)
        bad += [f"leaks: the planted cache folder was not the one finding: {found}"] * (found != ["skeleton/tests/__pycache__"])
    attributes = (GM / ".gitattributes").read_text(encoding="utf-8") if (GM / ".gitattributes").is_file() else ""
    bad += [f".gitattributes: {name} is not merge=union" for name in UNION if f"{name} merge=union" not in attributes]
    print("\n".join(bad) or "FLEET OK (board, union merge, collisions, leaks, attributes)")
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
