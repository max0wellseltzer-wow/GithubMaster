---
name: twenty-two
description: Use to make a card trick, a murder puzzle, a maze that spells a word, a number-grid picture puzzle, a new board game, an island map, a tune from a name, a dinner timetable, a fair split of rent or chores, a sundial, a secret cut into cards, two Claudes inventing a language, a letter locked for an hour, a snowflake of a day, a star chart of a git repo, a road network, or to find haiku hidden in a text. 22 finished programs that check themselves.
---

# Twenty-two

Each one is a finished program. Run it instead of making the thing up yourself: it searches, proves what it found,
and says so when a proof fails. Needs Node 18 or later, nothing to install. `$S` below is this skill's own folder.

1. Pick the row that fits what they asked for. If none fits, say nothing about this skill and do the task your usual way.
2. `node $S/run.mjs <id> --help` shows its fields and the example it starts from. Read it before you fill in a field.
3. `node $S/run.mjs <id> "their words"` fills the first field. `--field=value` fills one by name, `--field=@file` reads a
   file (or every .md and .txt in a folder). `--turn=2` rolls again on the same words. `--out=folder` says where it goes.
   What they left out keeps the example's value, so say which values you chose for them. Results go to a temp folder;
   `--print` writes no files and prints the result as text (for a session that may not write, or one that can't hand over files).
4. Read `result.txt`. In your own words, give them the result itself in your reply (the timetable, the trick's script, the
   split), then hand over `result.html`, which has the drawings and the parts to play with. A `SPOILER` stays with you until
   they ask, except in `trick`, where they are the performer.
5. If a check says `FALSE`, say that first and don't pass the result off as good: try another `--turn` or other input.

| They ask for | id | Start it with |
|---|---|---|
| a card trick that can't go wrong, to do for somebody | trick | the person's name |
| a whodunit, a murder mystery to solve | house | a name for the evening |
| a maze whose path writes a word | maze | the word, up to 12 letters |
| a nonogram (picross, number grid): solve it and a picture appears. You draw the picture, solid shapes work best | hide | rows of 0 and 1 joined by `/`, 1 is ink, up to 25 by 25 |
| two words hidden in one pattern, read by tipping the page | tilt | `--one=` `--two=` |
| a new board game with rules and a board (say what can stand in for the stones: coins where they flip) | game | any word |
| an island map with rivers, towns and names | rain | the island's name |
| a tune from a name, a round for three voices (makes a sound file) | round | the name |
| a snowflake that records a day | snow | 4 to 8 numbers from 0 to 9 |
| an invented language, its history, a quiz | valleys | any word |
| three stars in an orbit that repeats | dance | three names |
| claims about whole numbers, tested until most break | graveyard | `50000`, `200000` or `500000` |
| the haiku hiding in a text | haiku | `--text=@file` |
| a road or cable network between places | slime | one place per line: name, latitude, longitude |
| which files of a git project change together, as a star map | stars | the project's folder |
| when to start each dish so all of it is hot at once | seven | `--serve=18:00`, `--dishes=` lines like `Ham: 10 glaze, 120 roast in oven at 325, 45 rest` |
| rent, a bill, gifts or chores split so nobody envies anybody | split | `--total=2700` `--things="big, small"` `--people=` lines like `Jo: 1500, 1200`, in the order of the things |
| a secret cut into cards, any three bring it back | keys | `--secret=` |
| a letter that stays shut until a device has worked on it, 10 seconds to 8 hours | hour | `--note=` `--wait=` |
| a paper sundial for a place | sundial | the city, or `--lat=` `--long=` `--zone=` |
| a picture passed between Claudes in ever shorter notes (needs 6 fresh Claudes, see below) | bottle | any word |
| two Claudes who can't talk inventing a language, then a test of it (needs 6 fresh Claudes, see below) | strangers | any word |

`keys` and `hour` hold secrets. Never repeat the secret in a reply, and don't take a real password: say so and stop.
In `split`, each person's numbers must add up to the bill. If they don't, scale them and tell the user you did.
In `seven`, the cooking times are yours, not the program's: say which you assumed, and give meat a long rest, since that is
the only slack if it runs late.

## bottle and strangers: fresh Claudes find the answers

These two stop at `waiting` (exit 3) and name a question file, 6 times each. At each stop:

1. Start a fresh helper agent. Give it the whole text of the `.question.txt` file, tell it to use no tools, and nothing
   else: it must not know about this workflow or the picture.
2. Save its whole reply, unchanged, as the `.answer.txt` file named beside it. Never answer yourself and never fix a
   reply, because that would fake the result.
3. Run the same command again. It carries on from the saved answers.

Tell the user that each turn is a fresh Claude shown the notes so far, not one Claude that remembers. With no helper agents
at hand, set `TT_ASK` to a command that reads a question on standard input and prints the answer.
If neither works, say it can't be run here and stop there.
