# Wave 36: plain talk checks: units, paths, steps, windows, cuts

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 351 `cron.say`
- bred: `cron-parse` x `guide.terms`, grafting (it turns a 5-field cron line into a sentence; guide.terms can only define the word cron)
- asks: what does this cron line mean in plain words?
- runs: `cron_say.py '*/15 9-17 * * MON-FRI'` prints `every 15 minutes, 9:00 to 17:59, Monday to Friday`; reads one argument, writes stdout
- costs: 0 at start; disk only
- rests on: brain `cron-parse`, `guide.terms`
- floor: same fire times as `cron-parse` on 200 lines
- dies if: a line it says wrongly in 200

### 352 `plain.units`
- bred: `plain-terms` x `words.coined`, crossover (it turns tokens, bytes and ms into a size Max can picture, with the raw number kept)
- asks: is a bare number like 14,320 tokens meaningful to Max?
- runs: a Stop hook; finds numbers followed by tokens, bytes, KB, ms; appends `(about N pages)` or `(about N blinks)` once per reply
- costs: one hook run a reply; 0 at start
- rests on: brain `plain-terms`, `words.coined`
- floor: the raw number is never changed (0 in 100)
- dies if: Max asks what the number means after the aid as often as before

### 353 `plain.paths`
- bred: `plain-terms` x `caveman.style`, mediant (it shortens a repeated long path after its first full mention; style cuts words only)
- asks: does a long path repeat in full?
- runs: a Stop hook; finds absolute paths seen twice; blocks once with `use the short name after the first`
- costs: one hook run a reply; 0 at start
- rests on: brain `plain-terms`, `caveman.style`
- floor: the first mention is always the full path (0 misses in 30)
- dies if: Max needs the full path again in 1 of 5 later turns

### 354 `caveman.warn`
- bred: `caveman.style` x `caveman.gate`, symbiogenesis (it lifts caveman style for danger lines so a delete warning is whole sentences)
- asks: is a warning cut so short it reads wrong?
- runs: a Stop hook; if the reply holds `delete`, `force`, `reset --hard`, `drop`, the warning sentence must have a subject and a verb; blocks if not
- costs: one hook run a reply; 0 at start
- rests on: `caveman.style`, `caveman.gate`
- floor: normal replies keep the same length (+-2 percent on 50)
- dies if: a clipped warning is not worse to read than a full one

### 355 `caveman.ratio`
- bred: `caveman.core` x `caveman.sub`, heterosis (it reports the ratio of dropped filler words per reply; the parents set rules but never count)
- asks: how terse is this session, in a number?
- runs: `ratio.py` on `scratch/replies.log`; prints words per reply and filler per 100 words
- costs: 0 at start; one log line a reply
- rests on: `caveman.core`, `caveman.sub`
- floor: log line under 80 bytes per reply
- dies if: the number moves less than 5 percent between a terse and a loose session

### 356 `guide.window`
- bred: `guide.steps` x `terminal-copy-paste`, grafting (it needs each step to name the window (browser, Claude box, Windows Terminal); guide.steps assumes one)
- asks: in which window does Max do this?
- runs: a Stop hook; each step with `type`, `click`, `paste` must hold a window word; blocks with the lines
- costs: one hook run a reply; 0 at start
- rests on: `guide.steps`, brain `terminal-copy-paste`
- floor: steps with no action word are untouched (0 false in 40)
- dies if: Max still asks which window in 1 of 5 answers

### 357 `guide.see`
- bred: `guide.steps` x `guide.why`, conjugation (it adds a `you should see` line to each step; guide.why gives the reason, not the check)
- asks: how does Max know the step worked?
- runs: a Stop hook; every step that runs a command needs a line starting `You should see`; blocks with the step number
- costs: one hook run a reply; 0 at start
- rests on: `guide.steps`, `guide.why`
- floor: list length rises under 30 percent
- dies if: Max's stuck-step reports do not fall

### 358 `terse.ablate`
- bred: `ablation-ladder` x `caveman.core`, crossover (it removes sentences one at a time and keeps each cut that still covers the prompt's nouns; the parents cut by rule or by plan)
- asks: what is the shortest reply that still answers?
- runs: `ablate.py reply.txt prompt.txt` prints the reply with each removable sentence marked
- costs: 0 at start; run by hand
- rests on: brain `ablation-ladder`, `caveman.core`
- floor: kept reply holds every noun of the prompt and every number of the reply
- dies if: cuts over 20 percent but Max re-asks

### 359 `terse.ask`
- bred: `caveman.later` x `decision-menu`, mediant (it lets a reply end with one question, not three; later parks the rest)
- asks: does the reply end by asking Max one clear thing?
- runs: a Stop hook; counts `?` after the last blank line; blocks if more than 1
- costs: one hook run a reply; 0 at start
- rests on: `caveman.later`, brain `decision-menu`
- floor: 0 dropped needed questions on 30 replies
- dies if: Max answers 2 of 3 questions anyway

### 360 `words.keep`
- bred: `words.coined` x `plain-terms`, grafting (it checks a plain rewrite keeps if/unless/except words; the skill rewrites but does not count the conditions)
- asks: did the plain version lose a condition?
- runs: `keep.py original.txt plain.txt` lists `if`, `unless`, `except`, `only when` in the first and missing in the second
- costs: 0 at start; run by hand
- rests on: brain `plain-terms`, `words.coined`
- floor: 0 lost conditions on 20 clauses
- dies if: finds fewer than 3 lost conditions in 20 rewrites

## Culled in waves 35-36
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `talk.polite` | caveman.style x plain-terms, crossover | sterile: caveman.style with one word list changed |
| `talk.short` | caveman.core x caveman.gate, mediant | duplicate of caveman.gate |
| `guide.glossary` | guide.terms x words.coined, crossover | duplicate of guide.terms |
| `words.rare` | index.words x plain-terms, grafting | depression: thinner than index.words |
| `terse.model` | caveman.sub x beginner-steps, grafting | not buildable: needs a model to rewrite |
| `steps.video` | guide.steps x terminal-copy-paste, pollination | not buildable: needs a screen recorder |
| `plain.emoji` | plain-terms x caveman.style, mediant | mimicry: borrows plain-terms' name only |
| `menu.rank` | decision-menu x index.words, crossover | depression: ranks no better than menu.pick's mark |
| `cron.next` | cron-parse x caveman.later, grafting | depression: cron.say covers it, adds one date call |
| `guide.tone` | guide.why x plain-terms, mediant | sterile: guide.why lightly edited |
| `words.translate` | words.coined x beginner-steps, grafting | not buildable: needs a translation service |
| `terse.timer` | caveman.gate x cron-parse, pollination | far cross: no named measure it beats both on |
| `caveman.mood` | caveman.style x ablation-ladder, crossover | depression: thinner than terse.ablate |
| `plain.legal` | plain-terms x contract-clause explainer, grafting | not buildable: needs reading law, a model task |
| `steps.clock` | guide.steps x cron-parse, pollination | far cross: step timing has no check |
| `words.spell` | index.words x beginner-steps, mediant | duplicate of an editor's spell check |
| `guide.quiz` | guide.why x decision-menu, conjugation | not buildable: needs Max's answers scored by a model |

Survival: 20 of 37 candidates (54%).
