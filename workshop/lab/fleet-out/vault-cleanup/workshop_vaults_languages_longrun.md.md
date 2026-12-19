# Tidy-up of `workshop/vaults/languages/longrun.md`

**Read this before applying anything.** The folder's `VAULT.md` says pages here are not edited by hand: "Nobody edits a page here by hand: a new version is copied in whole from the account" (workshop/vaults/languages/VAULT.md:7). `skills.lang` also copies the page byte for byte into `.claude/skills/longrun/SKILL.md` (loadout/kits/limit/skills/skills.lang/install.py:40). Its selftest checks two things: that each copy is identical to its vault page, and that `name: "longrun"` appears in the first 200 characters (install.py:52-55). The diff below keeps the front matter unchanged, so the selftest still passes. But by the vault's own rule, the right way to apply it is to edit Max's claude.ai account skill and copy it back in whole.

## Broken links
The note has no wiki or markdown links. The only references to paths are to `scripts/focus.py`:
- **Broken:** `scripts/focus.py` (longrun.md:17, :18). It doesn't exist next to the note (`workshop/vaults/languages/scripts/focus.py`: file does not exist) or at the repo root (`/scripts/focus.py`: file does not exist). The installer copies only `SKILL.md` (install.py:38-40), so a repo that installs the skill never gets `scripts/focus.py` either. The script exists only as the code block at longrun.md:54-181. The fallback at longrun.md:53 covers this, but the instructions at :17-18 don't mention it.

## Tags
- None of the 8 pages in the folder has a `tags:` field. Every front matter is only `name` + `description`: sutra.md:1-4, sutra-glyph.md:1-4, ops-lean.md:1-4, indra.md:1-4, indra-corpus.md:1-4, braid.md:1-4, receipt-cage.md:1-4. longrun.md:1-4 follows the same pattern, so there is nothing to fix.
- Inline evidence tags: longrun uses `[M]/[D]/[U]` and defines them (longrun.md:7). ops-lean uses `tested/docs/untested` and defines them (ops-lean.md:8). Each page defines its own, so this isn't a fault.

## Text that repeats another note
| longrun.md | Repeats | Note |
|---|---|---|
| :43-50 Handoff template | **ops-lean.md:92-99** (Handbrief template) | Same six fields with small wording differences ("Changed this session" vs "Changed", "Do not redo" text). Two copies can drift apart, so the diff replaces this one with a pointer. |
| :10-11 one task, seal, batch questions | ops-lean.md:36-40 (rollcost, seal, onetask, batchask) | |
| :14 quote or NOT IN CONTEXT, 0/36 | ops-lean.md:58 (quoteor) | |
| :21 core, 15% repeated; :23 patches 138 vs 16.4k | ops-lean.md:43-47, :50 (core, patchsave, heldout) | |
| :22 one map, 31→26/36 | ops-lean.md:57 (onemap) | |
| :27-30 chart+summary, tables, screenshots | ops-lean.md:62-65 (chartsum, gridimg, headonce, cropshot) | |
| :34 prefix order, 0.05x, -83% | ops-lean.md:59 (fixfront) | |
| :39 >=6 one-way disagreements | ops-lean.md:78 (sameq) | |

I left everything except the template in place. ops-lean holds these as one-line terms and longrun holds the full rules. Also, `lean-lang` installs both pages (lean-lang.json:17), but `--skill longrun` alone would not (install.py:3).

