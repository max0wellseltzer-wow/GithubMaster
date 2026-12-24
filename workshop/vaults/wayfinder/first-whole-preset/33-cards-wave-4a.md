type: result (wave 4, first half, of ticket 19's primary set: cards 8, 9, 10, 28, 38, 39, 44)
status: open (7 cards classed; 2 pieces built this round; 5 OPEN with a named decider; 2 UNMEASURABLE as stated; no paid run spent)
files: `loadout/kits/find/index/index.sessions/`, `loadout/kits/find/route/route.card/`, `workshop/bench/usage.txt` (read only), `workshop/bench/benchGHM.py --armer` (run only)

# 33: cards wave 4a

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

No card in this wave cuts billed tokens by a measured amount against bare. None was run 5 v 5. Every number below comes from a command run in this session, or is quoted with its source file. Paid spend: $0.00 (no `claude -p` run).

Numbering: ticket 19 carries two series. The numbered table (rows 1 to 100, used by ticket 24) is the one used here: 8 `ledger.armed`, 9 `ledger.plan`, 10 `ledger.warm`, 28 `route.card`, 38 `index.chunk`, 39 `index.sessions`, 44 `recall.focus`. The three-digit list in "Built so far" and `cards/wave-*.md` is another series with other names for the same numbers (008 `budget.count`, 009 `cache.lint`, 010 `ledger.control`, 028 `recall.edges`, 038 `tools.codemode`, 039 `recall.seen`, 044 `route.cardpatch`). Those seven were not classed here. `route.cardpatch` is the same idea as card 28; `recall.seen` is the same idea as card 39 (this round's `index.sessions` answers it).

## The cards
State before = ticket 19's table and "Built so far". Receipt = the real-data check run for the card in this round.

| Card | Name | State before | Bin now | Piece or why not | Receipt (real data) |
|---|---|---|---|---|---|
| 8 | `ledger.armed` | built as `benchGHM.py --armer` (a bench command, not a piece) | OPEN-WITH-DECIDER | not rebuilt. Its floor ("every saver in a preset has both runs") is not met: 3 savers have a case | `--armer` run: `trim.pointer` ARMED (acted 1 of 1 planted, quiet 2 of 2), `reads.once` ARMED (1 of 1, 3 of 3), `reads.outline` ARMED (1 of 1, 2 of 2). Of the 45 pieces the 12 `presets/use/*.json` name, 23 install a script besides `install.py`; 3 of those 23 have a case |
| 9 | `ledger.plan` | not built; the bench records the plan share on its own | UNMEASURABLE-AS-STATED | not built: duplicate in part (the bench writes `plan_used` per row, `seven_day` only) and the per-run share is below the reading's resolution | `usage.txt`: 3,189 of 3,608 rows carry `plan_used`, values in whole percents. Between consecutive rows the same day, 2,998 of 3,179 pairs show no change (133 up, 48 down); those 2,998 rows cost $185.33 in list price. A run cannot be given a share. The status line's `limit_log.jsonl` is not on this machine (a `find /` found none) |
| 10 | `ledger.warm` | built; floor "flags the known cold row" not met (its transcript is gone) | UNMEASURABLE-AS-STATED | the floor as worded cannot be run. The piece works on a row that is here | `warm.py` over `usage.txt`: 151 rows measured, 150 warm, 1 COLD (2026-11-28T14:50:59 bare, `call_count-03`: read 0, wrote 35,217, overstated by at most 66,912 input units); 3,457 rows "not measured" (their transcripts are not on this machine). Selftest: LEDGER WARM OK |
| 28 | `route.card` | untouched | OPEN-WITH-DECIDER | built: `loadout/kits/find/route/route.card/` (`card_patch.py`). It writes the file `fractal.base` already reads for a person's words on a card (`.claude/fractal-says.json`), so a patch survives every rebuild of the cards | this repo's own file list (`git ls-files`): a patch naming `README.md`, `loadout/kits/` and `workshop/bench/benchGHM.py` is accepted; a patch naming a made-up file in that folder is refused with 1 fault. The saving is not measured (see the decider) |
| 38 | `index.chunk` | built; its own kill test fired over all files | OPEN-WITH-DECIDER | not rebuilt. Floor ("a one-line edit re-stores under 10%") holds only from 100 lines | re-run on this repo, 1,000 text files, one random line edited, seed 1: median 13.0% re-stored, 387 of 1,000 under 10%. By length: under 50 lines 33.6% (390 files), 50 to 99 11.1% (308), 100 to 199 7.7% (184), 200 to 499 5.4% (102), 500 or more 3.5% (16). Selftest on the 53 files of 200 lines or more: median 4.5%. Tool results in the 31 local transcripts: 725, median 23 lines, 121 of them 100 lines or more |
| 39 | `index.sessions` | untouched (`index.trigram` indexes tracked files, not transcripts) | OPEN-WITH-DECIDER | built: `loadout/kits/find/index/index.sessions/` (`sessions.py`) | floor met on the real transcripts: `sessions.py check` on the three longest local ones (465, 174 and 131 assistant messages): 20 of 20 each, each line found at the turn it entered. One transcript (6,550,478 bytes): 7,875 lines seen, 6,474 kept once each, index 2,977,792 bytes. No token saving measured |
| 44 | `recall.focus` | built; "kill test met" in ticket 19 | OPEN-WITH-DECIDER | not rebuilt. Read plainly, the card's kill test FIRES: 28 of 36 against 31 of 36 for the whole memory is 3 below, and the card dies at "2 or more below". `23-every-saver-saved.md` says the same ("quality floor NOT met"). Ticket 19's "kill test met" line reads the other way and is wrong as worded | `21-e2.md`: on 31 single-passage questions 30 of 31 against 31 of 31, 2,675 against 81,580 tokens read a question. `receiptsGHM.py`: recall.focus "no receipt yet, only inside preset rows" (`syn-focus-brief`, 3 runs, -6%, ranges overlap: a TIE, `21-syn.md`) |

## What was built and how it was held
| Piece | Selftest cases that can fail | Mutation check (`mutantsGHM.py`, default sample 25, seed 1) | Real data |
|---|---|---|---|
| `index.sessions` | decoy line that holds a word's trigrams apart is dropped; a line repeated 40 times kept once with `x40`; a line of turn 17 named at turn 17; the first prompt at turn 0; absent word exits 1 with nothing; missing index exits 2; `-n 3` gives the 3 earliest turns; a cut last line is skipped; 322 lines counted; floor 20 of 20 on a made-up 40-turn talk, and a gap with under 20 usable lines never passes; the floor on the largest real transcript here | 21 of 25 caught (84%); survivors: a `mkdir` that the later write repeats, a `sys.path` insert the installed copy does not need, a `>=` to `>` on a word count, and the line counter (the last then got its own assertion) | `check` on 3 real transcripts, 20 of 20 each |
| `route.card` | a good patch applied; refused with exit 2 and nothing written: an id that is no file, a text naming a missing file, a bare missing file name, a missing folder, a symbol id, a line break, 201 characters, an empty text, a list, a file written as a folder, a non-git folder, a kept file that is not JSON; one bad card among good ones refuses all; a second patch replaces its card and keeps the rest; `show` with nothing exits 1; `fractal.base`'s own `says` reads the patch | 22 of 25 caught (88%); survivors: the console encoding line, `file.is_file()` forced true (the read then fails the same way), the git return-code test (the later checks refuse the same folder) | this repo's file list, accepted and refused as above |

The two pieces are not in `PIECES.md`, the canvas or a stack: the integrator adds them. The gate's dupes check first flagged `transcript_lines` (same name in `shutdown.stub`); the function was renamed to `turn_lines`, not copied.

## The five-bin tally (7 cards)
- SAVES-NEW: 0
- SAVES-KNOWN: 0
- COSTS: 0
- UNMEASURABLE-AS-STATED: 2 (9, 10)
- OPEN-WITH-DECIDER: 5 (8, 28, 38, 39, 44)

## Deciders, cheapest first
- 8: write armer cases for the 20 script-installing pieces of the presets that have none, starting with `trim.quiet`, `trim.diff`, `trim.shell`. Free, no paid run. A new file under `workshop/bench/`, since `benchGHM.py` is not mine to edit.
- 38: restate the floor over what a hook would store (outputs of 100 lines or more, 121 of 725 here, 17%) and run card 63 (`trim.chunk`) 3 v 3. Free to restate; the 3 v 3 is a bench round.
  - Recheck 2026-12-04, card 38 floor on this worktree: FAIL over all files. 1,000 of 13,551 tracked text files (seed 1, one random line edited, bytes newly stored / bytes of the edited file, the list counted): median 27.2% re-stored, 280 of 1,000 under 10%. Bin stays OPEN-WITH-DECIDER (floor holds only from about 100 lines, as above; the population here has more short files than the 8,209 earlier). Command: `python3 <scratch>/m38.py` run from the repo top (a throwaway script importing `chunk_store.put`; the piece has no measure command, its `--selftest` covers only files of 200 lines or more and is unchanged). No paid run.
- 39: one paired haiku run, a session of 30 or more turns asked for a line from turn 1, with and without `sessions.py` named in its rule: counts whether the session re-reads the file anyway (the card's second kill test). Not run here.
- 28: a paired helper run: the lead answers 5 questions about one folder from the patched card or from the helper's prose, 3 v 3, haiku. Needs the card index built (graphify's `graph.json`, absent here) and the helper wired. By the scale of `22-cards.md` (a haiku long-session run $0.0161 bare) it is under $1; that is a scale, not a measurement, and it was not run.
- 44: the 36 blind handoff questions again, focus against the whole memory, 3 runs a side. One arm alone is about 36 x 3 x $0.0165 = $1.78 by `21-e2.md`'s cold per-question cost for whole files: over this job's cap, so not run.
- 9: none worth running. A per-run share needs a reading finer than 1%, or a run long enough to move it (the 133 rows that did move cost a median $0.094).
- 10: none. The known row cannot come back; a new known cold row would have to be made on purpose.

## Single point of failure
That "found at the right turn" means "useful". `sessions.py check` picks lines of 4 or more words that were seen once, and asks for them by their first six words of three characters or more. A real session asks vaguer questions and a line repeated many times is named at its first turn only. The floor is a floor on exactness, not on usefulness.

## Not verified
- Whether any of these pieces, in any stack, cuts billed tokens against bare: no 5 v 5 round was run and no paid run was spent.
- `index.sessions` and `route.card` inside a live session: no session named either. `route.card` has no card index to patch on this machine (no `graphify-out/graph.json`); only its writer and its checks ran.
- The numbers for `index.chunk` over 8,209 files (15.1%) are quoted from its own docstring (2026-11-24); this round re-ran 1,000 files of one repo.
- `ledger.armed` count of "23 script-installing pieces" counts any `.py` besides `install.py` in the piece's folder; it is a heuristic, not a hook-wiring check.
- The 3 real transcripts in `index.sessions`' receipt are this machine's own; the largest was still growing while it was read, so its line counts will not repeat.
- The seven three-digit cards with the same numbers (see Numbering) were not classed.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: usage.txt: 3,189 of 3,608 rows carry plan_used; 2,998 of 3,179 same-day pairs unchanged (133 up, 48 down); those rows cost $185.33
  Later reading: Restate as dated figures: 'at 2026-11-28 (first 3,608 rows): 3,191 carry plan_used; 3,152 same-day pairs, 2,949 unchanged, 146 up, 57 down; unchanged rows $182.15 list.' Do not claim 3,189/2,998/133/48/$185.33 without a source.
- Claim: ledger.warm over usage.txt: 151 measured, 150 warm, 1 COLD (2026-11-28T14:50:59 bare, call_count-03), 3,457 not measured
  Later reading: Add a dated note: 'at 2026-11-28 (3,608-row file): 151 measured, 150 warm, 1 COLD (14:50:59 bare). At b7f376a8 the file has 5,192 rows: 372 measured, 366 warm, 6 COLD, the named row at line 4849.'
- Claim: --armer: of the 23 script-installing pieces of the 12 presets, 3 have a case (the armer floor is not met)
  Later reading: Restate: 'at 2026-11-28, 3 of the preset pieces had an armer case. At b7f376a8 --armer reports 17 savers with a case and 132 kits that install a script without one (repo-wide, not preset-scoped); a preset-scoped count needs a new script.'
- Claim: Of the 45 pieces the 12 presets/use/*.json name
  Later reading: Date it: 'at 2026-11-28, the 12 presets/use files named 45 pieces. At b7f376a8, 10 files name 60 distinct pieces (sure-quality alone 40).'
- Claim: index.sessions mutation check (mutantsGHM.py default sample 25, seed 1): 21 of 25 caught (84%)
  Later reading: Restate with date and version: 'at 2026-11-28: 21 of 25 (84%). At b7f376a8: 22 of 25 (88%), survivors mkdir, sys.path insert, and >= to >; 247 sites.'
- Claim: index.chunk selftest: 'on the 53 files of 200 lines or more: median 4.5%'
  Later reading: Cite the actual script and run that produced 4.5% over the 53 files, or drop the figure and quote the selftest line: 'selftest at b7f376a8: median 5.4% over 1,446 files (one-line edit), 4.8% (three inserted lines).'

