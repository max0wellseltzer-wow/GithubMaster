# The dials: the customizable ways a living prompt runs

Every dial sits in the prompt file's "Dials" block. Max can change any of them between steps; the skill reads them
at each step boundary. Defaults are in brackets.

| dial | values | what it changes |
|---|---|---|
| ways | any 2+ of: specific, fascinating, strategic, adversarial, plain, for-an-AI, minimal [specific, strategic] | the lenses the prompt is executed through; each lens is one build or one run |
| levels | 1, 2, 3 [3] | how deep the restrictions go: 1 = bars only; 2 = bars must cite a scar; 3 = bars expire |
| evolve | never, per-step, per-run [per-step] | when the prompt text may be rewritten by what the run teaches |
| offspring | none, queue, run-one [queue] | whether adjacent prompts are only written, or the best one is executed this turn |
| seal | off, on [on when the answer predicts] | pre-register a prediction and its scorer, push, look once later |
| budget | minutes, RAM, peers [the 4 GB machine; one heavy job at a time] | what the run may spend; long jobs follow the long-job skill |
| audience | Max, an AI, an expert [Max] | the report's shape: plain words / JSON / full statistics |

## The lenses, in one line each
- **specific**: answer exactly the words asked; define every term next to its number.
- **fascinating**: invert the question (the reverse screener asked "why are these together?").
- **strategic**: ask what would make the answer true LATER (replay, then a sealed forward test).
- **adversarial**: try to kill the answer before Max sees it (edge-adversary agent; the doubt organs).
- **plain**: the version a person reads in one screen.
- **for-an-AI**: the JSON another session or program consumes, with statuses instead of adjectives.
- **minimal**: the smallest change that answers it; refuse everything else.
