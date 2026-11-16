"""obsidian.base, plus dashboards: live tables over the header block of the repo's notes.

    python "C:/GithubMaster/kits/obsidian/obsidian.base+dash/install.py" <repo> --templates <dir> --new-notes <dir>
                                                                       [--hide <dir> ...] [--dest <dir>]

Installs obsidian.base first, then writes three Bases files into <dest> (default `dash`). Bases is an
Obsidian core plugin, so nothing has to be installed by hand; the kit switches it on. A dashboard already
there is left alone, so Max's edits survive.

  Waiting on Max.base   every note whose header says `waiting_on: max`. A session that needs a decision
                        writes that line in its handoff; Max sees every open question in one table,
                        answers in the note's `answer:` field, and the next session reads it.
  Memory.base           notes by type; a view of the ones past their `stale_after` date; a view of the
                        ones nobody has verified.
  Recent.base           every note changed in the last week, newest first.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

DASHBOARDS = {
    "Waiting on Max.base": """filters:
  and:
    - 'waiting_on == "max"'
views:
  - type: table
    name: "Open questions"
    filters:
      and:
        - '!answer'
    order:
      - file.name
      - note.question
      - note.date
      - file.folder
  - type: table
    name: "Answered"
    filters:
      and:
        - answer
    order:
      - file.name
      - note.question
      - note.answer
""",
    "Memory.base": """filters:
  and:
    - type
views:
  - type: table
    name: "By type"
    groupBy:
      property: note.type
      direction: ASC
    order:
      - file.name
      - note.date
      - note.status
      - note.stale_after
      - note.replaces
  - type: table
    name: "Stale"
    filters:
      and:
        - stale_after
        - 'date(stale_after) < today()'
    order:
      - file.name
      - note.type
      - note.stale_after
  - type: table
    name: "Not verified"
    filters:
      and:
        - '!verified'
    order:
      - file.name
      - note.type
      - note.generated
""",
    "Recent.base": """filters:
  and:
    - 'file.ext == "md"'
    - 'file.mtime > now() - "1 week"'
views:
  - type: table
    name: "Changed this week"
    order:
      - file.name
      - note.type
      - file.mtime
      - file.folder
""",
}


def base():
    spec = importlib.util.spec_from_file_location("obsidian_base", G / "kits/obsidian/obsidian.base/install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path, templates: str, new_notes: str, hide: list, dest: str = "dash") -> None:
    repo = Path(repo).resolve()
    base().install(repo, templates, new_notes, hide)
    plugins = repo / ".obsidian" / "core-plugins.json"
    switches = json.loads(plugins.read_text(encoding="utf-8"))
    if "bases" not in switches:                      # add only: a switch Max set is kept
        switches["bases"] = True
        plugins.write_text(json.dumps(switches, indent=2) + "\n", encoding="utf-8")
    folder = repo / dest
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in DASHBOARDS.items():
        if not (folder / name).exists():
            (folder / name).write_text(text, encoding="utf-8", newline="\n")
    settings_merge.allow_new(repo, [dest.rstrip("/") + "/*"], "obsidian.base+dash")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--new-notes", required=True)
    ap.add_argument("--hide", action="append", default=[])
    ap.add_argument("--dest", default="dash")
    a = ap.parse_args()
    install(a.repo, a.templates, a.new_notes, a.hide, a.dest)
    print("obsidian.base+dash installed")
