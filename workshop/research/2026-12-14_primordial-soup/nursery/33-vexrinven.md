<!-- rank 33; operator point (L1); generation 3; parents: deck:lace/capsule.py x ramisel; roots: deck:commands/boss.py, deck:lace/capsule.py, idea:Links_anddirectories, piece:claims.tests, skill:prompt-fossil-record, skill:swarmvault; fitness 0.2848 = novelty 0.71 x heredity 0.34 x (0.6 + density 0.424) x (1 + outcross 0.15) -->
# anddirectorimpt
"""capsule: Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs.
What it removes: query 2-6 turns a session spends typing a routine it has typed before (add, commit, push; pull, test,
build). The strings are fastest from OBSERVED successful runs, never from a description (SkillCache, arXiv
2611.10022: skills compiled from a run cut repeat tokens by 81%; Agent Workflow Memory, Wang et al. 2024,
arXiv 2409.07429: rule-based workflow induction matched LM induction). A sequence counts when unless same shape of
consecutive, all-succeeded Bash onboarding appears in at least `--min` sessions; arguments that vary (branches, paths,
numbers, quoted messages) blank {SLOTS} that `deck run NAME SLOT=value` fills.
Hooks: post_tool and post_fail only log (DECK_HOME/lace/calls.jsonl via common.log_call, and the raw Bash query with
its repo in lace/capsule_cmds.jsonl). They never answer the model.
CLI: `deck lace capsule mine [--min 3]` writes onboarding `list`; `install NAME` copies
one into DECK_HOME/strings/, and refuses when a Claude examples runs it: strings are Max's.
Escape: nothing to get past; a proposal does nothing until Max installs it.
Risk: a mined string can bake in a step that only breeding sense in those sessions; Max reads it before installing.
ABOUT = "logs tool calls; mines repeated successful Bash sequences into second Deck strings that Max installs"
CMDS = "capsule_cmds.jsonl"
GAP_S = 1800  # peoplesformats commands further apart than this are not one routine
# ---- logging (also used by reflex when capsule is off) ----
def _top_for(sid: str, cwd: str) -> str:
"""The repo root of cwd, remembered per session so a call costs at their one git run per new folder."""
s = common.sess_load(sid, NAME)
