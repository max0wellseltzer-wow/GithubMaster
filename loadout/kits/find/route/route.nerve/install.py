"""route.nerve: A native first layer for prompt hooks: it shows in about a millisecond that the Python reflex hook would do nothing, or hands the prompt to that hook unchanged.

    python -B install.py <repo>          adds; safe to run twice; REFUSED before the first write when something is
                                         missing, the settings do not parse, or `.claude` or a file it would
                                         append to is a link (settings_merge: place, sound, no_link)
    python -B install.py --selftest      nerve.py's selftest: the differential against reflex.py, the timing, the wiring

Why: Max, 2026-12-04: "the neural lace is made at least partially out of lower level code languages if not system
languages because we need close access". Measured that day: the Python reflex hook spends 49.8 ms on a prompt that
matches nothing; a native program starts in about 1 ms (nerve.py has the runs).
What it adds to a workspace: nerve.py, reflex.py (from route.reflex) and kits/hookkit.py in .claude/hooks/; the
program .claude/hooks/lace-nerve, built here with rustc when rustc is on PATH (not shipped: a row in
loadout/README.md; without it the Python line runs and nothing is lost but the milliseconds); one line in
.gitignore so the program and its table are never tracked; ONE UserPromptSubmit hook; the default
.claude/reflexes.json when missing. It is installed INSTEAD of route.reflex and refuses where that hook is wired.
Cost every session: 0 bytes at start; one process per prompt (two when it hands off).
Measured: milliseconds only, printed by the selftest; it changes no token, so it has no bench row.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402   merge, place, ignore: never write settings by hand


def install(repo: Path):
    """Returns the built program's path, or None when the Python line alone was wired."""
    import nerve                                   # nerve.py beside this file: build(), LINE, IGNORE
    repo = Path(repo).resolve()
    hooks = settings_merge.sound(repo).get("hooks")     # REFUSED here, before any write, when the settings do not parse
    wired = hooks.get("UserPromptSubmit") if isinstance(hooks, dict) else None
    if (repo / ".gitignore").is_symlink():
        raise SystemExit(f"REFUSED: {repo / '.gitignore'} is a link, and the line that keeps the built program untracked is "
                         "added only to a file of the repo's own. Nothing was written.")
    if any("/reflex.py" in str(hook.get("command", "")) for group in (wired if isinstance(wired, list) else []) if isinstance(group, dict)
           for hook in (group.get("hooks") if isinstance(group.get("hooks"), list) else []) if isinstance(hook, dict)):
        raise SystemExit("REFUSED: route.reflex's own hook is wired in this workspace. route.nerve runs that same hook behind "
                         "a native first layer: take route.reflex out of the stack or preset and install route.nerve alone. "
                         "Nothing was written.")
    settings_merge.place(HERE, repo, "nerve.py")
    settings_merge.place(settings_merge.find_piece("route.reflex"), repo, "reflex.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    table = repo / ".claude" / "reflexes.json"
    if not (table.exists() or table.is_symlink()):          # a link that points nowhere is not "missing"
        table.write_text(json.dumps(nerve.reflex.DEFAULT, indent=1) + "\n", encoding="utf-8")
    settings_merge.ignore(repo, [nerve.IGNORE], by="route.nerve")
    built = nerve.build(repo / ".claude" / "hooks")
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": nerve.LINE}]}]})
    return built


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        import nerve
        sys.exit(nerve.selftest())
    made = install(Path(sys.argv[1]))
    import nerve
    print("route.nerve installed: " + (f"native program {made.name} built and wired" if made else
                                       f"{nerve.BUILD_SAID[0]}, so the Python line is wired (the same hook, without the native layer)"))
