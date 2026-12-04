I made three fixes. The worst problem is that the note says none of these skills has been benched, but the repo's own test records show several have. There were no broken repo links and no tags to fix.

## Links (does each target exist?)

| Target in VAULT.md | Result |
|---|---|
| The 8 pages in the map table (`VAULT.md:14-21`) | All exist: each starts with `name:`/`description:` front matter (e.g. `sutra.md:1-4`, `receipt-cage.md:1-4`) |
| `loadout/kits/limit/skills/skills.lang` and its `install.py` (`:32`) | Exists. The command usage matches `install.py:3` |
| `loadout/stacks/languages.txt` (`:33`) | Exists. It lists the eight and points back to this note (`languages.txt:1-3`) |
| `loadout/applyGHM.py <repo> languages` (`:33`) | Matches the usage at `applyGHM.py:5` |
| `loadout/presets/use/lean-lang.json` (`:34`) | Exists. `presetGHM.py apply <preset> <repo>` matches `presetGHM.py:5` |
| `workshop/vaults/wayfinder/first-whole-preset/` (`:23`) | Exists (reading it fails because it is a directory). Listed at `wayfinder/VAULT.md:22` |
| Ticket 08 and ticket 13 files in that map | NOT CHECKED. I can't list the folder and could not guess the file names. `MAP.md:41-54` has no entry for 08 or 13 |
| The brain repo paths, the 29 claude.ai artifact links, and `<brain>/skill-library/librarian/find.py` (`:41-78`) | NOT CHECKED: they are outside this repo |

## Tags
VAULT.md has no front matter or tags. The other notes in the folder carry only skill front matter (`name`, `description`, e.g. `sutra.md:1-4`), not tags. `install.py:29` skips VAULT.md when it collects skills. Nothing to fix.

## Text that repeats another note
- `VAULT.md:25-26`: "Where Max's account skills are loaded too (a cloud session), a language is listed twice" repeats `loadout/kits/limit/skills/skills.lang/install.py:11-12` almost word for word. It is about installing, not about the map, so I cut it and point to install.py.
- `VAULT.md:4-5`: Max's quote also appears in `lean-lang.json:3`. I kept it because this note is where the quote is recorded.

## Claims that no longer match the repo
1. **`VAULT.md:24-25`, "no arm for these skills or for lean-lang has been run": out of date.**
   - lean-lang was one of the 38 entries in the clean contest (`first-whole-preset/TESTS.md:27`).
   - race-sutra, race-longrun and race-indra each have a round-1 score (`TESTS.md:21-22`).
   - Ticket 23 lists four results:
     - "the one needed skill installed | -57%, 12/12 right | `skills.lang --skill <name>`" (`23-every-saver-saved.md:57`)
     - "race-sutra -24% (3 runs)" (`:71`)
     - "sutra +53%, braid +81% $ per answered question" on replies Max reads (`:104`)
     - "indra-corpus core alone | 11/31 facts" (`:116`)
2. **`VAULT.md:19`, indra-corpus "none given": wrong.** `indra-corpus.md:8` gives its own numbers: "full memory 88.6k real Claude tokens answered 40/42 and ~35/36 ... the 16.4k-token always-loaded core answered ~24/36".
3. **Rows that match their pages:**
   - sutra about 38% (`sutra.md:3`)
   - sutra-glyph 2.5 to 55 times (`sutra-glyph.md:3`)
   - longrun 33/36 at about 1.1k, and 33/36 for the full 88.6k memory (`longrun.md:17`)
   - ops-lean about 3.5k to about 1.5k (`ops-lean.md:28`)
   - indra 3.7k text + 9.2k image answered all 42 (`indra.md:39`)
   - the four skills in the preset (`lean-lang.json:17`)
   - sutra-glyph's "8.8 times, 25 of 25": NOT CHECKED (I only read lines 1-15 of that page).
4. **Same stale claim outside this note (not in the diff):** `lean-lang.json:39` also says "none is a bench row here yet".

## Diff

```diff
--- a/workshop/vaults/languages/VAULT.md
+++ b/workshop/vaults/languages/VAULT.md
@@ -16,15 +16,19 @@
 | `longrun.md` | a session or project runs long, or usage limits are near | what to load, in what form, when to start fresh; `focus.py` builds a small context per question | the answer key was in the built context for 33 of 36 questions at about 1,100 tokens; the whole 88,600-token memory scored 33 of 36 |
 | `ops-lean.md` | work spans many sessions | sealed handoffs, a handbrief of at most 600 tokens, small startup, memory patches | startup about 3,500 to about 1,500 tokens |
 | `indra.md` | something must be remembered across chats | layered memory: one-line core, live decisions with reasons, details on demand | 3,700 text + 9,200 image tokens answered all 42 questions a 42,700-token log answered |
-| `indra-corpus.md` | the material is too big for a context | turns a large corpus into a tested indra memory | none given |
+| `indra-corpus.md` | the material is too big for a context | turns a large corpus into a tested indra memory | on a 627k-token corpus: the 88.6k-token full memory answered 40 of 42 and about 35 of 36; the 16.4k-token core about 24 of 36 |
 | `braid.md` | a claim must show how it is known | proof-marked lines: did, saw, sign, told, recall | saves nothing; it marks proof |
 | `receipt-cage.md` | a report must be checkable | every action logged with a receipt number; a script checks each claim | saves nothing; it catches false claims |
 
 The numbers are each page's own, or ticket 08's of `workshop/vaults/wayfinder/first-whole-preset/` ("Max's saving
-languages and methods"). None is a bench row of GithubMaster yet: ticket 13 there lists the strategies to
-measure; no arm for these skills or for lean-lang has been run. Where Max's account skills are loaded too (a cloud session), a language is listed twice: once from the repo,
-once from the account.
+languages and methods"). The bench has since measured some of them (that map's ticket 23 and `TESTS.md`):
+lean-lang ran in the clean contest; race-sutra cost 24% less on 3 runs; sutra and braid on replies Max reads
+cost 53% and 81% more per answered question; installing only the one needed skill cost 57% less, 12 of 12
+right; indra-corpus's core alone kept 11 of 31 facts. The numbers in the table above are still not bench rows.
+Cost at session start, and the double listing in a cloud session: `loadout/kits/limit/skills/skills.lang/install.py`.
 
 ## How a repo gets them
```

All the new wording quotes or closely paraphrases the lines cited above. If a ticket 08 or 13 file turns up, check the "ticket 08's" line against it, since I could not open either one.
