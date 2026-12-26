# loadout/kits/hive: Haiku bots that read so the session does not

A bot is a preset for the small model and nothing else: one job and a set of genes. It has no memory, no project files,
no tools and no second turn. It reads a lot and answers with line numbers or quotes; code looks each one up and prints
the repo's own text. So a bot can miss or pick badly, but it cannot invent a path or a line.

Install: `python loadout/kits/hive/bee/bee.base/install.py <repo>`, or the stack `hive`.

- Plain: nothing is wired and nothing is said at start. A session that sends no bot pays nothing.
- `--cue`: each session is told at its start which licensed bots there are.
- `--lab`: the exam and the breeder come along, to breed bots on that repo's own code.

Start with `python .claude/hooks/hive.py brief "<the task>"`: one card with the files, the lines that matter in the first,
functions that do it already and notes to read. `hive.py` alone prints every job, `hive.py board` every bot with its exam
and licence, `hive.py spent` what they cost here. In a flow: the block `bee-brief`, the flow `bee-line`.

| File in `bee/bee.base/` | What it does |
|---|---|
| `hive.py` | the jobs, the genes (`GENES` says what each does), the command |
| `hive-bots.json` | every bot: its job, size, genes and exam. Written by `hive_breed.py crown`, never by hand |
| `hive_exam.py` | writes the question sheets, grades a bot against the best method that needs no model, races one against a big model |
| `hive_breed.py` | eleven founding strategies, crossing and mutation; keeps the best bot of each size for each job |
| `sheets/` | the questions with their known answers. Odd ones are for tuning; only the even ones give a licence |

Changing a prompt or a gene voids the licence of the bots that use it (`STALE`). The held-out questions have then been
seen once, so a new licence after tuning wants a new sheet: `write <job>` on a changed repo, or more questions with `--n`.
To breed for another repo: `install.py <repo> --lab`, then there `hive_exam.py write <job>`, `hive_breed.py breed <job>`,
`hive_breed.py crown`. To add a job: its prompt in `BEES`, its questions and its free rival in `hive_exam.py`.
Race only in a clean clone: a session that can read `sheets/` finds the answers there.
`race seek|sift` asks one question a session; `race table|rot` gives one session the whole batch.

## `mite/`: one small job, one character

Bees read much. A mite gets one short text and does one thing to it: 24 jobs, such as `mend` (the one wrong line of a file),
`cron`, `secret`, `order`, `regex`, `redact`. Each job has ten bots and a control: five characters designed by hand
(`founders.txt`), five bred from the best of them by the hive's crossing rule, and the plain task with no character.

Install: `python loadout/kits/hive/mite/mite.base/install.py <repo>`. Nothing is wired. `mite.py jobs` prints the jobs, what
each reads and which bot does it; `mite.py cron -` reads the text from stdin; `mite.py board` prints every score.

Everyday use is `errand.py`: twelve commands that fetch their own text and check the answer with code. `leaks` (secrets in the staged
lines), `danger` (a script's risky commands), `typos`, `first` (where a log went wrong), `todo` (what a mail asks), `hide` (take people
out of a text), `json`, `short`, `proven` (claims against a log), `date`, `cron`, `regex`. Each sends the best bot that passed.
`install.py <repo> --cue` tells each session about them.

| File in `mite/mite.base/` | What it does |
|---|---|
| `mite.py` | the genes, the prompt, the command |
| `errand.py` | the twelve everyday bots |
| `mite_jobs.py` | the 24 tasks and their graders; `mite_sheets.py` writes the questions from this repo and from generators |
| `mite_breed.py` | the tournament: practice, breeding, the held-out final. `run` costs money and stops at `--cap` |
| `mites.json` | every bot with its exam, the failures too. Written by `mite_breed.py crown`, never by hand |

## What it saves (measured 2026-12-25, GHM's own code, Opus as the big model)

Opus sessions at the price the CLI reported, bots as if nothing was cached and added to the helped session's bill. "Alone" is the bot called by a person, a script or a flow; "helper" is a whole Opus session told to use it.

| Job | Bot alone | As a helper | Right: Opus / helped / bot alone |
|---|---|---|---|
| `rot`, 24 functions | 38x cheaper | 4.1x | 22 / 20 / 21 of 24 |
| `table`, 24 messages | 23x | 1.2x | 22 / 24 / 24 of 24 |
| `sift`, 12 questions | 21x per right answer | 1.7x | 10 / 10 / 7 of 12 (first pick only) |
| `seek`, 12 questions | 7.6x per right answer | 2.3x | 10 / 11 / 8 of 12 (first pick only) |

- No race showed 80x. A helped session still pays for its own start, so the big factors come only when no big session runs.
- Small samples: 12 questions once, or 24 texts three times. The figures are for that kind of question, not for a week's use.
- The exam's functions are short. On 104 real ones `rot` cost about $0.0005 each and took over a minute, so send a whole folder in the background.
- On 221 real functions in six core files it flagged 6 for $0.10: read by hand, 2 were true and both trivial. Treat its list as places to look, never as faults to fix unread.
- `twin` and `kin` are licensed but not raced. `ripple` and `sort` failed: `ripple` got 21 of 24 where a plain word search got 18, `sort` 18 where copying the nearest note's label got 12, too close to call on 24 questions.

## Best uses, cheapest first

1. Batches with no session at all, from a script or a night job: `rot` over every Python file, `table` over a folder of mails or logs.
2. Output too long to read: `<command> | hive.py sift "<question>" -`. A log of 492,000 characters took 13 s and 3 cents.
3. The start of a task in a big repo: `hive.py brief "<task>"`, or the flow `bee-line`. About 7 cents, so not for a repo you know.
4. Before a new function or a new note: `twin`, `kin`.
5. Old saved transcripts in a project of many sessions: `sift` over the file, in place of loading it again.

What would raise the savings next: bigger batches in one call, `sift` bred on logs and transcripts (its sheet has only repo files), a
race for `twin` and `kin`, and bots bred on a second repo with `--lab` to see whether these genes carry over.
