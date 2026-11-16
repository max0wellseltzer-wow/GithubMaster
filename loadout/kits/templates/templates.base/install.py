"""Copy the note templates (decision, finding, handoff, how-to, idea, prereg) into a repo.

    python C:/GithubMaster/loadout/kits/templates/templates.base/install.py <repo> --dest <dir>

<dir> is relative to <repo>. A template already there is left alone, so edits survive.
Registers <dir>/* in config/allowed-new.txt.
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402


def install(repo: Path, dest: str) -> None:
    repo = Path(repo).resolve()
    folder = repo / dest
    folder.mkdir(parents=True, exist_ok=True)
    for template in sorted((HERE / "templates").glob("*.md")):
        if not (folder / template.name).exists():
            shutil.copyfile(template, folder / template.name)
    settings_merge.allow_new(repo, [dest.rstrip("/") + "/*"], "templates.base")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--dest", required=True)
    a = ap.parse_args()
    install(a.repo, a.dest)
    print("templates.base installed")
