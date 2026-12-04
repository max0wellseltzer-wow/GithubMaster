"""route.nerve: A native first layer for prompt hooks: it shows in about a millisecond that the Python reflex hook would do nothing, or hands the prompt to that hook unchanged.

    python -B install.py <repo>          adds; safe to run twice; REFUSED before the first write when something is
                                         missing, the settings do not parse or have another shape, a folder on the
                                         way is a link, or a place it writes holds a folder or a pipe
                                         (settings_merge.ready: every place is asked about before the first write)
    python -B install.py --selftest      nerve.py's selftest: the differential against reflex.py, the timing, the wiring

Why: Max, 2026-12-04: "the neural lace is made at least partially out of lower level code languages if not system
languages because we need close access". Measured that day: the Python reflex hook spends 49.8 ms on a prompt that
matches nothing; a native program starts in about 1 ms (nerve.py has the runs).
What it adds to a workspace: nerve.py, reflex.py (from route.reflex) and kits/hookkit.py in .claude/hooks/; the
program .claude/hooks/lace-nerve, built here with rustc when rustc is on PATH and the system is Linux or macOS
(on Windows the Python line runs alone: nerve.unproven says why; not shipped: a row in
loadout/README.md; without it the Python line runs and nothing is lost but the milliseconds) and its table, both
made new by every install (a program or a table that came with a clone is replaced, or removed when nothing can
be built here: only what this machine built is run); one line in
.gitignore so the program and its table are never tracked; ONE UserPromptSubmit hook; the default
.claude/reflexes.json when missing. It is installed INSTEAD of route.reflex and refuses where that hook is wired.
Cost every session: 0 bytes at start; one process per prompt (two when it hands off).
Measured: milliseconds only, printed by the selftest; it changes no token, so it has no bench row.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402   merge, place, ignore: never write settings by hand


# route.reflex's hook, however its path is spelled and whatever follows it: the file name reflex.py with no character
# of a file name on either side (round 6: a list of what may FOLLOW the name missed `reflex.py;` and `reflex.py)`).
REFLEX_HOOK = re.compile(r"(?<![\w.-])reflex\.py(?![\w.-])")


def install(repo: Path):
    """Returns the built program's path, or None when the Python line alone was wired."""
    import nerve                                   # nerve.py beside this file: build(), LINE, IGNORE
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks"
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    places = [f".claude/hooks/{name}" for name in ("nerve.py", "reflex.py", "hookkit.py", *nerve.PROGRAMS, nerve.TAB, nerve.NEW)]
    wired = settings_merge.ready(repo, *places, ".claude/reflexes.json", lines=(".gitignore",)).get("hooks", {}).get("UserPromptSubmit", [])
    if any(REFLEX_HOOK.search(hook.get("command", "")) for group in wired for hook in group.get("hooks", [])):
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
    built = None if nerve.unfit(repo) else nerve.build(dest)     # where it could never be silent it is not built
    if nerve.unfit(repo):
        nerve.BUILD_SAID[0] = nerve.unfit(repo)
    if built:
        nerve.compile_table(repo, dest)                     # made new: a table that came with a clone proves nothing
    for name in (*nerve.PROGRAMS, nerve.TAB):                # what a clone carried under a name the wired line could run (the
        if not built or name not in (built.name, nerve.TAB):     # program's name on either system) or read is not kept
            (dest / name).unlink(missing_ok=True)
    settings_merge.unhook(repo, "/.claude/hooks/lace-nerve")     # an earlier spelling of the line: one hook, never two
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": nerve.LINE}]}]})
    return built


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        import nerve
        sys.exit(nerve.selftest())
    made = install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    import nerve
    print("route.nerve installed: " + (f"native program {made.name} built and wired" if made else
                                       f"{nerve.BUILD_SAID[0]}, so the Python line is wired (the same hook, without the native layer)"))
