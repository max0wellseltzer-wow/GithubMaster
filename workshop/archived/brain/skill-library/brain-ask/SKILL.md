---
name: brain-ask
description: Ask the brain folder a question and get the best file and line, or a plain NOT IN THE BRAIN when nothing matches well. Use instead of reading brain notes by hand when you need what was decided, tried, measured or killed earlier.
---

# brain-ask

`python -S -B C:/Autotrade/brain/ask.py your question words` prints up to 5 `file:line  text` results, best first.
`-n 10` shows more. `--rebuild` forces a new index, which otherwise rebuilds when a note changes.

Read only the line ranges it names. "NOT IN THE BRAIN" means no line matched enough of the rare words: try other words once, then
say the brain doesn't know, and don't guess. Its accuracy is in `brain/library/brain-ask-exam/results.json`.
