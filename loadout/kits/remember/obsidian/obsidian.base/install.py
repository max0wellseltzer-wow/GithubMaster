"""Make a repo an Obsidian vault: vault settings, where new notes go, which template folder to use.

    python <GithubMaster>/loadout/kits/remember/obsidian/obsidian.base/install.py <repo> --templates <dir> --new-notes <dir>
                                                                [--hide <dir> ...] [--purpose "<what this vault is for>"]
    python install.py --selftest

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
    repo = Path(repo).resolve()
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
            f"- `.obsidian/` is Obsidian's and {settings_merge.owner()}'s. A session does not edit it."], repo=repo)
    if (repo / templates / "decision.md").is_file():      # templates.base came first: its line goes in now
        settings_merge.append_lines(repo / "VAULT.md", [
            settings_merge.piece(settings_merge.find_piece("templates.base") / "install.py").VAULT_LINE], repo=repo)
    dest = repo / ".claude" / "hooks" / "vault_about.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "vault_about.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, GITIGNORE, "obsidian.base: per-machine layout and plugin code stay local")
    settings_merge.allow_new(repo, [".obsidian/*", "VAULT.md"], "obsidian.base")



def selftest() -> int:
    """Installed into a throwaway git repo: the vault settings, VAULT.md with the purpose, vault_about.py and its
    hook, a second install changes nothing; a VAULT.md and an app.json setting already there are kept as they were."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        install(repo, "tpl", "notes", ["private"], "Notes for the test.")
        app = json.loads((repo / ".obsidian" / "app.json").read_text(encoding="utf-8"))
        bad += ["app.json does not send new notes to notes/"] * (app.get("newFileFolderPath") != "notes")
        bad += ["a --hide folder is not ignored"] * ("private/" not in app.get("userIgnoreFilters", []))
        bad += ["templates.json does not name tpl"] * (json.loads((repo / ".obsidian/templates.json").read_text(encoding="utf-8")).get("folder") != "tpl")
        vault = (repo / "VAULT.md").read_text(encoding="utf-8") if (repo / "VAULT.md").is_file() else ""
        bad += ["VAULT.md does not open with the purpose"] * ("Notes for the test." not in vault)
        copied = repo / ".claude" / "hooks" / "vault_about.py"
        bad += ["vault_about.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "vault_about.py").read_bytes())
        bad += ["the SessionStart hook is missing"] * (HOOK not in [h["command"] for g in json.loads(
            (repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"].get("SessionStart", []) for h in g["hooks"]])
        bad += [".obsidian/* is not in config/allowed-new.txt"] * (".obsidian/*" not in (repo / "config/allowed-new.txt").read_text(encoding="utf-8"))
        bad += ["Obsidian's per-machine files are not gitignored"] * (GITIGNORE[0] not in (repo / ".gitignore").read_text(encoding="utf-8"))
        before = tree(repo)
        install(repo, "tpl", "notes", ["private"], "Notes for the test.")
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        said = subprocess.run([sys.executable, "-S", "-B", str(copied)], capture_output=True, text=True, encoding="utf-8").stdout
        bad += ["the installed hook does not tell the session what the vault is for"] * ("Notes for the test." not in said)
        kept = Path(tmp) / "kept"
        subprocess.run(["git", "init", "-q", str(kept)], check=True)
        (kept / ".obsidian").mkdir()
        (kept / ".obsidian/app.json").write_text('{"newFileFolderPath": "inbox"}', encoding="utf-8")
        (kept / "VAULT.md").write_text("# Max's own words\n", encoding="utf-8")
        install(kept, "tpl", "notes", [], "Another purpose.")
        bad += ["a VAULT.md already there was rewritten"] * ((kept / "VAULT.md").read_text(encoding="utf-8") != "# Max's own words\n")
        bad += ["a setting already in app.json was overwritten"] * (
            json.loads((kept / ".obsidian/app.json").read_text(encoding="utf-8")).get("newFileFolderPath") != "inbox")
    for item in bad:
        print("  " + item)
    print("OBSIDIAN.BASE FAILED" if bad else "OBSIDIAN.BASE OK")
    return 1 if bad else 0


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
