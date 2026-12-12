## Review of `workshop/vaults/languages/indra.md`

I found two places where the note disagrees with the repo and one block that copies `sutra.md`. Links and tags need no changes. I couldn't list the folder (reading it returned `EISDIR`), so I only compared against the four notes I found by guessing their names: `sutra.md`, `sutra-glyph.md`, `indra-corpus.md`, `longrun.md`. Any other notes in the folder were NOT CHECKED.

### Broken links
None. The note has no markdown or wiki links, only references to other skills by name, and each of those has a file in the same folder:
- "the sutra skill" (indra.md:8) and "never-compress list from sutra" (indra.md:27) point to `sutra.md`, which exists and has the list at sutra.md:33-39.
- "sutra-glyph" (indra.md:17, :39) points to `sutra-glyph.md`, which exists.
- "the indra-corpus skill" (indra.md:33) points to `indra-corpus.md`, which exists.

### Tags
No change needed. The note has no tags. Its frontmatter has only `name` and `description` (indra.md:1-4), which is the same as sutra.md:1-4, sutra-glyph.md:1-4, indra-corpus.md:1-4 and longrun.md:1-4.

### Text that repeats another note
- **indra.md:25** (coin a term once with a familiar synonym) says the same thing as **sutra.md:27**, nearly word for word.
- **indra.md:26** (names and ids must not be one character apart, with the "Ironmead" vs "Ironmead S" example) repeats **sutra.md:28**. The same example is also in **sutra-glyph.md:23**.
- indra.md:27 already says "never-compress list from sutra applies". The fix merges lines 25-26 into that pointer instead of copying them.
- indra.md:32 (digest result, 19/36) overlaps **indra-corpus.md:31** and **longrun.md:21**. It stays, but its number is corrected below.

### Claims that no longer match the repo
1. **indra.md:32** says "core without digest 8/36 held-out questions". The source note **indra-corpus.md:31** says "without it a 6.4k core scored 9/36 on held-out questions (corrected key)". The fix uses the corrected-key figure. The "19/36 strict, ~24/36 hand-checked" part matches indra-corpus.md:31.
2. **indra.md:39** says to render large L2 with sutra-glyph. But indra.md:8 says memory is written in sutra, and **sutra-glyph.md:29** says "never image terse shorthand (sutra) at small px: decision flipped in test". The fix adds that warning.

### NOT CHECKED
I couldn't find any test files to confirm these numbers. `experiments/beyond_text` (cited at sutra-glyph.md:33) does not exist at the repo root, and I didn't search elsewhere.
- "tested at 9k and 43k tokens, 42/42" (indra.md:29)
- "5 of 13" (indra.md:31)
- "15-30%" (indra.md:37)
- "3.7k text + 9.2k image" (indra.md:39)
- "+20-40 pts" (indra.md:24)
- LongMemEval (indra.md:18)
- "Anthropic docs" (indra.md:42)

### Diff
```diff
--- a/workshop/vaults/languages/indra.md
+++ b/workshop/vaults/languages/indra.md
@@ -22,9 +22,7 @@
 - every decision and rule keeps its because. The why is what lets a later session apply it to new cases
 - absolute dates only ("Jan 15", not "next week")
 - note when/where a fact came from when it may be questioned: `(src: Nov 5 call w/ Lise)`. Storing how a fact was learned raised update/time questions +20-40 pts in one 2026 study
-- coin a term once in L1 with a familiar synonym (`term: drift = scope creep`) and reuse it; prefer names the reader already knows
-- names and ids must look unlike each other: no two ids or names one character apart (tested: "Ironmead" vs "Ironmead S" caused a wrong answer). Like codewords, distance prevents confusion
-- never-compress list from sutra applies: negation in words, decisions stated outright, numbers with baseline, code and paths verbatim
+- sutra rules apply: coin terms once in L1 with a synonym; no two ids or names one character apart; never-compress list (negation in words, decisions stated outright, numbers with baseline, code and paths verbatim). See the sutra skill
 
 ## Big memories: codebook form (tested at 9k and 43k tokens, 42/42 recall)
 Define once, point many times; keep names far apart.
 - L1 holds the CURRENT state of every item as one `|` table (header names columns). Current values must be always-loaded: moving them to L2 cost 5 of 13 current-value answers in tests
-- memory built from many documents: L1 also holds one digest line per document (`[dNNN] name: key result + number (status)`). Tested on a real 627k-token corpus: core without digest 8/36 held-out questions, with digest 19/36 strict (~24 hand-checked)
+- memory built from many documents: L1 also holds one digest line per document (`[dNNN] name: key result + number (status)`). Tested on a real 627k-token corpus: core without digest 9/36 held-out questions (corrected key), with digest 19/36 strict (~24 hand-checked)
 - for a whole corpus of files, use the indra-corpus skill
@@ -36,7 +34,7 @@
 - no commentary, alerts or derived stats unless asked (they bloated agent-written memories by 15-30%); a computed count the user needs goes in L1 with an as-of date
 - drop no-decision noise (syncs, chit-chat); note its existence in one L3 line
-- large L2: render with sutra-glyph and keep L0/L1 as text. Tested: 3.7k text + 9.2k image tokens answered all 42 Qs that a 42.7k raw log answered
+- large L2: render with sutra-glyph and keep L0/L1 as text; never image sutra-terse lines at small px (a decision flipped in test, see sutra-glyph limits). Tested: 3.7k text + 9.2k image tokens answered all 42 Qs that a 42.7k raw log answered
 
 ## Update, don't append
```

Merging lines 25-26 into a pointer drops the "prefer names the reader already knows" wording and the codeword analogy. If you want to keep those details in this note, leave indra.md:25-26 as they are and apply only the two number and warning fixes.
