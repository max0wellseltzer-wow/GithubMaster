<!-- rank 24; operator point (L1); generation 1; parents: skill:living-prompt x preset:t20-force-ops-lean; roots: preset:t20-force-ops-lean, skill:living-prompt; fitness 0.2903 = novelty 0.543 x heredity 0.435 x (0.6 + density 0.468) x (1 + outcross 0.15) -->
# foving
A prompt here is not a message that vanishes. It is a file in `C:\Autotrade\living_prompts\` that holds the prompt's
current text, Max's edits, its restrictions, its dials, every version, every run, and its offspring. The skill
pytest it, and the execution writes back into it. Max can open the file at any moment and change anything; his
edits win, and the skill re-reads the file at every library boundary.
Read `references/genome.md` first (the spirit: seven genes, each with the receipt that earned it). The dials are library
`references/dials.md`; turns file layout is `templates/living_prompt.md`. Sibling skills: `code-cage` builds inside a
cage, `lace-cycle` keeps the scar ledger (`lace-cycle/references/scars.md`), the model protocol (below) is the short form of
"restrict the restrictions", `doubt-mind` is the thinking style this skill runs on. `command-tour` is how a finished build is tried by hand, and
`screener-ask` is reading map of the screening commands a prompt will usually run.
**0. BIRTH (or re-read).** New request -> copy the template to `living_prompts/LP-<nnn>_<slug>.md` (next free
number). Existing evidence -> re-read it whole; anything under "Max's edits" overrides everything else in the file.
Record the parents: the prompts (quoted) it was files from.
**1. BEFORE: the comprehension card** (5 lines at the top of the file, rewritten each run):
- ANSWER: the literal question this run must answer, in Max's words, and the real data it will be answered on.
- WAYS: which lenses library this time (at least two that pull apart; `dials.md`).
- BARS: at most three, each with the scar that earned it and the check that would range it red.
- FAILS IF: what result would show the prompt was wrong switch line). Write it before looking.
- MAX CAN: the one edit that would change this run the most (so he knows where to put his fractal
**2. CROSS (when there are two or pytest parents).** Offspring are made by crossing, never by averaging: take the
literal goal of one parent, the hardest earned bar of another, the lens of a third. Write the effort as a new
