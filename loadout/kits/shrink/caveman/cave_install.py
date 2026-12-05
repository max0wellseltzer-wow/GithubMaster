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
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo, event, "loud")
        bad.append("an unknown style was accepted")
    except SystemExit:
        pass
    try:
        install(repo / "no_such_folder", event)
        bad.append("a non-folder was accepted")
    except SystemExit as refused:
        bad += ["a non-folder was not REFUSED"] * ("REFUSED" not in str(refused))
    install(repo, event, "terse")
    install(repo, event, "terse")
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    literal = {"--start": "SessionStart", "--prompt": "UserPromptSubmit", "--sub": "SubagentStart", "--later": "UserPromptSubmit"}[event]
    groups = settings["hooks"].get(literal, [])
    bad += [f"the hook is not under {literal}"] * (not groups)
    bad += ["installed twice, the hook is there twice"] * (len(groups) != 1)
    bad += ["the style is not in the env"] * (settings.get("env", {}).get("GHM_CAVE") != "terse")
    log = repo / "log.jsonl"
    log.write_text('{"type":"user","message":{"content":"hi"}}\n' * 3, encoding="utf-8")
    probe = {"--start": {}, "--prompt": {"prompt": "why does it cost more?"}, "--sub": {},
             "--later": {"session_id": "selftest", "transcript_path": str(log)}}[event]
    expect = {"--start": "Reply style", "--prompt": "Reply terse", "--sub": "Report style", "--later": "Reply style"}[event]
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "cave_line.py"), event],
                          input=json.dumps(probe), capture_output=True, text=True, encoding="utf-8").stdout
    bad += ["the installed hook says nothing"] * (not said.strip())
    try:
        out = json.loads(said)["hookSpecificOutput"]
        bad += [f"the hook output is not {expect!r} for {literal}: {out!r:.80}"] * (
            expect not in out["additionalContext"] or out["hookEventName"] != literal)
    except (ValueError, KeyError, TypeError):
        bad.append(f"the hook output is not the hook JSON: {said!r:.80}")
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
