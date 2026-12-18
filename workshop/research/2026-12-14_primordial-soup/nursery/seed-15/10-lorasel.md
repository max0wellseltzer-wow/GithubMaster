<!-- rank 10; operator epigenetic (L2); generation 1; parents: deck:lace/transpose.py x piece:assay.slow; roots: deck:lace/transpose.py, piece:assay.slow; fitness 0.3522 = novelty 0.594 x heredity 0.483 x (0.6 + density 0.469) x (1 + outcross 0.15) -->
# transpose
## expressed when
assay.slow: keeps seconds per test from pytest --durations, so the slowest show first (card 287; bred from tests.prefetch x cheapest-falsifier-first).
python -B install.py <repo>          copies assay_slow.py and hookkit.py to .claude/hooks/, wires PostToolUse:Bash
The script's own selftest is the proof: python -B assay_slow.py --selftest. Cost every session: 0 at start; one hook
run per pytest call; prints nothing. Measured: not measured.

## genome (unchanged)
"""transpose: one edit, told once, applied everywhere the same text sits (output tokens are the dearest kind).
After an Edit (or each edit of a MultiEdit), the old text is looked up in the rest of the repo. If the exact same
text sits elsewhere, the edit is remembered as E<n> and the model is told once where, and that one command
`deck lace transpose apply E<n>` makes the same change at every place. That removes the N more Edit calls (N turns,
N copies of old and new written as output) the model would spend repeating a change it already wrote.
Source: Coccinelle semantic patches (https://coccinelle.lip6.fr/): write a change once, apply it across a code base;
Refazer (Rolim et al., ICSE 2017, "Learning syntactic program transformations from examples"): learn the edit from one
example. This brace is the plain, exact-text case of both: no pattern, no learning, only identical text.
Escape: the note is advice; ignore it and nothing happens. `apply --only FILE...` limits the change. `show` is a dry
run (a unified diff). Apply refuses when a chosen file no longer holds the text.
Risk: identical text can mean different things in different places; the note lists the places so the model can
choose, and nothing is changed until the model runs apply.
Cost in the hook: one `git grep -F -l` (2 s cap, 200 files cap) per edit with old text of 25+ characters.
ABOUT = "an edit whose old text sits elsewhere too: told once, and `deck lace transpose apply E<n>` does the rest"
