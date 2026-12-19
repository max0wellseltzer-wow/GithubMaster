**Every claim I checked is true.** I opened each path:line the card cites and found nothing false or unsupported.

## The entry and the four checks in its table
- `apps/caveman-plugin/README.md:48`: the quoted row matches the file word for word.
- **`--start`**: true. `cave.py:113` gives `RESUMED` when `source == "resume"` and the full `rules()` otherwise. `RESUMED` is defined at `cave.py:58`.
- **`--prompt` at `cave.py:115-130`**: true. That range holds the switches, the status lines, the reminder, the steps line and the explain line.
- **`--sub` is "loose wording, not wrong"**: true. `cave.py:111` sets `said = SUB`, and `cave.py:55-56` tells the helper to "Write fragments". The hook itself cuts nothing.
- **Wiring at `hooks.json:9,20,31`**: true. Those lines run `--start`, `--prompt` and `--sub`.

## The ten things the entry leaves out
1. **Off at a start:** true. `OFF_START` is at `cave.py:57` and is chosen at `cave.py:113`.
2. **No reminder after a switch or status:** true. `cave.py:124` checks `mode == "on" and not lines`.
3. **Steps line with caveman off:** true. `cave.py:126-127` gives it unless `GHM_STEPS=off`, and the comment says "given with caveman off too".
4. **Status gives three lines:** true. `cave.py:100-104` builds them and `cave.py:122-123` adds them.
5. **`--selftest`:** true. It appears at `cave.py:8` and `cave.py:202-203`, and `README.md:53` mentions it.
6. **Where on/off is stored:** true. `cave.py:70` uses `CLAUDE_PLUGIN_DATA`, else `~/.claude/caveman-ghm`, with `state.json`. The 30 days come from `KEEP` at `cave.py:33` and are applied at `cave.py:79`.
7. **`GHM_CAVE=off`:** true. It is at `cave.py:83-84`, and `README.md:38` mentions it.
8. **Where the rules come from:** true. `cave.py:63-66` reads `SKILL.md` and strips the frontmatter, and `README.md:45` says so.
9. **A broken hook:** true. `cave.py:211-212` prints only a `systemMessage`.
10. **`--prompt` isn't checked:** true. `cave.py:204` treats anything other than `--start` or `--sub` as a `UserPromptSubmit`.

## The smaller gap and the search notes
- **"talk normally":** true. `README.md:33` leaves it out, and the code's `OFF` pattern at `cave.py:35` includes it.
- **Fractal cards:** supported. `loadout/kits/find/fractal/fractal.base/install.py:8` says the cards go into `graphify-out/fractal-cards.db`.

## Suggested replacement entry
Everything it says matches the code above. The symbol list leaves out `ROOT`, `RULES` and `KEEP`, but that is an omission, not a false claim.

## Not verified
- **NOT CHECKED:** that `CLAUDE.md`, `CARDS.md`, `apps/caveman-plugin/hooks/CARDS.md` and `workshop/maps/CARDS.md` don't exist.
- **NOT CHECKED:** that `marketplace.json` has 951 lines.
- **NOT CHECKED:** what the card says about `README.md` and `apps/README.md`.

The card is accurate, and its citations point to the right lines.

VERDICT: 5 keep
