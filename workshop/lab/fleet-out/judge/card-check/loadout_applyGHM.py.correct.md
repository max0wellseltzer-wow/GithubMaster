I found no false claims. Every path:line the report cites shows what the report says it shows. Two wordings in the proposed card are slightly broader than the code, and I could not check the list of files the report says don't exist.

## Checked and true

- **Fractal cards:** `loadout/kits/find/fractal/fractal.base/install.py:8-9` says the cards are rebuilt into `graphify-out/fractal-cards.db` and never committed.
- **The two README entries:** `README.md:99` and `README.md:132` are quoted word for word.
- **Running with no arguments:** with no repo and no `--owner`, it prints `guide()` (`loadout/applyGHM.py:250-253`).
- **Installing:** it runs each piece's `install.py` in order (`:288-292`) and then calls `remember` (`:293`).
- **Updating:** with no stack named, it uses the recorded stacks (`:260`). `RECORD = "config/stack.txt"` is at `:60`.
- **`--plan`:** declared at `:243`, and it stops before installing at `:282-284`.
- **`--with` / `--without`:** declared at `:241-242`, merged at `:256-259`, and written to the record by `remember` (`:157-168`).
- **`--owner`:** declared at `:245`, handled at `:247-249`.
- **`--install-tools` and readyGHM:** the flag is at `:244`, the readyGHM tool check, install step and banner are at `:276-281`, and the SessionStart hook is added at `:285`.
- **Asking at a terminal:** `choose` is at `:217-233`. The refusal when nobody can answer is at `:261-270`.
- **`--selftest`:** `selftest` is at `:299-365` and the switch is at `:370`. The docstring (`:1-38`) does not mention it.
- **`README.md:201` nuance:** the `shown` flag at `:270-273` stops the plan being printed a second time.
- **`README.md:203` against the docstring:** the README shows `<repo> <stack> --install-tools`, while `:7` shows `<repo> [<stack>]`. The report describes this accurately.
- **Usage lines and argparse:** `README.md:199-203` and `:211-216` match the docstring (`:3-8`, `:16-22`) and the argparse setup (`:238-245`).
- **`README.md:223`:** quoted correctly ("A hook is replaced where it stands, never doubled (`settings_merge.merge`)").
- **Symbols and constants in the proposed card:** all 17 functions are defined between `:67` and `:299`. All 7 constants (`G`, `STACKS`, `RECORD`, `ME`, `NOTED`, `NOTE`, `MAP`) are at `:54-64`.

## Minor imprecision (not false)

- **"At a terminal it asks which stack to use":** it only asks when nothing is recorded and no stack was named (`loadout/applyGHM.py:260-265`). The card's wording suggests it always asks.
- **"Records … any `--with`/`--without` choices":** a bare `with` for a piece the stack already names is not written (`:164-165`).

## NOT CHECKED

- That the nine guessed card or index files (`workshop/maps/CARDS.md`, `CLAUDE.md`, and the rest) really don't exist. I did not try to open them.

VERDICT: 5 keep
