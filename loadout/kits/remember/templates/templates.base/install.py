"""Copy the note templates (decision, finding, handoff, how-to, idea, prereg) into a repo.

    python <GithubMaster>/loadout/kits/remember/templates/templates.base/install.py <repo> --dest <dir>
    python install.py --selftest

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



def selftest() -> int:
    """Installed into a throwaway git repo: every template but README.md copied with PROJOWNER filled in, <dir>/*
    registered, no VAULT.md made where there was none, a second install changes nothing; an edited template is kept,
    and VAULT_LINE goes into a VAULT.md that is there."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        install(repo, "notes/tpl")
        folder, kit = repo / "notes" / "tpl", sorted(t.name for t in (HERE / "templates").glob("*.md") if t.name != "README.md")
        bad += [f"the templates copied are {sorted(p.name for p in folder.glob('*'))}"] * (sorted(p.name for p in folder.glob("*")) != kit or not kit)
        bad += ["PROJOWNER was left in a template"] * any("PROJOWNER" in (folder / name).read_text(encoding="utf-8") for name in kit)
        bad += ["notes/tpl/* is not in config/allowed-new.txt"] * ("notes/tpl/*" not in (repo / "config/allowed-new.txt").read_text(encoding="utf-8").splitlines())
        bad += ["a VAULT.md was made where there was none"] * (repo / "VAULT.md").exists()
        before = tree(repo)
        install(repo, "notes/tpl")
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        (folder / kit[0]).write_text("# Max's own\n", encoding="utf-8")
        (repo / "VAULT.md").write_text("# What this vault is for\n", encoding="utf-8")
        install(repo, "notes/tpl")
        bad += ["an edited template was overwritten"] * ((folder / kit[0]).read_text(encoding="utf-8") != "# Max's own\n")
        bad += ["VAULT_LINE did not go into the VAULT.md there"] * (VAULT_LINE not in (repo / "VAULT.md").read_text(encoding="utf-8"))
    for item in bad:
        print("  " + item)
    print("TEMPLATES.BASE FAILED" if bad else "TEMPLATES.BASE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--dest", required=True)
    a = ap.parse_args()
    install(a.repo, a.dest)
    print("templates.base installed")
