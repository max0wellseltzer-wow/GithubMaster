"""What caveman.core, caveman.gate and caveman.sub share: copy cave_line.py and hook it to one event.

Each variant's install.py names its event and calls install(). The caveman plugin is not needed and not
touched: a repo that also switches the plugin on gets both, which the bench measures as its own arm.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

EVENTS = {"--start": "SessionStart", "--prompt": "UserPromptSubmit", "--sub": "SubagentStart", "--later": "UserPromptSubmit"}
STYLES = ("gloss", "terse")


def install(repo: Path, event: str, style: str | None = None) -> Path:
    if style is not None and style not in STYLES:
        raise SystemExit(f"REFUSED: style {style!r}; one of {', '.join(STYLES)}.")
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    hook = repo / ".claude" / "hooks" / "cave_line.py"    # as settings_merge.place, which older checkouts lack
    hook.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cave_line.py", hook)
    command = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cave_line.py" {event}'
    settings_merge.merge(Path(repo), {EVENTS[event]: [{"hooks": [{"type": "command", "command": command}]}]})
    if style is not None:                                  # no --style: keep the repo's own choice
        settings_merge.env(Path(repo).resolve(), {"GHM_CAVE": style}, replace=True)
    return hook


def selftest(event: str, name: str) -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo, event, "loud")
        bad.append("an unknown style was accepted")
    except SystemExit:
        pass
    install(repo, event, "gloss")
    install(repo, event, "terse")
    install(repo, event, "terse")
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings["hooks"][EVENTS[event]]
    bad += ["installed twice, the hook is there twice"] * (len(groups) != 1)
    bad += ["the style is not in the env (gloss then terse keeps gloss)"] * (settings.get("env", {}).get("GHM_CAVE") != "terse")
    install(repo, event)                                   # no style given: the repo's choice stays
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["a re-install with no style changed the style"] * (settings.get("env", {}).get("GHM_CAVE") != "terse")
    probe = {"--start": {}, "--prompt": {"prompt": "why does it cost more?"}, "--sub": {}, "--later": {}}[event]
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "cave_line.py"), event],
                          input=json.dumps(probe), capture_output=True, text=True, encoding="utf-8").stdout
    bad += ["the installed hook says nothing"] * (not said.strip() and event != "--later")
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "cave_line.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print(f"{name.upper()} FAILED" if bad else f"{name.upper()} OK")
    return 1 if bad else 0


def main(event: str, name: str, doc: str) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--style", default=None, choices=STYLES)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest(event, name)
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo, event, a.style)
    print(f"{name}: {EVENTS[event]} hook, style {a.style or 'as the repo has it'}")
    return 0
