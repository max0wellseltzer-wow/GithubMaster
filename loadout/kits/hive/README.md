# loadout/kits/hive: Haiku bots that read so the session does not

A bot is a preset for the small model and nothing else: one job and a set of genes. It has no memory, no project files,
no tools and no second turn. It reads a lot and answers with line numbers or quotes; code looks each one up and prints
the repo's own text. So a bot can miss or pick badly, but it cannot invent a path or a line.

Install: `python loadout/kits/hive/bee/bee.base/install.py <repo>`, or the stack `hive`. Nothing is wired and nothing is
said at session start. Use: `python .claude/hooks/hive.py` alone prints every job; `hive.py board` prints every bot, its
exam and its licence. In a flow: the blocks `bee-seek` and `bee-twin`, the flow `bee-line`.

| File in `bee/bee.base/` | What it does |
|---|---|
| `hive.py` | the jobs, the genes (`GENES` says what each does), the command. The only script an install copies |
| `hive-bots.json` | every bot: its job, size, genes and exam. Written by `hive_breed.py crown`, never by hand |
| `hive_exam.py` | writes the question sheets, grades a bot against the best method that needs no model, races one against a big model |
| `hive_breed.py` | eleven founding strategies, crossing and mutation; keeps the best bot of each size for each job |
| `sheets/` | the questions with their known answers. Odd ones are for tuning; only the even ones give a licence |

Changing a prompt or a gene voids the licence of the bots that use it (`STALE`): run `crown` again. To add a job: its
prompt in `BEES`, its questions and its free rival in `hive_exam.py`, then `write`, `breed`, `crown`.
Race only in a clean clone: a session that can read `sheets/` finds the answers there.
