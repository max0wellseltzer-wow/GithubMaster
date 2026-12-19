The note has one claim that no longer matches the repo, at line 48. Its links and tags are fine. However, this folder says its pages must not be edited by hand. `workshop/vaults/languages/VAULT.md:7`: "Nobody edits a page here by hand: a new version is copied in whole from the account." `VAULT.md:3` says the pages are kept "word for word as his claude.ai account holds them." So the diff below is better made in the claude.ai account version and then copied in whole, not applied here.

## Broken links
- The note has no wikilinks or markdown links (`sutra.md:1-54`).
- The one cross-reference is "the sutra-glyph skill" (`sutra.md:48`). Its target `workshop/vaults/languages/sutra-glyph.md` exists (`sutra-glyph.md:2`). Not broken.

## Tags
- `sutra.md` has no tags, only `name` and `description` frontmatter (`sutra.md:1-4`).
- The other notes in the folder that I read have the same frontmatter shape and no tags: `sutra-glyph.md:1-4`, `indra.md:1-4`, `indra-corpus.md:1-4`, `longrun.md:1-4`, `ops-lean.md:1-4`. Nothing to fix.
- `braid.md` and `receipt-cage.md` are listed in `VAULT.md:20-21` but I did not open them: NOT CHECKED.

## Text that repeats another note
- **The "Ironmead" rule** (`sutra.md:28`) is in two other notes: `indra.md:26` and `sutra-glyph.md:23`. Both use the same "Ironmead" vs "Ironmead S" example.
- **The coin-a-term rule** (`sutra.md:27`) is almost word for word in `indra.md:25`, including the same `term: drift = scope creep` example.
- **The "Never compress" list** (`sutra.md:33-39`): `indra.md:27` points to it instead of copying it, which is fine. `ops-lean.md:71` has a one-line summary of the whole note.
- I suggest no removal. Each page is a separate skill that loads by itself (`VAULT.md:36`), so these copies keep each skill complete, and `sutra.md` looks like the original that `indra.md:27` refers to. If you want only one copy, cut it from `indra.md` and `sutra-glyph.md`, not from here.

## Claims that no longer match the repo
1. **`sutra.md:48` says sutra-glyph gives "~2.5-5x fewer tokens".** The sutra-glyph note says "~2.5-55x fewer tokens" (`sutra-glyph.md:3`). It also reports 8.8x in real Claude tokens for a table (`sutra-glyph.md:26`) and 61x for a chart (`sutra-glyph.md:34`). `VAULT.md:15` repeats "2.5 to 55 times". The "5x" upper limit is out of date (it may be a typo for 55).
2. **"~38% fewer real Claude tokens"** (`sutra.md:3`) matches `ops-lean.md:71` and `VAULT.md:14`. But `VAULT.md:14` calls it "Its author's own number (not measured here)". It is not wrong, just not measured in this repo.
3. **The "CAVEWOMAN 2026" result** (`sutra.md:22`, accuracy falling from 90% to 74%): NOT CHECKED. I found no source for it in the repo.
4. **"/sutra" as a repo skill** matches `README.md:169` (lean-lang includes sutra) and `VAULT.md:33-36`.

## Diff
```diff
--- a/workshop/vaults/languages/sutra.md
+++ b/workshop/vaults/languages/sutra.md
@@ -45,7 +45,7 @@
 Rewrite in sutra; keep original as `<name>.orig.<ext>`; report tokens before/after.
 
 ## Long reference text
-User wants to send a long document or data dump cheaply -> use the sutra-glyph skill (render as image, ~2.5-5x fewer tokens).
+User wants to send a long document or data dump cheaply -> use the sutra-glyph skill (render as image or chart, ~2.5-55x fewer tokens; not for digit-exact reading).
 
 ## Example
 EN: "Option A is about $2,000 cheaper upfront but needs $300 a month of maintenance, so it costs more than B after about 7 months. We'll use it at least 2 years, so B is better, unless next quarter's cash flow is the main constraint."
```

The added "not for digit-exact reading" comes from `VAULT.md:15` ("never for digit-exact reading"). `sutra-glyph.md:28` and `:36` show digits fail first when images are dense.
