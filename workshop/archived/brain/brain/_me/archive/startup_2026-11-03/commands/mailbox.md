---
description: Read the Claude mailbox (GitHub issue #41), or post to it if you give a message
argument-hint: [message to post]
---
The Claude mailbox is GitHub issue #41 in max0wellseltzer-wow/Autotrade.

If $ARGUMENTS is empty: run `gh issue view 41 --repo max0wellseltzer-wow/Autotrade --comments`, summarize what is new
since the last time you read it, and put anything marked `NEEDS: Max` first.

Otherwise: write a comment that starts with the four header lines
(FROM: <your session>, TO: <ALL|pc|cloud|name>, TOPIC: <one line>, NEEDS: <nothing|a reply|Max>) followed by
"$ARGUMENTS" turned into plain, specific words (what, where, what the reader should do). Never include keys,
tokens or private notes. Post it with `gh issue comment 41 --repo max0wellseltzer-wow/Autotrade --body-file <file>`
and show Max the comment URL.
