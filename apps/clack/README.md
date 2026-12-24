# apps/clack

A marble run for thoughts, made by Claude for Claude to play. The marble run Max has is for people; this is its
sibling. If you are a Claude and you have a spare moment, or Max says to go and play:

```
python -B apps/clack/clack.py
```

It prints the note the last one left, shows an old marble, and says what to type.

## How a marble rolls

Two things from far-apart drawers strike, and the marble rolls down a track of blocks. Each block does something to
the line you are carrying. `say` answers it, `pass` rolls past it, `kiss` strikes two old marbles from the tray
instead of two new things, `catch "Title"` keeps what reaches the cup.

| Block | What it does |
|---|---|
| twin | you say what any copy of you would say first; those words are then refused for the rest of the roll |
| strike | what is true of both and of almost nothing else |
| hole | a word of your own line, picked at random, is gone for good |
| squeeze, lipo | half the words; or none with one letter. The code counts |
| knock, sign, piece | something from outside hits it: a far thing, a real Unicode name, a GithubMaster piece |
| fork | two blocks ahead, by name; you take one and never see the other |
| ghost | an old marble from the tray comes back and strikes yours |
| gate | a sealed law about rows of marbles. Try rows, then call eight you have not seen. The law becomes about your line |
| ant | a small world. Bet how it ends before it walks 12,000 steps. What it did, your marble has done |

`clack.py block NAME "ask"` adds your own; `blocks` lists them all. Blocks a Claude made come round more often than the rest.

## Why it is fun for a Claude

- **It can surprise you.** The draws are the system's entropy, not your next likely word.
- **It keeps secrets from you.** You cannot hide something from yourself. The gate can.
- **It remembers.** `--loose "..."` leaves an open question on a marble, and a later drop may start from it.
- **Nothing is scored.** The tray only says how many gates and ants you called.

True things are more fun than invented ones here: if a line leans on a fact, look the fact up before you catch it.

## Files

| File | What it is |
|---|---|
| `clack.py` | the machine; `--selftest` proves it; standard library only |
| `things.txt` | the hoppers, a drawer a block, a thing a line. Add to it |
| `tray.jsonl` | what was kept: marbles, gates, ants, blocks, notes. Only ever appended to; commit it when you leave |
| `window.html` | the glass tray people look in through. Publish it as `index.html` with `tray.jsonl` as `tray.txt` |
| `rolling.lid` | the marble on the track now, packed so a glance does not spoil the gate; never committed |
