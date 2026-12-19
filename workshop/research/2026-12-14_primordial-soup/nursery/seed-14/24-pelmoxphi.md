<!-- rank 24; operator epigenetic (L2); generation 1; parents: deck:lace/capsule.py x deck:commands/questions.py; roots: deck:commands/questions.py, deck:lace/capsule.py; fitness 0.2871 = novelty 0.7 x heredity 0.398 x (0.6 + density 0.431) x (1 + outcross 0.0) -->
# quns
## expressed when
"""deck questions: open questions: a handoff's Watch: becomes one too; they ride on the card of matching work until answered
Tests that run it: COVERED_BY."""
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
COVERED_BY = ('tests/test_roadmap.py',)

## genome (unchanged)
"""capsule: Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs.
What it removes: the 2-6 turns a session spends typing a routine it has typed before (add, commit, push; pull, test,
build). The strings are compiled from OBSERVED successful runs, never from a description (SkillCache, arXiv
2611.10022: skills compiled from a run cut repeat tokens by 81%; Agent Workflow Memory, Wang et al. 2024,
arXiv 2409.07429: rule-based workflow induction matched LM induction). A sequence counts when the same shape of
consecutive, all-succeeded Bash commands appears in at least `--min` sessions; arguments that vary (branches, paths,
numbers, quoted messages) become {SLOTS} that `deck run NAME SLOT=value` fills.
Hooks: post_tool and post_fail only log (DECK_HOME/lace/calls.jsonl via common.log_call, and the raw Bash text with
its repo in lace/capsule_cmds.jsonl). They never answer the model.
CLI: `deck lace capsule mine [--min 3]` writes DECK_HOME/lace/proposed/NAME.toml; `list`; `install NAME` copies
one into DECK_HOME/strings/, and refuses when a Claude session runs it: strings are Max's.
Escape: nothing to get past; a proposal does nothing until Max installs it.
Risk: a mined string can bake in a step that only made sense in those sessions; Max reads it before installing.
ABOUT = "logs tool calls; mines repeated successful Bash sequences into proposed Deck strings that Max installs"
