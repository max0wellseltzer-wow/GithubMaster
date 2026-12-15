<!-- rank 19; operator polyploidy (L2); generation 2; parents: venphisel x loethkel x piece:claims.carry; roots: deck:commands/strings.py, deck:commands/timebox.py, piece:claims.carry, piece:dupes.clones, preset:t20-plug-madhan-reducer; fitness 0.3048 = novelty 0.435 x heredity 0.572 x (0.6 + density 0.465) x (1 + outcross 0.15) -->
# man
PRESET t20-plug-madhan-reducer (ticket 20 arm on t20-pc plus claude-token-reducer@Madhan230205-claude-token-reducer)
"""deck strings: one-push command strings
claims.carry: Quote a claim together with its limit, or NO LIMIT.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
Install the duplicate check (dupes_check.py): a session cannot end with something new that exists twice.
python <GithubMaster>/loadout/checks/claims/claims.carry/install.py <repo>
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
Its EXAMPLES are its test."""
python install.py --selftest
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
python <GithubMaster>/loadout/checks/dupes/dupes.clones/install.py <repo> [--all]
Copies carry.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/carry.py quote ID [config/claims.jsonl]   prints the claim and its limit field, or NO LIMIT.
"""deck timebox: a budget in minutes from now; the brief shows used/budget (0 removes)
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
Why: card 117 (bred from `yes-but-limit-carry` x `ledger.record`): a claim quoted without the limit it was proved under gets over-claimed. It reads and prints only; the one write is the copy.
Tests that run it: COVERED_BY."""
Needs dupes.graph installed first: the check uses its names, its rules and its allowed list. Adds one line
Cost every session: 0 at start; no hook is wired; one run a question. Stacks on anything. Safe to run again.
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
EXAMPLES = [([], "deck-selftest")]
Measured: not measured (it changes no session).
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
def run(a: list, as_json: bool) -> int:
