"""Install the architecture canvas (canvas_map.py): the repo drawn for Obsidian, redrawn when a session starts.

    python <GithubMaster>/loadout/kits/remember/obsidian/obsidian.base+canvas/install.py <repo>

Needs graphify.base+map (its graph and its list of skipped folders) and obsidian.base (a vault to show it in).
The picture is architecture.canvas at the repo root. It is redrawn, never edited, so it is gitignored and
registered in config/allowed-new.txt. One line about it goes in VAULT.md. Safe to run again; it only adds.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FILE, PICTURE = ".claude/hooks/canvas_map.py", "architecture.canvas"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
LINE = (f"- `{PICTURE}` is the code drawn from graphify's graph: a box per file, an arrow where one uses another. "
        "It is redrawn at every session start; nobody edits it.")


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    for needed, piece in ((".claude/hooks/graph_map.py", "graphify.base+map"), ("VAULT.md", "obsidian.base")):
        if not (repo / needed).is_file():
            raise SystemExit(f"REFUSED: obsidian.base+canvas needs {piece} installed first.")
    shutil.copyfile(HERE / "canvas_map.py", repo / FILE)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    settings_merge.allow_new(repo, [PICTURE], "obsidian.base+canvas")
    settings_merge.ignore(repo, [PICTURE], "obsidian.base+canvas: the picture is redrawn, never committed")
    settings_merge.append_lines(repo / "VAULT.md", [LINE])


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("obsidian.base+canvas installed")
