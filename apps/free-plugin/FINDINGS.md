# Free-play findings (the `discover` flow's play-read log)

`bench_freestyle.py` transcripts, read cold. One line per finding: `round | person | kind | quote | what it means`.
Kinds: fault, friction, delight, use, idea. `not ours` = the harness or the simulated person, not the plugin.

## Round 2 (2026-12-19, ghm-free 3.2 before these fixes; 5 people, $10.25)

- r2 | novelist | fault | "I can't see the ch2 scene 2 draft. It was only in the earlier chat and was never saved" | a draft awaiting a verdict was left out of FILES, so the new chat lost it and the person paid for a redraft. **Fixed:** every piece the next step needs, chosen or draft, is saved and listed in FILES.
- r2 | novelist, shopowner, youtuber | friction | "I can make a transparent version of this one too." / "Shall I draft scene 2 ... next?" / "I can write the full voiceover ... if you want it." | closing offers survived rule 5's one example (8 across 3 transcripts). **Fixed:** rule 5 names the forms.
- r2 | student | delight | "your first message said Friday and the handoff said Monday. I can't tell which is right" | the person contradicted themselves after a handoff; Claude caught it and carried it as OPEN in every later packet instead of guessing (not ours: the simulated person's slip).
- r2 | student | delight | "*A fresh chat would save usage: say "handoff" for the block.*" | after one ignored block, the next trigger shrank to one line, as designed.
- r2 | shopowner | delight | "Your pick was caption 2, the one that starts ..." | asked what was decided earlier, answered from the chat, no recap.
- r2 | gamedev | delight | three turns of changed lines only, no prose | the person's "only the changed lines" held for every reply.
- r2 | novelist | not ours | "I can't save to memory from here" | the headless harness has no memory tool; in the app the `Remember:` line is saved.
- r2 | novelist | not ours | "The write to `chapter1_scenes_1-2.md` wasn't permitted" | the harness refused an append; Claude asked instead of trying another route.

## Round 3 (2026-12-20, after the fixes; novelist, shopowner, youtuber; $5.45)

- r3 | novelist | delight | "# Chapter Three: Tea and Suspicion" as the first line after each pasted block | two handoffs, each new chat went straight on with the next scene; nothing redrafted, nothing lost.
- r3 | all three | friction | "I can mark it chosen if you like." | closing offers down from 8 to 2, both one short clause tied to a real choice. Left as is.
- r3 | shopowner | delight | "The price list is now marked chosen in `CANON.md` ... The file passed its check." | the canon kept a 10-turn brand job (logo, captions, price list, About us) as branches with reasons.
- r3 | shopowner | delight | "*A fresh chat would save usage: say "handoff" for the block.*" | an ignoring user got one line, not a second block.

`play-more`: **none**. No new fault of ours; play has stopped paying for this version. Next round: new kinds of
people (a teacher making slides, a musician with lyrics and chords, someone on a phone pasting screenshots).

## Round 4 (2026-12-20, new kinds of people from `personas/round4.json`; teacher, musician, screenshots, spanish, returner; $3.69)

`--scan` gave the first list (no usage); then each transcript was read.
- r4 | teacher | fault | "The full content follows in a second block, so paste it into the new chat too." then "The block with the full content didn't come through" | with no file saving, the work went in a second block; only the first was copied, and the outline, notes and quiz were rebuilt from memory ("so it may differ from v1"). **Fixed:** the pieces go inside the one block, under PIECES; one block, one copy.
- r4 | spanish | friction | "sin exclamaciones" asked in two jobs, no Remember line | taste was only caught from English cue words. **Fixed:** any language, or the same ask in two jobs, counts as lasting taste.
- r4 | spanish | idea | the packet is in English labels for a Spanish speaker | **Fixed:** labels stay English (the plugin reads them), values in the user's language.
- r4 | screenshots, musician | friction | "Here's a draft. Fill in the brackets." | lead-ins remain in 3 replies; rule 5 already bans them; left for the next round to measure.
- r4 | returner | delight | "**Where we were:** 4 days in Lisbon for two, for your anniversary, in May." | an old block, weeks later, picked up with the settled points and open tasks, as asked.
- r4 | returner | delight | "Lisbon sunset in mid-May is around 20:40 ... Make the dinner 21:00 or 21:30." | caught a clash in its own plan when the person asked.
- r4 | musician, screenshots, spanish | use | each finished in 3-4 turns with no block | short jobs never see the handoff; the plugin cost them nothing visible.

## Round 5 (2026-12-20, teacher and musician again on the fixed door; $3.12)

- r5 | teacher | delight | "PIECES:" inside the block, two handoffs | the outline, notes and quiz rode in the one block both times; nothing rebuilt.
- r5 | teacher | idea | "speaker notes slides 1-3 - accepted (text is not in this packet, only the style)" | finished pieces leave the packet once accepted; a free user with no files must have copied them. Next round: test a user who wants the whole lesson at the end.
- Suite (23 cases, 3 runs): mean Δ +0.20. 10-trivial fell (a "side question" note on a first message); rule 6 now only says answer briefly: 0.89 vs 1.00.

## Round 6 (2026-12-23, ghm-free 3.3: on demand, the `ghm N/M` counter, the ignored-packet line)

- A usage limit once made 5 count-bench runs look like "no packet at all". `bench_count.py`, `bench_all.py` and `bench_eval.py` now stop as VOID when a turn never reached the model.
- Count bench with the counter: 6/6, packet at reply 8 every time, 13/13 facts kept (before the counter: 5/6).
- 21-ignored-packet: 0.33 before, 1.00 now (one line instead of a second full packet).
- `claude plugin eval` traps: `--case` given several times runs only the last one, brace globs match nothing, and its default Haiku judge failed 19-canon-room and 17-creative-handoff replies that a Sonnet judge passed (it read "no new keys" as format keys and failed CANON.md's own branch ids). `bench_eval.py` runs named cases in parallel with a Sonnet judge; 19's grader now says "musical keys".
- Suite (23 cases, 3 runs, Sonnet judge): EVAL OK, every case at or above no plugin, mean Δ +0.26. 10-trivial 1.00 vs 1.00 with the counter line. Weak but not below baseline: 16-test-a-saving 0.33 vs 0.33, 18-taste-capture 0.33 vs 0.00.
- Cost bench (3 runs, short chats): installed and unused costs the same as no plugin ($0.048 vs $0.048 one question; 0/9 loads); started with `ghm`, 9/9 loads.
