"""Copy the note templates (decision, finding, handoff, how-to, idea, prereg) into a repo.

    python <GithubMaster>/loadout/kits/remember/templates/templates.base/install.py <repo> --dest <dir>

<dir> is relative to <repo>. A template already there is left alone, so edits survive.
PROJOWNER in a template is written as what this PC's owner is called (settings_merge.owner).
Registers <dir>/* in config/allowed-new.txt.

templates/README.md here explains the header fields. It is this kit's own page and is never copied into a
workspace: a vault has one documentation file, VAULT.md (Max, 2026-11-16), so what a session must know
about the fields is VAULT_LINE, added to VAULT.md by this kit or by obsidian.base, whichever comes second.
"""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

VAULT_LINE = ("- Findings, decisions and preregistrations carry `generated`, `verified`, `sources` and `stale_after`. "
              "Leave a field empty rather than guess. Your own report of your work is not a `verified` entry.")


def install(repo: Path, dest: str) -> None:
    repo = Path(repo).resolve()
    folder = repo / dest
    folder.mkdir(parents=True, exist_ok=True)
    for template in sorted((HERE / "templates").glob("*.md")):
        if template.name != "README.md" and not (folder / template.name).exists():
            text = template.read_text(encoding="utf-8").replace("PROJOWNER", settings_merge.owner())
            (folder / template.name).write_text(text, encoding="utf-8", newline="\n")
    if (repo / "VAULT.md").is_file():
        settings_merge.append_lines(repo / "VAULT.md", [VAULT_LINE], repo=repo)
    settings_merge.allow_new(repo, [dest.rstrip("/") + "/*"], "templates.base")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--dest", required=True)
    a = ap.parse_args()
    install(a.repo, a.dest)
    print("templates.base installed")
