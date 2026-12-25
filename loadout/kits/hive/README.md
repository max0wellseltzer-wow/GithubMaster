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
