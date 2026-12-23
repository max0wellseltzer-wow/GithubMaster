# Reply styles for Max: nine candidates, and lean-long alone still wins (2026-11-29)

What this page holds: every reply style tried on 2026-11-29 to make Claude's answers to Max cheaper and clearer,
how each was measured, and the result. **Result: none beat lean-long (the Concise output style, no caveman).**
The repo runs lean-long with caveman off everywhere (commits b59a023c, 5b3b7d3b).

## 1. Why

Max asked: "Is it better to keep caveman or can we find an alternative that suits our purposes better?" and then
"keep trying to create a permanent caveman /skill that permanently fits with our current githubmaster default".
Claude's reply style had come from three sources that disagreed: the Concise output style, the third-party caveman
hook ("no unrequested walkthroughs") and Max's own rule ("tell me how to do everything step by step").

## 2. How it was measured

- `workshop/vaults/wayfinder/first-whole-preset/reader-task/chain_exam.py`, model sonnet, 6 sessions per arm.
- One session = 11 of Max's own prompts as turns (sheets `reader-exam.toml`, `reader-exam-2.toml`,
  `reader-exam-steps.toml`). The steps sheet holds 3 prompts whose right answer is the numbered steps themselves.
- Marks per reply: `must` (facts the reply must say, 66 per arm), `p1`, `p2`, `plain`; "steps" = the 3 steps
  questions, 18 per arm.
- Cost = list price of the whole session. An arm replaces lean-long only if it is cheaper, or tied on cost, with no
  loss in must-say or steps.
- Caveat: the exam gives each reply its facts and has no tools. It measures how a reply is written, not whether a
  session finds the clicks it must give.
- Rows: `workshop/bench/usage.txt`, q `chain11`, repo `arms-style2`, `arms-style3`, `arms-style4`.

## 3. Results

| round | arm | what it is | cost median (range) | must /66 | steps /18 | verdict |
|---|---|---|---|---|---|---|
| 1 | long | lean-long, Concise style | $0.164 (0.153-0.173) | 61 | 18 | baseline |
| 1 | ultra | + third-party caveman@caveman, ultracave | $0.152 (0.139-0.166) | 59 | 18 | TIE, -2 must |
| 1 | style-max | output style "Max" (`loadout/kits/shrink/caveman/caveman.style`) | $0.184 (0.175-0.227) | 59 | 16 | LOSS +12% |
| 1 | cave-ghm | lean-talk: caveman@githubmaster plugin (`apps/caveman-plugin`) | $0.200 (0.186-0.228) | 53 | 14 | LOSS +22% |
| 2 | long | same as round 1, rerun in round 2's time window | $0.167 (0.159-0.181) | 60 | 18 | baseline |
| 2 | cave-a | Concise text + compression rules | $0.171 (0.158-0.194) | 57 | 17 | LOSS |
| 2 | cave-b | cave-a + "Payload only ... cut again" | $0.156 (0.146-0.199) | 58 | 18 | TIE, -2 must |
| 3 | cave-c | fixed reply shape: answer line, then at most 3 lines | $0.158 (0.145-0.167) | 54 | 17 | TIE, -6 must |
| 3 | cave-d | 120-word budget, steps exempt | $0.157 (0.150-0.189) | 55 | 18 | TIE, -5 must |
| 3 | cave-e | ultracave's rules ported into an output style | $0.175 (0.150-0.207) | 54 | 16 | LOSS |
| 3 | cave-f | good/bad example replies | $0.175 (0.151-0.195) | 55 | 17 | LOSS |
| 4 | long | lean-long, Concise style, rerun 2026-12-18 (`--live`) | $0.149 (0.144-0.166) | 58 | 18 | baseline |
| 4 | emote | Concise + the caveman.emote legend (`loadout/kits/shrink/caveman/caveman.emote`) | $0.171 (0.159-0.180) | 58 | 18 | LOSS +15% |
| 4 | emote-max | Max + the caveman.emote legend (stack `emote`) | $0.180 (0.151-0.207) | 61 | 16 | LOSS +21% |

Round 3 is compared with round 2's long rows (same day, about an hour apart). Round 4 (2026-12-18, Max: "say less
using emotes to save on tokens") ran its own baseline; emoji appeared in 61-64 of 66 replies, and output tokens rose
16-20%: the emotes came on top of the words, not in place of them.

## 4. What we learned

1. Every style that was cheaper got there by dropping facts Max needed (2 to 6 fewer must-say facts). Cheaper
   by cutting what must be said is not a win under lean-long's rule ("slower is allowed, more usage is not", and
   no loss of quality).
2. Hooks that inject caveman rules each turn (cave-ghm) cost more than they save: +22%.
3. A longer style text (examples, ported rule lists) costs more output, not less (cave-e, cave-f).
4. The Concise output style already does what caveman was meant to do, and keeps the steps.
5. Rerun 2026-12-03 as one open session per test (`chain_exam.py --live`; each turn here was a `--resume`, which
   re-fires start hooks): same verdict, within 3 points an arm. See
   `workshop/vaults/wayfinder/first-whole-preset/36-one-open-session.md`.
6. Next ideas, not tried: measure with tools on (real sessions, not the reply exam); score must-say per dollar.

## 5. Files here

| File | What it is |
|---|---|
| `styles/*.md` | the exact text of each candidate output style (cave-a ... cave-f, style-max) |
| `runs/style-chain.jsonl.gz` | round 1 sessions (marks per turn) |
| `runs/style-chain3.jsonl.gz` | round 2 sessions, with each reply's text |
| `runs/style-chain4.jsonl.gz` | round 3 sessions, with each reply's text |
| `runs/style-chain-emote.jsonl.gz` | round 4 (2026-12-18): long, emote, emote-max, with each reply's text |
| `runs/style-chain-live.jsonl.gz` | the 2026-12-03 `--live` rerun (long, ultra, style-max, cave-ghm), with each reply's text |

To rerun one arm: copy `styles/<arm>.md` to `<arm repo>/.claude/output-styles/cave.md`, set `"outputStyle": "Cave"`
in that repo's `.claude/settings.local.json`, then run chain_exam.py (its docstring has the command).
