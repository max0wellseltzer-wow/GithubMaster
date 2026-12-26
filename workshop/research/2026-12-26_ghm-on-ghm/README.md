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

`python -B loadout/hearGHM.py --exam`. Up to three commands and three pieces are shown. Two versions, the same questions:

| Questions | First version: shown (first) | Now: shown (first) |
|---|---|---|
| 40 trigger phrases from GithubMaster's skills, read only after the last change | 33 (24) | 32 (26) |
| 28 of Max's own sentences, not scored until the end, but read beforehand | 13 (11) | 21 (20) |

- **The first row is the clean one, and it shows no gain.** On short questions the finder is right about 8 times in 10,
  in both versions.
- The second row is a gain on long, rambling sentences, but part of it may be leakage: the new `say` lines were written
  by a session that had read those sentences.
- The first 30 unseen questions gave 17 of 30. They were written to be hard; they were then fitted to (`fresh`, 27 now).
- One session chose which quotes count as questions and which answers are right.
- What the second version added: a `say` phrase said nearly whole counts as an answer, a slip in spelling is read as the
  nearest word, and about 100 more pieces have `say` lines.
- What word matching cannot do: `does it really work` finds nothing, `why is this default here` finds the wrong thing.
  Max said it before (`the picker needs to pick from meaning and purpose not words`). The next step up is a small model
  picking from the finder's list, which costs a call for each question.
