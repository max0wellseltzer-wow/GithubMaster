"""Make a repo an Obsidian vault: vault settings, where new notes go, which template folder to use.

    python <GithubMaster>/loadout/kits/remember/obsidian/obsidian.base/install.py <repo> --templates <dir> --new-notes <dir>
                                                                [--hide <dir> ...] [--purpose "<what this vault is for>"]

Paths are relative to <repo>. The template files themselves come from kits/remember/templates. Registers
.obsidian/* in config/allowed-new.txt so any layout guard accepts the vault files.

Every session is told what the vault is for (Max, 2026-11-16: not negotiable). The kit writes VAULT.md at
the root, "what this vault is for and how a session uses it", and a SessionStart hook (vault_about.py)
prints it. --purpose is its first line. A VAULT.md already there is kept; kits only add lines to it.
One documentation file per vault, never more (Max, 2026-11-16): VAULT.md is it. A kit with something to
tell sessions about the vault adds lines to VAULT.md and writes no second file.
By hand afterwards: open the folder in Obsidian with "Open folder as vault".
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

CORE_PLUGINS = ["file-explorer", "global-search", "switcher", "graph", "backlink", "outgoing-link", "tag-pane",
                "properties", "templates", "page-preview", "outline", "file-recovery", "canvas"]
GITIGNORE = [".obsidian/workspace*.json", ".obsidian/plugins/", ".obsidian/cache", ".trash/"]
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/vault_about.py"'
PURPOSE = f"This repo is also an Obsidian vault: {settings_merge.owner()} opens it in Obsidian to read, search and steer the work without a chat."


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


def install(repo: Path, templates: str, new_notes: str, hide: list, purpose: str = "") -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    write_json(repo / ".obsidian/app.json", {
        "useMarkdownLinks": True, "newLinkFormat": "relative", "alwaysUpdateLinks": True,
        "newFileLocation": "folder", "newFileFolderPath": new_notes, "showUnsupportedFiles": False,
        "userIgnoreFilters": ["graphify-out/", ".github/", *[h.rstrip("/") + "/" for h in hide]],
    })
    write_json(repo / ".obsidian/templates.json", {"folder": templates, "dateFormat": "YYYY-MM-DD", "timeFormat": "HH:mm"})
    write_json(repo / ".obsidian/core-plugins.json", {p: True for p in CORE_PLUGINS})
    (repo / new_notes).mkdir(parents=True, exist_ok=True)
    if not (repo / "VAULT.md").exists():
        settings_merge.append_lines(repo / "VAULT.md", [
            "# What this vault is for", "", purpose or PURPOSE, "",
            "How a session uses it:",
            f"- A new note goes in `{new_notes}/`, started from a template in `{templates}/`.",
            "- Every note starts with a header block (type, date, status), so Obsidian can list and filter it.",
            f"- Link notes with relative markdown links, `[text](../folder/note.md)`: links are what {settings_merge.owner()}'s graph view shows.",
            f"- `.obsidian/` is Obsidian's and {settings_merge.owner()}'s. A session does not edit it."])
    if (repo / templates / "decision.md").is_file():      # templates.base came first: its line goes in now
        settings_merge.append_lines(repo / "VAULT.md", [
            settings_merge.piece(settings_merge.find_piece("templates.base") / "install.py").VAULT_LINE])
    dest = repo / ".claude" / "hooks" / "vault_about.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "vault_about.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, GITIGNORE, "obsidian.base: per-machine layout and plugin code stay local")
    settings_merge.allow_new(repo, [".obsidian/*", "VAULT.md"], "obsidian.base")



def _snap(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def _refused(call, t):
    try:
        call(Path(t) / "ghost")
        raise AssertionError("a path that is no folder was not refused")
    except SystemExit as e:
        assert str(e).startswith("REFUSED"), e
    assert not any(Path(t).iterdir()), "a refused install made something"

def _hooks(repo):
    import json
    hooks = json.loads((Path(repo) / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    return {k: sum(len(g["hooks"]) for g in v) for k, v in hooks.items()}


def selftest() -> int:
    import tempfile
    want = sorted([".claude/hooks/vault_about.py", ".claude/settings.json", ".gitignore", ".obsidian/app.json",
                   ".obsidian/core-plugins.json", ".obsidian/templates.json", "VAULT.md", "config/allowed-new.txt"])
    with tempfile.TemporaryDirectory() as t:
        _refused(lambda r: install(r, "tpl", "notes", []), t)
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo, "tpl", "notes", ["secret"], "A test vault.")
        first = _snap(repo)
        assert sorted(first) == want, sorted(first)
        assert (repo / ".claude/hooks/vault_about.py").read_bytes() == (HERE / "vault_about.py").read_bytes()
        assert _hooks(repo) == {"SessionStart": 1}, _hooks(repo)
        assert (repo / "notes").is_dir() and b"A test vault." in first["VAULT.md"]
        install(repo, "tpl", "notes", ["secret"], "A test vault.")
        assert _snap(repo) == first, "the second run changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--new-notes", required=True)
    ap.add_argument("--hide", action="append", default=[])
    ap.add_argument("--purpose", default="", help="one sentence: what this vault is for")
    a = ap.parse_args()
    install(a.repo, a.templates, a.new_notes, a.hide, a.purpose)
    print("obsidian.base installed")