## Claims that no longer match
- **Numbers that disagree between pages (not fixed, can't tell which is current):**
  - longrun says the answer was in context for 33/36 questions at ~1.1k tokens and 34/36 at ~2.6k (longrun.md:17, :58).
  - ops-lean says 32/36 at 1k and 34/36 at 2.5k, with "default budget 2.5k" (ops-lean.md:54).
  - The code's default budget is 1000 (longrun.md:171), which matches longrun and contradicts ops-lean.
- **Matches the repo:**
  - The `-q`/`--outdir` filename (:64 ↔ :177).
  - The cap of 4 correction lines (:60 ↔ :167).
  - `#` comment lines (:64 ↔ :173).
  - VAULT.md's summary row (VAULT.md:16 ↔ longrun.md:17).
- **NOT CHECKED:**
  - "cache read 0.05x on Opus 5.5 [D]" (longrun.md:34). No Anthropic docs in the repo to check against.
  - "19 skill listings cost ~3.9k tokens" (:35). Nothing in the repo measures this; install.py:10-11 only gives about 2,200 bytes for the eight descriptions, which is a different quantity.
  - "the project README names them" (:18). I read README.md:1-222 of 382, and that part doesn't name memory files; the rest is unread.

## Diff
```diff
--- a/workshop/vaults/languages/longrun.md
+++ b/workshop/vaults/languages/longrun.md
@@ -16,4 +16,4 @@
 ## 2 Big sources and memory: never attach everything
-- Keep sources whole on disk. Per question, build a fresh small context with `scripts/focus.py` (section search, verbatim text): answer key in context 33/36 at ~1.1k real tokens, 34/36 at ~2.6k; the full 88.6k-token memory scored 33/36 with readers [M]. It appends any "old -> new" correction line whose old value appears in a picked passage: +5 of 78 questions at equal tokens, 5:0 [M]. Needs file access (Claude Code, agents). In a plain chat, attach only the core
-- Quick start for questions: put one question per line in q.txt, run `python3 scripts/focus.py <docs folder> <memory or notes files> -Q q.txt --outdir ctx/`, read each ctx/qNNN.md and answer from it. Search the raw sources and the memory files together (the project README names them; core = the small always-loaded file, full memory = the big one)
+- Keep sources whole on disk. Per question, build a fresh small context with `focus.py` (written from the last section of this page; section search, verbatim text): answer key in context 33/36 at ~1.1k real tokens, 34/36 at ~2.6k; the full 88.6k-token memory scored 33/36 with readers [M]. It appends any "old -> new" correction line whose old value appears in a picked passage: +5 of 78 questions at equal tokens, 5:0 [M]. Needs file access (Claude Code, agents). In a plain chat, attach only the core
+- Quick start for questions: put one question per line in q.txt, run `python3 focus.py <docs folder> <memory or notes files> -Q q.txt --outdir ctx/`, read each ctx/qNNN.md and answer from it. Search the raw sources and the memory files together (the project README names them; core = the small always-loaded file, full memory = the big one)
 - NOT IN CONTEXT ladder - also use it when the quoted line only half-answers (a range, a bound, an older value, a different quantity) - in order: (1) rerun that question at `--budget 2500` (answer in context 72/78 at ~1.1k, 76/78 at ~2.6k [M]); (2) rerun with the source's own words: exact numbers, symbols, names, file ids you already saw; (3) grep the folder for the key number or term and read only the hit lines; (4) answer NOT IN CONTEXT and list what was searched. Never fill the gap from memory
@@ -41,13 +41,6 @@
 ## Handoff brief (<=600 tokens)
 Save it as HANDOFF.md in the project folder (overwrite; it is the one authoritative resume point) and paste it in the reply. Update it at each decision during the session, not only at the end, so early decisions survive. 600 tokens is about 1,200 characters of dense markdown (measured ~1.9-2 characters per real token); check with count_tokens when a key is available. The next chat starts with: attach or read HANDOFF.md, then the core, nothing else until a question needs it. Put unfinished answers under Open with what was already searched.
-```
-L0: <project in one line>
-Now: <current state, decisions with reasons>
-Changed this session: <X was Y because Z>
-Open: <the one next gate + what closes it>
-Files: <where things are; which file is authoritative>
-Do not redo: <tried and failed, with the reason>
-```
+Template: the ops-lean skill's "Handbrief template (seal)" (fields L0, Now, Changed, Open, Files, Do not redo); one copy, so the two cannot drift.
 
-## scripts/focus.py
+## focus.py
 Write this to `focus.py` and run it (if scripts/focus.py already exists, run that and skip reading this).
```

If `longrun` might be installed without `ops-lean` (`--skill longrun` alone), drop the second hunk and keep the template here. The pointer only works when both skills are installed.
