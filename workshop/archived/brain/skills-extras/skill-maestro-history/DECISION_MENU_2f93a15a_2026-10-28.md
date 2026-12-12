## 1. Make `--no-ledger` truly write nothing
- Meaning: SKILL.md line 160 promises `--no-ledger` "writes nothing", but the meaning model still saves its own skill-vector cache and lock files (no task text is in them), so the sentence is not literally true.
- You do: reply "1 strict" (I make `--no-ledger` skip those writes too; such runs get a few seconds slower) or "1 reword" (I change only the sentence to say what is still written).
- When: NOW
- Default: strict. The whisper hook that needed those writes is gone (settings.json runs no Maestro hook), and a privacy switch should mean what it says.

## 2. Clean up after an uninstall
- Meaning: removing the Maestro leaves its 85 MB history folder (C:\Users\Max\.claude\skill-maestro-state: ratings, past task text, caches), and nothing tells a user it exists or how to remove it.
- You do: reply "2 forget" (I add `maestro.py forget`: it lists what it would delete and deletes only with `--yes`, plus one line in SKILL.md naming the folder) or "2 doc" (only the SKILL.md line).
- When: NOW
- Default: forget.

## 3. Push the "cover" and "role" extra picks down
- Meaning: these extras, added after the main picks, fitted 2 of 18 checks versus 13 of 57 for the other picks, but with so few checks the gap could easily be luck (Fisher p = 0.235).
- You do: reply "3 keep" or "3 demote".
- When: NOW
- Default: keep, and look again when there are about twice as many fit checks.

## 4. Idea H4: count the skills you actually used as favourites
- Meaning: the 10-19 study's idea H4 would read your past transcripts and treat skills you really used as favourites, instead of reading only the favourites file.
- You do: reply "4 build" or "4 later".
- When: NOW (your answer; the build itself needs a heavy held-out test)
- Default: later. It reads transcripts, which widens what the tool touches, and a fair test needs the LABEL_ME labels that only you can give.

## 5. Idea H5: curiosity picks from outside the top 40
- Meaning: this already exists as dial M44, and on 58 held-out prompts it lost 4 pool hits and won none (HISTORY_v18), so it is off; the only unbuilt piece is letting `encore`'s single curiosity pick reach past the top 40.
- You do: reply "5 no" or "5 build".
- When: NOW
- Default: no. The measured version cost hits, and that piece would make every saved run store 80 more skill names.

## 6. The learned re-ranker (dial M40)
- Meaning: I re-ran the learned re-ranker today on 204 prompts it never saw. It moved the right skill into the top 3 on 52 of them versus 50 without it, and a fair test says a gap that small is luck (McNemar p = 0.85).
- You do: reply "6 off" (it stays switched off and nothing is saved) or "6 write" (I save the model and switch it on).
- When: NOW
- Default: off, and test it again when the hand labels have about doubled.

## 7. Tidy the history folder
- Meaning: the history folder holds 17 small index files that only old test libraries used (24-25 Oct), one half-written vector file and one stale server note, about 2 MB in all.
- You do: reply "7 tidy" (I move them into a dated subfolder there; nothing is deleted) or "7 leave".
- When: NOW
- Default: tidy.

## 8. Rate the 9 runs nobody rated
- Meaning: 9 past runs have no rating, and only you may rate them (I never rate for you); the learning dials need these labels to grow.
- You do: in PowerShell (Start menu > type PowerShell > Enter), run `python C:\Users\Max\.claude\skills\skill-maestro\maestro.py rate <run> <skill> useful` (or fascinating, favourite, unused, wrong) for any pick you remember; the 9 runs are listed in the report.
- When: LATER (whenever you have ten minutes; it needs your memory of those runs, not mine)
- Default: rate the ones you remember and skip the rest.

Reply now: "1 strict, 2 forget, 3 keep, 4 later, 5 no, 6 off, 7 tidy"
