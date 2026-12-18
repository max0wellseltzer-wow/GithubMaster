<!-- rank 16; operator apoptosis (L0); generation 1; parents: hook:save_ladder; roots: hook:save_ladder; fitness 0.3007 = novelty 0.729 x heredity 0.407 x (0.6 + density 0.413) x (1 + outcross 0.0) -->
# save
"""Save ladder: work climbs three rungs, commit -> push -> merge. A session is told at each rung, then held from NEW work.
Stop, UserPromptSubmit, PreToolUse (Write|Edit|MultiEdit|NotebookEdit):  python -S -B .claude/hooks/save_ladder.py
python save_ladder.py --status [<folder>]     the three rungs now, for a person
python save_ladder.py --selftest
a check passed, a part done. Each rung has a soft line (told) and a hard line (held):
since a commit (a new session counts from 0; files and lines do not reset)
hours the oldest has waited
request, with the command. Said again when a rung climbs or after 8 more turns; silent under every soft line.
Held: past a commit or push hard line, Stop is blocked once per HEAD (never while stop_hook_active), so the session
(Write, Edit, NotebookEdit, and Bash redirects as hookkit.writes reads them; cp/mv/scripts are not read); editing a
its parent's CLAUDE_CODE_ENTRYPOINT) can never save, so a hold would stall it for good (only told).
A tool call that writes no file runs no git.
Cost to a session: 0 bytes under every soft line; ~3 lines when told. Not measured.
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
STATE = "save-ladder.json"
"commit": ((8, 400, 8), (25, 1500, 20)),
"push": ((3, 2), (10, 24)),
"merge": ((15, 800, 2), (40, 3000, 5)),
SAVE = 'git commit -m "savepoint: x"'   # the save a rule must match to stop it
