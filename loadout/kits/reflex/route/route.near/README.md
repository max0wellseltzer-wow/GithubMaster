# route.near: how often it is right

`python -B workshop/bench/nearGHM.py` prints this again (6 seconds, no model). 2026-12-27.

46 tools sleep until the owner asks for them. Each wakes at words its row foresaw. `requests.jsonl` holds 138 sentences that
a helper wrote from the tools' one-line descriptions alone: for each tool one clear request, one that only names the trouble,
and one ordinary request on the same topic that must wake nothing. `near.txt` was written after reading half of them (`seen`),
never the other half (`blind`).

| 46 blind requests | rows alone | sure (Claude gets the answer) | sure or likely (the owner gets a line) |
|---|---|---|---|
| 23 clear | 6 | 12 | 13 |
| 23 that only name the trouble | 2 | 5 | 7 |
| wrong tool | 1 | 0 | 0 |

The rows still answer first. Both together: 19 answered to Claude, 3 more told to the owner, 1 wrong tool (a row's). On the 23 blind near
misses nothing woke.

| ordinary prompts | sure | likely |
|---|---|---|
| 1,251 the marks were set on | 4 | 9 |
| 466 never looked at before | 1 | 7 |

- **It still misses half.** 23 of the 46 blind requests get silence. Silence is the cheap mistake, so the marks are strict.
- The weight of meaning beside shared words was picked by hearing each line of `near.txt` without itself, on the ordinary
  prompts; the blind half was in view while that was done, so read its numbers as a little too kind.
- The helper and the writer of `near.txt` are both Claude. How Max words things was not tested.
- The word table comes from the npm package `wink-embeddings-sg-100d` 1.1.0 (MIT, GRAYPE Systems): 8,000 words cut to 64
  numbers of one byte. It is needed only to make the table anew (`nearGHM.py words`), never to add a line (`route_near.py build`).
- With a real Claude Code and a stand-in server: a prompt that is only `likely` sends the very bytes it sent without this piece.
