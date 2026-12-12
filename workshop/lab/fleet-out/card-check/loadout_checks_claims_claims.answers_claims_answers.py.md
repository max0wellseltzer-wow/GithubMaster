# Card check: `loadout/checks/claims/claims.answers/claims_answers.py`

**No card found.** I couldn't do the search you asked for: this session only has a Read tool, so I couldn't grep `.md`/`.json` files for `claims_answers`. Instead I tried the likely index paths, and none of them exist: `CARDS.md`, `loadout/CARDS.md`, `loadout/checks/claims/CARDS.md`, `loadout/checks/claims/claims.answers/CARDS.md`, `loadout/checks/claims/claims.answers/README.md`, `loadout/checks/README.md`, `workshop/maps/CARDS.md`, `workshop/maps/cards.json`, `workshop/maps/FILES.md`, `workshop/maps/INDEX.md`, `workshop/maps/README.md`, `workshop/maps/pieces.json`, `CLAUDE.md`, `cards.json`. The repo's "fractal cards" go into `graphify-out/fractal-cards.db`, not into a `.md` or `.json` file (`loadout/kits/find/fractal/fractal.base/install.py:8`). Whether some other `.md`/`.json` file mentions this file is **NOT CHECKED**.

## Index entries I did find, compared with the code

Neither of these is a per-file card. Both describe the piece the file belongs to.

**1. `workshop/maps/PIECES.md:12`**: "Install the answer check (claims_answers.py): a question the owner asked this turn is not left unanswered. | not benched yet | orbit"
- **Correct:** the wording copies `install.py:1`, and the code does this (`claims_answers.py:85-88`). "orbit" is correct: `loadout/stacks/orbit.txt:11`.
- **Incomplete:** it leaves out that questions sent while the session worked count too (`claims_answers.py:35-36,61-62`, `install.py:5-6`).
- "not benched yet": **NOT CHECKED**.

**2. `README.md:67`** (orbit row): "a question left unanswered sent back"
- **Correct**, matching `claims_answers.py:86-88`. It is very short.

**3. `loadout/checks/claims/claims.answers/install.py:5-7`**: this docstring describes the file, but it is a `.py`, not an index entry. It says the installer copies `claims_answers.py` and `hookkit.py` and adds a Stop hook. The code backs this up: it imports `hookkit` (`claims_answers.py:23-24`) and installs with `{"Stop": ""}` (`install.py:19`). "No tokens unless it blocks, and then once" matches the `stop_hook_active` check (`claims_answers.py:79-80`). "One process per stop" is **NOT CHECKED**.

**Wrong claims:** none in the entries I read.

## Two small mismatches inside the file's own docstring
- `claims_answers.py:8-9` says subject words are "words of 4 or more letters". The code takes only lowercase ASCII `[a-z]{4,}` after lowercasing (`:72`), so accented and non-Latin words never count as subject words.
- `:7` says the turn starts at "the owner's last typed prompt". The code also skips typed text that begins with `<` and entries marked `isMeta` (`:38,44`), and it ignores queued messages whose origin is not human (`:36`). The docstring doesn't mention either.

## Proposed card (one line)

```
loadout/checks/claims/claims.answers/claims_answers.py — Stop hook: sends the session back (once; silent if stop_hook_active or no transcript) when a "?" question the owner asked this turn, typed or queued mid-turn, has none of its uncommon 4+-letter words (first 5 letters) in the session's text; quotes up to 4 questions. Symbols: COMMON, QUESTION, human, turn, unanswered, reply, selftest.
```

Every symbol in it comes from `claims_answers.py:26,29,32,47,69,78,92`. The cap of 4 questions comes from `:88`.
