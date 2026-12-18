"""protocol.style: Max's rigor protocols (Crucible, Controlled Fire, Keystone) as Claude Code output styles, with a Stop check that a reply under one has its required lines.

    python -B install.py <repo> [--protocol crucible|fire|keystone]    default crucible; safe to run twice
    python -B install.py --selftest

Why: Max pastes these protocols by hand at a session's start (uploads 2026-12-18: crucible_protocol.md,
controlled-fire.md, claude-code-prompt-keystone-v1.md; written for a physics project and a trading lab). IDEAS.md C6:
"rigor installable instead of pasted", and it fails if a Stop check can't tell from a reply whether the protocol's
required lines were produced. Here the texts are made generic (code, systems, research) and each names the lines it
requires; protocol_style.py (Stop) sends a substantial reply that lacks them back once.
What it adds: .claude/output-styles/{crucible,fire,keystone}.md, outputStyle set to the one chosen (settings.json, and
settings.local.json when that already names a style, since it wins), protocol_style.py + hookkit.py as a Stop hook.
Change protocol later: run again with another --protocol. Cost every session: the style's text in the system prompt
(1,366-2,073 bytes by wc -c, cached once; replaces the default style), one Stop hook run per reply. Measured: not measured.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

STYLES = {"crucible": ("crucible.md", "Crucible"), "fire": ("fire.md", "Controlled Fire"), "keystone": ("keystone.md", "Keystone")}


def install(repo: Path, which: str = "crucible") -> str:
    if which not in STYLES:
        raise SystemExit(f"REFUSED: --protocol is one of {', '.join(STYLES)}, not {which!r}")
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.kit(HERE, repo, "protocol_style.py", {"Stop": ""}, "--hook")
    styles = repo / ".claude" / "output-styles"
    styles.mkdir(parents=True, exist_ok=True)
    for file, _ in STYLES.values():
        shutil.copyfile(HERE / file, styles / file)
    name = STYLES[which][1]
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings["outputStyle"] = name
    settings_merge.save(target, settings)
    local = repo / ".claude" / "settings.local.json"
    mine = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    if "outputStyle" in mine:
        mine["outputStyle"] = name
        settings_merge.save(local, mine)
    return name


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text('{"permissions": {"deny": ["X"]}, "outputStyle": "Concise"}')
    (repo / ".claude" / "settings.local.json").write_text('{"outputStyle": "Concise"}')
    install(repo)
    snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    install(repo)
    bad += ["a second install changed something"] * ({p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} != snap)
    cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["outputStyle is not Crucible"] * (cfg.get("outputStyle") != "Crucible")
    bad += ["settings.local.json still names another style"] * (
        json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("outputStyle") != "Crucible")
    bad += ["a setting the repo had is gone"] * (cfg.get("permissions") != {"deny": ["X"]})
    bad += ["the Stop hook is not wired"] * ("protocol_style.py" not in json.dumps(cfg.get("hooks", {}).get("Stop", [])))
    bad += ["a style file is missing"] * (sorted(p.name for p in (repo / ".claude" / "output-styles").iterdir()) != ["crucible.md", "fire.md", "keystone.md"])
    bad += ["--protocol fire did not switch"] * (install(repo, "fire") != "Controlled Fire")
    try:
        install(repo, "nope")
        bad.append("an unknown protocol was not refused")
    except SystemExit as stop:
        bad += ["the refusal did not say REFUSED"] * ("REFUSED" not in str(stop))
    ran = subprocess.run([sys.executable, "-B", str(HERE / "protocol_style.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"protocol_style selftest: {ran.stdout.strip()[-300:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("protocol.style FAILED" if bad else "protocol.style OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    which = "crucible"
    if "--protocol" in args:
        i = args.index("--protocol")
        which = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    print(f"protocol.style installed: {install(settings_merge.repo_arg(args, __doc__, ()), which)}")
