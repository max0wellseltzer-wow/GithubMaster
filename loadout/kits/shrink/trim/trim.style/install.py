"""A 3-line output style in place of Claude Code's coding instructions: few words, no narration. Measured; in no preset.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.style/install.py <repo>
    python install.py --selftest

Writes .claude/output-styles/lean.md (keep-coding-instructions: false, so Claude Code's own coding section is left
out of the system prompt) and sets "outputStyle": "lean" in the repo's .claude/settings.json.
Measured (ticket 22 wave 9, 2026-12-03/04, workshop/bench/jobs/tally, haiku, one 8-message chat, paired by round):
on top of tools.cloudcut it was -7% median, with pairs from -27% to +26% (4 v 4, all 12/12): no steady saving, so
no preset holds it. Kept as a stackable so the arm can be raced again on other jobs (the ruling: save every one).
A local outputStyle (presets write "Concise" to settings.local.json) wins over this one: apply it after a preset,
or take outputStyle out of settings.local.json.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

STYLE = """---
name: lean
description: Few words, no narration
keep-coding-instructions: false
---
You are a coding agent in a git repository (the current directory). Use the tools to find out; never guess.
Answer in as few words as the question allows: no preamble, no narration of steps, no closing summary.
Code, commands and file contents stay whole and exact.
"""


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    style = repo / ".claude" / "output-styles" / "lean.md"
    style.parent.mkdir(parents=True, exist_ok=True)
    style.write_text(STYLE, encoding="utf-8")
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings["outputStyle"] = "lean"
    settings_merge.save(target, settings)


def selftest() -> int:
    import tempfile
    repo = Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Skill"]}}))
    install(repo)
    install(repo)
    s = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    text = (repo / ".claude" / "output-styles" / "lean.md").read_text(encoding="utf-8")
    bad = ["outputStyle not set"] * (s.get("outputStyle") != "lean")
    bad += ["the repo's own settings were lost"] * (s.get("permissions", {}).get("deny") != ["Skill"])
    bad += ["the style file is wrong"] * ("keep-coding-instructions: false" not in text or "name: lean" not in text)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("TRIM STYLE FAILED" if bad else "TRIM STYLE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.style installed")
