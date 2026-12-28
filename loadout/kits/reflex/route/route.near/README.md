# route.near: how often it is right

`python -B workshop/bench/nearGHM.py` prints this again (3 seconds, no model). 2026-12-28.

46 tools sleep until the owner asks for them. Each wakes at words its row foresaw; this piece hears the rest. `requests.jsonl`
holds what a helper wrote from the tools' one-line descriptions alone, never having seen `near.txt`: 138 sentences on 2026-12-27
(`seen` and `blind`; a third are ordinary requests on the same topic that must wake nothing) and 92 on 2026-12-28 (`fresh`).

Rows and this piece together, on requests nobody tuned on:

| | answered | told to the owner | wrong tool answered | told wrong | silence |
|---|---|---|---|---|---|
| 46 `blind`, rows alone | 8 | 0 | 1 | 0 | 37 |
| 46 `blind`, 2026-12-27 | 19 | 3 | 1 | 0 | 23 |
| 46 `blind`, now | 19 | 10 | 1 | 2 | 14 |
| 92 `fresh`, 2026-12-27 | 31 | 11 | 1 | 5 | 44 |
| 92 `fresh`, now | 32 | 32 | 0 | 1 | 27 |

Of 1,251 ordinary prompts the marks were set on 3 wake a tool and 9 tell the owner; of 466 never looked at before, 2 and 8.

- What changed on 2026-12-28: 364 more ways of saying it in `near.txt`; two measures in place of one (is it far ahead of the
  next tool: answer; is it one of the likeliest two: name both to the owner alone); the lines are read once by `build`.
- **It still misses a quarter to a third**, nearly all of them complaints that hold no word of what is wrong. A lower mark would hear more
  of them and speak up at ordinary prompts too. Silence is the cheap mistake.
- The weights were picked by hearing each line of `near.txt` without itself. The `blind` numbers were in view on 2026-12-27; `fresh`
  was read by nobody before these numbers. While choosing between two shapes of the measure its totals were seen four times.
- The helpers and the writer of `near.txt` are all Claude. How Max words things was not tested.
- The word table comes from the npm package `wink-embeddings-sg-100d` 1.1.0 (MIT, GRAYPE Systems): 8,000 words cut to 64
  numbers of one byte. It is needed only to make the table anew (`nearGHM.py words`), never to add a line (`route_near.py build`).
- With a real Claude Code and a stand-in server: a prompt that is only `likely` sends the very bytes it sent without this piece.
