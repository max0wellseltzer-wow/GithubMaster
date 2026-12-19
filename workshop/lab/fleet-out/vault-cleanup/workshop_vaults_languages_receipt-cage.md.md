# Review of `workshop/vaults/languages/receipt-cage.md`

The note has no broken internal links and no tag mismatch. The main issue is that part of its BRAID-25 block copies `braid.md`, so the diff adds a link to that note. I couldn't list the folder (`Read` on the directory returned EISDIR), so I only compared it with sibling notes I could guess and open.

## Broken links

The note has no wiki-links or relative links to files. Its only targets are outside the repo:

| Target | Where | Status |
|---|---|---|
| `https://claude.ai/artifact/KNF8Tj9mjYx7EYZ26a5vB3` ("BRAID Playground") | receipt-cage.md:14 | Outside the repo, NOT CHECKED. `braid.md:103` also mentions a "BRAID Playground" artifact, but gives no URL. |
| `cage.txt` inside that artifact | receipt-cage.md:14 | NOT CHECKED. There is no `workshop/vaults/languages/cage.txt` in the repo (the read failed). |
| `cage.py` | receipt-cage.md:14–21 | There is no `workshop/vaults/languages/cage.py`. That's consistent with the note, which says to fetch the script or write it. |
| "Max's own code-cage skill" | receipt-cage.md:8 | There is no `workshop/vaults/languages/code-cage.md`. I didn't check other locations. |
| arXiv 2603.10060 "Tool Receipts" | receipt-cage.md:70 | Outside the repo, NOT CHECKED. |

## Tags

The note has no `tags:` field. Its frontmatter has only `name` and `description` (receipt-cage.md:1–4). The one sibling I could open, `braid.md:1–4`, has the same two fields. So there's no mismatch with that note. I couldn't check other notes in the folder (`lex.md`, `ops.md` and `README.md` don't exist, and I couldn't list the directory).

## Text that repeats another note: `braid.md`

- receipt-cage.md:30 is the same as braid.md:16 apart from the version label ("BRAID-25" vs "BRAID v2.3 core").
- receipt-cage.md:31 is a shortened copy of braid.md:17 plus braid.md:41 (`none`).
- receipt-cage.md:33 condenses braid.md:32–34 (`was`, `dead`, `clash`).
- receipt-cage.md:34 repeats braid.md:18, with `gate`/`once`/`beyond` from braid.md:35, 40 and 67.
- receipt-cage.md:36 is the first clause of braid.md:24.
- receipt-cage.md:37 repeats braid.md:22–23 ("x not" = not x; numbers and names stay exact).

I kept the block because the skill should work on its own and the checker depends on those exact words. The diff adds a link to `braid.md` so the two notes don't drift apart without anyone noticing.

## Claims compared with the repo

- **"Words cut from full BRAID" (line 41):** every listed word is defined in braid.md:
  - `felt` 17, `spur`/`helix`/`twist` 20, `mid` 22, `more` 23, `mine yours ours` 39, `wow` 42, `thanks` 59/72, `hold` 66, `willing` 68, `enough` 74, `vow` 76, `mend` 77, `oops` 83, `yay` 84, `hmm` 85, `meh` 86, `near`/`far` 88.

  So the list is accurate. The note just doesn't say which version "full BRAID" means. braid.md:6 says v2.3.
- **Untested words:** braid.md:8 says the v2.3 words (`once`, `none`, ...) are "NOT tested yet". BRAID-25 relies on `once` and `none` (lines 31, 34) but doesn't say this. The diff adds a note.
- **Dates, figures and results** (2026-11-20, the 87%/67% results from 1,650 claims, "research read that day"): nothing in the repo backs or contradicts these. NOT CHECKED.

## Diff

```diff
--- a/workshop/vaults/languages/receipt-cage.md
+++ b/workshop/vaults/languages/receipt-cage.md
@@ -24,6 +24,8 @@
 7. After the checked report, give the same content in plain words for the user.
 
 ## BRAID-25: the only special words allowed
+
+BRAID-25 is a cut-down form of BRAID v2.3 (see [[braid]]). The block below repeats the core and AI-pack lines from that note on purpose, so this skill works on its own. If you change them there, update them here too. Note: `none` and `once` are v2.3 words, which [[braid]] lists as not yet tested.
 
 ```
 BRAID-25 (the cage form). Line = SEEN / UNSEEN / PATH   (optional 4th part: for <who>)
@@ -38,7 +40,7 @@
 a receipted claim may not contain "not" (say what you found, or use none). word your claim with the words and numbers that are in the log entry, so the script can mark it QUOTED
 ```
 
-Words cut from full BRAID and refused here: felt hold spur helix twist willing vow mend mine yours ours enough more thanks yay hmm oops wow meh mid near far.
+Words cut from full BRAID (v2.3, see [[braid]]) and refused here: felt hold spur helix twist willing vow mend mine yours ours enough more thanks yay hmm oops wow meh mid near far.
 
 ## Spec of cage.py (if it must be rewritten)
 
```

The diff uses a `[[braid]]` wiki-link because `braid.md` is in the same folder. If this vault uses relative markdown links instead, change it to `[braid](braid.md)`. I didn't confirm the vault's link style because I couldn't open any other note that has links.
