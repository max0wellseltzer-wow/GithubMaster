The note's links to files beside it work. Six of its claims or links do not match the repo. Section 9 points to working files (`closing/`, `leak/`) as if they sat beside the note, but they are not in this folder. Two paths in the GithubMaster repo have moved. The doctor finding is now out of date. One tag used in the note is missing from its legend. Where the parent note repeats this text, I name it below. I did not edit it, because the request was about this file only.

## Links checked

| Target in the note | Result |
|---|---|
| `REF.md` (line 13) | exists: `…/REF.md:1` |
| `X1.md` to `X4.md` (line 95) | all four exist: `X1.md:1`, `X2.md:1`, `X3.md:1`, `X4.md:1` |
| `loadout/kits/plugins/plugins.lean/install.py:10-12` (line 56) | **broken.** It is now `loadout/kits/limit/plugins/plugins.lean/install.py`. Its lines 10-11 hold the rule word for word; line 12 is the exception for this piece. |
| `STACKS.md` (line 82) | not at the root. "about 4 bytes to a token" is at `workshop/bench/STACKS.md:7`, so the claim still holds. |
| `PIECES.md` (line 158) | not at the root. It is `workshop/maps/PIECES.md` (`README.md:124`). |
| `closing/` (246), `closing/hook_floor.py` (301), `closing/harness-tests-on-windows.patch` (303, 328) | **broken here.** Neither `closing/hook_floor.py` nor `closing/harness-tests-on-windows.patch` is in this folder. The parent note says the evidence is in `C:\SLOPprotocols\FromGithubMaster\mission2\closing\` and `leak\` (`…cross.md:107-108`). |
| `leak/winspawn.patch` (262, 303), `leak/REPORT_FOR_MSRC.md` (287) | **broken here** for the same reason. |
| `C:/SLOPprotocols/...`, `CROSS_BENCH_MISSION_1.md`, `C:/Autotrade...` | outside the repo. NOT CHECKED |

## Tags
- The legend at line 26 defines only `[me]`, `[agent]` and `[own]`. The note also uses `[referee]` / `[agent K1; referee]` at lines 103, 105, 107, 108 and 136. That tag matches the folder's own `REF.md` ("hostile referee", `REF.md:1`), so the fix is to add it to the legend.
- The other notes in the folder (`X1.md`, `REF.md`, `SHORTLIST.md`, `MISSION_STATE.md`) carry no tags or frontmatter. The parent note uses the same `[me]` meaning (`…cross.md:59`). Nothing else needs changing.

## Repeated text
In each case the parent note `2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md` repeats this file, which is the original.
- Line 33 / section 5 table (deny entries per checkout) ≈ `…cross.md:35-39`
- Line 56 (Max's rule, same old path) ≈ `…cross.md:44-46`
- Lines 157-159 (doctor report) ≈ `…cross.md:93-95`, almost word for word
- Section 9.3 ≈ `…cross.md:106-119`
- Line 45-46 "from several of them" repeats `SHORTLIST.md:3-4`, which is its source.

The parent note has the same old plugins path and the same out-of-date doctor line. If you want those fixed too, that is a separate edit.

## Claims that no longer match
- **Lines 10-11:** "in the session scratchpad, not in a repo". The file is now in this vault (`VAULT.md:16`) and was committed on master as `74441a7` (`…cross.md:90, 96`).
- **Lines 157-159:** both `starts/prototype/prototype.base` and `guards/rebuild/rebuild.notice` are now listed in `workshop/maps/PIECES.md:10` and `:36`. I did not check whether `gate-sent-back.json` and `notice-ledger.jsonl` are still untracked: NOT CHECKED.
- **Line 33 ("724") vs line 257 ("738"):** this is not stale. The 738 counts both worktrees at 14. Section 9 says it overrides earlier sections (line 4), so I left it alone.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md
@@ -2,13 +2,15 @@
 
 **Closed 2026-11-18.** Section 9 says what was done about every finding and how each of the ten questions
 was closed. Where it differs from sections 1 to 8, section 9 is the later word. This file and its working
-files now live in `C:/SLOPprotocols/FromGithubMaster/mission2/`. Max sent the report to Microsoft the
-same day, submission VULN-269242 (9.3, question 4). Nothing here waits on anyone.
+files now live in `C:/SLOPprotocols/FromGithubMaster/mission2/` and, without `closing/` and `leak/`, in
+this GithubMaster vault folder. Max sent the report to Microsoft the same day, submission VULN-269242
+(9.3, question 4). Nothing here waits on anyone.
 
 Draft for discussion, run under `C:/SLOPprotocols/CROSS_BENCH_PROTOCOL.md`. Nothing is installed, wired
 or committed and no repo or settings file was changed. One thing was changed on Max's word: 23 leftover
-files holding his environment variables were deleted (section 5). This file and its working files are in
-the session scratchpad, not in a repo.
+files holding his environment variables were deleted (section 5). This file and its working files were
+written in the session scratchpad; Max later committed them to GithubMaster's `perm handoffs` vault
+(`74441a7`).
 
 This is the second version. A hostile referee (`REF.md`) failed the first version's headline and its
 timing evidence; section 6 lists what it overturned.
@@ -24,7 +26,8 @@
 ```
 
 Tags: **[me]** checked by the lead session itself; **[agent]** reported by one agent and not re-checked;
