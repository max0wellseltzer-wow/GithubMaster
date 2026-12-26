# GHM run on GHM, as a stranger types it (2026-12-26)

Every read-only `ghm` command was run on GithubMaster's own checkout, then the words a person would type.

## What tripped, and what was done

| Typed | Before | Now |
|---|---|---|
| `ghm` here | 7 faults, `next: by hand: the line says what` | 3 faults, `next: ghm ready --install-tools` |
| `ghm what did I spend` | `REFUSED: 'what' is not a ghm command` | names `ghm usage .` (still exit 1); quoted, exit 0 |
| `ghm doctr` | `REFUSED` | `did you mean: ghm doctor` |
| `ghm track my spending` | put a folder `my` that does not exist on the list | runs nothing |
| `ghm update the docs` | `update()` ignores the words: pull, then apply to every tracked workspace (read in the code, not run) | runs nothing |

- Four of the seven faults were hooks switched off on purpose. A workspace that had switched one off could not be
  `alive` again. They are one `resting` line now. A guard switched off is still a fault.
- 339 pieces could be searched by an agent (`ghm_find_piece`) and by no person, and not in a fresh clone, where the
  generated PIECES.md is missing. Both now use `loadout/hearGHM.py`.

## How often the finder is right

`python -B loadout/hearGHM.py --exam`. Up to three commands and three pieces are shown.

| Questions | Right one shown | Right one first |
|---|---|---|
| 110 the word list was fitted to | 106 | 88 |
| 30 written after the last change, never fitted to | 17 | 14 |

The 30 are the number to believe. An earlier fresh set of 40 scored 24 shown, 14 first; it was then fitted to and moved
into the 110. One session wrote the questions, the answers and the word list, so people's own words may score lower.
On the 23 fresh questions a piece answers, the old agent search had a right piece in its first three 8 times, this 14.

What helped is `say` lines in `loadout/hear.txt` (the trouble in plain words, per piece): without them the first fresh 40
scored 18 shown, with them 24. Changing BM25's weights moved it by 1 or 2. A missed question is mended by a `say` line.
Known wrong: `order a pizza` and `fix my grammar` still get an answer.
