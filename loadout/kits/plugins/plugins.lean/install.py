"""Switch off, for one repo, the plugins it has no use for, so its sessions stop loading their skill lists.

    python C:/GithubMaster/loadout/kits/plugins/plugins.lean/install.py <repo> [--off <plugin@marketplace> ...]

Every installed plugin's skills are listed to every session, used or not. A repo's own
.claude/settings.json can switch a plugin off for that repo only; the user's settings are not touched.
Without --off it switches off WEB, the web and mobile plugins a Python or data repo never needs.
A switch the repo already has is kept, so a plugin Max switched back on stays on.
"""

import argparse
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

WEB = ["vercel@claude-plugins-official", "expo@claude-plugins-official", "frontend-design@claude-plugins-official"]


def install(repo: Path, off: list) -> None:
    settings_merge.plugins(Path(repo).resolve(), {name: False for name in off or WEB})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--off", action="append", default=[], help="a plugin to switch off, as name@marketplace")
    a = ap.parse_args()
    install(a.repo, a.off)
    print("plugins.lean installed")
