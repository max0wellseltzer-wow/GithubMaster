<!-- rank 8; operator inversion (L2); generation 1; parents: hook:read_ledger; roots: hook:read_ledger; fitness 0.3517 = novelty 0.566 x heredity 0.565 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# rer
"""PostToolUse and SessionStart hook: what this session already read and edited, given back after it forgets.
Installed by recall.ledger as .claude/hooks/read_ledger.py. Standard library only.
the line ranges already read, and whether it was edited after (then the new lines are worth a look; the rest is
SessionStart, source compact, clear or resume: the newest LIMIT entries come back as context, one line a file:
`tail`, `nl` in a shell command) and each file edited is added to .claude/ledger/<session>.tsv.
PostToolUse (Read, Bash, Edit, Write): each file read (Read with its offset and limit; `cat`, `sed -n A,Bp`, `head`,
files it had read, to learn what it knew. This keeps the knowing in a file, by code, no model:
REPAY (ticket 25) is what a session pays again when it forgets: after a compaction or a /clear it reads again the
in the summary or can be read by range). Nothing at a fresh start: there is nothing to forget yet.
Each such start also marks the ledger (a `#forgot` line), so the next one knows what came after it.
--edits (the hook's argument): give back only the files edited since the last mark, at most EDITS lines.
Ticket 26: the full ledger (up to 40 lines) cost 35% on a task that compacts 5-9 times, since what it gave back
filled the context and brought the next compaction sooner; this gives back what the summary is likeliest to lose
(the newest edits) in a few lines.
HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
ROOT = next((p for p in HERE.parents if (p / ".claude").is_dir()), HERE.parent)
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
LIMIT = 40          # files given back after a compaction; past this they are counted
KEPT_DAYS = 30      # a session's ledger is deleted when a new session starts one and it is older than this
EDITS = 10          # with --edits: files edited since the last compaction, at most this many
MARK = "#forgot"    # a line the ledger gets at each compaction, /clear or resume
