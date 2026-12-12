# brain_9, the hollow: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: conjugation, the parent's `ask.py` passed through
a membrane that keeps the question and lets the answer go.
Pressure: `brain/ask.py` answers and forgets what it was asked. The parent knows 1,087 things and nothing about which
of them anyone wanted. When it answers NOT IN THE BRAIN, that is the most valuable sentence it ever says, and it is
said to a terminal and lost. The ablation in `brain/library/ablation` shows the brain's value is as a lookup; a lookup
should at least know its misses.

What is different, constitutionally:
1. **It holds only questions, never answers.** `why.py ask <words>` runs the parent's `ask.py`, shows its answer, and
   keeps one line: the question, the time, and whether the brain had it or not. The answer is not stored; the parent
   has it.
2. **Its gaps are its product.** `why.py gaps` lists the questions the brain could not answer, most repeated first.
   A gap asked three times by three sessions is a note that should exist, named by the people who needed it.
3. **It never writes the missing note itself.** A hollow that fills itself is the parent again. It names the gap; a
   session writes the note; the next `ask` for it closes the gap on its own, because the parent now answers.
4. **It is one append-only file.** `asked.tsv`, four columns, no edits. Its size is the number of times anyone reached
   for the brain, which the parent has never been able to say.
5. **It forgets a gap the moment the brain can answer it.** `gaps` re-asks each open gap before listing it, so a gap
   closed by any note anywhere disappears without anyone marking it.

Genes kept from the parent: plain wording, one line per event, append only, nothing requires Max, nothing moved.
How to know it worked (stated before trying): after asking it the four exam questions another session proposed today,
`asked.tsv` holds four lines, `gaps` lists exactly the ones the parent could not answer, and re-running `gaps` after
nothing changed lists the same ones.
