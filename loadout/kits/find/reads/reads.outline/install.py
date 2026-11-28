"""A whole read of a big file (over 400 lines or 16,000 bytes) is answered with its outline and line ranges, or a
short file of long lines with its byte map; reads with an offset or limit pass.

    python <GithubMaster>/loadout/kits/find/reads/reads.outline/install.py <repo> [--mode deny|page|reader]
    python <GithubMaster>/loadout/kits/find/reads/reads.outline/install.py --selftest

Copies read_outline.py to .claude/hooks/ and adds it as a PreToolUse hook on Read. The mode is written on the hook
command (GHM_OUTLINE_MODE in the session's environment beats it): deny (the default) refuses one call and gives the
outline in the refusal, so it costs a turn when it acts; page cuts the read to its first lines and adds the outline
as context, no extra turn; reader refuses a main-session whole read and names the reader agent, subagents read
whole. Run again with another mode and the hook is rewritten where it stands, never doubled. Says so when the
token-optimizer's own read cache (TOKEN_OPTIMIZER_READ_CACHE_MODE) is set: it can block the second whole read this
hook lets through. Stacks on anything, reads.once included. Safe to run again.
"""

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_outline.py"'
MODES = ("deny", "page", "reader")


def hook_command(mode: str) -> str:
    return HOOK if mode == "deny" else f"{HOOK} --mode {mode}"


def cache_note(repo: Path) -> str:
    """A line for the installer to print when TOKEN_OPTIMIZER_READ_CACHE_MODE is set in the shell or the
    workspace's settings, else ''."""
    found = os.environ.get("TOKEN_OPTIMIZER_READ_CACHE_MODE", "")
    for name in ("settings.json", "settings.local.json"):
        target = repo / ".claude" / name
        try:
            found = found or str(json.loads(target.read_text(encoding="utf-8-sig")).get("env", {}).get("TOKEN_OPTIMIZER_READ_CACHE_MODE", ""))
        except (OSError, ValueError, AttributeError):
            pass
    return (f"note: TOKEN_OPTIMIZER_READ_CACHE_MODE={found} is set: the token-optimizer blocks a file read again, so "
            "the second whole read reads.outline lets through may be blocked by it.") if found else ""


def install(repo: Path, mode: str = "deny") -> str:
    """Install the hook in `mode`; returns the hook command written."""
    if mode not in MODES:
        raise SystemExit(f"reads.outline: mode is one of {', '.join(MODES)}, not {mode!r}")
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_outline.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_outline.py", dest)
    command = hook_command(mode)
    target = repo / ".claude" / "settings.json"
    if target.is_file():                                     # an older mode's hook is rewritten in place
        settings, stale = json.loads(target.read_text(encoding="utf-8-sig")), 0
        for group in settings.get("hooks", {}).get("PreToolUse", []):
            for hook in group.get("hooks", []):
                if '/read_outline.py"' in hook.get("command", "") and hook["command"] != command:
                    hook["command"], stale = command, stale + 1
        if stale:
            settings_merge.save(target, settings)
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": command}]}]})
    return command


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    keep = os.environ.pop("TOKEN_OPTIMIZER_READ_CACHE_MODE", None)
    install(tmp)
    install(tmp, "page")
    groups = json.loads((tmp / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    ours = [h["command"] for g in groups for h in g["hooks"] if "read_outline.py" in h["command"]]
    bad += ["a second install doubled the hook"] * (len(ours) != 1)
    bad += ["the mode was not written on the hook"] * (ours != [hook_command("page")])
    bad += ["the hook file was not copied"] * (not (tmp / ".claude" / "hooks" / "read_outline.py").is_file())
    bad += ["a note with no read cache set"] * (cache_note(tmp) != "")
    (tmp / ".claude" / "settings.local.json").write_text('{"env": {"TOKEN_OPTIMIZER_READ_CACHE_MODE": "block"}}', encoding="utf-8")
    bad += ["the read cache in settings.local.json was not named"] * ("=block" not in cache_note(tmp))
    if keep is not None:
        os.environ["TOKEN_OPTIMIZER_READ_CACHE_MODE"] = keep
    for item in bad:
        print("  " + item)
    print("READS.OUTLINE INSTALL FAILED" if bad else "READS.OUTLINE INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    mode = args[args.index("--mode") + 1] if "--mode" in args[:-1] else "deny"
    if "--mode" in args:                                     # the mode flag and its value are not the repo
        at = args.index("--mode")
        args = args[:at] + args[at + 2:]
    if len(args) != 1:
        raise SystemExit("usage: install.py <repo> [--mode deny|page|reader]  |  install.py --selftest")
    where = Path(args[0])
    install(where, mode)
    print(f"reads.outline installed ({mode})")
    note = cache_note(where.resolve())
    if note:
        print(note)
