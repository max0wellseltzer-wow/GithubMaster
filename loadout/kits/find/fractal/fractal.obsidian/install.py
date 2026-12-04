"""Show the fractal in the workspace's Obsidian vault: notes for its folders and groups, and one canvas.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.obsidian/install.py <repo>

Copies fractal_vault.py to .claude/hooks/ and writes the first export to <repo>/fractal-vault/ (open the
repo as a vault, as obsidian.base sets up, and the folder is there). No hook: re-export by hand or from
the nightly, `python .claude/hooks/fractal_vault.py export . fractal-vault`. Needs fractal.base and its
cards; with no cards yet it installs the tool and exports nothing. fractal-vault/ is rebuilt, never
committed. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "fractal.base"))


def install(repo: Path) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal_vault.py", hooks / "fractal_vault.py")
    if not (hooks / "fractal.py").is_file():
        shutil.copyfile(HERE.parent / "fractal.base" / "fractal.py", hooks / "fractal.py")
    ignore = repo / ".gitignore"
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.is_file() else []
    if "fractal-vault/" not in lines:
        ignore.write_text("\n".join([*lines, "fractal-vault/"]) + "\n", encoding="utf-8")
    import fractal
    import fractal_vault
    if fractal.connect(repo):
        fractal_vault.export(repo, repo / "fractal-vault")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("fractal.obsidian installed")
