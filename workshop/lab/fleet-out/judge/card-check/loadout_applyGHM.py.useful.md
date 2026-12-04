# Can a maintainer act on `loadout_applyGHM.py.md` without more reading?

**Only partly.** The proposed card (`loadout_applyGHM.py.md:42`) is close to ready to paste. But the report never says where the card should go or what should change, so the maintainer still has a decision and some lookups to do.

I judged this by actionability only. I did not open `loadout/applyGHM.py` or `README.md`, so whether its citations are accurate is NOT CHECKED.

## Vague
- **No place to put the card.** Line 8 says cards are rebuilt from the graph into `graphify-out/fractal-cards.db`, which is never committed. Line 42 then offers a card in markdown. The report doesn't say whether the maintainer should edit `README.md:99`, add a card file, or change some source the graph build reads. As written, "Proposed card" has no destination.
- **No action for the "Missing" rows.** Lines 20–25 list six flags or behaviours that `README.md:99` leaves out. Line 27 then says the entry is "not wrong or stale". So should the README be extended, or should the card simply replace it? The report doesn't say.
- **Line references for symbols are too broad.** Line 44 gives the symbols as `:67-299` for 17 names. A maintainer checking the list would have to read the whole file. One line number per symbol would fix this.
- **Line 35 has no recommendation.** It flags the `<repo> <stack>` vs `<repo> [<stack>]` mismatch, then says "neither form is wrong" and leaves it there.

## Missing
- **No ready-to-apply change** to `README.md:99`, such as the line rewritten or the flags to add.
- **No reason why some places weren't searched.** Line 11 leaves `workshop/maps/PIECES.md` and the `mirrorGHM.py catalog` output NOT CHECKED. These are named paths, and the agent opened other guessed paths, so it could have opened these too. A card may already exist in one of them. That leaves the headline "No card for this file turned up" (line 3) uncertain.
- **The `settings_merge` checks are open** (lines 37–38). They lie outside this file, which is reasonable, but nobody is named to follow them up.

## Padded
- **Line 7** is a list of nine guessed paths that don't exist. It records the agent's process, and the maintainer can't act on it. One sentence would do.
- **Lines 31–35** check other README usage lines (`:199-223`). This goes beyond a card check and gives no action, apart from the small nit on line 35.
- **Line 29** re-confirms `README.md:132` in a second place. Line 10 already covers that entry.

## What works
- Each verdict in the claim table (lines 15–25) comes with file:line evidence.
- Unverified items are clearly marked NOT CHECKED.
- The card text itself is short and complete.

VERDICT: 3 fix
