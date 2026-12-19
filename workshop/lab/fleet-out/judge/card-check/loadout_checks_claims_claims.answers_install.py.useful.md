# Actionability review: `loadout_checks_claims_claims.answers_install.py.md`

**Short answer: not fully.** A maintainer gets a card they can paste today (line 36), but they would have to do more reading or searching to know where it goes and whether two claims hold. I judged only how usable the answer is. I did not re-check any of its code citations against the source.

## What a maintainer can act on now
- The main finding comes first and is clear: there is no per-file card, and the one index row is correct but incomplete (line 1).
- Every claim in the index row gets a verdict with a `file:line` citation (lines 14–19).
- The proposed card is ready to use (line 36).

## Vague
- **No place to put the card.** Line 36 offers a card but never says which file to put it in. Line 3 says the card store is unknown ("fractal cards", `README.md:56`, NOT CHECKED). That is the next action, and it is left open.
- **No fix for the index row.** Line 1 calls the `PIECES.md` row "incomplete". Line 10 says that file is generated and shouldn't be edited by hand. The answer never says what should change instead: the bench, the generator, or nothing at all.
- **A path in the card has no source.** The card says `kits/hookkit.py` (line 36), but the evidence only says "`hookkit.py`" (line 25). The `kits/` prefix isn't backed by any cited line.

## Missing
- **"In no other stack" was not checked** (line 18). Line 36 states "Stack: orbit" as if it were complete. Checking it means reading the other files in `loadout/stacks/`.
- **The bench status was not checked** (line 19). A maintainer can't tell if "not benched yet" is stale.
- **The "no tokens unless it blocks" claim was not checked** (line 32). The answer names no function or line range to look at next.
- **No summary of next steps.** The answer ends with the card and never lists who should do what.

## Padded
- **The list of paths that didn't exist** (line 3, about 20 entries). It helps with audit, but a maintainer doesn't need it. One sentence would do: "no Grep; manual path guesses found no card store."
- **Items 3–5** (lines 28–30), about re-running safely, when it refuses, and mid-turn questions. They are correct context, but nothing about them needs action, and only "safe to run again" makes it into the card.

VERDICT: 3 fix
