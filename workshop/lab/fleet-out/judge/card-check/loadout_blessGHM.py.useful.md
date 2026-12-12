## Can a maintainer act on this today without reading anything else?

Partly. The proposed README row can be pasted in as it is, and the bug reports cite exact lines. But the report finds problems and then mostly stops. For most of them the maintainer still has to choose the fix and write the wording.

**The main claims check out against the code:**
- `UNUSED` does not contain `Artifact` (loadout/blessGHM.py:34), but the deny.unused receipt cites "deny Artifact" (loadout/blessGHM.py:87).
- caps.kept, gate.envsafe and meter.right have no apply step: their action is `None` (loadout/blessGHM.py:112, 121, 123), and `apply` skips any blessing without one (loadout/blessGHM.py:134).
- The docstring says KEPT-OFF blessings are removed by `--apply` (loadout/blessGHM.py:10), which caps.kept contradicts.
- The README tool table has no `blessGHM.py` row (README.md:96-110).

### What is vague
- **deny.unused:** the report says the measured lever is not the one this blessing applies, but it doesn't pick a fix. The options are to add `Artifact` to `UNUSED`, to rewrite the receipt at :87, or to re-bench. The maintainer has to decide.
- **23-hard.md:52 and :57:** these are marked "Wrong as written" and "Incomplete", but no replacement text is given. Each needs a ready-to-paste corrected sentence.
- **Docstring :10:** the error is named but no corrected wording is offered.
- **"Probably stale" (row 26):** this can't be acted on. The tool was not run, so the claim is a guess.
- **"Consistent with the receipt" (row 27):** this is a weaker verdict than "Correct", and the report doesn't say why it differs or whether anything needs doing.
- **Where the card goes:** the report proposes a README row and also a one-line "card". It notes the fractal cards live in `graphify-out/fractal-cards.db`, then never says whether the card belongs there. The maintainer can't tell which of the two is the real deliverable.

### What is missing
- **A short, ordered list of edits** (file:line, then the new text). Right now the actions are spread across three sections.
- **The proposed README row repeats unchecked claims.** It says "removes twin hooks", but whether `dupes_hooks.fix` touches only settings.local.json is listed as NOT CHECKED (line 60). The row also leaves out the optional `[repo]` argument (loadout/blessGHM.py:3, 173).
- **The same overclaim in the selftest output was missed.** loadout/blessGHM.py:165 prints "apply holds them", which is also untrue for the 3 blessings with no apply step.
- **The two unmatched receipts (-77%, -83%)** are left as NOT CHECKED with no next step, such as which file and line range to read.

### What is padded
- **Line 1 and the "Other places I opened" list (lines 7-11):** a long account of how the search was done. The maintainer only needs "no card found; README table lacks it".
- **"Receipts I matched" (lines 35-41):** it confirms nothing is wrong, so there is nothing to act on. One line would do.
- **The table rows marked "Correct" (about 7 rows):** they could be folded into one line ("8 claims verified at :86-123, :173-180") so the 4 rows that need action stand out.
- **The symbols list in the one-line card:** it lists every function, which is more than a card needs.

VERDICT: 3 fix
