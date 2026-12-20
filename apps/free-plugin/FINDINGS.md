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
