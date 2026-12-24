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
STYLES = ("gloss", "terse", "tight")


def install(repo: Path, event: str, style: str = "gloss") -> Path:
    if style not in STYLES:
        raise SystemExit(f"REFUSED: style {style!r}; one of {', '.join(STYLES)}.")
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    hook = repo / ".claude" / "hooks" / "cave_line.py"    # as settings_merge.place, which older checkouts lack
    hook.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cave_line.py", hook)
    command = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cave_line.py" {event}'
    settings_merge.merge(Path(repo), {EVENTS[event]: [{"hooks": [{"type": "command", "command": command}]}]})
    settings_merge.env(Path(repo).resolve(), {"GHM_CAVE": style})
    return hook


def selftest(event: str, name: str) -> int:
    """One variant's test, in a throwaway git repo that is removed after (the variants' install.py call this)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        return selftest_in(Path(tmp), event, name)


def selftest_in(repo: Path, event: str, name: str) -> int:
    bad = []
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    tree = lambda: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                    if p.is_file() and ".git" not in p.relative_to(repo).parts}
    try:
        install(repo, event, "loud")
        bad.append("an unknown style was accepted")
    except SystemExit:
        pass
    bad += ["a refused style wrote files"] * bool(tree())
    install(repo, event, "terse")
    before = tree()
    install(repo, event, "terse")
    bad += ["a second install changed the workspace"] * (tree() != before)
    bad += ["cave_line.py was not copied"] * ((repo / ".claude/hooks/cave_line.py").read_bytes() != (HERE / "cave_line.py").read_bytes())
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings["hooks"][EVENTS[event]]
    bad += ["installed twice, the hook is there twice"] * (len(groups) != 1)
    bad += ["the style is not in the env"] * (settings.get("env", {}).get("GHM_CAVE") != "terse")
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
    ap.add_argument("--style", default="gloss", choices=STYLES)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest(event, name)
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo, event, a.style)
    print(f"{name}: {EVENTS[event]} hook, style {a.style}")
    return 0


if __name__ == "__main__":
    # The gate runs every file that holds `def selftest(`: this one, too. Run as a file, it tests every event
    # (each variant's install.py tests its own), so the gate's line for it is no longer a pass that tested nothing.
    if sys.argv[1:] != ["--selftest"]:
        sys.exit("usage: cave_install.py --selftest   (installing is each variant's install.py)")
    sys.exit(max(selftest(event, f"cave_install {event}") for event in EVENTS))
