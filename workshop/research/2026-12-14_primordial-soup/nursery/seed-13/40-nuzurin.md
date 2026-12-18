<!-- rank 40; operator chimera (L2); generation 1; parents: deck:lace/capsule.py x piece:nap.timings; roots: deck:lace/capsule.py, piece:nap.timings; fitness 0.2573 = novelty 0.806 x heredity 0.276 x (0.6 + density 0.407) x (1 + outcross 0.15) -->
# timimings
"""capsule: Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs.
What it removes: the 2-6 turns a session spends typing a routine it has typed before (add, commit, push; pull, test,
build). The strings are compiled from OBSERVED successful runs, never from a description (SkillCache, arXiv
`python -S -B nap_timings.py --selftest`. Safe to run again.
numbers, quoted messages) become {SLOTS} that `deck run NAME SLOT=value` fills.
Hooks: post_tool and post_fail only log (DECK_HOME/lace/calls.jsonl via common.log_call, and the raw Bash text with
its repo in lace/capsule_cmds.jsonl). They never answer the model.
Risk: a mined string can bake in a step that only made sense in those sessions; Max reads it before installing.
ABOUT = "logs tool calls; mines repeated successful Bash sequences into proposed Deck strings that Max installs"
CMDS = "capsule_cmds.jsonl"
"""The repo root of cwd, remembered per session so a call costs at most one git run per new folder."""
s = common.sess_load(sid, NAME)
tops = s.get("tops") or {}
