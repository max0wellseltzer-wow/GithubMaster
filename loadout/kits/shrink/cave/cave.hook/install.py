"""Caveman where it pays, by hook: a short terse rule at start, the full rules only once a session runs long, and
a plain-words line on questions the owner reads. See cave_hook.py for what each mode does and ticket 22-cave for
what each one measured.

    python <GithubMaster>/loadout/kits/shrink/cave/cave.hook/install.py <repo> --mode <micro|late|gate> [--mode ...]
                                                                 [--after N] [--rules micro|ultracave]
    python install.py --selftest

Copies cave_hook.py to <repo>/.claude/hooks/, writes <repo>/.claude/cave.json and wires one SessionStart and one
UserPromptSubmit hook. A mode must be named. Safe to run again: the choices are replaced, the hooks never doubled.
It does not switch the caveman plugin on or off: a preset that wants it off says CAVEMAN_DEFAULT_MODE=off.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

MODES = ("micro", "late", "gate")
START = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cave_hook.py" --start'
PROMPT = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cave_hook.py" --prompt'


def install(repo: Path, modes: list, after: int = 4, rules: str = "micro") -> dict:
    wrong = [m for m in modes if m not in MODES]
    if not modes or wrong or rules not in ("micro", "ultracave") or after < 1:
        raise SystemExit(f"REFUSED: name each mode with --mode ({', '.join(MODES)}); --rules micro|ultracave; "
                         f"--after 1 or more. Got modes {modes}, rules {rules}, after {after}. Nothing was written.")
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "cave_hook.py")
    cfg = {"modes": list(dict.fromkeys(modes)), "after": after, "rules": rules}
    (repo / ".claude" / "cave.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8", newline="\n")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": START}]}],
                                "UserPromptSubmit": [{"hooks": [{"type": "command", "command": PROMPT}]}]})
    return cfg


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    for wrong in ([], ["loud"]):
        try:
            install(repo, wrong)
            bad.append(f"{wrong or 'no mode'} was accepted")
        except SystemExit:
            pass
    bad += ["a refusal wrote something"] * (repo / ".claude").exists()
    install(repo, ["micro"])
    install(repo, ["late", "gate"], after=3)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["installed twice, a hook is there twice"] * (len(hooks["SessionStart"]) != 1 or len(hooks["UserPromptSubmit"]) != 1)
    cfg = json.loads((repo / ".claude" / "cave.json").read_text(encoding="utf-8"))
    bad += [f"choices are {cfg}"] * (cfg != {"modes": ["late", "gate"], "after": 3, "rules": "micro"})
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "cave_hook.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("CAVE.HOOK FAILED" if bad else "CAVE.HOOK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--mode", action="append", default=[], help="micro, late or gate; again for more")
    ap.add_argument("--after", type=int, default=4, help="late: the prompt number the rules arrive at")
    ap.add_argument("--rules", default="micro", help="late: micro, or ultracave (the caveman plugin's own)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("cave.hook: " + json.dumps(install(a.repo, a.mode, a.after, a.rules)))
