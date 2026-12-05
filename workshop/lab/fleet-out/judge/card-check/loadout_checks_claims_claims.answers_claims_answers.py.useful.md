# Can a maintainer act on the card-check answer without more reading?

**Partly.** The checks on the code are solid. I spot-checked `claims_answers.py:36,38,44,72,79-80,88` against the code and they match. But the answer never says what to change or where to put it, so a maintainer still has decisions to make before acting.

## What a maintainer can act on now
- The proposed one-line card is concrete and could be pasted somewhere (answer:27-29).
- The two docstring mismatches name exact lines. The code confirms the `[a-z]{4,}` filter (`claims_answers.py:72`). It also confirms the `<`/`isMeta` skips and the non-human queued-message filter (`claims_answers.py:36,38,44`). The current docstring mentions none of these (`claims_answers.py:6-12`).

## Missing
- **No place for the card.** The answer proposes a card but never says where it should go: `PIECES.md`, `fractal-cards.db`, or a new file. The answer itself says cards go into `graphify-out/fractal-cards.db` (answer:3), yet it never checks that database.
- **"No card found" claims too much.** The answer says cards live in `fractal-cards.db`, but that database was never read. It should be marked NOT CHECKED in the headline, not only in the line about other `.md`/`.json` files.
- **No replacement text for `PIECES.md:12`.** The answer calls the entry "Incomplete" (answer:11) but doesn't give the corrected wording.
- **No fix for the docstring mismatches.** It doesn't say whether to change the docstring or the code, and offers no new wording.
- **The proposed card leaves out real behaviour:**
  - A question with no subject words passes as long as the session wrote any text this turn (`claims_answers.py:10-11,73`).
  - Each quoted question is cut to 120 characters (`claims_answers.py:88`).
  - Only the assistant's text blocks count as "said" (`claims_answers.py:64-65`).
- **Unchecked claims are left open.** "Not benched yet" and "one process per stop" are NOT CHECKED, and the answer doesn't say how a maintainer would settle them.

## Vague
- On `README.md:67`, "It is very short" (answer:15) gives no action: it doesn't say whether to expand it or leave it.
- The section header says the answer found index entries, and the next line says "Neither of these" (answer:5-7). Three items follow, and item 3 admits it is not an index entry. The count is muddled.

## Padded
- The list of 14 index paths that don't exist (answer:3) could be one sentence ("no `CARDS.md`/`README`/`INDEX` at repo, `loadout/`, or `workshop/maps` levels").
- Item 3 (answer:17) mostly repeats what the installer does. It has nothing to do with whether a card exists or is right.
- The answer explains its tool limits (answer:3). That is useful once, but it opens the answer ahead of the result.

I did not check `install.py`, `PIECES.md`, `README.md`, `orbit.txt` or `fractal-cards.db`.

VERDICT: 3 fix
