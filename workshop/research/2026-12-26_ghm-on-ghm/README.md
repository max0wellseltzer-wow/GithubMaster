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

## Words when they are clear, Haiku when they are not

Max asked for the mix. The 70 questions are the 40 above and 30 more of the same kind, labelled before Haiku was asked.
Word search called itself unsure of 53 of them, and those went to Haiku.

| 70 questions | Right one first | Right one shown |
|---|---|---|
| words alone | 33 | 44 |
| words, then Haiku when unsure | 51 | 56 |

- Haiku's first answer was better on 21 questions and worse on 3. The rest came out the same.
- It is asked often: 3 of 4 of these questions, not the rare case. Each asking sends about 12,000 characters.
- How it was run: this container's `claude` is not signed in, so five Haiku helpers read the exact prompts from files,
  about ten each, instead of one `claude -p` call a question. Their answers: `haiku-picks.txt`. The real call's speed and
  cost were not measured, and the call itself has only been tested with a stand-in answer.
- Word search was sure of 17, and had the right answer first for 12 of them. Haiku never sees those misses.
- A Claude session is not sent to Haiku: it reads the list itself. `ghm haiku off` turns the calls off on a PC.

## Haiku by itself: chorus.five

Max asked to automate the Haiku calls "in a really cool and harmonious and inspirational set of ways". What was measured:

| Question | Answer |
|---|---|
| How often fixed words wake `hint` or `lesson` on ordinary work | 16 of 2,002 prompts (the corpus of situations.router), with the first, narrower words |
| How many of those prompts hold three asks, so that `ends` reads the reply | 295 of 2,002 (three asks; now two are enough) |
| How often they wake on short questions about a trouble or a setup | tune 29 of 110, fresh 5 of 30, real 9 of 56. The word lists were widened after reading all three, so none is a clean score |
| Haiku's answers to 14 made-up cases of the four instructions | all 14 as meant: the first 14 of `cases.json`. One Haiku helper read them all in one go, not one `claude -p` call each; the session that wrote the cases judged them |

The same day Max said: "use those liberally if they are that cheap and can actually do the job". So:

- **What Claude Code adds to a call.** The command was pointed at a stand-in server on this computer and its request
  kept: one request, model claude-haiku-5-5, no tools, about 550 tokens of Claude Code's own text, priced by Claude Code
  at $0.10 in and $0.50 out per million. The 2,000 tokens assumed before were too many.
- **The limits.** 25 cents a day over all folders in place of 20 calls. The words were loosened: 21 of 2,002 ordinary
  prompts now wake hint or lesson, 472 hold two asks. A compaction and a `/clear` now also get the thread.
- **The proof.** `ghm haiku try` puts 27 cases (`cases.json` beside the piece) to Haiku for real and prints right answers,
  seconds and dollars. The rules that grade them were written before any real answer was seen.

The answers, case by case: 1 markdown files, never docx. 2 AGAIN 1. 3 to 5 NONE. 6 only the tests that touch the change.
7 is the database running at all: pg_isready. 8 pip installs into another Python: which python, which pip. 9 how long the
cookie lasts. 10, 11 NONE. 12 the phone check; why the page is slow. 13 "Fourteen prices fold / into cards that fit a
thumb, / by the open door." 14 "Two o'clock collides; / backup kept the lock, job moved. / Nine gigabytes wait."
