---
name: focus-pack-batch
description: Builds a small verbatim context per question from a big folder of notes. Use when many questions must be answered from one memory or docs folder, or asked for 'focused context per question'.
---

# Focus pack (batch)

For each question on a list, the focus script picks the best sections of the folder, verbatim, up to a token
budget. Each answer then reads one short file, not the whole memory. For one question, use `focus-pack-one`.

## Steps

1. Get the focus script. It is kept inside the longrun page, so copy it out into a scratch folder (not the repo):
   ```bash
   mkdir -p <scratch>/focus
   python3 -S -B -c "
   import sys
   sys.path.insert(0, '{{GHM}}/loadout/kits/find/recall/recall.focus')
   import install
   open(sys.argv[1], 'w', encoding='utf-8').write(install.focus_source())
   " <scratch>/focus/focus.py
   ```
2. Write the questions, one per line, in `<scratch>/q.txt`. Lines starting with `#` are comments.
3. Build one context file per question:
   ```bash
   python3 -S -B <scratch>/focus/focus.py <folder or files> -Q <scratch>/q.txt --budget 1000 --outdir <scratch>/ctx
   ```
   Each file is named after its question. A rerun adds files and does not overwrite them.
4. Answer each question from its own context file only. Quote the line you use with its file and section.
5. A question whose context does not hold the answer gets `not-in-context` (its ladder), not a guess.

## Report

```
QUESTIONS: <n>   budget: <tokens> each
answered:  <n>   not in context: <n>
contexts:  <scratch>/ctx (<n> files)
```

## Rules

- Never load the whole memory next to the focus contexts. The two together repeat the same text.
- The budget is an estimate. Say "about" when you quote a token count.
- The script does not write into the repo. Keep the scratch folder out of it.

## When

Build a small verbatim context for each question on a list, from a big folder of notes or docs, so each answer is read from its own passages only. Use when many questions must be answered from one memory or documentation folder, or when someone asks for focused context per question.
