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
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        target = repo / ".claude" / "settings.json"
        first = target.read_text(encoding="utf-8")
        assert json.loads(first)["enabledPlugins"] == {name: False for name in WEB}
        install(repo)
        assert target.read_text(encoding="utf-8") == first   # twice is safe
        target.write_text(json.dumps({"enabledPlugins": {WEB[0]: True}}), encoding="utf-8")
        install(repo, ["x@y"])
        got = json.loads(target.read_text(encoding="utf-8"))["enabledPlugins"]
        assert got == {WEB[0]: True, "x@y": False}, got   # a switch already there is kept
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and sorted(p.name for p in Path(t).iterdir()) == ["r"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--off", action="append", default=[], help="a plugin to switch off, as name@marketplace")
    a = ap.parse_args()
    install(a.repo, a.off)
    print("plugins.lean installed")
