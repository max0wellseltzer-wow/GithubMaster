# situations.router — the right short harness for each prompt, or none

A hook reads each prompt, picks the kind of job (12 kinds), and gives Claude that job's harness: short standing orders, 430-720 bytes. Picking costs no Claude usage (plain Python, about 25 ms). The harness is given in full the first time its job comes up in a session, as a one-line pointer when the job comes back, and not at all when the job did not change or the picker is unsure.

## Install on a workspace

1. From the GithubMaster folder run:
   `python loadout/kits/limit/situations/situations.router/install.py <repo>`
2. Start a new Claude session in `<repo>`. Nothing else to do.

Overrides, typed in any prompt: `harness:debug` (or any name below) forces one; `harness:off` / `harness:on` stop or restart it for the session. Env `SITUATIONS_OFF=1` stops it everywhere.

## What is in this folder

| Path | What it is |
|---|---|
| `harnesses/<name>.md` | the 12 harnesses: debug, question, build, review, research, creative, refactor, plan, gitops, docs, data, setup |
| `situation.py` | the hook and the pickers; `python situation.py pick "<prompt>"` shows a pick |
| `model.json` | the trained picker (naive Bayes + softmax regression), from `corpus/` |
| `bench_pick.py` | scores every picker on the prompt sets (no Claude usage) |
| `corpus/` | 1742 labeled prompts: dev (312), trainA terse (390), trainB long (390), trainC tricky (390), test blind (260), test2 fresh blind (260) |
| `install.py` | copies the hook into a workspace; `--selftest` |

## How the picker was chosen (Max's ruling 2026-11-28: never the wrong harness; none when unsure)

Wrong = a harness given that is not the prompt's job. Covered = right harness given. Numbers: train on the other sets, score the one left out.

| Picker | Wrong | Covered | On |
|---|---|---|---|
| keywords only (`kw`) | 31.5% | 43.5% | blind test |
| keyword scores (`score`) | 28.8% | 46.2% | blind test |
| softmax regression (`lr`, p 0.8) | 8.5% | 75.0% | blind test |
| naive Bayes + keyword markers (`hyb`, margin 2) | 3.5% | 83.1% | blind test |
| `either` (margin 1) | 3.1% | 83.5% | blind test |
| **`strict`: nb margin >= 5 and lr p >= 0.95 agree (default)** | **0 of 1482** | 49.4% | leave-one-set-out, 4 sets |
| `strict` | 2 of 260 (0.8%) | 60.0% | blind test |
| `strict` | **0 of 260** | 76.9% | fresh blind test2 (written after the picker was fixed, scored once) |

The 2 blind misses: a spreadsheet "#N/A" bug picked as build; "write a haiku for each failing test" picked as docs.
A keyword veto (no harness when another job's keywords score higher) was tried: it cost 4-11 points of coverage for 0-3 fewer misses; not used.

NOT measured: that a harness improves a session's quality or lowers its usage. That needs a paid bench run (`workshop/bench/benchGHM.py`), not made.

## Retrain after adding prompts

`python bench_pick.py --train corpus/dev.jsonl --train corpus/trainA.jsonl --train corpus/trainB.jsonl --train corpus/trainC.jsonl --train corpus/test.jsonl --save-model`
