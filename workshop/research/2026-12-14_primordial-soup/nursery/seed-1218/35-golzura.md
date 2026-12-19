<!-- rank 35; operator heterosis (L2); generation 1; parents: skill:cheapest-falsifier-first x deck:commands/slot.py; roots: deck:commands/slot.py, skill:cheapest-falsifier-first; fitness 0.278 = novelty 0.342 x heredity 0.711 x (0.6 + density 0.394) x (1 + outcross 0.15) -->
# fafier
1. List the checks with their cost in seconds, using `tests.json` timings if present in `tv-tests/tests.json`.
def run(a: list, as_json: bool) -> int:
name: cheapest-falsifier-first
"""deck slot: who holds each repo's slot (deep work: edits, shell writes, git moves); an instruction given mid-response once SID holds it; pass it on
description: Rank the available checks by cost and run the one most likely to break the claim first. Use this whenever several checks exist and a long one is tempting.
Its EXAMPLES are its test."""
# cheapest-falsifier-first
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
2. Rank by probability of failure divided by cost.
EXAMPLES = [([], "live link")]
3. Run the top one and read its output before the next.
got = live.call("state", wait_ms=3000).get("state", {})
4. Stop at the first failure and record it, because the claim is already falsified.
for ln in live.slot_lines(got):
Parents: long-check-economy (cheap gates before long checks) x predict-then-run (write expectation first) x VERIFY
for k, v in sorted(got.get("sessions", {}).items(), key=lambda kv: -(kv[1].get("seen") or 0)):
Status: Method only: not yet tested on this project.
p(f"  {k[:8]} {v.get('state', ''):7} {(v.get('ctx') or 0) // 1000:>4}k"
