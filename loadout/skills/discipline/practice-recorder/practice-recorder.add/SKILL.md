---
name: practice-recorder-add
description: "Records one owner ruling in the practices table, in their exact words with the date. Use when the owner gives a standing rule: 'never do X', 'always Y', 'I do not want Z'. Asks before writing."
---

# Practice recorder (add)

A practice is a rule the owner gave, in his own words. Once a session reworded it, it stopped being his rule. This
adds the owner's exact words as a dated row, after he says yes.

## Steps

1. Take the owner's words from the conversation, copied exactly, with any typos. Do not summarise them.
2. Write the `About` field: two to four words naming the topic (for example "Tests" or "A failing check").
3. Find the table: `loadout/practices/README.md` in the repo. Check the table's last row with
   `grep -n "^|" <README>`.
4. Plan the row with the script, without writing:
   `python3 -B {{GHM}}/loadout/skills/discipline/practice-recorder/practice_rows.py add <README> "<about>" "<owner's words>" <YYYY-MM-DD>`
   Use today's date.
5. Show the owner the planned row and the file, and ask: "Add this row to <README>?" Wait for a yes.
6. After a yes, run the same command with `--write` at the end. Then run
   `python3 -B {{GHM}}/loadout/skills/discipline/practice-recorder/practice_rows.py check <README>` and show `rows: ok`.
7. Reply: `RECORDED: <about>, <date>. Not yet re-read by the owner.`

## Rules

- Exact words only. If the owner's words are unclear, ask him to repeat them. Never tidy them.
- One ruling per row. Two rulings are two rows.
- A row the owner has not seen is not a ruling. Say so in the reply.
- Never edit or delete an old row from here. Changing a row is the owner's decision, after a yes.

## When

Record one owner ruling as a practice row, with the owner's exact words and today's date, in the practices table. Use when the owner gives a standing rule about how to work ("never do X", "always Y", "I do not want Z"), so it is kept in his own words. Asks before every write; the row is never reworded.
