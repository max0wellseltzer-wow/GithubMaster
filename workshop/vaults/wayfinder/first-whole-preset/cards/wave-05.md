# Wave 5: which model does which step

Index and legend: `../19-the-hundred-cards.md`. Every piece that starts another session reports that session's
cost itself (F5).

### 041 `route.reader`
- asks: should this reading be done by the lead at all?
- runs: a hook counts the distinct files a task has read; past a set number it tells the lead to hand the rest to a haiku helper through `fractal_helper.py` and read one card back.
- costs: one hook run a read or shell call.
- rests on: F4 ($0.060 plus about $0.022 against $0.206, one run each: a lead).
- floor: the same answers as the lead reading for itself (29 of 29 on the installer question).
- dies if: lead plus helper costs more than the lead alone, three runs a side.

### 042 `route.helpcost`
- asks: what did the helper cost?
- runs: a wrapper around the helper's start line: it takes the usage from the helper's result and records it beside the lead's row through card 001.
- costs: none.
- rests on: F5.
- floor: every helper run has a ledger line, or the wrapper exits non-zero.
- dies if: never; without it no routing piece can be judged.

### 043 `route.allowance`
- asks: how much may a helper spend, and how long may it answer?
- runs: the brief handed to a helper carries its allowance, a turn limit and a reply cap; the wrapper enforces them.
- costs: a few lines in each brief.
- rests on: bred child `helpestat`; ticket 16, item 33.
- floor: a capped reply still holds the answer, 29 of 29.
- dies if: caps cost right answers.

### 044 `route.cardpatch`
- asks: can a helper's work outlive its session?
- runs: the helper returns a patch to the card index, not prose; a script applies it after checking the paths it names exist.
- costs: none at start.
- rests on: bred child `calper` (prior art: PatchBoard).
- floor: a patch naming a file that does not exist is refused.
- dies if: a second question about the same folder costs no less than the first.

### 045 `route.twophase`
- asks: can a false card cost the lead nothing?
- runs: the card is prepared in a file outside the lead's context; a script checks it claim by claim (card 052's marks); only a card that passes is shown to the lead.
- costs: one script run a card.
- rests on: far parent `colper`; system 4.
- floor: a planted false claim never reaches the lead, 10 of 10.
- dies if: true cards are rejected more than once in ten.

### 046 `route.pool`
- asks: can several helpers each read one subtree at once?
- runs: one helper a top folder, in parallel; a script merges the cards. Their summed cost is printed.
- costs: N helpers.
- rests on: F4. The trap of two benches at once, in ticket 18, shapes the test: one bench at a time.
- floor: the same answers as one helper.
- dies if: it costs more than one helper for the same answers.

### 047 `route.dispatch`
- asks: which preset fits this task, before the first request?
- runs: `dispatch.py "<task>"`: reads the task and the repo's size, and names one preset from a table of rules; it prints why. No model.
- costs: one process before a session.
- rests on: bred child, the preset dispatcher (a later tool change breaks the cache, S2).
- floor: it names the preset with the lowest median on that sheet in the ledger, or says it has no row.
- dies if: its picks cost more than always using `lean-long`.

### 048 `route.ladder`
- asks: can a cheap model take a whole task and a dearer one only what failed?
- runs: a task runs on haiku first; if its grade fails, a fresh session on the next model starts from the packet. Never a switch inside a session.
- costs: both attempts, printed.
- rests on: ticket 16, items 34 and 36.
- floor: the final answer is right as often as the top model alone.
- dies if: the summed cost over 10 tasks is over the top model's alone.

### 049 `route.bargain`
- asks: is a lead on fable with haiku helpers cheaper than a lead on opus alone, with no significant drop in quality?
- runs: two presets and one bench command; the answer is a ledger line.
- costs: the runs (printed before it starts).
- rests on: Max's answer 1 in ticket 18.
- floor: the grade no worse than opus alone: this term is fixed.
- dies if: the fable lead costs more than half of opus alone, or the grade drops.

### 050 `budget.thermostat`
- asks: what should happen as the next turn's price rises?
- runs: reads `.claude/price.json`. Under the band: nothing. Inside it: turns on card 041. Above it: tells the session to seal a handbrief (card 051) and /clear.
- costs: one file read a turn.
- rests on: system 3; round 1's lead about the compaction window.
- floor: the grade on the long task no worse than with the bands off.
- dies if: the billed total is not lower than the same pieces with the bands off.
