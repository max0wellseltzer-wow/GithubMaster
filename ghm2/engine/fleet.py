"""fleet: many sessions' pull requests at once. census (every open PR classed DONE, ONE MORE PASS, LIVE or STALE,
through the pr-census skill's gh reader, with a board of what moved since the last census), collisions (files two
or more branches touched, and whether their selftests and installed copies still hold), leaks (caches inside the
template folders a start copies). Nothing here pushes, merges or closes.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from engine import place

ORDER = ("DONE", "ONE MORE PASS", "LIVE", "STALE")
LEAK_NAMES = {"__pycache__", "node_modules", ".DS_Store"}
LEAK_SUFFIXES = {".pyc", ".pyo"}
TEMPLATE_DIRS = ("skeleton", "templates", "template")
USAGE = "usage: ghm fleet census OWNER/REPO | collisions <base> <branch> <branch> ... | leaks [<folder>]"


def git(repo: Path, *args: str) -> str:
    raw = subprocess.run(["git", "-C", str(repo), "-c", "color.ui=false", *args], capture_output=True).stdout
    text = raw.decode("utf-8", "replace")
    return text[:-1] if text.endswith("\n") else text


def _census_skill():
    path = place.loadout() / "skills" / "fleet" / "pr-census" / "pr_census.py"
    spec = importlib.util.spec_from_file_location("pr_census", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def board(counts: dict, before: dict | None) -> str:
    parts = []
    for cls in ORDER:
        n = counts.get(cls, 0)
        moved = n - (before or {}).get(cls, n)
        parts.append(f"{cls.lower()} {n}" + (f" ({moved:+d})" if moved else ""))
    filled = round(10 * counts.get("DONE", 0) / (sum(counts.values()) or 1))
    return f"fleet [{'#' * filled}{'.' * (10 - filled)}] " + " | ".join(parts)


def census(argv: list) -> int:
    repo = next((a for a in argv if "/" in a and not a.startswith("-")), "")
    if not repo:
        print("REFUSED: name the repo as OWNER/REPO (e.g. ghm fleet census max0wellseltzer-wow/GithubMaster)", file=sys.stderr)
        return 2
    skill, rows = _census_skill(), []
    base = argv[argv.index("--base") + 1] if "--base" in argv[:-1] else skill.github_default_branch(repo)
    for pr in skill.gh(f"repos/{repo}/pulls?state=open&per_page=100"):
        row = skill.facts(repo, pr["number"], base)
        row["class"], row["next"] = skill.classify(row)
        rows.append(row)
    counts = {cls: sum(r["class"] == cls for r in rows) for cls in ORDER}
    store = place.home() / "scratch" / "fleet-board.json"
    saved = json.loads(store.read_text(encoding="utf-8")) if store.is_file() else {}
    print(board(counts, saved.get(repo)))
    for cls in ORDER:
        for r in (r for r in rows if r["class"] == cls):
            print(f"  {cls:<13} #{r['number']:<5} {r['title'][:56]}\n{'':17}next: {r['next']}")
    store.parent.mkdir(parents=True, exist_ok=True)
    saved[repo] = counts
    store.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")
    return 0


def collisions(argv: list, cwd: Path | None = None) -> int:
    cwd = cwd or Path.cwd()
    if len(argv) < 3:
        print(USAGE, file=sys.stderr)
        return 2
    seen: dict = {}
    for branch in argv[1:]:
        for name in git(cwd, "diff", "--name-only", f"{argv[0]}...{branch}").split():
            seen.setdefault(name, []).append(branch)
    risky = {name: who for name, who in sorted(seen.items()) if len(who) > 1}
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
    print(f"collisions: {len(risky)} file(s) changed by 2+ branches, {broken} broken" if risky
          else "collisions: no file changed by 2+ branches")
    return 1 if broken else 0


def leaks(root: Path) -> list[str]:
    out = set()
    for folder in (p for p in root.rglob("*") if p.is_dir() and p.name in TEMPLATE_DIRS and "archived" not in p.parts):
        for path in folder.rglob("*"):
            inside = any(parent.name in LEAK_NAMES for parent in path.relative_to(folder).parents)
            if (path.name in LEAK_NAMES or path.suffix in LEAK_SUFFIXES) and not inside:
                out.add(path.relative_to(root).as_posix())
    return sorted(out)


def main(argv: list) -> int:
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
    print(USAGE, file=sys.stderr)
    return 2
