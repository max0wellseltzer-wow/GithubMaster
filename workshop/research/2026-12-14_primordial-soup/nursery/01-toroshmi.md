<!-- rank 1; operator inversion (L2); generation 1; parents: hook:memory; roots: hook:memory; fitness 0.3926 = novelty 0.663 x heredity 0.552 x (0.6 + density 0.473) x (1 + outcross 0.0) -->
# memomory
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
HERE = Path(__file__).resolve()      # the root, whether this was copied into .claude/hooks/ or runs where it lives
rules. The types in FREE are the malleable ones: their notes may be rewritten or thrown out.
is split by year. A folder elsewhere (a docs folder the repo already had) is used flat and keeps its own
write that file: a new type is a line Max adds, never a folder a session invents. A folder under memory/
The types and their folders are the lines of config/memory-types.txt, `type = folder`. Sessions cannot
new one with --replaces; the old one stays, so nothing remembered is ever lost.
PreToolUse    refuses an Edit or Write to a note that already exists. A note is corrected by adding a
python .claude/hooks/memory.py --selftest
its context again only when it changed (core/src/context/world_state).
session, kept in the system temp folder) one line says so instead; as OpenAI Codex sends
or a fork the session already holds what it was shown, so when that is unchanged (a hash per
SessionStart  (--start) prints the short-term notes and the newest titles, at most CAP bytes. On a resume
python .claude/hooks/memory.py sweep        exit 1: a stale note, a broken link, an edited note
python .claude/hooks/memory.py list [type] [--all]
and the next session is shown it at start
shows in his Waiting on Max dashboard; he fills in `answer:`
[--ask "QUESTION"]   a question for Max, in a FREE type: it
[--stale-after YYYY-MM-DD] [--replaces PATH] [--by WHO]
a command     python .claude/hooks/memory.py add <type> "<title>" [--body TEXT] [--source S ...]
Installed by memory.base as .claude/hooks/memory.py. Standard library only. It is three things:
"""A repo's long-term memory: one dated note per thing remembered, sorted by type, never edited.
TYPES = "config/memory-types.txt"
