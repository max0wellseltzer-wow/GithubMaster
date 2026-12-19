The note needs almost no fixing, and the folder's own rule says it should not be edited by hand. `workshop/vaults/languages/VAULT.md:7` says: "Nobody edits a page here by hand: a new version is copied in whole from the account." So the diff below is optional. The proper fix is to change the BRAID skill in Max's claude.ai account and copy it in again.

## Broken links

- `braid.md` has no markdown links or file paths, so no link is broken.
- The section "Where the rest lives" (`braid.md:102-103`) names two artifacts but gives no address:
  - "BRAID v1: A Crossbred Language" and "BRAID Playground" both exist. `VAULT.md:52-53` lists them with claude.ai links, and with the folders `braid-v1/` and `braid-playground/` in the brain repo.
  - Neither artifact is in this repo. I tried a few likely copies under `workshop/archived/brain/` and none exist, but I could not list folders, so I can't rule out a copy elsewhere.
- What the two artifacts hold is NOT CHECKED: the tabs named at `braid.md:102`, and the "small memory core of all six language docs" at `braid.md:103`. I can't read claude.ai artifacts from here.

## Tags

There is nothing to fix. No page in the folder has a `tags:` field. Every page I opened has the same front matter as `braid.md:1-4`: just `name` and `description`. That includes `sutra.md:1-4`, `indra.md:1-4`, `longrun.md:1-4`, `ops-lean.md:1-4`, `receipt-cage.md:1-4`, `sutra-glyph.md:1-4` and `indra-corpus.md:1-4`. Adding tags would make this page the odd one out. The front matter must also keep `name: "braid"` in its first 200 bytes, because the installer's self-test checks for it (`loadout/kits/limit/skills/skills.lang/install.py:54-55`).

## Text that repeats another note

- **`receipt-cage.md:29-38`** (the BRAID-25 block) repeats `braid.md` almost word for word in several places:
  - `braid.md:16` matches `receipt-cage.md:30`, the line defining a SEEN thing.
  - The proof words at `braid.md:17` mostly match `receipt-cage.md:31`.
  - The `was`, `dead` and `clash` words at `braid.md:32-34` match `receipt-cage.md:33`.
  - The reply rule at `braid.md:24` matches `receipt-cage.md:36`.
- I would leave this alone. BRAID-25 is meant as a cut-down form with its own list of refused words (`receipt-cage.md:41`). Each page is also installed as its own skill (`install.py:37-40`), so a pointer from one page to the other would break whichever skill is installed alone.
- Within the note itself, `yes` is defined in three places: `braid.md:35`, `:43` and `:55`. They agree, so this is overlap rather than a mistake.

## Claims checked against the repo

- **The page is copied into repos as a skill.** `install.py:38-40` copies it byte for byte to `.claude/skills/braid/SKILL.md`. Any edit here changes what every installed repo gets on its next install.
- **BRAID saves no tokens.** `VAULT.md:20` says "saves nothing; it marks proof". The note never claims it saves tokens, so this agrees.
- **BRAID is one of the eight languages.** `loadout/stacks/languages.txt:1-2` and `install.py:6` both list it. This agrees.
- **NOT CHECKED:**
  - The test status at `braid.md:8` (v2.2 tested on 2026-11-20, v2.3 untested, no human tested). There is no test record in this repo for it.
  - The open gates at `braid.md:104`.

## Diff (optional)

If you edit by hand anyway, this only adds the artifact addresses from `VAULT.md:52-53` and says where the copies are kept:

```diff
--- a/workshop/vaults/languages/braid.md
+++ b/workshop/vaults/languages/braid.md
@@ -99,6 +99,7 @@
 
 ## Where the rest lives
 
-- Doc: "BRAID v1: A Crossbred Language" (tabs: v2.2 rules, 16 prompts, cycles, uses, goofy round).
-- Page: "BRAID Playground" artifact: checks a line and explains it; also holds the small memory core of all six language docs (LEX, LEX-C, LEX-H, OPS, Three Unparaphrasable Languages, BRAID).
+- Doc: "BRAID v1: A Crossbred Language" (https://claude.ai/artifact/UvwQJa5b4Sp2BzAD1TJ4DZ) (tabs: v2.2 rules, 16 prompts, cycles, uses, goofy round).
+- Page: "BRAID Playground" artifact (https://claude.ai/artifact/KNF8Tj9mjYx7EYZ26a5vB3): checks a line and explains it; also holds the small memory core of all six language docs (LEX, LEX-C, LEX-H, OPS, Three Unparaphrasable Languages, BRAID).
+- Copies of both: repo max0wellseltzer-wow/brain, folder brain/library/cowork-2026-11-24/ (braid-v1/, braid-playground/).
 - Open gates: test v2.3 words with fresh readers; test with real people.
```

This change goes into every repo's installed BRAID skill the next time `skills.lang` runs. If the account copy isn't changed to match, the next copy from the account will overwrite this edit.
