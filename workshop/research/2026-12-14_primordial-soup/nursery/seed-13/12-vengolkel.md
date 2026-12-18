<!-- rank 12; operator mediant (L0); generation 1; parents: hook:save_ladder x deck:commands/rent.py; roots: deck:commands/rent.py, hook:save_ladder; fitness 0.3362 = novelty 0.593 x heredity 0.455 x (0.6 + density 0.484) x (1 + outcross 0.15) -->
# save
"""Save ladder: work climbs three rungs, commit -> push -> merge. A session is told at each rung, then held from NEW work.
Stop, UserPromptSubmit, PreToolUse (Write|Edit|MultiEdit|NotebookEdit):  python -S -B .claude/hooks/save_ladder.py
python save_ladder.py --status [<folder>]     the three rungs now, for a person
python save_ladder.py --selftest
Why: sessions pile up hours of work that is uncommitted, unpushed or never merged; one bad step, a dead container or
a stale branch loses it or makes it unmergeable. Any domain (code, docs, data, notes): it reads only git (files, lines,
commits, ages), never what the files hold. A save point is any moment the work could be shown to someone: a turn ended,
a check passed, a part done. Each rung has a soft line (told) and a hard line (held):
rung    measures                                                      soft            hard
commit  files changed or new / lines changed / this session's turns   4 / 201 / 4     16 / 750 / 14
since a commit (a new session counts from 0; files and lines do not reset)
push    commits on no remote (a merged-in master's are on one) /      2 / 5           5 / 16
hours the oldest has waited
merge   commits on this branch not in the default / lines / days      8 / 404 / 5    21 / 1501 / 2
Told: at Stop a systemMessage for the owner; at UserPromptSubmit context for Claude: save before starting the new
request, with the command. Said again when a rung climbs or after 4 more turns; silent under every soft line.
Held: past a commit or push hard line, Stop is blocked once per HEAD (never while stop_hook_active), so the session
saves before it ends its turn. Past any hard line, a tool call that writes a file not already changed is refused
(Write, Edit, NotebookEdit, and Bash redirects as hookkit.writes reads them; cp/mv/scripts are not read); editing a
file already changed is allowed (finish it, then save). The merge rung resets when the branch is merged or new work
starts on a fresh branch cut from the default. Nothing is held while a merge, rebase, cherry-pick or revert is under way,
nor before the first commit (`ghm new project` makes none: nothing to come back to, and the first commit is the
owner's), nor when settings ask or deny `git commit`: a headless run (no sure sign of one: a `claude -p` child inherits
its parent's CLAUDE_CODE_ENTRYPOINT) can never save, so a hold would stall it for good (only told).
