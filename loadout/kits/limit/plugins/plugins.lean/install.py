"""Switch off, for one repo, the plugins it has no use for, so its sessions stop loading their skill lists.

    python <GithubMaster>/loadout/kits/limit/plugins/plugins.lean/install.py <repo> [--off <plugin@marketplace> ...]
    python install.py --selftest

Every installed plugin's skills are listed to every session, used or not. A repo's own
.claude/settings.json can switch a plugin off for that repo only; the user's settings are not touched.
Without --off it switches off WEB, the web and mobile plugins a Python or data repo never needs.
A switch the repo already has is kept, so a plugin Max switched back on stays on.

The rule everywhere else (Max, 2026-11-17): a plugin stays on unless it gets in the way of a GithubMaster
piece, and what it costs in tokens is never by itself a reason to switch it off. This piece is the one
exception, and only where a stack chose it on purpose: no start and no other piece installs it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

WEB = ["vercel@claude-plugins-official", "expo@claude-plugins-official", "frontend-design@claude-plugins-official"]


def install(repo: Path, off: list | None = None) -> None:
    settings_merge.plugins(Path(repo).resolve(), {name: False for name in off or WEB})



def selftest() -> int:
    """Installed into throwaway git repos: without --off the WEB plugins are switched off, with --off only the one
    named, a plugin the repo already switched on stays on, nothing else is written, a second install changes nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".claude").mkdir()
        (repo / ".claude/settings.json").write_text(json.dumps({"enabledPlugins": {WEB[0]: True}}), encoding="utf-8")
        install(repo)
        have = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["enabledPlugins"]
        bad += ["a plugin the repo switched on was switched off"] * (have.get(WEB[0]) is not True)
        bad += ["the WEB plugins were not switched off"] * any(have.get(name) is not False for name in WEB[1:])
        bad += ["a file besides the settings was written"] * (set(tree(repo)) != {".claude/settings.json"})
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        named = Path(tmp) / "named"
        subprocess.run(["git", "init", "-q", str(named)], check=True)
        install(named, ["x@market"])
        have = json.loads((named / ".claude/settings.json").read_text(encoding="utf-8"))["enabledPlugins"]
        bad += [f"--off x@market switched {have}"] * (have != {"x@market": False})
    for item in bad:
        print("  " + item)
    print("PLUGINS.LEAN FAILED" if bad else "PLUGINS.LEAN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--off", action="append", default=[], help="a plugin to switch off, as name@marketplace")
    a = ap.parse_args()
    install(a.repo, a.off)
    print("plugins.lean installed")
