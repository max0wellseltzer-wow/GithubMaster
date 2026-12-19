I checked every path:line the file cites. All of them say what the file claims, apart from one shortened quote. The one real problem is in the proposed card's wording.

## Claims that hold
- **`fractal.base/install.py:8`**: the cards go into `graphify-out/fractal-cards.db`. True.
- **`PIECES.md:12`**: the wording matches `install.py:1` word for word, and the stacks column says "orbit". True.
- **`claims_answers.py:85-88`**: this is where the block happens. True.
- **`orbit.txt:11`**: lists `checks/claims/claims.answers`. True.
- **Mid-turn questions**: `claims_answers.py:35-36` and `:61-62`, and `install.py:5-6` ("Questions sent while the session worked count too"). True.
- **`README.md:67`**: the orbit row contains "a question left unanswered sent back". True.
- **Installer**:
  - `install.py:5` says it copies both files as a Stop hook.
  - `claims_answers.py:23-24` imports hookkit.
  - `install.py:19` passes `{"Stop": ""}`.
  - `claims_answers.py:79-80` is the `stop_hook_active` check.

  All true.
- **Docstring mismatches**: `:8` says "4 or more letters" while `:72` matches only `[a-z]{4,}`. `:7` says "last typed prompt", while `:38` drops `isMeta` entries, `:44` drops text starting with `<`, and `:36` drops queued messages that aren't from a human. All accurate.
- **Symbol lines**: `COMMON` :26, `QUESTION` :29, `human` :32, `turn` :47, `unanswered` :69, `reply` :78, `selftest` :92. The 4-question cap (`left[:4]`) is at :88. All accurate.
- **"Silent if … no transcript"**: if the transcript can't be read, the code returns `None` (`claims_answers.py:81-84`). True.

## False or unsupported claims
1. **The card's rule is wrong for questions with no subject word.** The card says a question is sent back when it "has none of its uncommon 4+-letter words … in the session's text". That only holds when the question has at least one subject word. If it has none (for example "hello?"), it is sent back only when the session wrote no text at all this turn (`claims_answers.py:73`; the docstring says so at `:10-11`). Read literally, the card says such questions are always sent back. The card also leaves out that every question is sent back when the turn has no text (`not low.strip()`, `:73`). This is the only real error.
2. **One quote is cut short.** The file quotes `PIECES.md:12` as "not benched yet". The line actually says "not benched yet: run the full bench". The meaning doesn't change.
3. **Small internal mismatch.** The section says "Neither of these is a per-file card", then lists three items. Item 3 is admitted to be a `.py` file, not an index entry. This is about wording, not facts.
4. **Unsupported, but marked as such.** The answer says 14 index paths don't exist. It rests on reads I can't repeat, so this is NOT CHECKED. The answer itself marks "One process per stop" and "not benched yet" as NOT CHECKED, which is correctly hedged.

VERDICT: 4 fix
