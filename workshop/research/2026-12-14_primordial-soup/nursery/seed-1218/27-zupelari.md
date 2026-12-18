<!-- rank 27; operator heterosis (L2); generation 1; parents: skill:phase-transition-claim-test x preset:cx-ceiling; roots: preset:cx-ceiling, skill:phase-transition-claim-test; fitness 0.2934 = novelty 0.3 x heredity 0.834 x (0.6 + density 0.419) x (1 + outcross 0.15) -->
# cem
1. List what signatures the claim names and what the standard definition requires.
7. Claim only what a line you read or a command you ran shows; else say NOT IN CONTEXT or not run.
2. Check the data or model for each signature.
8. Before End: check every asked item by file:line or a command run after the last edit. A miss: fix it, don't report it.
4. Report which signatures are absent and mark the claim S2 at best.
1. Locate: `fractal.py find`, then `open`; read line ranges only.
Parents: condensed-matter-physicist (order parameters and universality) x superconductivity-scientist (Tc and gap evidence) x VERIFY cheapest falsifier first
3. Helpers: apex-reader (read), apex-worker (edit): x-apex, a card back; others only if better (web/MCP). Side q: `python .claude/bin/leanp.py --read "<q>"`.
name: phase-transition-claim-test
4. Tests `pytest -q`: a failure is cut to evidence; grep it, don't rerun.
description: Check a claimed phase transition for the signature it needs, such as a divergence, order parameter or hysteresis. Use this whenever a text reports a transition or critical point.
5. New task: /clear. No model/effort switch mid-task.
# phase-transition-claim-test
9. Newest correction wins (was X, now Y because Z). Failed approach: `dead:`, never retry. Irreversible: ask first.
Status: Method only: not yet tested on this project.
PRESET sure-quality (lean-long + quality)
3. Fit critical behaviour on both sides and print exponents with uncertainty.
2. Batch independent calls in one message.
