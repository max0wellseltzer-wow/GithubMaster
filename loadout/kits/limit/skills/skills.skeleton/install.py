"""Give a repo's sessions the Skeleton output style: the long built-in coding instructions out, five short rules in.

    python <GithubMaster>/loadout/kits/limit/skills/skills.skeleton/install.py <repo>
    python install.py --selftest

Copies skeleton.md to .claude/output-styles/ and sets `outputStyle: "Skeleton"` in .claude/settings.json.
`keep-coding-instructions: false` drops Claude Code's own software-engineering section from the system prompt; the
style's body puts back what a session needs: find facts with tools, chain commands, stop when the answer is known,
smallest edit, answer only (code, commands and errors stay whole).

Measured 2026-11-25 (workshop/research/2026-11-25_stack-experiments): on top of lean-long, haiku, five recall
questions three times each, 15/15 right both ways, list cost -22% (turns 3.6 -> 2.5). The saving is fewer turns, not
a smaller prefix (19,806 -> 19,535 tokens). It replaces any other output style the repo had (lean-long's Concise).
Safe to run again. No repo, a flag (`--help`) or a path that is no folder is refused: nothing is written and the
two lines above are printed.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "Skeleton"


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "output-styles" / "skeleton.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "skeleton.md", dest)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings["outputStyle"] = NAME
    settings_merge.save(target, settings)
    return dest


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text('{"permissions": {"deny": ["X"]}, "outputStyle": "Concise"}')
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    style = (repo / ".claude" / "output-styles" / "skeleton.md").read_text(encoding="utf-8")
    bad += ["outputStyle is not Skeleton"] * (settings.get("outputStyle") != NAME)
    bad += ["a setting the repo had is gone"] * (settings.get("permissions") != {"deny": ["X"]})
    bad += ["the style keeps the coding instructions"] * ("keep-coding-instructions: false" not in style)
    bad += ["the style's name is not the one set"] * (f"name: {NAME}" not in style)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("SKILLS SKELETON FAILED" if bad else "SKILLS SKELETON OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(f"skills.skeleton installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))}")