-**[own]** a tool's claim about itself. Bytes are bytes, not tokens, unless a line says tokens.
+**[own]** a tool's claim about itself; **[referee]** re-derived by the hostile referee (`REF.md`).
+Bytes are bytes, not tokens, unless a line says tokens.
 
 ## 1. The result
 
@@ -53,7 +56,7 @@
    depending on the fit, from only 3 messages [me]. What megacave gives the children is two properties,
    not its register: it is hidden until called, and its text says "Token savings are small and noisy;
    never claim them."
-5. **Max's rule** (as worded in `loadout/kits/plugins/plugins.lean/install.py:10-12` [me]): a plugin stays
+5. **Max's rule** (as worded in `loadout/kits/limit/plugins/plugins.lean/install.py:10-11` [me]): a plugin stays
    on unless it gets in the way of a GithubMaster piece, and its token cost is never by itself a reason to
    switch it off. Nothing below switches a plugin off. Two of the questions change a plugin's setting;
    each says what capability that removes.
@@ -79,7 +82,7 @@
 starts a shell and then python [agent S02, O02].
 
 Side finding of gate 1: 0.362 tokens per byte is 2.76 bytes per token. GithubMaster's bench assumes "about
-4 bytes to a token" (`STACKS.md`). If input text tokenizes like this output text, the bench undercounts
+4 bytes to a token" (`workshop/bench/STACKS.md:7`). If input text tokenizes like this output text, the bench undercounts
 tokens by about 31%. Not checked on input text.
 
 ## 3. The 162 pairs
@@ -155,8 +158,10 @@
   system text [agent K1, one reading]. That is the largest thing nobody in this mission measured.
 - **GithubMaster's doctor** reported, at this session's two resumes: `starts/prototype/prototype.base` and
-  `guards/rebuild/rebuild.notice` on disk and not in `PIECES.md`; `gate-sent-back.json` and
-  `notice-ledger.jsonl` untracked at the root. Not this session's doing; not touched.
+  `guards/rebuild/rebuild.notice` on disk and not in `workshop/maps/PIECES.md`; `gate-sent-back.json` and
+  `notice-ledger.jsonl` untracked at the root. Not this session's doing; not touched. Since then both
+  pieces are listed in `workshop/maps/PIECES.md` (rows `starts/prototype/prototype.base` and
+  `guards/rebuild/rebuild.notice`).
 
 ## 6. Errata of this session (incident first)
 
@@ -243,7 +248,8 @@
 ## 9. Closed, 2026-11-18
 
 Session `a8846eb3`, the day after the mission. Everything here was done on Max's word and checked by the
-session itself [me] unless a line says otherwise. The scripts and logs behind each number are in `closing/`.
+session itself [me] unless a line says otherwise. The scripts and logs behind each number are in
+`C:/SLOPprotocols/FromGithubMaster/mission2/closing/`; `closing/` and `leak/` below are paths there, not in this vault.
 
 Max's words: "Yes, protect them". "Yes, give them back". "yes give everything back". "Yes, set it up".
 "close out all that is open, close out ALL gaps, and close the remaining loopholes tightly shut."
```

The last hunk handles every later `closing/…` and `leak/…` path (lines 262, 287, 301, 303, 328) with one rule, so those lines stay as they are. If you'd rather have each path written out in full, I can expand the diff.
