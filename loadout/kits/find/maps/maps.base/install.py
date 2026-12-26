"""maps.base: the repo's map comes up by itself, at five moments, as an answer made by code: files, lines, names and who uses them.

A request that names something here, a search that finds nothing, a new file, a change to what others use, a compaction.

Why: Max, 2026-12-26: "ghm is to big for a claude to know all its tools ... Why does claude not search and utilize GHM like it
used to when given new tasks?", "multiple intelligent compromises where the maps get automatically used when they are likely
needed", "hooks are our best friends here, code is king". The big start map (graphify.base+map) was read at every start and cut
to a preview by Claude Code; words that tell Claude to go and look are not followed. Here code looks, and hands over what it found.
What it adds: maps.py, graph_fresh.py (graphify.base's, which keeps graphify's graph where graphify is installed) and hookkit.py
in .claude/hooks/, and hooks on five events. The map is one database in the git folder, never tracked.
nearest: graphify.base+map (the whole map, at start); delta: nothing at start, only the slice the moment asks for. nearest:
index.defs (one name's file, needs dupes.graph); delta: uses, words, notes and freshness, at five moments.
Cost every session: 0 bytes at start. At most 900 bytes a moment, each thing said once a session. No model call: Haiku as a
tie-breaker is built and off (GHM_MAPS_JUDGE=1), until a paid test shows it earns its price.
Measured: workshop/research/2026-12-26_maps-at-their-moment/README.md. Not measured: whether a session goes better for it.

    python -B install.py <repo>          copies the three files, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

EVENTS = {"SessionStart": "", "UserPromptSubmit": "", "PreToolUse": "Edit|MultiEdit|Write", "PostToolUse": "Grep|Glob|Bash", "PostToolUseFailure": "Bash"}


def install(repo: Path) -> None:
    settings_merge.place(LOADOUT / "kits/find/graphify/graphify.base", repo, "graph_fresh.py")
    settings_merge.kit(HERE, repo, "maps.py", EVENTS, f'--hook "{LOADOUT.as_posix()}"')


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.path.insert(0, str(HERE))
        import maps_test
        sys.exit(maps_test.selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("maps.base installed")
