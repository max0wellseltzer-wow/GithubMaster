"""Give a repo's sessions the Max output style: short, plain and exact, with full numbered steps whenever the
reader must act. It replaces the built-in Concise style.

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.style/install.py <repo>
    python install.py --selftest

Copies max.md to .claude/output-styles/ and sets `outputStyle: "Max"` in .claude/settings.json.
`keep-coding-instructions: true` keeps Claude Code's own software-engineering section; only the reply style changes.

Why (2026-11-29): the reply style had come from three places that disagreed: the Concise output style ("short"),
the third-party caveman plugin's prompt hook ("no unrequested walkthroughs") and Max's own rule ("tell me how to
do everything step by step"). caveman.steps and then caveman@githubmaster (apps/caveman-plugin) fought that with
hooks. An output style is one text in the system prompt, cached once, that replaces Concise instead of stacking
on it, so nothing is left for it to disagree with. nearest: skills.skeleton (an output style for the fewest tool
calls); delta: this one is about the reply a person reads, and keeps the coding instructions.
Measured 2026-11-29 (chain_exam.py, sonnet, 11 replies in one session: reader-exam, reader-exam-2 and
reader-exam-steps; 6 sessions per arm; rows in usage.txt, arm "style-max", repos in arms-style2): median $0.184
($0.175-0.227) against lean-long's $0.164 ($0.153-0.173), +12%, every run but none under lean-long's dearest: a
LOSS. Must-say 59/66 against 61/66; the three steps questions 16/18 against 18/18. In the same runs the
third-party caveman (ultra) cost $0.152 (-7%, ranges overlap: a TIE, must-say 59/66, steps 18/18) and
caveman@githubmaster $0.200 (+22%, a LOSS, must-say 53/66, steps 14/18). No preset uses this piece.
Safe to run again.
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

NAME = "Max"


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    dest = repo / ".claude" / "output-styles" / "max.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "max.md", dest)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings["outputStyle"] = NAME
    settings_merge.save(target, settings)
    # settings.local.json wins over settings.json: a preset that set a style there (lean-long: Concise) would
    # silently keep it (found 2026-12-03, page 36: the session's init event said Concise). Set it there too.
    local = repo / ".claude" / "settings.local.json"
    mine = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    if "outputStyle" in mine:
        mine["outputStyle"] = NAME
        settings_merge.save(local, mine)
    return dest


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text('{"permissions": {"deny": ["X"]}, "outputStyle": "Concise"}')
    (repo / ".claude" / "settings.local.json").write_text('{"env": {"A": "1"}, "outputStyle": "Concise"}')
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    local = json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    bad += ["settings.local.json still names another style, and it wins"] * (local.get("outputStyle") != NAME)
    bad += ["a local setting the repo had is gone"] * (local.get("env") != {"A": "1"})
    style = (repo / ".claude" / "output-styles" / "max.md").read_text(encoding="utf-8")
    head = style.split("---")[1]
    bad += ["outputStyle is not Max"] * (settings.get("outputStyle") != NAME)
    bad += ["a setting the repo had is gone"] * (settings.get("permissions") != {"deny": ["X"]})
    bad += ["the style's name is not the one set"] * (f"name: {NAME}" not in head)
    bad += ["the style drops the coding instructions"] * ("keep-coding-instructions: true" not in head)
    # the rule that caused this piece: short must never cut the steps of a "how"
    for must in ("👉 YOUR TURN", "numbered steps", "Short never shortens these steps", "Claim only what you checked",
                 "moved is not renamed", "Ask before saving"):
        bad += [f"the style lost the rule: {must}"] * (must not in style)
    for never in ("no walkthroughs", "no unrequested", "Answer only what was asked"):
        bad += [f"the style says what Max's rule forbids: {never}"] * (never.lower() in style.lower())
    fresh = Path(tempfile.mkdtemp())                       # no settings at all: made; no local file: none made
    bad += ["install did not return the style file"] * (install(fresh) != fresh.resolve() / ".claude" / "output-styles" / "max.md")
    bad += ["a fresh repo got no outputStyle or got a local file it never had"] * (
        json.loads((fresh / ".claude" / "settings.json").read_text(encoding="utf-8")).get("outputStyle") != NAME
        or (fresh / ".claude" / "settings.local.json").exists())
    (fresh / ".claude" / "settings.local.json").write_text('{"env": {"B": "2"}}', encoding="utf-8")
    install(fresh)
    bad += ["a local file with no style was given one"] * ("outputStyle" in json.loads(
        (fresh / ".claude" / "settings.local.json").read_text(encoding="utf-8")))
    try:
        install(fresh / "absent")
        bad.append("a missing folder was not refused")
    except SystemExit as stop:
        bad += ["the refusal did not say REFUSED"] * ("REFUSED" not in str(stop))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("CAVEMAN.STYLE FAILED" if bad else "CAVEMAN.STYLE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(f"caveman.style installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))}")
