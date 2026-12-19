<!-- rank 32; operator conjugation (L3); generation 1; parents: preset:t20-plug-mattpocock x skill:phase-transition-claim-test; roots: preset:t20-plug-mattpocock, skill:phase-transition-claim-test; fitness 0.2699 = novelty 0.242 x heredity 0.933 x (0.6 + density 0.439) x (1 + outcross 0.15) -->
# transitiim
name: phase-transition-claim-test
description: Check a claimed phase transition for the signature it needs, such as a divergence, order parameter or hysteresis. Use this whenever a text reports a transition or critical point.
# phase-transition-claim-test
1. List what signatures the claim names and what the standard definition requires.
2. Check the data or model for each signature.
3. Fit critical behaviour on both sides and print exponents with uncertainty.
4. Report which signatures are absent and mark the claim S2 at best.
Parents: condensed-matter-physicist (order parameters and universality) x superconductivity-scientist (Tc and gap evidence) x VERIFY cheapest falsifier first
Status: Method only: not yet tested on this project.

## plasmid from preset:t20-plug-mattpocock
PRESET t20-plug-mattpocock (ticket 20 arm on t20-pc plus mattpocock-skills@mattpocock)
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
6. End: three lines (RESULT / FILES / OPEN).
