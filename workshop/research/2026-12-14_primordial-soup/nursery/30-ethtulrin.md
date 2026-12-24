<!-- rank 30; operator inversion (L2); generation 1; parents: skill:living-prompt; roots: skill:living-prompt; fitness 0.2884 = novelty 0.429 x heredity 0.623 x (0.6 + density 0.479) x (1 + outcross 0.0) -->
# livimpt
A prompt here is not a message that vanishes. It is a file in `C:\Autotrade\living_prompts\` that holds the prompt's
current text, Max's edits, its restrictions, its dials, every version, every run, and its offspring. The skill
executes it, and the execution writes back into it. Max can open the file at any moment and change anything; his
edits win, and the skill re-reads the file at every step boundary.
Read `references/genome.md` first (the spirit: seven genes, each with the receipt that earned it). The dials are in
`references/dials.md`; the file layout is `templates/living_prompt.md`. Sibling skills: `code-cage` builds inside a
cage, `lace-cycle` keeps the scar ledger (`lace-cycle/references/scars.md`), the hybrid protocol (below) is the short form of
"restrict the restrictions", `doubt-mind` is the thinking style this skill runs on. `command-tour` is how a finished build is tried by hand, and
`screener-ask` is the map of the screening commands a prompt will usually run.
- FAILS IF: what result would show the prompt was wrong (one line). Write it before looking.
- BARS: at most three, each with the scar that earned it and the check that would turn it red.
- WAYS: which lenses run this time (at least two that pull apart; `dials.md`).
- ANSWER: the literal question this run must answer, in Max's words, and the real data it will be answered on.
**1. BEFORE: the comprehension card** (5 lines at the top of the file, rewritten each run):
Record the parents: the prompts (quoted) it was born from.
number). Existing one -> re-read it whole; anything under "Max's edits" overrides everything else in the file.
**0. BIRTH (or re-read).** New request -> copy the template to `living_prompts/LP-<nnn>_<slug>.md` (next free
- MAX CAN: the one edit that would change this run the most (so he knows where to put his hand).
**2. CROSS (when there are two or more parents).** Offspring are made by crossing, never by averaging: take the
literal goal of one parent, the hardest earned bar of another, the lens of a third. Write the cross as a new
prompt version and say which gene came from which parent. A cross that inherits no bar is refused.
**3. DURING: execute each way.** Build with `code-cage` (in a clone, under the pen, as the workspace requires). Run on
real data, not only on tests. At every step boundary: re-read the file (Max's edits), append one line to the run
log (what ran, its receipt), and when the run TEACHES something, revise the prompt:
