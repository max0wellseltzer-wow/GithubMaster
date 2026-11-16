"""Make a repo an Obsidian vault: vault settings, where new notes go, which template folder to use.

    python C:/GithubMaster/kits/obsidian/obsidian.base/install.py <repo> --templates <dir> --new-notes <dir>
                                                                [--hide <dir> ...]

Paths are relative to <repo>. The template files themselves come from kits/templates. Registers
.obsidian/* in config/allowed-new.txt so any layout guard accepts the vault files. By hand
afterwards: open the folder as a vault, install Dataview and Obsidian Git.
"""

import argparse
import json
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

CORE_PLUGINS = ["file-explorer", "global-search", "switcher", "graph", "backlink", "outgoing-link", "tag-pane",
                "properties", "templates", "page-preview", "outline", "file-recovery", "canvas"]
GITIGNORE = [".obsidian/workspace*.json", ".obsidian/plugins/", ".obsidian/cache", ".trash/"]


def write_json(path: Path, data: dict) -> None:
    """Add only: a setting already in the file is kept (Obsidian and Max both edit these files), a list
    gains what it lacks, a missing setting is added."""
    have = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for key, value in data.items():
        if key not in have:
            have[key] = value
        elif isinstance(value, list) and isinstance(have[key], list):
            have[key] += [item for item in value if item not in have[key]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(have, indent=2) + "\n", encoding="utf-8")


def install(repo: Path, templates: str, new_notes: str, hide: list) -> None:
    repo = Path(repo).resolve()
    write_json(repo / ".obsidian/app.json", {
        "useMarkdownLinks": True, "newLinkFormat": "relative", "alwaysUpdateLinks": True,
        "newFileLocation": "folder", "newFileFolderPath": new_notes, "showUnsupportedFiles": False,
        "userIgnoreFilters": ["graphify-out/", ".github/", *[h.rstrip("/") + "/" for h in hide]],
    })
    write_json(repo / ".obsidian/templates.json", {"folder": templates, "dateFormat": "YYYY-MM-DD", "timeFormat": "HH:mm"})
    write_json(repo / ".obsidian/core-plugins.json", {p: True for p in CORE_PLUGINS})
    (repo / new_notes).mkdir(parents=True, exist_ok=True)
    settings_merge.ignore(repo, GITIGNORE, "obsidian.base: per-machine layout and plugin code stay local")
    settings_merge.allow_new(repo, [".obsidian/*"], "obsidian.base")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--new-notes", required=True)
    ap.add_argument("--hide", action="append", default=[])
    a = ap.parse_args()
    install(a.repo, a.templates, a.new_notes, a.hide)
    print("obsidian.base installed")
