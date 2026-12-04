The note has no broken links, but it does have three internal repeats, a large overlap with `longrun.md`, and one `focuspack` claim that disagrees with the repo's own `focus.py`.

**Before you apply anything:** the folder's own page says pages here are not edited by hand: "Nobody edits a page here by hand: a new version is copied in whole from the account" (`workshop/vaults/languages/VAULT.md:7`). They are copies of Max's claude.ai pages, "word for word" (`VAULT.md:3`). So the diff below is safest made in the account page and then copied in again. Applying it directly would make this copy different from the account.

## Broken links
- **None to check.** The note has no markdown links, wiki links or file paths (lines 1–111). Names like `pathref` and `focuspack` are terms it defines itself, not links.
- **One unexplained reference.** "the ~300-token micro pack" (`ops-lean.md:26`) and "paste the micro pack" (`:27`) point to something that is not defined in this note or in `VAULT.md`. Where it actually lives: NOT CHECKED. I can't list folders, and its file name isn't given anywhere I read.

## Tags
- **Front matter matches.** Like `sutra.md:1-4`, `longrun.md:1-4` and `indra.md:1-4`, it has only `name` and `description`. None of the notes I read has a `tags:` field.
- **Evidence labels differ.** This note marks evidence as `tested/docs/math/untested` (`ops-lean.md:8`). `longrun.md:7` uses `[M]/[D]/[U]`, and `sutra.md` and `indra.md` use none. Changing the labels would mean rewriting the whole Terms block, so I flag it and leave it unchanged.
- **The note contradicts its own label list.** `tagall` (`ops-lean.md:77`) lists only "tested/docs/untested", but the note also uses `math` (`:8`, `:81`, `:87`). The diff fixes this.
- The other notes in the folder (`sutra-glyph.md`, `indra-corpus.md`, `braid.md`, `receipt-cage.md`, listed at `VAULT.md:15-21`): NOT CHECKED.

## Text that repeats

**Within the note:**
- `:30` repeats `:28` (34x at 1.5k startup). `:103` repeats it a third time.
- The BOOT/`bootcap` line (`:80-81`) repeats `:22-25`.
- The BRIDGE/`bridge` line (`:83-84`) repeats `:14-17`.

**Repeats `longrun.md`:**
- The handbrief template `:92-99` matches `longrun.md:43-50` line for line; only two slot labels differ.
- `seal`/`onetask`/`batchask` match `longrun.md:10-11`.
- `quoteor` matches `:14`; `focuspack` matches `:17`; `core`/`coreline` match `:21`; `onemap` matches `:22`.
- `patchsave`/`heldout` match `:23` and `:39`.
- `chartsum`/`gridimg`/`headonce`/`cropshot` match `:27-30`; `fixfront` matches `:34`; `sameq` matches `:39`.

**Repeats `sutra.md`:**
- `sutra` (`:71`, "~38%") matches `sutra.md:3`.
- `deltaonly` (`:69`) matches `sutra.md:31`.
- Bridge `:15` overlaps `sutra.md:22` and `:42`.

I kept the template and the cross-note terms. The skills installer can install `ops-lean` on its own (`--skill <name> ...`, `VAULT.md:32`), so this page can't count on `longrun` being there. The diff removes only the repeats within the note.

## Claims that no longer match the repo
- **Budget default.** `focuspack` says "default budget 2.5k tok" (`:54`). The repo's `focus.py` defaults to `--budget 1000` (`longrun.md:171`), and 2500 is a rerun step, not the default (`longrun.md:19`).
- **Score at the small budget.** `focuspack` says "32/36 at 1k". `longrun.md:17` and its script's docstring (`longrun.md:58`, "corrected key") give 33/36 at about 1.1k.
- **"tested" is the author's testing, not this repo's.** The Nov 2026 date is consistent (`:8`), but `VAULT.md:23-25` and `lean-lang.json:39` say none of these numbers is a bench result in this repo yet. I left the labels as they are, because that caveat belongs to `VAULT.md`, which already states it.

## Diff

```diff
--- a/workshop/vaults/languages/ops-lean.md
+++ b/workshop/vaults/languages/ops-lean.md
@@ -27,4 +27,3 @@
 - Skill vs paste: unused, this skill costs only its ~50-token description. Invoked, it puts ~2.3k tokens into history, which is re-sent every later turn. For OPS-heavy chats, paste the micro pack instead of invoking the skill. For occasional use, let the skill load when needed.
 - Measured: cutting startup from ~3.5k to ~1.5k raised the combined saving from 26.8x to 34.3x.
 - Cheapest format: plain `term=definition` lines. No markdown bullets, no JSON.
-- In a reference project, startup at 1.5k gave a 34x combined saving; at 9.3k, only 16x.
@@ -53,3 +52,3 @@
 diskwhole | big sources | keep whole on disk; never attach all | tested
-focuspack | per question, files available | search disk, load top sections verbatim, default budget 2.5k tok: 34/36 at 2.5k > 33/36 w/ full 88.6k > 32/36 at 1k | tested
+focuspack | per question, files available | search disk, load top sections verbatim; use --budget 2500 (focus.py default 1000): 34/36 at ~2.6k > 33/36 w/ full 88.6k = 33/36 at ~1.1k | tested
 pathref | citing content | file + short stable section id, not pasted text | untested
@@ -76,11 +75,5 @@
 skeleton | long output | outline first, fill in stages; never one-shot | untested
-tagall | any claim | tag tested/docs/untested; upgrade only after measurement | untested
+tagall | any claim | tag tested/docs/math/untested; upgrade only after measurement | untested
 sameq | comparing methods | same questions; "better" needs >=6 one-way disagreements | tested
 
-BOOT
-bootcap | building session startup | startup target <=1.5k real tok, hard cap 9.3k; admit item only if needed most chats + missing it causes redo, else pathref | math
-
-BRIDGE
-bridge | reasoning / ambiguity / user talk / unsure term | compressed for storage+transfer; native language for reasoning, 2-reading lines, negation/numbers/decisions, first term use "term (gloss)"; to user plain words, no coined term unless user used it first | tested+untested
-
 COINING
```

Removing the BOOT and BRIDGE lines loses their `ev` labels (`math`; `tested+untested`). If you want to keep those labels, add them to the section headings at `:12` and `:20`.
