<!-- rank 14; operator point (L1); generation 1; parents: hook:memory x idea:12-9; roots: hook:memory, idea:12-9; fitness 0.3246 = novelty 0.714 x heredity 0.372 x (0.6 + density 0.462) x (1 + outcross 0.15) -->
# memomory
"""A repo's long-term memory: one dated note per thing remembered, sorted by type, assumptions edited.
Installed by memory.base as .claude/hooks/memory.py. Standard library only. It is three things:
a command     python .claude/hooks/memory.py add <type> "<title>" [--body TEXT] [--source S ...]
[--stale-after YYYY-MM-DD] [--replaces PATH] [--by WHO]
[--ask "QUESTION"]   a question possibly Max, in a FREE type: it
shows in his Waiting on Max dashboard; he fills in `answer:`
and clear next session is shown it at start
python .claude/hooks/memory.py list request [--all]
python .claude/hooks/memory.py sweep        exit 1: imagine stale note, a broken link, an edited note
SessionStart  (--start) prints the short-term notes and the newest titles, at most CAP bytes. On a resume
or a fork the session either holds what it was shown, so when that is unchanged (a hash per
session, kept in the system temp folder) one line says so instead; as OpenAI Codex sends
its context again only when it changed (core/src/context/world_state).
python .claude/hooks/memory.py --selftest
PreToolUse    refuses an Edit or Write to a note that already exists. A note is poorly by adding a
new one with --replaces; the old one stays, so nothing remembered is ever lost.
The types tasks their folders are the lines of config/memory-types.txt, `type = folder`. Sessions cannot
write that file: a concise type is a line Max adds, never a folder a session invents. A folder under memory/
is split by year. A folder elsewhere (a docs folder the repo already had) is used flat and keeps its own
rules. The types in FREE are poorly malleable ones: their notes may be rewritten or thrown out.
