# Wave 35: short, exact replies Max can follow (checks on length and words)

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 341 `plain.ids`
- bred: `plain-terms` x `guide.terms`, grafting (it checks the insider tags (D12, H4, sha) that guide.terms' word list misses, and plain-terms only asks)
- asks: does this reply use a bare tag Max has not been told the meaning of?
- runs: a Stop hook; reads the reply and the tags already glossed in `scratch/glossed.txt`; blocks once with the tags to explain
- costs: one hook run a reply; 0 at start
- rests on: `guide.terms`, brain `plain-terms`
- floor: no extra block on replies with no tags (0 in 50)
- dies if: a tag shape `[A-Z]\d+` fires on real names (code, file ids) more than 1 reply in 10

### 342 `terse.cap`
- bred: `caveman.gate` x `beginner-steps`, crossover (it caps length by question type; the gate has one cap, the skill none)
- asks: is a yes/no or one-fact answer longer than 40 words?
- runs: a Stop hook; reads the last prompt (ends in `?`, starts with is/does/can) and the reply; blocks over 40 words
- costs: one hook run a reply; 0 at start
- rests on: `caveman.gate`, brain `beginner-steps`
- floor: step lists and how-to answers are never capped (0 blocked in 30)
- dies if: it blocks more than 1 in 20 replies that Max later re-asks

### 343 `terse.opener`
- bred: `caveman.style` x `plain-terms`, mediant (it cuts filler openers by list, between style's rules and the skill's plain tone, and costs no tokens at start)
- asks: does the reply start with filler such as Sure, Great question, I'll now?
- runs: a Stop hook; matches the first sentence against 30 opener patterns; blocks once with the sentence to delete
- costs: one hook run a reply; 0 at start
- rests on: `caveman.style`, brain `plain-terms`
- floor: no loss of the first fact: the first sentence kept holds a noun from the prompt in 95 of 100
- dies if: caveman.style already removes the same openers in 95 percent of replies

### 344 `steps.count`
- bred: `guide.steps` x `decision-menu`, heterosis (it caps steps at 7 and one action each; guide.steps only orders them)
- asks: are there more than 7 steps, or two actions in one step?
- runs: a Stop hook; counts numbered lines and `and then` joins; blocks with the step to split
- costs: one hook run a reply; 0 at start
- rests on: `guide.steps`, brain `decision-menu`
- floor: a 9-step install is split into two lists, not cut
- dies if: Max finishes 2-list answers less often than 1-list ones

### 345 `steps.verb`
- bred: `guide.steps` x `beginner-steps`, grafting (it needs each step to start with a verb (Open, Type, Press); guide.steps checks order only)
- asks: does every step say what Max does with his hands?
- runs: a Stop hook; the first word of each numbered line must be in a 120-verb list; blocks with the bad lines
- costs: one hook run a reply; 0 at start
- rests on: `guide.steps`, brain `beginner-steps`
- floor: 0 false blocks on 40 steps taken from past good answers
- dies if: more than 10 percent of good steps start with a non-listed word

### 346 `steps.paste`
- bred: `caveman.steps` x `terminal-copy-paste`, conjugation (it puts each command in its own fence with no `$` and no comment, so one copy works)
- asks: can Max copy one block and run it?
- runs: a Stop hook; scans fences for a leading `$`, `#` comments or two commands in a block; blocks with the line
- costs: one hook run a reply; 0 at start
- rests on: `caveman.steps`, brain `terminal-copy-paste`
- floor: every fence still runs as written (checked by `bash -n` on 30 fences)
- dies if: `bash -n` shows the rewritten fences break more often than the old ones

### 347 `words.long`
- bred: `caveman.core` x `plain-terms`, crossover (it flags long sentences and long words together; neither parent counts both)
- asks: is any sentence over 25 words or any word over 14 letters?
- runs: a Stop hook; splits on `.`, counts; blocks with the offending sentence
- costs: one hook run a reply; 0 at start
- rests on: `caveman.core`, brain `plain-terms`
- floor: code and paths in fences are skipped (0 false hits in 30)
- dies if: a reading-level score by hand shows no gain on 20 replies

### 348 `words.drift`
- bred: `words.coined` x `guide.terms`, reassortment (it finds one thing called two names in a reply, which neither parent looks for)
- asks: did the reply call one thing by two words?
- runs: a Stop hook; takes coined words from `words.coined`'s list and their glosses; blocks when two names share one gloss
- costs: one hook run a reply; 0 at start
- rests on: `words.coined`, `guide.terms`
- floor: coined words with distinct glosses never collide (0 false in 20 pairs)
- dies if: fewer than 3 real drifts show in 100 past replies

### 349 `menu.pick`
- bred: `decision-menu` x `caveman.later`, heterosis (it forces a marked default and at most 4 options; the skill says so but nothing checks)
- asks: does the list of choices say which one to take?
- runs: a Stop hook; reads lists after `choose`, `options`, `NEEDS_MAX`; blocks if more than 4 or none marked `(take this)`
- costs: one hook run a reply; 0 at start
- rests on: brain `decision-menu`, `caveman.later`
- floor: Max's answer time per choice does not rise on 10 menus
- dies if: Max overrides the marked default on over half of the menus

### 350 `menu.cost`
- bred: `decision-menu` x `guide.why`, pollination (it needs each option to state minutes or risk, which neither parent asks for)
- asks: what does each choice cost Max?
- runs: a Stop hook; each option line must hold `min`, `risk` or `free`; blocks with the bare lines
- costs: one hook run a reply; 0 at start
- rests on: brain `decision-menu`, `guide.why`
- floor: menus stay under 4 options and 120 words
- dies if: Max ignores the cost words in 10 menus

