type: experiment
status: closed 2026-12-04 (written 2026-12-04 by cloud session 012R3Cnd on Max's ask "Do your 8 favorite tasks from here")
blocked-by: none

# 43: the goal line, 5 v 5, four presets against bare, on sonnet

## The goal line (Max's words, verbatim, from the repo)

"Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right,
proven 5 v 5."

## What was run

- Task: `long-task/long-cloud-exam.toml` (sheet label `long-cloud-exam.toml e421333d6a2b`). One long task,
  checked by code.
- Model: sonnet. Ticket 26 ran bare against lean-long on fable; this is the same test on the cheaper model,
  with three more presets.
- 5 arms, 5 runs each, 25 runs. Four chains side by side, each chain goes through the arms in a different
  order, so no arm is tied to one chain or one hour.
- Command, one run: `python -B workshop/bench/benchGHM.py --exam . --questions <sheet> --model sonnet --arm <arm>`
- Keeper before the runs: `KEEP OK (long-cloud-exam.toml: 0 faults)`.
- Rows: `workshop/bench/usage.txt` and `workshop/bench/exams.txt`, dated 2026-12-04, repo path ends `f-proof`.
- Spent: $20.0.

## Results

Dollars a run (sorted):

| arm | runs ($) | mean | vs bare | right | receipt |
|---|---|---|---|---|---|
| bare | 0.93 0.93 1.01 1.03 1.33 | 1.046 | - | 4 of 5 | - |
| lean-long | 0.68 0.76 0.84 0.86 0.91 | 0.810 | -22.6% | 5 of 5 | RECEIPT |
| lean-skeleton | 0.69 0.71 0.72 0.74 0.74 | 0.720 | -31.2% | 5 of 5 | RECEIPT |
| lean-bone | 0.69 0.71 0.71 0.73 0.76 | 0.720 | -31.2% | 5 of 5 | RECEIPT |
| lean-short | 0.56 0.67 0.72 0.75 0.78 | 0.696 | -33.5% | 4 of 5 | no: one answer wrong |

Tokens a run (sorted, thousands):

| arm | runs | mean | vs bare | receipt |
|---|---|---|---|---|
| bare | 2,746 2,879 3,240 3,344 4,191 | 3,280 | - | - |
| lean-long | 2,230 2,264 2,606 2,910 3,082 | 2,618 | -20.2% | no (2,910 and 3,082 are over bare's 2,746) |
| lean-skeleton | 2,129 2,271 2,283 2,355 2,467 | 2,301 | -29.8% | RECEIPT |
| lean-bone | 2,202 2,204 2,249 2,408 2,411 | 2,295 | -30.0% | RECEIPT |
| lean-short | 2,180 2,509 2,627 2,707 3,027 | 2,610 | -20.4% | no |

Receipt rule: at least 3 runs a side, and every run with the preset is cheaper than every run without.

## What it says

1. **The goal line is not met.** Best proven cut in billed tokens: 30% (lean-bone, lean-skeleton). The line
   asks for more than 50%.
2. **lean-bone and lean-skeleton are the first presets with a receipt on both dollars and tokens** on a long
   task, with every answer right. They are also the steadiest: their dearest run ($0.76, $0.74) is under
   bare's cheapest ($0.93).
3. lean-long saves less here (-23% dollars) than the two above, and its token saving has no receipt.
4. lean-short is cheapest by mean but got one answer wrong, so it earns nothing here.
5. bare also got one answer wrong (the $0.93 run of 08:34). 2 wrong of 25 is too few to say a preset makes
   answers better or worse.

## Limits

- One task, one model, one day. Sonnet, not fable. On fable (ticket 26) lean-long cut tokens 24.5%.
- The task runs in one sitting. It does not span sessions that end and start again, so pieces that act
  between sessions cannot show here.
- The two wrong runs were not read to find why.

## Next

- The gap from 30% to 50% is not in these presets. Ticket 31 found 92% of spend comes after 200k of context:
  the place to look is session length (when to clear, see ticket 36, when-to-clear), not more start-of-session trimming.
