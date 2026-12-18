<!-- rank 8; operator inversion (L2); generation 1; parents: deck:lace/capsule.py; roots: deck:lace/capsule.py; fitness 0.3569 = novelty 0.669 x heredity 0.514 x (0.6 + density 0.437) x (1 + outcross 0.0) -->
# capsupsule
"""capsule: Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs.
What it removes: the 2-6 turns a session spends typing a routine it has typed before (add, commit, push; pull, test,
build). The strings are compiled from OBSERVED successful runs, never from a description (SkillCache, arXiv
2611.10022: skills compiled from a run cut repeat tokens by 81%; Agent Workflow Memory, Wang et al. 2024,
arXiv 2409.07429: rule-based workflow induction matched LM induction). A sequence counts when the same shape of
consecutive, all-succeeded Bash commands appears in at least `--min` sessions; arguments that vary (branches, paths,
numbers, quoted messages) become {SLOTS} that `deck run NAME SLOT=value` fills.
Hooks: post_tool and post_fail only log (DECK_HOME/lace/calls.jsonl via common.log_call, and the raw Bash text with
its repo in lace/capsule_cmds.jsonl). They never answer the model.
common.sess_save(sid, NAME, s)
tops[cwd] = common.root(cwd) if os.path.isdir(cwd) else ""
tops = s.get("tops") or {}
s = common.sess_load(sid, NAME)
"""The repo root of cwd, remembered per session so a call costs at most one git run per new folder."""
def _top_for(sid: str, cwd: str) -> str:
# ---- logging (also used by reflex when capsule is off) ----
GAP_S = 1800  # two commands further apart than this are not one routine
CMDS = "capsule_cmds.jsonl"
ABOUT = "logs tool calls; mines repeated successful Bash sequences into proposed Deck strings that Max installs"
Risk: a mined string can bake in a step that only made sense in those sessions; Max reads it before installing.
Escape: nothing to get past; a proposal does nothing until Max installs it.
one into DECK_HOME/strings/, and refuses when a Claude session runs it: strings are Max's.
CLI: `deck lace capsule mine [--min 3]` writes DECK_HOME/lace/proposed/NAME.toml; `list`; `install NAME` copies
def record(ev, ok: bool) -> None:
