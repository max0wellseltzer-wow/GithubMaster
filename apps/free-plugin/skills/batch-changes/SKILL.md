---
name: batch-changes
description: "For any change to code or a document that touches several places, list every change first, then give them all in one reply, grouped by file or section, so the user applies them once instead of over many messages. Use when a fix spans several files, functions or sections."
---

# Batch the changes

Changes handed out one at a time cost a message each, and the later ones often undo the earlier ones.

1. First, one line per change: `<file or section> | <function or part> | <what changes, five words or fewer>`.
2. Check the list: any line touching something the user has not shown you, ask for that part first (one ask, all parts at once).
3. Then give every change in the same reply, grouped by file, each as only the lines that change with one line saying where they go.
4. End with the one check that shows it all worked (a command, a click, an expected output).
5. A change found later goes in the list again with the others still open, not as a lone follow-up.
6. Fewer, bigger turns: put all searches in one step, all line-range reads in one, all edits in one, and run the tests once. Cut the number of replies, not their length. (GHM bench in Claude Code, not chat: 4/4 right at mean $0.167 on the wide task, -65% against bare; told to take short steps, the model made twice the round trips.)
7. Give edits as exact find-and-replace blocks: each block names the old text, which must appear exactly once in the file, and the new text. A block whose old text appears twice or not at all is not applied; say so and give a longer old text.
8. Before sending, check the fix list for contradictions (fix 4 and fix 8 touching the same line in opposite ways). Overlapping edits go out as one combined block.
