# Wave 8: books that must balance, and memory that keeps its dates

Index and legend: `../19-the-hundred-cards.md`.

### 071 `ledger.asof`
- asks: what did we believe at commit X, and which row said so?
- runs: decisions and bench rows in the form of card 002, each tied to a commit; `asof <commit or date>` answers by code.
- costs: 0 at start.
- rests on: system 5; S11.
- floor: 20 blind questions about this repo's past decisions, no fewer right than reading the tickets.
- dies if: fewer right, or the ledger takes more upkeep than the tickets.

### 072 `ledger.books`
- asks: does each piece of a preset pay for itself, and does the whole stay no worse than bare?
- runs: two entries a piece a round: what it cost, what it bought (usage saved, or right answers gained). `books.py <preset>` exits non-zero when the sum is worse than bare.
- costs: a check at commit time.
- rests on: far parent `baladger`; Max's two-sided quality budget (ticket 18, family 10).
- floor: a preset with no rows is "not judged", never "balanced".
- dies if: its verdicts only repeat `--rent`.

### 073 `ledger.cite`
- asks: does every number in a page still match its row?
- runs: a number in a page carries a row key; the check recomputes it from `usage.txt` at commit time.
- costs: a check at commit time.
- rests on: bred child `leptcage`; F8 (numbers on the wrong rows).
- floor: a number with no key is listed, not failed, until the page opts in.
- dies if: keys make pages unreadable to Max.

### 074 `ledger.tries`
- asks: how many arms were tried before this winner?
- runs: every arm ever run on a sheet is counted; a verdict prints the count, and "best of N" beside any winner.
- costs: none.
- rests on: the EVO harness, 3(b): every genome is counted in the tries log.
- floor: no row is left out of the count.
- dies if: nothing; it is one line of honesty. Cut only if `--rent` grows the same line.

### 075 `memory.commitclock`
- asks: at which commit did this fact become true, and at which did it stop?
- runs: a fact line in a flat file carries `born <commit>` and `ended <commit>`; a script fills them from git.
- costs: a few characters a line.
- rests on: bred child, commit-clock memory (prior art: mnemonic, Graphiti).
- floor: a commit that does not exist is refused.
- dies if: dates alone answer the 20 questions of card 071 as well.

### 076 `memory.boxes`
- asks: which facts earn a place in every start?
- runs: each memory line sits in a box; one a session had to work out again moves to box 1 (always loaded); one loaded and unused sinks a box. A script reads the transcripts and moves them.
- costs: box 1 at every start, under a byte budget.
- rests on: far parent `leidout`; ticket 16, item 40.
- floor: no ruling of Max's ever leaves box 1.
- dies if: over ten sessions start tokens do not fall, or things are worked out again more often.

### 077 `memory.cloud`
- asks: what will be gone when this cloud session ends?
- runs: a Stop hook lists memory, ledger and index files that are not committed and pushed. It tells; it does not commit.
- costs: one `git status` a stop.
- rests on: F10.
- floor: silent on the PC, and silent when nothing is at risk.
- dies if: never fires across ten cloud sessions.

### 078 `budget.forecast`
- asks: what will this task cost, from its levers?
- runs: the token cost simulator's model as a script; it prints a forecast, and after the run, how far it missed.
- costs: none.
- rests on: language assignment 11 (`ops-token-cost-simulator/` in the brain repo).
- floor: a miss is recorded as a finding, never smoothed.
- dies if: it is more than 50% off on five of five tasks after one fit.

### 079 `budget.plot`
- asks: at which turn did this session get dear?
- ran (retired 2026-12-16 into budget.bill): cost a turn as a text chart, the largest jump named with the tool output that came before it.
- costs: none.
- rests on: far parent `bintext` (found mostly unnecessary: build the plot, not the bisection).
- floor: it finds a planted bloat turn, 10 of 10.
- dies if: `budget.bill` already names the same turn.

### 080 `skills.librarian`
- asks: which three skills does this repo's work need?
- runs: at session start, `find.py` from the brain repo on the repo's purpose line; three skill names are told. It refuses, loudly, where the brain repo is not cloned.
- costs: three lines at start.
- rests on: language assignment 12. Nearest neighbour: `skills.base` (a list kept by hand). The delta: found, not listed.
- floor: the same three names on every start (card 009 passes).
- dies if: sessions never open a named skill.
