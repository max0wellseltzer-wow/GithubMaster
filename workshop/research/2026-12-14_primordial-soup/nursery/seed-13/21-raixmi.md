<!-- rank 21; operator polyploidy (L2); generation 2; parents: ixkator x skill:pruner x phizurin; roots: deck:commands/packets.py, piece:breaker.trip, piece:guard.canary, piece:nap.blur, skill:pruner, skill:word-sex; fitness 0.301 = novelty 0.555 x heredity 0.458 x (0.6 + density 0.43) x (1 + outcross 0.15) -->
# word
"""deck packets: state packets: checkpoints generated from the state, append-only, with quality tests and a staleness check
<!-- rendered by code-types/build_family.py from types.json: edit types.json, not this file -->
guard.canary: proves one guard still refuses the bad input it exists for, in a copy of the workspace (canary.py).
No test runs it yet: tests/test_plugins.py UNTESTED names it."""
**Purpose:** remove or simplify without changing behaviour: dead code, duplication, refactors, renames.
python <GithubMaster>/loadout/checks/guard/guard.canary/install.py <repo>
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
**Not this type:** fixing behaviour (rootmend) or speeding it up (whetstone).
Adds nothing to settings: it copies canary.py to .claude/hooks/ so a workspace can run it on demand. Stacks on
EXAMPLES: list = []  # none: it starts something, or needs a live link
**Name:** word-sex: prune x shear.
anything. Safe to run again.
def run(a: list, as_json: bool) -> int:
| personality | a gardener with shears: removes with confidence because they checked what each branch feeds |
## The tool (ships with this skill)
return shared("packets", a, as_json)
| strategy | prove a part is unused or duplicated, remove it, prove the answers are the same |
`word_sex.py` is the implementation - pure stdlib, deterministic, with a selftest that reaches a real portmanteau and proves the pronounceability gate can fail:
## transferred from ghm:piece:breaker.trip
| state | unsentimental and careful |
python word_sex.py skill sex            # ranked offspring (word <tab> score)
tools, and as a PostToolUse hook on the shell and editing tools (a success or an edit closes the circuit; its
| brainwave pattern (tempo) | alpha: calm and steady: careful hands, no surprises |
python word_sex.py breakfast lunch 5    # top 5
