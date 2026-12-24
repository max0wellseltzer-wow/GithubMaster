"""Deny reads of what no session should spend context on: virtual environments, installed packages, caches, minified
bundles and git's object store.

    python <GithubMaster>/loadout/kits/find/reads/reads.fence/install.py <repo>
    python install.py --selftest

Each of these is rebuilt by a tool, never written by hand, and one stray Read or Grep result into them can be
megabytes that then ride in the cache for the rest of the session (arXiv 2601.16746: reads were 76.1% of an
agent's tokens). Max's user settings already fence these for C:/Autotrade only; this carries the fence to any repo.
Build and dist folders are left open (some repos keep source there), and so are lock files (a session may need a
pinned version). Deny rules are merged with the repo's own; safe to run again.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FENCED = [".venv", "venv", "node_modules", "__pycache__", "site-packages", ".pytest_cache", ".mypy_cache", ".ruff_cache",
          ".hypothesis", ".tox", ".git/objects", "graphify-out/cache"]
RULES = [f"Read(**/{folder}/**)" for folder in FENCED] + ["Read(**/*.min.js)", "Read(**/*.min.css)", "Read(**/*.map)"]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=RULES)


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a fence rule is missing"] * (not set(RULES) <= set(deny))
    bad += ["a rule was written twice"] * (len(deny) != len(set(deny)))
    bad += ["source folders were fenced"] * any(word in rule for rule in RULES for word in ("/src/", "/build/", "/dist/", ".lock"))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("READS FENCE FAILED" if bad else f"READS FENCE OK ({len(RULES)} rules)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.fence installed")
