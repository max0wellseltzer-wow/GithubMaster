"""briefs.style: installs the ghm-lean output style (terse work, replies end RESULT / FILES / OPEN) and turns it on when no style is set.

Why: the RESULT / FILES / OPEN ending and the claim rules ride in CLAUDE.md text (deck/CLAUDE.md "sure-quality
steps" 7-10), read as project instructions; an output style is Claude Code's own slot for how replies are shaped,
switched with /output-style and kept out of CLAUDE.md (idea #43, 2026-12-18).
What it adds: .claude/output-styles/ghm-lean.md, and "outputStyle": "ghm-lean" in .claude/settings.json only when
the settings name no outputStyle (another style is never replaced).
Cost every session: the style file, 1,236 bytes (wc -c), in the system prompt while it is on. Measured: size only; effect on replies not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

NAME = "ghm-lean"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    dest = repo / ".claude" / "output-styles"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / f"{NAME}.md", dest / f"{NAME}.md")
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    if "outputStyle" in settings:
        if settings["outputStyle"] != NAME:
            print(f"briefs.style: outputStyle is {settings['outputStyle']!r} already; left alone (/output-style {NAME})")
        return
    settings["outputStyle"] = NAME
    settings_merge.save(target, settings)


def selftest() -> int:
    import tempfile
    bad = []
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    style = repo / ".claude" / "output-styles" / f"{NAME}.md"
    text = style.read_text(encoding="utf-8") if style.is_file() else ""
    bad += ["style file not placed"] * (not text)
    bad += ["style has no name line"] * (f"name: {NAME}" not in text.split("---")[1] if text.count("---") >= 2 else True)
    bad += ["style does not end RESULT / FILES / OPEN"] * (not all(k in text for k in ("RESULT:", "FILES:", "OPEN:")))
    got = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["outputStyle not set"] * (got.get("outputStyle") != NAME)
    other = Path(tempfile.mkdtemp())
    (other / ".claude").mkdir()
    (other / ".claude" / "settings.json").write_text('{"outputStyle": "Explanatory"}', encoding="utf-8")
    install(other)
    bad += ["replaced another style"] * ("Explanatory" not in (other / ".claude" / "settings.json").read_text(encoding="utf-8"))
    try:
        install(repo / "ghost")
        bad.append("a path that is no folder was not refused")
    except SystemExit:
        pass
    for item in bad:
        print("  " + item)
    print("briefs.style FAILED" if bad else "briefs.style OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("briefs.style installed")
